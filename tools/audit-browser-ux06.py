"""UX06: real Symfony browser audit, isolated synthetic data, no Google calls.
Run from any directory. Requires composer install and Playwright Chromium.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import sqlite3
from contextlib import closing
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from qa_isolation import copy_runtime

ROOT = Path(__file__).resolve().parents[1]
WIDTHS = (320, 375, 768, 1440)
SLUG = 'audit-ux06'
BOOK = '/libri/' + SLUG
BOARD = '/classifiche/' + SLUG
TOPIC = BOARD + '/argomento/1'
LAYOUT_JS = r'''() => {
 const visible = e => e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden';
 const rect = e => e.getBoundingClientRect();
 const bad = [...document.querySelectorAll('main input:not([type=hidden]), main select, main textarea, main button, main .button, main .panel, main .ranking-table, main .table-scroll')].filter(e => visible(e) && !e.closest('.ranking-table table,.table-scroll table') && (rect(e).right > innerWidth+1 || rect(e).left < -1)).map(e=>({tag:e.tagName,id:e.id,cls:e.className}));
 const unlabeled = [...document.querySelectorAll('main input:not([type=hidden]), main textarea, main select')].filter(e=>visible(e)&& !(e.labels?.length || e.getAttribute('aria-label') || e.getAttribute('aria-labelledby'))).map(e=>({tag:e.tagName,name:e.name,id:e.id}));
 const shortActions = [...document.querySelectorAll('main button, main .button')].filter(e=>visible(e)&&rect(e).height<43).map(e=>({text:e.textContent.trim().slice(0,100),height:rect(e).height}));
 const gaps = [...document.querySelectorAll('.form-stack')].map(f=>{const field=f.querySelector(':scope > .form-field');const action=f.querySelector(':scope > button');return field&&action?Math.round(rect(action).top-rect(field).bottom):null}).filter(x=>x!==null);
 return {viewport:innerWidth,scrollWidth:document.documentElement.scrollWidth,bad,unlabeled,shortActions,gaps,main:document.querySelectorAll('main').length,h1:document.querySelectorAll('main h1').length,style:!![...document.styleSheets].find(s=>s.href?.includes('/assets/style.css'))};
}'''


def hashes(root=ROOT):
    paths = ['var/app.db','var/app.db-wal','var/app.db-shm','var/app.db-journal','.env.local','composer.lock']
    return {p:hashlib.sha256((root/p).read_bytes()).hexdigest() if (root/p).is_file() else None for p in paths}


def seed(db):
    """Populate only an explicitly passed, empty migrated synthetic DB."""
    with closing(sqlite3.connect(db)) as c, c:
        c.execute('PRAGMA foreign_keys=ON')
        if c.execute('SELECT COUNT(*) FROM book').fetchone()[0]:
            raise RuntimeError('Refusing to seed nonempty database')
        now = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        c.execute("INSERT INTO book VALUES(1,?,?,'Autore sintetico','published')", ('Libro di prova UX06 — titolo lungo per verificare la navigazione responsive',SLUG))
        c.execute("INSERT INTO macro_area VALUES(1,1,'Macroarea dimostrativa',1)")
        c.executemany('INSERT INTO topic VALUES(?,1,?,?)', [(1,'Argomento Alfa',1),(2,'Argomento Beta con titolo lungo',2),(3,'Quindici alternative',3)])
        for q in range(1,22):
            topic = 1 if q<=10 else 2 if q<=20 else 3
            c.execute('INSERT INTO question VALUES(?,?,?)',(q,topic,q))
            c.execute("INSERT INTO question_revision(id,question_id,revision,prompt,explanation,status) VALUES(?,?,1,?,?,'draft')",(q,q,f'Quesito sintetico {q}: seleziona la risposta prevista. Questa frase più lunga verifica il ritorno a capo senza alterare la struttura della pagina.', 'Spiegazione sintetica di verifica.'))
            for i in range(1,16 if q==21 else 5):
                c.execute('INSERT INTO answer_option(id,revision_id,position,label,is_correct) VALUES(?,?,?,?,?)',(q*100+i,q,i,f'Alternativa {i} — testo sintetico di lunghezza variabile per il controllo della visualizzazione.',int(i==1)))
        # Trusted synthetic raster, attached before publishing the assigned revision.
        png=(ROOT/'tools/fixtures/media-r09c4g1.png').read_bytes()
        for q in range(1,11):
            for slot,option in [('prompt',None),*[('option',q*100+i) for i in range(1,5)],('explanation',None)]:
                c.execute("INSERT INTO revision_media(revision_id,slot,option_id,position,mime,width,height,alt,sha256,content) VALUES(?,?,?,1,'image/png',640,180,?,?,?)",(q,slot,option,'Diagramma sintetico '+slot,hashlib.sha256(png).hexdigest(),png))
        c.execute("UPDATE question_revision SET status='published'")
        c.execute("UPDATE question_revision SET prompt_markup=replace(prompt,'Quesito','<em>Quesito</em>'),explanation_markup='<strong>Spiegazione</strong> sintetica di verifica.'")
        c.execute("UPDATE answer_option SET label_markup=replace(label,'Alternativa','<u>Alternativa</u>')")
        for uid,nick in [(1,'ZetaAudit'),(2,'MobileAudit')]+[(i,f'Giocatore{i:02}') for i in range(3,33)]:
            c.execute('INSERT INTO app_user VALUES(?,?,?,?)',(uid,nick,nick.lower(),now))
            c.execute("INSERT INTO external_identity VALUES(?,?,'google',?)",(uid,uid,f'audit-ux06-{uid}'))
            if uid<3: continue
            c.execute("INSERT INTO quiz_session VALUES(?,?,1,'competitive','completed',?)",(uid,uid,now))
            for q in range(1,11):
                sq=uid*100+q
                c.execute('INSERT INTO session_question VALUES(?,?,?,?,?,?)',(sq,uid,q,q,q,now))
                c.execute('INSERT INTO first_exposure(user_id,question_id,session_question_id) VALUES(?,?,?)',(uid,q,sq))
                c.execute("INSERT INTO quiz_response(session_question_id,revision_id,option_id,outcome,recorded_at) VALUES(?,?,?,'correct',?)",(sq,q,q*100+1,now))
        if c.execute('PRAGMA foreign_key_check').fetchall(): raise RuntimeError('Invalid synthetic fixture')


def environment():
    env=os.environ.copy()
    env.update(APP_ENV='test',APP_DEBUG='0',APP_SECRET=secrets.token_hex(32),DATABASE_URL='sqlite:///%kernel.project_dir%/var/audit.db',GOOGLE_CLIENT_ID='',GOOGLE_CLIENT_SECRET='',GOOGLE_REDIRECT_URI='http://127.0.0.1/auth/google/callback',EDITOR_GOOGLE_SUBJECTS='audit-ux06-1')
    return env


def preflight():
    php=shutil.which('php')
    missing=[]
    if not php: missing.append('PHP non disponibile nel PATH')
    else:
        if subprocess.run([php,'-r','exit(PHP_VERSION_ID >= 80400 && PHP_VERSION_ID < 90000 && extension_loaded("pdo_sqlite") ? 0 : 1);'],capture_output=True).returncode:
            missing.append('PHP 8.4+ / pdo_sqlite non disponibile')
    if not (ROOT/'vendor/autoload.php').is_file(): missing.append('vendor/autoload.php assente: eseguire composer install')
    try: from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError: missing.append('Playwright assente: python -m pip install playwright')
    return php,missing


class Report:
    def __init__(self,out):
        self.out=out; self.results=[]; self.layouts=[]; self.errors=[]; self.status='running'; self.stage='preflight'; self.exercised=False
    def check(self,condition,name,detail=None):
        row={'name':name,'passed':bool(condition)}
        if detail is not None: row['detail']=detail
        self.results.append(row); print(('PASS ' if condition else 'FAIL ')+name,flush=True)
        return bool(condition)
    def require(self,condition,name,detail=None):
        if not self.check(condition,name,detail): raise RuntimeError(name)
    def write(self):
        data={'audit':'UX06','status':self.status,'stage':self.stage,'symfony_browser_exercised':self.exercised,'widths':WIDTHS,'passed':sum(x['passed'] for x in self.results),'failed':sum(not x['passed'] for x in self.results),'checks':self.results,'layouts':self.layouts,'errors':self.errors,'limitations':['Google OIDC non esercitato: sessioni sintetiche create offline nella copia temporanea.','Dati sintetici: il catalogo reale non viene copiato né interrogato.','Controlli geometrici e funzionali, non certificazione di accessibilità o sicurezza.']}
        (self.out/'report.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
        lines=['# UX06 — Audit browser Symfony',f'Stato: {self.status}',f'Fase: {self.stage}',f'Browser Symfony esercitato: {self.exercised}',f'Passati: {data["passed"]}; falliti: {data["failed"]}','']
        lines.extend(('PASS ' if x['passed'] else 'FAIL ')+x['name']+(' — '+str(x['detail']) if not x['passed'] and 'detail' in x else '') for x in self.results)
        lines.extend(['','Errori/blocchi:']+self.errors+['','Limiti:']+data['limitations'])
        (self.out/'report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')


def copy_app(dest):
    copy_runtime(ROOT, dest)
    (dest/'var/audit-sessions').mkdir()
    # Temporary configuration only; never installed in the original app.
    (dest/'config/packages/ux06_audit.yaml').write_text("framework:\n    session:\n        name: UX06AUDIT\n        handler_id: null\n        save_path: '%kernel.project_dir%/var/audit-sessions'\n",encoding='utf-8')
    # Serve existing public static assets only, never PHP or paths outside public/assets.
    (dest/'audit-router.php').write_text(r"""<?php
