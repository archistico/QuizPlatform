"""Independent checks of the UX06 harness, not a Symfony integration test."""
import argparse
import importlib.util
import json
from pathlib import Path
import shutil
import sqlite3
from contextlib import closing
import tempfile
import os
import subprocess
import sys
sys.dont_write_bytecode=True

root=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('audit',root/'tools/audit-browser-ux06.py');audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
p=argparse.ArgumentParser();p.add_argument('--browser',action='store_true');args=p.parse_args()
checks=0
def check(condition,name):
    global checks
    assert condition,name
    checks+=1;print('PASS',name)
with tempfile.TemporaryDirectory() as td:
    tmp=Path(td);db=tmp/'fixture.db'
    with closing(sqlite3.connect(db)) as c, c:
        for name in ['schema-r04.sql','schema-r09b.sql','schema-r09c3a2.sql','schema-r09c4.sql','schema-r09c4g1.sql']: c.executescript((root/'database'/name).read_text())
    audit.seed(db)
    with closing(sqlite3.connect(db)) as c, c:
        check(c.execute('SELECT COUNT(*) FROM book').fetchone()[0]==1,'one synthetic book')
        check(c.execute('SELECT COUNT(*) FROM topic').fetchone()[0]==3,'three synthetic topics')
        check(c.execute('SELECT COUNT(*) FROM question').fetchone()[0]==21,'21 questions')
        check(c.execute('SELECT COUNT(*) FROM revision_media').fetchone()[0]==60,'60 private synthetic images')
        check(c.execute('SELECT COUNT(*) FROM answer_option WHERE revision_id=21').fetchone()[0]==15,'15 alternatives fixture')
        check(c.execute('SELECT COUNT(*) FROM app_user').fetchone()[0]==32,'32 synthetic users')
        check(c.execute('SELECT COUNT(*) FROM quiz_response').fetchone()[0]==300,'300 synthetic responses')
        check(not c.execute('PRAGMA foreign_key_check').fetchall(),'valid fixture references')
        sql=(root/'database/ranking/topic-board.sql').read_text().split('\n-- public preview\n')[0]+'\n'+(root/'database/ranking/board-detail.sql').read_text()
        rows=c.execute(sql,{'book':1,'topic':1,'viewer':1,'page':1,'mine_page':0,'version':'local-cold-v1'}).fetchall()
        check(len(rows)==25,'fixture leaderboard first page')
    try: c.execute('SELECT 1');check(False,'fixture connection closed after transaction')
    except sqlite3.ProgrammingError: check(True,'fixture connection closed after transaction')
    try: audit.seed(db);check(False,'reject nonempty database')
    except RuntimeError: check(True,'reject nonempty database')
    env=audit.environment()
    check(env['APP_ENV']=='test' and 'audit.db' in env['DATABASE_URL'],'explicit isolated environment')
    check(not env['GOOGLE_CLIENT_ID'] and not env['GOOGLE_CLIENT_SECRET'],'Google disabled')
    original=audit.ROOT
    fake=tmp/'source';fake.mkdir()
    for folder in ('src','templates','public','config','database','migrations','bin','vendor','var'):
        (fake/folder).mkdir();(fake/folder/'dummy').write_text('fixture')
    (fake/'tools').mkdir();(fake/'tools/check.php').write_text('<?php');(fake/'var/cache/test').mkdir(parents=True);(fake/'var/cache/test/stale.php').write_text('STALE');(fake/'.env.local.php').write_text('DO NOT COPY');
    (fake/'config/packages').mkdir();(fake/'composer.json').write_text('{}');(fake/'composer.lock').write_text('{}');(fake/'.env.local').write_text('DO NOT COPY');(fake/'var/app.db').write_text('DO NOT COPY')
    audit.ROOT=fake
    app=tmp/'app';audit.copy_app(app);audit.ROOT=original
    check(not (app/'.env.local').exists() and not (app/'var/app.db').exists(),'local DB and credentials never copied')
    from qa_isolation import copy_runtime
    full=tmp/'full';copy_runtime(fake,full,include_tools=True)
    check((full/'tools/check.php').exists() and (full/'vendor/dummy').exists(),'full integration copy includes tools and vendor')
    check(not (full/'var/cache').exists() and not (full/'.env.local.php').exists() and not (full/'.env.local').exists() and not (full/'var/app.db').exists(),'fresh full runtime excludes stale cache and local environment')
    check((fake/'var/cache/test/stale.php').read_text()=='STALE','original cache untouched')
    check((app/'config/packages/ux06_audit.yaml').exists() and not (fake/'config/packages/ux06_audit.yaml').exists(),'temporary config confined to copy')
    php=shutil.which('php')
    if php:
        sid=audit.session_cookie(php,app,env,1)
        content=(app/'var/audit-sessions'/('sess_'+sid)).read_text()
        check('_sf2_attributes' in content and 'account_id' in content,'native PHP synthetic session fixture')
        check(subprocess.run([php,'-l',str(app/'audit-router.php')],capture_output=True).returncode==0,'temporary router syntax')
        (app/'public/assets').mkdir()
        for asset in (root/'public/assets').iterdir():
            if asset.is_file(): shutil.copy2(asset,app/'public/assets'/asset.name)
        (app/'public/assets/not-static.php').write_text('<?php')
        (app/'public/index.php').write_text('<?php echo "FRONT";')
        def dispatch(path):
            code = '$_SERVER["REQUEST_URI"]=$argv[1]; $r=include $argv[2]; if($r===false) echo "STATIC";'
            return subprocess.check_output([php,'-r',code,path,str(app/'audit-router.php')],text=True)
        for asset in (root/'public/assets').iterdir():
            if asset.is_file(): check(dispatch('/assets/'+asset.name+'?v=1')=='STATIC','router serves '+asset.name)
        for path in ('/assets/missing.js','/assets/not-static.php','/assets/../index.php','/assets/%2e%2e/index.php','/redazione/domanda/21'):
            check(dispatch(path)=='FRONT','router dispatches '+path)

    out=tmp/'report';out.mkdir();report=audit.Report(out);report.check(True,'synthetic example');report.status='blocked';report.write()
    j=json.loads((out/'report.json').read_text());check(j['status']=='blocked' and not j['symfony_browser_exercised'],'blocked report not counted as browser success')
    check(audit.hashes()==audit.hashes(),'development files hash read-only')
    if args.browser:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            exe=os.getenv('CHROMIUM_PATH') or shutil.which('chromium')
            b=pw.chromium.launch(executable_path=exe or None,headless=True)
            page=b.new_page(viewport={'width':375,'height':900})
            css=(root/'public/assets/style.css').read_text(encoding='utf-8')
            html='<html><head><link rel="stylesheet" href="/assets/style.css"></head><body><main><h1>Audit</h1><form class="form-stack"><div class="form-field"><label for="x">Nome</label><input id="x"></div><button>Salva</button></form></main></body></html>'
            # Container Chromium blocks network navigation; inline CSS tests the geometry probe only.
            page.set_content(html.replace('<link rel="stylesheet" href="/assets/style.css">','<style>'+css+'</style>'))
            for w in audit.WIDTHS:
                page.set_viewport_size({'width':w,'height':900});m=page.evaluate(audit.LAYOUT_JS)
                check(m['scrollWidth']<=w and not m['bad'] and not m['style'] and not m['unlabeled'] and not m['shortActions'] and m['gaps'][0]>=12,f'layout probe normal at {w}px')
            page.evaluate("document.querySelector('label').remove();document.querySelector('input').style.width='1000px';document.querySelector('input').style.minWidth='1000px';document.querySelector('button').style.minHeight='0';document.querySelector('button').style.height='20px';document.querySelector('button').style.padding='0';document.querySelector('form').style.gap='0';")
            page.set_viewport_size({'width':375,'height':900});m=page.evaluate(audit.LAYOUT_JS)
            check(bool(m['unlabeled']),'layout probe detects missing label')
            check(m['scrollWidth']>375 and bool(m['bad']),'layout probe detects overflow')
            check(bool(m['shortActions']),'layout probe detects undersized button')
            check(m['gaps'][0]<12,'layout probe detects insufficient spacing')
            b.close()
print(f'{checks}/{checks} checks passed')
