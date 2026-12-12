"""Parity of real SQL and pure PHP qualification, with read-only development DB backup."""
import json, math, runpy, sqlite3, subprocess, hashlib
from pathlib import Path
from contextlib import closing
root=Path(__file__).resolve().parents[1]
v1='local-cold-v1';v2='local-cold-v2';n=0
f=runpy.run_path(str(root/'tools/test-ranking-sql-r08a.py'))
db=f['db'];insert=f['insert'];book=f['book'];question=f['question'];attempt=f['attempt'];u=f['u'];u2=f['u2']
center=(root/'database/ranking/center.sql').read_text();topic=(root/'database/ranking/topic-board.sql').read_text();evidence=(root/'database/ranking/evidence.sql').read_text();book_sql=(root/'database/ranking/book-board.sql').read_text()
schema=(root/'database/schema-r09c3a2.sql').read_text()
def check(name,ok):
 global n
 assert ok,name
 n+=1;print('PASS',name)
def params(v,uid=u,p='test'):
 return dict(version=v,parameters=p,viewer=uid,now='2026-12-12T12:00:00Z',day='2026-12-11T12:00:00Z',week='2026-12-05T12:00:00Z')
def rows(d,v,uid=u,p='test'):
 return {(r['kind'],r['book_id'],r['topic_id']):dict(r) for r in d.execute(center,params(v,uid,p))}
def php(data):
 code='require "src/Ranking/LocalRanking.php"; $in=json_decode(stream_get_contents(STDIN),true,512,JSON_THROW_ON_ERROR); $r=new App\\Ranking\\LocalRanking(); $out=[]; foreach($in as $x)$out[]=$r->calculate($x[0],$x[1]); echo json_encode($out,JSON_THROW_ON_ERROR);'
 return json.loads(subprocess.run(['php','-r',code],input=json.dumps(data),text=True,cwd=root,check=True,capture_output=True).stdout)
