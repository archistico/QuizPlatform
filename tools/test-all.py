"""Cumulative local gate. No migrations or mutations of var/app.db.
--full requires pre-installed Composer dependencies and pdo_sqlite.
--epub optionally adds the original R05 source audit.
"""
import argparse, hashlib, os, pathlib, shutil, subprocess, sys, tempfile, zipfile
from qa_isolation import copy_runtime
from qa_archive import copy_historical_workspace
root=pathlib.Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(); p.add_argument('--full',action='store_true');p.add_argument('--epub',type=pathlib.Path);p.add_argument('--archive',type=pathlib.Path,help='Historical data/evidence ZIP; replay in disposable copy');args=p.parse_args()
php=shutil.which('php')
if not php: sys.exit('PHP not available')
env=os.environ.copy();env.update(APP_ENV='test',APP_DEBUG='0',APP_SECRET='test-only-not-for-production',DATABASE_URL='sqlite:///:memory:',GOOGLE_CLIENT_ID='',GOOGLE_CLIENT_SECRET='',EDITOR_GOOGLE_SUBJECTS='',GOOGLE_REDIRECT_URI='http://localhost/auth/google/callback')
# Test DBAL suites use their own explicit in-memory connection. Console checks use this isolated URL.
files=[root/name for name in ('var/app.db','var/app.db-wal','var/app.db-shm','var/app.db-journal','composer.lock','.env.local')]
def hashes(): return {str(x.relative_to(root)):hashlib.sha256(x.read_bytes()).hexdigest() if x.exists() else None for x in files}
initial=hashes();failed=[];passed=[];skipped=[]
def run(name,cmd,cwd=root):
    print('\n== '+name+' ==',flush=True)
    code=subprocess.run(cmd,cwd=cwd,env=env).returncode
    (passed if code==0 else failed).append(name)
