"""Publication rehearsal: actual PHP planner + isolated SQL, not the DBAL service."""
import collections,contextlib,hashlib,importlib,json,pathlib,sqlite3,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[1];n=0
def check(ok,label):
 global n
 assert ok,label
 n+=1;print('PASS',label)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
e=ROOT/'evidence/r09c4f2';s=json.loads((e/'summary.json').read_text(encoding='utf-8'));source=json.loads((e/'candidates.json').read_text(encoding='utf-8'));rows=source['candidates'];stats=s['stats'];details=json.loads((e/'details.json').read_text(encoding='utf-8'));old=json.loads((ROOT/'evidence/r09c4f1/summary.json').read_text(encoding='utf-8'))
check(source['sources']==old['sources'],'eight pinned source editions');check(len(rows)==stats['candidates']==955 and len({(r['book'],r['number']) for r in rows})==len(rows),'unique candidates');check(sum(len(r['fields']) for r in rows)==1511,'1511 fields');check(sum(x['position']==-1 for r in rows for x in r['fields'])==149,'149 explanations');check(sum(bool(r['review']) for r in rows)==186,'alternative review separated');check(all(bool(r['review'])==any(x['position']>0 for x in r['fields']) for r in rows),'no alternative bypass');check(collections.Counter(d['status'] for d in details)=={'aligned_special':130,'alignment_remaining':8},'130 special groups matched; 8 held');check(stats['explanations_matched']==stats['explanations_examined']==1297,'all nonflagged explanations compared')
db=ROOT/'var/app.db';before=sha(db)
loader=importlib.import_module('load-books-r09c4d')
with contextlib.closing(sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)) as disk,contextlib.closing(sqlite3.connect(':memory:')) as c:
 disk.backup(c);c.execute('pragma foreign_keys=on');c.row_factory=sqlite3.Row
 def current():
  out=collections.defaultdict(list);wanted={(r['book'],r['number']) for r in rows}
  for r in c.execute('SELECT b.slug,b.id book_id,b.status book_status,q.source_number,r.*, EXISTS(SELECT 1 FROM revision_media m WHERE m.revision_id=r.id) AS has_media FROM book b JOIN macro_area a ON a.book_id=b.id JOIN topic t ON t.macro_area_id=a.id JOIN question q ON q.topic_id=t.id JOIN question_revision r ON r.question_id=q.id AND r.revision=(SELECT MAX(x.revision) FROM question_revision x WHERE x.question_id=q.id)'):
   if (r['slug'],r['source_number']) not in wanted:continue
   r=dict(r);r['options']=[dict(o) for o in c.execute('SELECT id,position,label,label_markup,is_correct FROM answer_option WHERE revision_id=? ORDER BY position',(r['id'],))];out[r['slug']+'/'+str(r['source_number'])].append(r)
  return out
 def plan():
  raw=current();p=subprocess.run(['php',str(ROOT/'tools/test-multi-typography-plan-r09c4f2.php'),'--batch'],input=json.dumps({'source':source,'rows':raw},ensure_ascii=False),encoding='utf-8',capture_output=True,check=True);return json.loads(p.stdout),raw
 plans,raw=plan();counts=collections.Counter(x['status'] for x in plans);print('Live plan:',dict(counts),flush=True)
 check(sum(counts.values())==len(rows),'all candidate states accounted for')
 ready=[x for x in plans if x['status']=='ready']
 check(all(not raw[x['book']+'/'+str(x['number'])][0]['has_media'] for x in ready),'no illustrated revisions eligible')
 check(all(x['next'][1:]==[o['label_markup'] for o in raw[x['book']+'/'+str(x['number'])][0]['options']] for x in ready),'all option markup unchanged')
 tables=[r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")];snap={t:[tuple(r) for r in c.execute('SELECT * FROM '+t+' ORDER BY 1')] for t in tables};users=[r[0] for r in c.execute('SELECT id FROM app_user')];books=[r[0] for r in c.execute("SELECT id FROM book WHERE status='published'")];topics=list(c.execute("SELECT a.book_id,t.id FROM topic t JOIN macro_area a ON a.id=t.macro_area_id JOIN book b ON b.id=a.book_id AND b.status='published' ORDER BY a.book_id,t.id"));versions=list(c.execute('SELECT code,parameters FROM ranking_version ORDER BY id'))
 def query(name,args):return [tuple(r) for r in c.execute((ROOT/'database/ranking'/name).read_text(encoding='utf-8'),args)]
 def competitive():
  evidence=[query('evidence.sql',dict(book=b,user=u)) for b in books for u in users]
  centers=[query('center.sql',dict(version=v,parameters=p,viewer=u,now='2026-12-12T18:00:00Z',day='2026-12-11T18:00:00Z',week='2026-12-05T18:00:00Z')) for v,p in versions for u in users+[0]]
  boards=[query('book-board.sql',dict(book=b,version=v,parameters=p)) for v,p in versions for b in books]+[query('topic-board.sql',dict(book=b,topic=t,version=v)) for v,p in versions for b,t in topics]
  return evidence,centers,boards
 prev=competitive();c.commit();created=[]
 with c:
  for x in ready:
   r=raw[x['book']+'/'+str(x['number'])][0];rid=loader.insert(c,'question_revision',dict(question_id=r['question_id'],revision=r['revision']+1,prompt=r['prompt'],explanation=r['explanation'],status='draft',prompt_markup=x['next'][0],explanation_markup=x['next_explanation']))
   for i,o in enumerate(r['options']):loader.insert(c,'answer_option',dict(revision_id=rid,position=o['position'],label=o['label'],is_correct=o['is_correct'],label_markup=x['next'][i+1]))
   c.execute("UPDATE question_revision SET status='published' WHERE id=? AND status='draft'",(rid,));created.append(rid)
 check(len(created)==len(ready),'publication rehearsal: '+str(len(created))+' revisions')
 check(all([tuple(r) for r in c.execute('SELECT * FROM '+t+' ORDER BY 1')]==v for t,v in snap.items() if t not in ('question_revision','answer_option')),'all non-content tables unchanged in rehearsal')
 check(all([tuple(r) for r in c.execute('SELECT * FROM '+t+' ORDER BY 1')][:len(snap[t])]==snap[t] for t in ('question_revision','answer_option')),'all historical revisions and options preserved')
 post=competitive();check(post[0]==prev[0],f'competitive evidence unchanged ({len(prev[0])} user/book pairs)');check(post[1]==prev[1],f'ranking center unchanged ({len(prev[1])} policy/viewer queries)');check(post[2]==prev[2],f'book and topic board results unchanged ({len(prev[2])} queries)')
 again,_=plan();check(not any(x['status']=='ready' for x in again),'repeat has no new ready entries');check(all(a['status']==b['status'] for a,b in zip(plans,again) if a['status']!='ready'),'all excluded states preserved');check(c.execute('pragma integrity_check').fetchone()[0]=='ok' and not c.execute('pragma foreign_key_check').fetchone(),'SQLite integrity and foreign keys')
check(sha(db)==before,'development database unchanged')
print(f'{n}/{n} checks passed')