def req(m):return min(m,max(10,math.isqrt(max(0,m-1))+1))
db.executescript(schema);check('migration defaults to v1',db.execute('SELECT code FROM ranking_policy').fetchone()[0]==v1)
try:db.execute("UPDATE ranking_policy SET code='invalid'");check('invalid rejected',False)
except sqlite3.IntegrityError:check('invalid policy rejected',True)
small,area,tt=book('short');[attempt(question(tt,i),'competitive','correct') for i in range(1,11)]
large,area,lt=book('large');items=[question(lt,i) for i in range(1,138)];[attempt(x,'competitive','correct') for x in items[:10]]
empty,area,et=book('empty');none=insert('book',title='no areas',slug='no-areas',author='demo',status='published')
a=rows(db,v1);b=rows(db,v2)
check('short book newly possible',not a['book',small,0]['qualifiable'] and b['book',small,0]['qualifiable'] and b['book',small,0]['ready_areas']==1 and b['book',small,0]['required']==10)
check('large book one topic possible',b['book',large,0]['qualifiable'] and b['book',large,0]['required']==20 and b['book',large,0]['ready_areas']==0)
check('empty areas and empty book blocked',not b['book',empty,0]['qualifiable'] and not b['book',none,0]['qualifiable'])
check('old qualified topic pending under new threshold',a['topic',large,lt]['my_position']==1 and b['topic',large,lt]['my_position'] is None and b['topic',large,lt]['required']==12)
check('topic detail excludes below adaptive threshold',not list(db.execute(topic,dict(book=large,topic=lt,version=v2))))
for x in items[10:12]:attempt(x,'competitive','correct')
b=rows(db,v2);check('topic qualifies exactly at threshold',b['topic',large,lt]['my_position']==1 and b['topic',large,lt]['my_attempted']==12)
check('detail score equals directory',db.execute(topic,dict(book=str(large),topic=str(lt),version=v2)).fetchone()['score']==b['topic',large,lt]['my_score'])
for x in items[12:20]:attempt(x,'competitive','correct')
check('one topic macroarea qualified at 20',rows(db,v2)['book',large,0]['ready_areas']==1)
# Real catalog: copy in memory, never write original. Rebuild shadow snapshots from pure PHP evidence, not DBAL.
path=root/'var/app.db';before=hashlib.sha256(path.read_bytes()).hexdigest()
with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)) as src, closing(sqlite3.connect(':memory:')) as real:
 src.backup(real);real.row_factory=sqlite3.Row;real.execute('PRAGMA foreign_keys=ON')
 if not real.execute("SELECT 1 FROM sqlite_master WHERE name='ranking_policy'").fetchone():real.executescript(schema)
 books=[x[0] for x in real.execute("SELECT id FROM book WHERE status='published'")];users=[x[0] for x in real.execute('SELECT id FROM app_user')];uid=users[0] if users else 0
 work=[(book,user,v,[dict(x) for x in real.execute(evidence,dict(book=book,user=user))]) for book in books for user in users+[0] for v in (v1,v2)]
 result=php([(w[3],w[2]) for w in work]); versions={}
 for v in (v1,v2):
  p='qa-shadow-'+v;code=v
  old=real.execute('SELECT id FROM ranking_version WHERE code=?',(v,)).fetchone()
  if old:real.execute('DELETE FROM ranking_snapshot WHERE ranking_version_id=?',(old[0],));real.execute('UPDATE ranking_version SET parameters=? WHERE id=?',(p,old[0]));versions[v]=old[0]
  else:versions[v]=real.execute('INSERT INTO ranking_version(code,parameters,created_at) VALUES(?,?,?)',(v,p,'qa')).lastrowid
 for (bid,user,v,ev),r in zip(work,result):
  if user and r['attempted']:real.execute('INSERT INTO ranking_snapshot(user_id,book_id,ranking_version_id,score,qualified,calculated_at) VALUES(?,?,?,?,?,?)',(user,bid,versions[v],r['score'],int(r['qualified']),'qa'))
 for (bid,user,v,ev),r in zip(work,result):
  rr=rows(real,v,user,'qa-shadow-'+v)['book',bid,0];assert rr['ready_areas']==sum(x['qualified'] for x in r['areas'].values()) and rr['required']==sum(x['requiredQuestions'] for x in r['areas'].values()) and bool(rr['qualifiable'])==(bool(r['areas']) and all(x['qualifiable'] for x in r['areas'].values())) and (rr['my_position'] is not None)==bool(user and r['qualified'] and r['attempted'])
 check('PHP and SQL area/progress/snapshot parity real catalog both versions',True)
 old=rows(real,v1,uid,'qa-shadow-'+v1);new=rows(real,v2,uid,'qa-shadow-'+v2);changed=0
 for key,r in new.items():
  kind,bid,tid=key
  if kind=='topic':
   assert r['required']==req(r['available']);changed+=r['required']!=old[key]['required'];q=topic;args=dict(book=bid,topic=tid,version=v2)
  else:q=book_sql;args=dict(book=bid,version=v2,parameters='qa-shadow-'+v2)
  # Full rank detail query (not the legacy top-100 preview).
  q=q.split('\n-- public preview\n',1)[0]+'\n'+(root/'database/ranking/board-detail.sql').read_text();out=list(real.execute(q,args|dict(viewer=uid,page=1,mine_page=0)));own=next((x for x in out if x['is_me']),None)
  assert out[0]['total']==r['participants'] and (own['position'] if own else None)==r['my_position'] and (own['score'] if own else None)==r['my_score'],key
 check(f'v2 center/detail parity {len(new)}/{len(new)} boards',True)
 print('Real catalog: books',len(books),'qualifiable v1/v2',sum(r['qualifiable'] for k,r in old.items() if k[0]=='book'),sum(r['qualifiable'] for k,r in new.items() if k[0]=='book'),'changed topic thresholds',changed,'personal qualified v1/v2',sum(r['my_position'] is not None for r in old.values()),sum(r['my_position'] is not None for r in new.values()))
 check('shadow migration integrity',real.execute('PRAGMA integrity_check').fetchone()[0]=='ok' and not list(real.execute('PRAGMA foreign_key_check')))
check('development database unchanged',before==hashlib.sha256(path.read_bytes()).hexdigest())
print(f'{n}/{n} checks passed')