python_tests=['test-schema-r04.py','test-catalog-r06a.py','test-ranking-sql-r08a.py','test-ranking-r08b.py','test-progress-r08c.py','test-security-r09b.py','test-active-ux01.py','test-center-ux03.py','test-board-ux04.py','test-ui-ux05.py','test-audit-ux06.py','test-qualification-sql-r09c3a2.py','test-editorial-ui-r09c3b.py','test-withdrawal-r09c3c.py','test-typography-r09c4.py','test-load-books-r09c4d.py','test-catalog-audit-r09c4e.py','test-cinema-audit-r09c4e1.py','test-stage-books-r09c4e2.py','test-typography-audit-r09c4f.py','test-multi-typography-r09c4f2.py','test-media-sql-r09c4g1.py','test-media-ui-r09c4g1.py','test-cinema-stage-r09c4g2.py','test-publish-typography-r09c4h.py','test-concurrency-r09c5b.py','test-security-package-r09c5c.py','audit-equity-r09c5d1.py','design-equity-r09c5d2.py','test-clean-package-r09c6b1b.py','test-query-contract-r09c6b3.py','test-interface-r09c6c1.py']
php_tests=['test-session-r03a.php','test-identity-r07a.php','test-ranking-r08a.php','test-editorial-r09a.php','test-security-r09b.php','test-center-filter-ux03.php','test-qualification-r09c3a2.php','test-editorial-r09c3b.php','test-inline-r09c4.php','test-recovery-plan-r09c4b.php','test-multi-typography-plan-r09c4f2.php','test-raster-r09c4g1.php','test-security-r09c5c.php','test-sqlite-write-r09c5d2a.php','test-rsa-fixture-r09c5d2a.php','test-sql-query-r09c6b.php','test-use-cases-r09c6b2.php']
integration=['test-session-r06b.php','test-session-r06c.php','test-correction-r07b.php','test-ranking-dbal-r08b.php','test-editorial-dbal-r09a.php','test-web-r07b.php','test-session-ux02.php','test-qualification-dbal-r09c3a2.php','test-withdrawal-dbal-r09c3c.php','test-typography-dbal-r09c4.php','test-recovery-dbal-r09c4b.php','test-multi-typography-dbal-r09c4f2.php','test-media-dbal-r09c4g1.php','test-publish-typography-dbal-r09c4h.php','test-concurrency-dbal-r09c5b.php','test-security-http-r09c5c.php','test-use-cases-dbal-r09c6b2.php']
historical_tests=['test-load-books-r09c4d.py', 'test-catalog-audit-r09c4e.py', 'test-cinema-audit-r09c4e1.py', 'test-stage-books-r09c4e2.py', 'test-typography-audit-r09c4f.py', 'test-multi-typography-r09c4f2.py', 'test-cinema-stage-r09c4g2.py', 'test-publish-typography-r09c4h.py', 'design-equity-r09c5d2.py']
print('QuizPlatform R09C6C1 — cumulative test runner',flush=True)
print(f'Project: {root}',flush=True)
print(f'Groups configured: {len(python_tests)} Python ({len(historical_tests)} historical), {len(php_tests)} PHP, {len(integration)+2} full integration/console',flush=True)
try:
    for name in python_tests:
        if name not in historical_tests: run(name,[sys.executable,'tools/'+name])
    if args.archive:
        with tempfile.TemporaryDirectory(prefix='quizplatform-history-') as td:
            app=pathlib.Path(td)/'app'
            try:
                count=copy_historical_workspace(root,app,args.archive.resolve())
            except (OSError,ValueError,RuntimeError,zipfile.BadZipFile) as exc:
                failed.append('Historical archive preflight: '+str(exc));skipped.extend(historical_tests)
            else:
                print(f'Historical QA: {count} verified archived files in disposable copy',flush=True)
                for name in historical_tests: run(name,[sys.executable,'tools/'+name],cwd=app)
    else:
        skipped.extend(name+' (historical archive optional)' for name in historical_tests)
    run('qualification-r09c3a self-test',[sys.executable,'tools/simulate-qualification-r09c3a.py','--self-test'])
    for name in php_tests: run(name,[php,'tools/'+name])
    if args.epub:
        run('test-import-r05.py',[sys.executable,'tools/test-import-r05.py',str(args.epub.resolve())])
        run('EPUB typography audit',[sys.executable,'tools/test-typography-r09c4.py','--epub',str(args.epub.resolve())])
        run('EPUB recovery plan',[sys.executable,'tools/test-recovery-r09c4b.py','--epub',str(args.epub.resolve())])
    else: skipped.append('EPUB audit (optional)')
    lint_files=sorted(x for folder in ['src','tools','migrations','public'] for x in (root/folder).rglob('*.php'))
    bad=[str(x.relative_to(root)) for x in lint_files if subprocess.run([php,'-l',str(x)],cwd=root,stdout=subprocess.DEVNULL,env=env).returncode]
    print(f'PHP lint: {len(lint_files)-len(bad)}/{len(lint_files)}'); (failed if bad else passed).append('PHP lint')
    if bad: print('\n'.join(bad))
    if args.full:
        ready=(root/'vendor/autoload.php').is_file() and subprocess.run([php,'-r','exit(extension_loaded("pdo_sqlite") ? 0 : 1);'],env=env).returncode==0
        if ready:
            # Avoid stale compiled test containers and local environment overrides.
            with tempfile.TemporaryDirectory(prefix='quizplatform-full-') as td:
                app=pathlib.Path(td)/'app'
                copy_runtime(root,app,include_tools=True)
                print('Full integration: fresh isolated runtime (no DB, credentials or cache copied)',flush=True)
                for name in integration: run(name,[php,'tools/'+name],cwd=app)
                run('Symfony about',[php,'bin/console','about','--env=test'],cwd=app)
                run('Twig lint',[php,'bin/console','lint:twig','templates','--env=test'],cwd=app)
        else: failed.append('Full preflight: vendor/autoload.php or pdo_sqlite missing');skipped.extend(integration+['Symfony about','Twig lint'])
    else: skipped.extend(integration+['Symfony about','Twig lint'])
finally:
    if hashes()!=initial: failed.append('Development database, local configuration or lock changed')
    else: passed.append('Development database/configuration/lock unchanged')
print('\nPassed:',len(passed),'Failed:',len(failed),'Skipped:',len(skipped))
for name in failed: print('FAIL',name)
for name in skipped: print('SKIP',name)
sys.exit(1 if failed else 0)
