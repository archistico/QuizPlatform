"""Private staging, reviewed closed draft import, rollback, and public-catalog invariants."""
import argparse,contextlib,copy,hashlib,importlib.util,json,pathlib,sqlite3,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('g2',ROOT/'tools/load-cinema-r09c4g2.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
p=argparse.ArgumentParser();p.add_argument('--epub',type=pathlib.Path);a=p.parse_args();n=0
def check(ok,label):
 global n
 assert ok,label
 n+=1;print('PASS',label)
def rejects(fn):
 try:fn()
 except (ValueError,sqlite3.IntegrityError,subprocess.CalledProcessError):return True
 return False
m,assets,plan=g.load_plan();qs=m['exercises'];check(len(qs)==10 and len({q['id'] for q in qs})==10,'ten distinct source exercises');check(all(q['source_options']==[] for q in qs),'all recognition exercises originally open');check(sum(q['source_solution'] is not None for q in qs)==9,'nine explicit source solutions');check(sum(len(q['images']) for q in qs)==18,'18 ordered recognition image references');check(len(assets)==20 and len(m['crossword']['images'])==len(m['crossword']['solution_images'])==1,'crossword and solution kept separate');check(sum(r['source_format']=='GIF' for q in qs for r in q['images'])==1,'one single-frame GIF normalized to PNG');check(len(plan)==0,'default import empty');check(all(q['status']!='requires_editorial_closed_adaptation' for q in qs if q['source_solution'] is None),'missing solution held');check(qs[7]['status']=='source_title_review','printed title conflict held');check({p.name for p in (g.STAGE/'media').iterdir()}=={x+'.png' for x in assets},'only referenced assets');check(not (ROOT/'public/data/staging').exists(),'private storage');
for b in assets.values():
 pos=8;chunks=[]
 while pos<len(b):
  size=int.from_bytes(b[pos:pos+4],'big');chunks.append(b[pos+4:pos+8]);pos+=12+size
 assert pos==len(b) and set(chunks)<={b'IHDR',b'IDAT',b'IEND'}
check(True,'sanitized PNG only structural chunks')
review=json.loads((g.STAGE/'review-template.json').read_text(encoding='utf-8'));check(len(review['items'])==8 and all(not q['approved'] and q['options']==[] for q in review['items']),'eight blank unapproved editorial templates')
with tempfile.TemporaryDirectory() as t:
 path=pathlib.Path(t)/'review.json'
 def load(r):
  path.write_text(json.dumps(r,ensure_ascii=False),encoding='utf-8');return g.load_plan(path)
 check(not load(review)[2],'unchanged template cannot stage')
 filled=copy.deepcopy(review);byid={q['id']:q for q in qs}
 for item in filled['items']:
  q=byid[item['id']];item.update(approved=True,options=['TEST non editoriale A',q['source_solution']['title'],'TEST non editoriale C'],image_alt=['Descrizione sintetica di test']*len(q['images']))
 _,_,plan=load(filled);check(len(plan)==8 and all(p['correct']==2 for p in plan),'reviewed fixture selects exact source title');
 def invalid(change):
  r=copy.deepcopy(filled);change(r);return rejects(lambda:load(r))
 check(invalid(lambda r:r.update(manifest_sha256='0'*64)),'stale review rejected');check(invalid(lambda r:r['items'][0].update(options=['X','Y'])),'missing source answer rejected');check(invalid(lambda r:r['items'][0].update(options=['Forrest Gump','forrest gump'])),'equivalent duplicate options rejected');check(invalid(lambda r:r['items'][0].update(image_alt=[])),'missing alt rejected');check(invalid(lambda r:r['items'][0].update(id=qs[8]['id'])),'unresolved solution cannot import');check(invalid(lambda r:r['items'][0].update(id=qs[7]['id'])),'printed title conflict cannot import');check(invalid(lambda r:r['items'].append(r['items'][0])),'duplicate review rejected')
 db=ROOT/'var/app.db';h=g.sha(db.read_bytes())
 with contextlib.closing(sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)) as src,contextlib.closing(sqlite3.connect(':memory:')) as c:
  src.backup(c);c.execute('PRAGMA foreign_keys=ON');tables=[r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")];before={t:c.execute('SELECT * FROM '+t+' ORDER BY rowid').fetchall() for t in tables};sql=(ROOT/'database/catalog/topics.sql').read_text();public=c.execute(sql,{'slug':m['book_slug']}).fetchall();center=(ROOT/'database/ranking/center.sql').read_text();params={'viewer':c.execute('SELECT MIN(id) FROM app_user').fetchone()[0],'version':'local-cold-v2','parameters':c.execute("SELECT parameters FROM ranking_version WHERE code='local-cold-v2'").fetchone()[0],'now':'2026-12-12T18:00:00Z','day':'2026-12-11T18:00:00Z','week':'2026-12-05T18:00:00Z'};ranking=c.execute(center,params).fetchall()
  c.execute("CREATE TRIGGER test_fail BEFORE INSERT ON revision_media WHEN NEW.position=5 BEGIN SELECT RAISE(ABORT,'test failure'); END")
  try:
   with c:g.stage_drafts(c,m,assets,plan)
   raise AssertionError('Expected injected error')
  except sqlite3.IntegrityError:pass
  check(all(c.execute('SELECT * FROM '+t+' ORDER BY rowid').fetchall()==rows for t,rows in before.items()),'mid-batch failure rolls back every table');c.execute('DROP TRIGGER test_fail')
  with c:ids=g.stage_drafts(c,m,assets,plan)
  check(len(ids)==8,'eight reviewed synthetic draft adaptations');check(c.execute("SELECT COUNT(*) FROM question_revision WHERE status='draft' AND question_id IN ("+','.join('?'*len(ids))+")",ids).fetchone()==(8,),'no publication');check(c.execute('SELECT COUNT(*) FROM revision_media').fetchone()[0]-len(before['revision_media'])==16,'16 prompt images in reviewed fixture');check(all(c.execute('SELECT * FROM '+t+' ORDER BY rowid LIMIT ?', (len(rows),)).fetchall()==rows for t,rows in before.items()),'every original row preserved');check(c.execute(sql,{'slug':m['book_slug']}).fetchall()==public,'public catalog unchanged');check(c.execute(center,params).fetchall()==ranking,'ranking center unchanged');check(rejects(lambda:g.stage_drafts(c,m,assets,plan)),'repeat import cannot duplicate topic');check(c.execute('PRAGMA integrity_check').fetchone()==('ok',) and not c.execute('PRAGMA foreign_key_check').fetchall(),'sqlite integrity');
 check(g.sha(db.read_bytes())==h,'development database unchanged')
 if a.epub:
  out=pathlib.Path(t)/'replay';subprocess.run([sys.executable,str(ROOT/'tools/stage-cinema-r09c4g2.py'),str(a.epub.resolve()),str(out)],check=True);check(all((out/f.relative_to(g.STAGE)).read_bytes()==f.read_bytes() for f in g.STAGE.rglob('*') if f.is_file()),'exact source and raster replay on this toolchain')
print(f'{n}/{n} checks passed')
