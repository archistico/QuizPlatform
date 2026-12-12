"""Production allowlist, reproducibility, and real process contention of the PHP limiter."""
import concurrent.futures
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

root=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('builder',root/'tools/build-production-r09c5c.py')
builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)
n=0

def check(ok,label):
    global n
    if not ok: raise AssertionError(label)
    n+=1; print('PASS',label,flush=True)

with tempfile.TemporaryDirectory(prefix='quiz-c5c-') as td:
    tmp=Path(td)
    out=tmp/'prod.zip'; count=builder.build(root,out)
    second=tmp/'prod2.zip';builder.build(root,second)
    check(out.read_bytes()==second.read_bytes(),'production ZIP reproducible')
    with zipfile.ZipFile(out) as z:
        names=z.namelist();files={x.removeprefix('QuizPlatform/'):z.read(x) for x in names if not x.endswith('/')}
        check(z.testzip() is None and all(x.startswith('QuizPlatform/') for x in names),'archive integrity and one root')
        check(len(files)==count+1,'manifest entry count')
        manifest=files.pop('SHA256SUMS').decode().splitlines();expected={name[2:]:digest for digest,name in (line.split('  ',1) for line in manifest)}
        check(expected=={name:hashlib.sha256(data).hexdigest() for name,data in files.items()},'all production hashes correct')
        check(files['.env']==builder.PROD_ENV and b'APP_ENV=prod' in files['.env'] and b'APP_SECRET=\n' in files['.env'],'generated empty production env')
        check(not any(x.startswith(('var/','data/','tools/','prototype/','vendor/','artifacts/')) or x.endswith(('.db','.epub','.zip','.env.local')) for x in files),'no dev data or tooling')
        check({x for x in files if x.startswith('public/')}=={'public/index.php','public/assets/style.css','public/assets/editorial-options.js'},'exact public paths')
        check('config/editorial-review-r05.json' in files and not any(x.startswith('evidence/') for x in files),'only required flag register')
        flags=json.loads(files['config/editorial-review-r05.json']);check(all(set(x)=={'number','flags'} for x in flags['issues']),'flag register has no source text')
        check(files['composer.lock']==(root/'composer.lock').read_bytes(),'locked dependencies preserved')
        check(all((p.relative_to(root).as_posix() in files) for p in (root/'migrations').glob('*.php')),'all migrations included')
    # The builder must reject a new public file, and unknown runtime extensions.
    fixture=tmp/'fixture';fixture.mkdir()
    for name,data in builder.selected(root):
        p=fixture/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    bad=fixture/'public'/'backup.sql';bad.write_text('synthetic')
    try: list(builder.selected(fixture))
    except ValueError:check(True,'unexpected public file rejected')
    else:raise AssertionError('unsafe public file accepted')
    bad.unlink();bad=fixture/'src'/'credentials.txt';bad.write_text('synthetic')
    try: list(builder.selected(fixture))
    except ValueError:check(True,'unexpected runtime file rejected')
    else:raise AssertionError('unexpected runtime file accepted')
    bad.unlink()
    try: builder.build(fixture,fixture/'archive.zip')
    except ValueError:check(True,'archive inside project rejected')
    else:raise AssertionError('archive inside project allowed')
    php=shutil.which('php');assert php
    worker='require $argv[1]; $l=new App\\Infrastructure\\AuthRateLimit($argv[2],"synthetic-key-for-concurrency"); echo $l->consume("google_start","192.0.2.5",601);'
    store=tmp/'store'
    def request(_):
        p=subprocess.run([php,'-r',worker,'--',str(root/'src/Infrastructure/AuthRateLimit.php'),str(store)],capture_output=True,text=True,timeout=10,check=True)
        return int(p.stdout)
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool: results=list(pool.map(request,range(20)))
    check(results.count(0)==10 and results.count(599)==10,'20 processes: precisely ten allowed, ten denied')
    state=json.loads((store/'auth.json').read_text());check(list(state['counts'].values())==[10],'no lost counter updates')
    check(not list(store.glob('auth-*')),'no leftover atomic-write temporary files')
print(f'{n} production and contention checks passed')