$p = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
if (is_string($p) && preg_match('~\A/assets/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_.-]+\.(?:css|js|png|jpe?g|gif|webp|svg|ico|woff2?|ttf)\z~D', $p)) {
    $root = realpath(__DIR__.'/public/assets');
    $file = realpath(__DIR__.'/public'.$p);
    if ($root !== false && $file !== false && is_file($file) && str_starts_with($file, $root.DIRECTORY_SEPARATOR)) {
        return false;
    }
}
$_SERVER['SCRIPT_FILENAME']=__DIR__.'/public/index.php';
$_SERVER['SCRIPT_NAME']='/index.php';
$_SERVER['PHP_SELF']='/index.php';
require __DIR__.'/public/index.php';
""",encoding='utf-8')



def verify_assets(report, base, app):
    """Check real HTTP asset delivery before the browser depends on it."""
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for name in ('style.css', 'editorial-options.js'):
        path = '/assets/'+name
        try:
            with opener.open(base+path, timeout=5) as response:
                status=response.status; mime=response.headers.get_content_type(); body=response.read()
        except (OSError, urllib.error.URLError) as exc:
            report.require(False,'Asset HTTP '+path,str(exc))
        expected = (app/'public/assets'/name).read_bytes()
        mime_ok = mime=='text/css' if name.endswith('.css') else mime in ('application/javascript','text/javascript','application/x-javascript')
        report.require(status==200 and mime_ok and body==expected,'Asset HTTP '+path,{'status':status,'mime':mime,'exact_bytes':body==expected})


def command(report,php,app,env,name,args):
    r=subprocess.run([php,'bin/console',*args],cwd=app,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=120)
    (report.out/(name+'.log')).write_bytes(r.stdout)
    report.require(r.returncode==0,name,f'Exit {r.returncode}')
    return r.stdout.decode('utf-8',errors='replace')


def session_cookie(php,app,env,user):
    sid=secrets.token_hex(24)
    # Symfony NativeSessionStorage uses the default AttributeBag storage key.
    code='session_save_path($argv[1]); session_name("UX06AUDIT"); session_id($argv[2]); if(!session_start()) exit(1); $_SESSION["_sf2_attributes"]=["account_id"=>(int)$argv[3],"auth_at"=>time(),"last_seen"=>time()]; session_write_close();'
    subprocess.run([php,'-d','session.save_handler=files','-d','session.serialize_handler=php','-d','session.use_strict_mode=0','-r',code,'--',str(app/'var/audit-sessions'),sid,str(user)],cwd=app,env=env,check=True,timeout=15,capture_output=True)
    return sid


def scalar(db,sql,params=()):
    with closing(sqlite3.connect(db)) as c, c: return c.execute(sql,params).fetchone()[0]


def capture(report,page,name,width):
    page.set_viewport_size({'width':width,'height':900})
    page.evaluate('window.scrollTo(0,0)')
    page.locator('main').wait_for(timeout=10000)
    metrics=page.evaluate(LAYOUT_JS)
    report.layouts.append({'page':name,'width':width,**metrics})
    report.check(metrics['scrollWidth']<=width+1 and not metrics['bad'],f'{name} {width}px: overflow pagina/controlli',metrics['bad'])
    report.check(not metrics['unlabeled'],f'{name} {width}px: etichette dei campi',metrics['unlabeled'])
    report.check(not metrics['shortActions'],f'{name} {width}px: altezza azioni',metrics['shortActions'])
    report.check(all(x>=12 for x in metrics['gaps']),f'{name} {width}px: spaziatura form',metrics['gaps'])
    report.check(metrics['main']==1 and metrics['h1']==1 and metrics['style'],f'{name} {width}px: struttura e CSS')
    title=page.title().strip()
    report.check(title.endswith(' · Parole.') and title!=' · Parole.',f'{name} {width}px: titolo descrittivo',title)
    page.screenshot(path=str(report.out/'screenshots'/f'{name}-{width}.png'),full_page=True,animations='disabled',timeout=30000)


def workflow(report,base,app,env,php):
    from playwright.sync_api import sync_playwright
    db=app/'var/audit.db'
    (report.out/'screenshots').mkdir()
    with sync_playwright() as pw:
        exe=os.getenv('CHROMIUM_PATH')
        browser=pw.chromium.launch(headless=True,executable_path=exe or None)
        def make_context(user=None,width=1440):
            ctx=browser.new_context(viewport={'width':width,'height':900},locale='it-IT',service_workers='block')
            ctx.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
            if user: ctx.add_cookies([{'name':'UX06AUDIT','value':session_cookie(php,app,env,user),'url':base,'httpOnly':True,'sameSite':'Lax'}])
            p=ctx.new_page(); p.set_default_timeout(12000)
            p.on('pageerror',lambda e: report.check(False,'JavaScript page error',str(e)))
            p.on('response',lambda r: report.check(False,'Risorsa HTTP '+str(r.status)+' '+r.url.split('?')[0],r.url.split('?')[0]) if r.status>=400 and r.request.resource_type not in ('document','other') else None)
            return ctx,p
        def visit(p,path,status=200):
            r=p.goto(base+path,wait_until='load'); report.require(r is not None and r.status==status,f'GET {path} (HTTP {r.status if r else None}, atteso {status})', None if r is None else r.status)
        def click(p,locator,status=200):
            with p.expect_navigation(wait_until='load') as nav: locator.click()
            r=nav.value; report.require(r is not None and r.status==status,'Azione HTTP '+str(status),None if r is None else r.status)
        def text(p,s): return p.locator('main').inner_text().find(s)>=0
        def snap(p,name,widths=WIDTHS):
            original=p.viewport_size['width']
            for w in widths: capture(report,p,name,w)
            p.set_viewport_size({'width':original,'height':900})
        def start(p,topic,mode,status=200): click(p,p.locator(f'form[action="/quiz/avvia/{topic}"] button[value="{mode}"]').first,status)
        def session_id(p):
            m=re.search(r'/quiz/(\d+)/gioca$',p.url)
            report.require(m is not None,'Arrivo diretto alla domanda senza ready');return int(m[1])
        def exposed(sid): return scalar(db,'SELECT COUNT(*) FROM session_question WHERE session_id=? AND exposed_at IS NOT NULL',(sid,))
        def answer(p,choice=0):
            p.locator('input[name=option]').nth(choice).check();click(p,p.get_by_role('button',name='Conferma risposta'))
            report.require('/correzione/' in p.url,'Risposta → correzione PRG')
        try:
            guest,g=make_context()
            for path,name in [('/','guest-home'),('/libri','guest-library'),(BOOK,'guest-book'),('/classifiche','guest-center'),(TOPIC,'guest-board'),(BOARD,'guest-book-board'),('/accesso','guest-login')]:
                visit(g,path);report.exercised=True;snap(g,name)
            visit(g,'/');g.keyboard.press('Tab');report.check(g.locator('.skip-link').evaluate('e=>e===document.activeElement'),'Tastiera: primo focus skip link')
            visit(g,'/profilo');report.check(g.url.endswith('/accesso'),'Profilo anonimo reindirizzato al login');guest.close()
            ctx,p=make_context(1)
            visit(p,'/profilo');report.require(text(p,'ZetaAudit'),'Sessione sintetica riconosciuta dal runtime reale');snap(p,'profile')
            for path,name in [('/profilo/impostazioni','settings'),('/storico','history-before'),('/progressi/'+SLUG,'progress'),('/percorso/'+SLUG,'journey'),('/redazione','editorial'),('/redazione/libro/1','editorial-book'),('/redazione/domanda/1','editorial-question'),(BOARD,'book-board')]:
                visit(p,path);snap(p,name)
            visit(p,BOOK);start(p,1,'competitive');sid=session_id(p);report.require(exposed(sid)==1,'Avvio: una sola esposizione');snap(p,'question')
            report.check(p.locator('.quiz-media').count()==5 and p.locator('.quiz-media').evaluate_all('imgs=>imgs.every(x=>x.complete && x.naturalWidth===640)'), 'Media: domanda e alternativa renderizzate')
            report.check(p.locator('.question-text em').count()==1 and p.locator('.answer-choice u').count()==4,'Tipografia: corsivo e sottolineatura renderizzati')
            q=p.locator('input[name=question]').input_value();mid=scalar(db,"SELECT m.id FROM revision_media m JOIN session_question sq ON sq.revision_id=m.revision_id WHERE sq.id=? AND m.slot='explanation'",(q,));solution_url=f'{base}/quiz/{sid}/media/{q}/{mid}'
            report.check(ctx.request.get(solution_url).status==404,'Media: soluzione non accessibile prima della risposta')
            other,_=make_context(2);report.check(other.request.get(base+p.locator('.quiz-media').first.get_attribute('src')).status==404,'Media: isolamento giocatore');other.close()
            anonymous,_=make_context();report.check(anonymous.request.get(base+p.locator('.quiz-media').first.get_attribute('src')).status==404,'Media: accesso anonimo negato');anonymous.close()
            visit(p,f'/quiz/{sid}/gioca');report.check(exposed(sid)==1 and p.locator('input[name=question]').input_value()==q,'Refresh senza nuova esposizione')
            visit(p,'/profilo');report.require(p.locator('.active-quiz').count()==1 and text(p,'Argomento Alfa'),'Profilo identifica quiz attivo');snap(p,'active-profile')
            click(p,p.get_by_role('button',name='Riprendi quiz'));report.check(session_id(p)==sid and exposed(sid)==1,'Ripresa: stessa domanda')
            visit(p,BOOK);start(p,2,'competitive',409);report.require(text(p,'Hai già un quiz in corso') and text(p,'Argomento Alfa') and text(p,'Argomento Beta'),'Conflitto contestuale 409');snap(p,'conflict')
            click(p,p.get_by_role('button',name='Riprendi quiz'));report.check(session_id(p)==sid,'Conflitto: riprendi sessione originale')
            for i in range(10):
                answer(p,1 if i==0 else 0)
                if i==0:
                    report.check(text(p,'Risposta errata'),'Correzione errata visibile');snap(p,'correction')
                    report.check(ctx.request.get(solution_url).status==200 and p.locator('.quiz-media').count()==2 and p.locator('.quiz-media').evaluate_all('imgs=>imgs.every(x=>x.complete && x.naturalWidth===640)'), 'Media: soluzione accessibile dopo risposta')
                    report.check(p.locator('.answer-text u').count()==1 and p.locator('.question-text strong').count()==1,'Tipografia: soluzione e spiegazione renderizzate')
                    report.check(exposed(sid)==1,'Correzione GET non espone il quesito successivo')
                if i<9:
                    click(p,p.get_by_role('button',name='Prossima domanda'));report.require(session_id(p)==sid and exposed(sid)==i+2,f'Avanzamento diretto {i+2}/10')
            click(p,p.get_by_role('link',name='Vedi risultati'));report.require(text(p,'Sessione completata'),'Completamento visibile');snap(p,'results')
            report.check(scalar(db,"SELECT COUNT(*) FROM quiz_response r JOIN session_question q ON q.id=r.session_question_id WHERE q.session_id=?",(sid,))==10,'Dieci risposte persistite')
            visit(p,'/classifiche?view=mine');report.check(text(p,'Argomento Alfa'),'Filtro Le mie include il quiz completato');snap(p,'center-mine')
            visit(p,'/classifiche');p.locator('#rank-q').fill('Argomento Alfa');p.locator('#rank-kind').select_option('topic');click(p,p.get_by_role('button',name='Applica filtri'));report.check(p.locator('.rank-card').count()==1 and text(p,'Argomento Alfa'),'Ricerca e filtro combinati');snap(p,'center-filter')
            visit(p,TOPIC);report.require(text(p,'La tua posizione') and text(p,'31°'),'Posizione personale oltre pagina 1');snap(p,'board-personal')
            click(p,p.get_by_role('link',name='Vai alla mia posizione'));report.check(p.locator('.board-own-row').count()>0 and text(p,'ZetaAudit'),'Salto alla propria riga');snap(p,'board-mine')
            visit(p,'/storico');snap(p,'history-after');visit(p,'/progressi/'+SLUG);snap(p,'progress-after')
            visit(p,BOOK);start(p,2,'competitive');sid2=session_id(p)
            visit(p,BOOK);start(p,1,'competitive',409);click(p,p.get_by_role('button',name='Termina e avvia Argomento Alfa'),409)
            report.check(scalar(db,'SELECT status FROM quiz_session WHERE id=?',(sid2,))=='open' and text(p,'rimasta aperta'),'Cambio impossibile: rollback e sessione conservata');snap(p,'switch-unavailable')
            visit(p,BOOK);start(p,3,'competitive',409);click(p,p.get_by_role('button',name='Termina e avvia Quindici alternative'));sid3=session_id(p)
            report.check(sid3!=sid2 and scalar(db,'SELECT status FROM quiz_session WHERE id=?',(sid2,))=='abandoned','Cambio riuscito: chiusura precedente')
            report.require(p.locator('input[name=option]').count()==15,'Quindici alternative reali');snap(p,'question-15');answer(p,14);click(p,p.get_by_role('link',name='Vedi risultati'))
            visit(p,BOOK);start(p,1,'review');sid4=session_id(p);report.check(p.locator('progress').get_attribute('max')=='1','Ripasso: solo errore non consolidato');answer(p);click(p,p.get_by_role('link',name='Vedi risultati'))
            visit(p,BOOK);start(p,2,'practice');sid5=session_id(p);click(p,p.get_by_role('link',name='Termina quiz'));snap(p,'end-confirm');click(p,p.get_by_role('button',name='Termina definitivamente'));report.check(text(p,'Sessione abbandonata'),'Abbandono esplicito');snap(p,'abandoned')
            # R09C3B: edit after the quiz scenarios, so existing fixture answers are unchanged.
            visit(p,'/redazione/domanda/21')
            report.require(p.locator('[data-option-action=up]').count()==15,'Editor: script dinamico caricato e controlli creati')
            rows=p.locator('[data-option-row]')
            report.check('<em>Quesito</em>' in p.locator('#prompt').input_value(),'Tipografia: sorgente editor conservato')
            report.require(rows.count()==15,'Editor: 15 alternative importate')
            rows.last.locator('input[name=correct]').check()
            p.get_by_role('button',name='Sposta alternativa 15 su',exact=True).click()
            report.check(rows.nth(13).locator('input').is_checked(),'Editor: soluzione segue riordinamento')
            p.get_by_role('button',name='Rimuovi alternativa 14',exact=True).click()
            report.check(p.locator('[data-option-row] input:checked').count()==0,'Editor: rimozione soluzione richiede nuova scelta')
            p.get_by_role('button',name='Aggiungi alternativa',exact=True).click()
            rows.last.locator('textarea').fill('Nuova alternativa <strong>sintetica</strong> R09C4')
            rows.last.locator('input').check()
            report.require(rows.count()==15,'Editor: aggiunta ripristina 15 alternative')
            snap(p,'editorial-15-edited')
            click(p,p.get_by_role('button',name='Salva nuova bozza'))
            revision=scalar(db,'SELECT id FROM question_revision WHERE question_id=21 ORDER BY revision DESC LIMIT 1')
            report.require(revision!=21 and scalar(db,'SELECT status FROM question_revision WHERE id=?',(revision,))=='draft','Editor: nuova bozza persistita')
            report.check(scalar(db,'SELECT COUNT(*) FROM answer_option WHERE revision_id=?',(revision,))==15 and scalar(db,'SELECT position FROM answer_option WHERE revision_id=? AND is_correct=1',(revision,))==15,'Editor: 15 alternative e soluzione persistite')
            report.check(scalar(db,'SELECT COUNT(*) FROM answer_option WHERE revision_id=21')==15 and scalar(db,'SELECT position FROM answer_option WHERE revision_id=21 AND is_correct=1')==1,'Editor: revisione originale immutata')
            report.check(scalar(db,'SELECT label_markup FROM answer_option WHERE revision_id=? AND position=15',(revision,))=='Nuova alternativa <strong>sintetica</strong> R09C4','Tipografia: markup persistito separatamente')
            p.locator('input[name=confirm]').check();click(p,p.get_by_role('button',name='Approva revisione salvata'))
            report.check(scalar(db,'SELECT status FROM question_revision WHERE id=?',(revision,))=='published','Editor: pubblicazione esplicita di 15 alternative')
            # R09C3C: retire a one-question practice quiz from a separate tab while the form is open.
            visit(p,BOOK);start(p,3,'practice');withdrawn=session_id(p)
            editor_page=ctx.new_page();visit(editor_page,'/redazione/domanda/21')
            editor_page.locator('input[name=confirm]').check();click(editor_page,editor_page.get_by_role('button',name='Ritira domanda e tutte le revisioni attive'))
            editor_page.close()
            report.check(scalar(db,'SELECT status FROM quiz_session WHERE id=?',(withdrawn,))=='completed','Ritiro: sessione esaurita chiusa')
            answer(p);report.require(text(p,'Domanda annullata'),'Ritiro: risposta obsoleta neutra');snap(p,'withdrawn-correction')
            click(p,p.get_by_role('link',name='Vedi risultati'));report.check(text(p,'Annullate dalla redazione'),'Ritiro: esito separato nei risultati');snap(p,'withdrawn-results')
            report.check(scalar(db,'SELECT COUNT(*) FROM quiz_response z JOIN session_question sq ON sq.id=z.session_question_id WHERE sq.session_id=?',(withdrawn,))==0,'Ritiro: nessuna omissione o risposta fittizia')
            ctx.close()
            mobile,m=make_context(2,375);visit(m,BOOK);snap(m,'mobile-book',(375,));start(m,2,'practice');mid=session_id(m);snap(m,'mobile-question',(375,));answer(m);click(m,m.get_by_role('button',name='Prossima domanda'));report.check(session_id(m)==mid and exposed(mid)==2,'Percorso mobile: risposta e avanzamento');snap(m,'mobile-next',(375,))
            visit(m,f'/quiz/{sid}/risultati',409);report.check(not text(m,'Sessione completata'),'Isolamento: sessione altrui non leggibile')
            visit(m,'/redazione',403);report.check(True,'Redazione negata a utente ordinario');mobile.close()
        except Exception:
            for i,ctx in enumerate(browser.contexts):
                for j,p in enumerate(ctx.pages):
                    try: p.screenshot(path=str(report.out/'screenshots'/f'failure-{i}-{j}.png'),full_page=True,timeout=10000)
                    except Exception: pass
            raise
        finally: browser.close()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path);p.add_argument('--adaptive',action='store_true',help='Activate v2 in the isolated database');args=p.parse_args()
    out=(args.output or ROOT/'artifacts'/('ux06-browser-'+dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ'))).resolve()
    archive=Path(str(out)+'.zip')
    if archive.exists(): p.error('Archivio report già esistente; scegliere un nuovo percorso')
    out.mkdir(parents=True,exist_ok=False)
    report=Report(out);before=hashes();server=None
    try:
        php,missing=preflight()
        if missing:
            report.status='blocked';report.errors.extend(missing)
            for msg in missing: print('BLOCKED',msg,flush=True)
        else:
            with tempfile.TemporaryDirectory(prefix='quizplatform-ux06-') as td:
                app=Path(td)/'app';env=environment();report.stage='copy';copy_app(app)
                report.stage='migrations';command(report,php,app,env,'migrations',['doctrine:migrations:migrate','--no-interaction'])
                db=app/'var/audit.db';report.require(db.is_file(),'Database isolato creato dalle migrazioni')
                report.stage='pragmas'
                pragma_code = "require 'vendor/autoload.php'; (new Symfony\\Component\\Dotenv\\Dotenv())->bootEnv('.env'); $k=new App\\Kernel('test',false); $k->boot(); $db=$k->getContainer()->get('doctrine')->getConnection(); echo json_encode(['foreign_keys'=>(int)$db->fetchOne('PRAGMA foreign_keys'),'busy_timeout'=>(int)$db->fetchOne('PRAGMA busy_timeout')],JSON_THROW_ON_ERROR); $k->shutdown();"
                pr=subprocess.run([php,'-r',pragma_code],cwd=app,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
                (out/'pragmas.log').write_bytes(pr.stdout+b'\n'+pr.stderr)
                report.require(pr.returncode==0,'Lettura PRAGMA dalla connessione Doctrine')
                values=json.loads(pr.stdout)
                for name,expected in [('foreign_keys',1),('busy_timeout',5000)]:
                    report.check(values.get(name)==expected,f'PRAGMA {name} = {expected}',values.get(name))
                report.stage='seed';seed(db);command(report,php,app,env,'ranking-rebuild',['app:ranking:rebuild','1']);
                if args.adaptive:
                    command(report,php,app,env,'ranking-activate',['app:ranking:activate','local-cold-v2'])
                    report.require(scalar(db,'SELECT code FROM ranking_policy WHERE id=1')=='local-cold-v2','Policy adattiva attiva nel database isolato')
                command(report,php,app,env,'twig-lint',['lint:twig','templates'])
                with socket.socket() as s: s.bind(('127.0.0.1',0));port=s.getsockname()[1]
                base=f'http://127.0.0.1:{port}';report.stage='server'
                with (out/'server.log').open('wb') as log:
                    try:
                        server=subprocess.Popen([php,'-d','session.serialize_handler=php','-S',f'127.0.0.1:{port}','-t','public','audit-router.php'],cwd=app,env=env,stdout=log,stderr=subprocess.STDOUT)
                        for _ in range(100):
                            if server.poll() is not None: raise RuntimeError('Server PHP terminato')
                            try:
                                with urllib.request.urlopen(base+'/',timeout=2) as r: ready=r.status==200
                                if ready: break
                            except urllib.error.HTTPError as e: raise RuntimeError(f'Boot HTTP fallito: {e.code}') from e
                            except (OSError,urllib.error.URLError): time.sleep(.15)
                        else: raise RuntimeError('Server PHP non raggiungibile')
                        report.stage='assets';verify_assets(report,base,app)
                        report.stage='browser';workflow(report,base,app,env,php)
                        report.check(scalar(db,'PRAGMA integrity_check')=='ok','Integrità database sintetico finale')
                        with closing(sqlite3.connect(db)) as c, c: report.check(not c.execute('PRAGMA foreign_key_check').fetchall(),'Foreign key database sintetico finale')
                        report.stage='complete';report.status='passed' if all(x['passed'] for x in report.results) else 'failed'
                    finally:
                        if server and server.poll() is None:
                            server.terminate()
                            try: server.wait(timeout=10)
                            except subprocess.TimeoutExpired: server.kill();server.wait()
    except Exception as e:
        report.errors.append(f'{type(e).__name__}: {e}');report.status='failed';print('FAIL',report.errors[-1],flush=True)
    finally:
        unchanged=report.check(before==hashes(),'Database/configurazione/lock di sviluppo invariati')
        if not unchanged: report.status='failed'
        report.write()
        with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
            for f in sorted(out.rglob('*')):
                if f.is_file(): z.write(f,f.relative_to(out))
        print(f'Report: {archive}\nStato: {report.status}',flush=True)
    return 0 if report.status=='passed' else 2 if report.status=='blocked' else 1

if __name__=='__main__': sys.exit(main())
