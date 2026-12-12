"""Frozen inventory + actual PHP planner on reference SQLite copy (no DBAL needed)."""
import argparse,collections,contextlib,hashlib,importlib,json,pathlib,sqlite3,subprocess,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1];p=argparse.ArgumentParser();p.add_argument('--sources',type=pathlib.Path);args=p.parse_args();n=0
def check(ok,label):
 global n
 assert ok,label
 n+=1;print('PASS',label)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
e=ROOT/'evidence/r09c4f2';s=json.loads((e/'summary.json').read_text(encoding='utf-8'));source=json.loads((e/'candidates.json').read_text(encoding='utf-8'));rows=source['candidates'];stats=s['stats'];details=json.loads((e/'details.json').read_text(encoding='utf-8'));old=json.loads((ROOT/'evidence/r09c4f1/summary.json').read_text(encoding='utf-8'))
check(source['sources']==old['sources'],'eight pinned source editions');check(len(rows)==stats['candidates']==955 and len({(r['book'],r['number']) for r in rows})==len(rows),'unique candidates');check(sum(len(r['fields']) for r in rows)==1511,'1511 fields');check(sum(x['position']==-1 for r in rows for x in r['fields'])==149,'149 explanations');check(sum(bool(r['review']) for r in rows)==186,'alternative review separated');check(all(bool(r['review'])==any(x['position']>0 for x in r['fields']) for r in rows),'no alternative bypass');check(collections.Counter(d['status'] for d in details)=={'aligned_special':130,'alignment_remaining':8},'130 special groups matched; 8 held');check(stats['explanations_matched']==stats['explanations_examined']==1297,'all nonflagged explanations compared')
db=ROOT/'var/app.db';before=sha(db)
if before==s['db_sha256']:
 loader=importlib.import_module('load-books-r09c4d')
 with contextlib.closing(sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)) as disk,contextlib.closing(sqlite3.connect(':memory:')) as c:
  disk.backup(c);c.execute('pragma foreign_keys=on');c.row_factory=sqlite3.Row
  def current():
   out=collections.defaultdict(list);wanted={(r['book'],r['number']) for r in rows}
   for r in c.execute('SELECT b.slug,b.id book_id,b.status book_status,q.source_number,r.* FROM book b JOIN macro_area a ON a.book_id=b.id JOIN topic t ON t.macro_area_id=a.id JOIN question q ON q.topic_id=t.id JOIN question_revision r ON r.question_id=q.id AND r.revision=(SELECT MAX(x.revision) FROM question_revision x WHERE x.question_id=q.id)'):
    if (r['slug'],r['source_number']) not in wanted:continue
    r=dict(r);r['options']=[dict(o) for o in c.execute('SELECT id,position,label,label_markup,is_correct FROM answer_option WHERE revision_id=? ORDER BY position',(r['id'],))];out[r['slug']+'/'+str(r['source_number'])].append(r)
   return out
  def plan():
   raw=current();p=subprocess.run(['php',str(ROOT/'tools/test-multi-typography-plan-r09c4f2.php'),'--batch'],input=json.dumps({'source':source,'rows':raw},ensure_ascii=False),encoding='utf-8',capture_output=True,check=True);return json.loads(p.stdout),raw
  local,_=plan();check(collections.Counter(x['status'] for x in local)=={'ready':729,'editorial_review':186,'missing':40},'live six-book plan via PHP: 729 ready, 186 hold, 40 absent')
  present={r[0] for r in c.execute('select slug from book')};loader.import_batch(c,[d for d in loader.load_inputs() if d['book']['slug'] not in present],True)
  plans,raw=plan();check(collections.Counter(x['status'] for x in plans)=={'ready':769,'editorial_review':186},'nine-book plan via PHP: 769 ready, 186 hold')
  # Emulate only the draft writes proposed by actual PHP planner on memory copy;
  # DBAL service transaction and authorization are exercised separately in full suite.
  tables=['quiz_session','session_question','quiz_response','first_exposure','ranking_snapshot','app_user','question_revision','answer_option'];snap={t:[tuple(r) for r in c.execute('select * from '+t+' order by id')] for t in tables};c.commit()
  with c:
   for x in plans:
    if x['status']!='ready':continue
    r=raw[x['book']+'/'+str(x['number'])][0];rid=loader.insert(c,'question_revision',dict(question_id=r['question_id'],revision=r['revision']+1,prompt=r['prompt'],explanation=r['explanation'],status='draft',prompt_markup=x['next'][0],explanation_markup=x['next_explanation']))
    for i,o in enumerate(r['options']):loader.insert(c,'answer_option',dict(revision_id=rid,position=o['position'],label=o['label'],is_correct=o['is_correct'],label_markup=x['next'][i+1]))
  check(all([tuple(r) for r in c.execute('select * from '+t+' order by id')][:len(v)]==v for t,v in snap.items()),'all pre-existing records unchanged in memory rehearsal');check(all(c.execute('select count(*) from '+t).fetchone()[0]==len(snap[t]) for t in tables[:6]),'sessions, exposures, responses, rankings and users unchanged');after,_=plan();check(collections.Counter(x['status'] for x in after)=={'already_formatted':769,'editorial_review':186},'idempotent plan after memory rehearsal');check(c.execute('pragma integrity_check').fetchone()[0]=='ok' and not c.execute('pragma foreign_key_check').fetchone(),'SQLite integrity')
else:print('Reference DB changed: frozen real-catalog rehearsal skipped; live CLI preview remains available.')
check(sha(db)==before,'development database unchanged')
if args.sources:
 m=importlib.import_module('complete-typography-r09c4f2')
 with tempfile.TemporaryDirectory() as t:
  dest=pathlib.Path(t);m.run(args.sources,db,dest);check(all((dest/f).read_bytes()==(e/f).read_bytes() for f in ('summary.json','candidates.json','details.json')),'source replay byte identical')
print(f'{n}/{n} checks passed')
