"""Run the actual shared ranking CTE and detail suffix on SQLite fixtures."""
import runpy, sqlite3, sys
from pathlib import Path
f=runpy.run_path(str(Path(__file__).with_name('test-ranking-r08b.py')))
db=f['db'];root=f['root'];insert=f['insert'];snap=f['snap'];b=f['b'];u=f['u'];u2=f['u2'];tt=f['tt'];checks=0
def check(name,condition):
 global checks
 assert condition,name
 checks+=1;print('PASS',name)
def sql(kind):return (root/f'database/ranking/{kind}-board.sql').read_text().split('\n-- public preview\n',1)[0]+'\n'+(root/'database/ranking/board-detail.sql').read_text()
def read(kind='book',page=1,viewer=u,mine=0,book=b,topic=tt,**extra):
 p=dict(book=book,viewer=viewer,page=page,mine_page=mine)
 p.update(dict(version='local-cold-v1',parameters='test') if kind=='book' else dict(topic=topic,version='local-cold-v1'));p.update(extra)
 return [dict(x) for x in db.execute(sql(kind),p)]
def page_rows(rs):return [r for r in rs if r['on_page']]
check('initial shared rank and personal row',[(r['position'],r['is_me']) for r in page_rows(read())]==[(1,1),(1,0),(3,0)])
check('topic ranking parity',[(r['nickname'],r['score'],r['attempted']) for r in page_rows(read('topic'))]==[('Other',90,10),('Demo',81,10)])
check('public anonymous no personal flags',all(not r['is_me'] and not r['nearby'] for r in read(viewer=0)))
check('empty result has metadata',read(book=f['bd'])[0]['total']==0 and read(book=f['bd'])[0]['row_no'] is None)
check('cross-book topic rejected',read('topic',book=f['b2'])[0]['total']==0)
check('wrong version excluded',read(parameters='wrong')[0]['total']==0)
for i in range(105):
 uid=insert('app_user',nickname=f'P{i:03}',nickname_key=f'p{i:03}',created_at='now');snap(uid,95)
rs=read();mine=next(r for r in rs if r['is_me']);check('rank beyond top 100',mine['position']==106 and not mine['on_page'] and mine['nearby'])
check('bounded page and neighbourhood',len(page_rows(rs))==25 and len(rs)<=30 and rs[0]['total']==108 and rs[0]['pages']==5)
check('tie continuation next',page_rows(rs)[-1]['tie_to_next']==1)
check('tie continuation previous',page_rows(read(page=2))[0]['tie_from_previous']==1)
check('ties retain same rank across pages',all(r['position']==1 for r in page_rows(read(page=2))))
rs=read(mine=1);check('jump to own page',rs[0]['page']==5 and any(r['is_me'] and r['on_page'] for r in rs))
check('neighbours stable',len([r for r in rs if r['nearby']])==5)
check('DBAL-style string pagination parameters',read(page='2',viewer=str(u),mine='0')[0]['page']==2 and read(page='1',viewer=str(u),mine='1')[0]['page']==5)
check('out of range clamped',read(page=9999)[0]['page']==5 and read(page=-99)[0]['page']==1)
allrows=[r for p in range(1,6) for r in page_rows(read(page=p))];check('every player reachable exactly once',len(allrows)==108 and len({r['row_no'] for r in allrows})==108)
check('no private ids in query results',not ({'user_id','nickname_key','subject','email'}&set(rs[0])))
check('no rank for unqualified viewer',read(viewer=f['u4'],mine=1)[0]['my_row'] is None)
# Two different scores that would look identical at 2 decimals.
uid=insert('app_user',nickname='Precise',nickname_key='precise',created_at='now');snap(uid,80.000001)
rs=read(mine=1);me=next(r for r in rs if r['is_me']);other=next(r for r in rs if r['nickname']=='Precise')
check('colliding display scores retain six decimals',me['precision']==other['precision']==6 and other['position']<me['position'])
check('ordinary scores use two decimals',all(r['precision']==2 for r in page_rows(read())))
center=(root/'database/ranking/center.sql').read_text();p=dict(viewer=u,version='local-cold-v1',parameters='test',now='2026-12-12T12:00:00Z',day='2026-12-11T12:00:00Z',week='2026-12-05T12:00:00Z')
c=next(r for r in db.execute(center,p) if r['kind']=='book' and r['book_id']==b)
check('center and detail same position score and precision',c['my_position']==me['position'] and c['my_score']==me['score'] and c['my_precision']==me['precision'] and c['participants']==rs[0]['total'])
# Use the actual selection predicate from the PHP service; DBAL default bindings can be strings.
import re
predicate=re.search(r"if\(\$selection\)\$sql\.='([^']+)'",(root/'src/Ranking/RankingCenter.php').read_text()).group(1)
check('selected board query same metadata',dict(db.execute(center+predicate,p|{'selected_book':b,'selected_topic':0}).fetchone())==dict(c))
for row in db.execute(center,p):
 for viewer in (p['viewer'],str(p['viewer'])):
  selected=db.execute(center+predicate,p|{'viewer':viewer,'selected_book':str(row['book_id']),'selected_topic':str(row['topic_id'])}).fetchone()
  assert selected is not None and dict(selected)==dict(row), (row['kind'],row['book_id'],row['topic_id'])
check('all book and topic selections with DBAL-style string bindings',True)
check('unknown book selection returns no row',db.execute(center+predicate,p|{'selected_book':'999999','selected_topic':'0'}).fetchone() is None)
check('unknown topic selection returns no row',db.execute(center+predicate,p|{'selected_book':str(b),'selected_topic':'999999'}).fetchone() is None)
# Actual development DB read-only; compare every board's totals and own positions to UX03 directory.
real=root/'var/app.db'
if "--development" in sys.argv and real.exists():
 d=sqlite3.connect(real.resolve().as_uri()+'?mode=ro',uri=True);d.row_factory=sqlite3.Row
 uid=d.execute('SELECT MIN(id) FROM app_user').fetchone()[0] or 0
 v=d.execute("SELECT parameters FROM ranking_version WHERE code='local-cold-v1' ORDER BY id DESC LIMIT 1").fetchone()
 if v:
  p.update(viewer=uid,parameters=v[0]);boards=list(d.execute(center,p));matched=0
  for row in boards:
   args=dict(book=row['book_id'],viewer=uid,page=1,mine_page=0)
   args.update(dict(version=p['version'],parameters=p['parameters']) if row['kind']=='book' else dict(topic=row['topic_id'],version=p['version']))
   result=[dict(x) for x in d.execute(sql(row['kind']),args)];own=next((x for x in result if x['is_me']),None)
   assert result[0]['total']==row['participants'] and (own['position'] if own else None)==row['my_position'] and (own['score'] if own else None)==row['my_score'] and (own['precision'] if own else None)==row['my_precision']
   matched+=1
  check(f'development board parity {matched}/{len(boards)}',matched==len(boards))
 d.close()
print(f'UX04 SQL: {checks}/{checks} checks passed')
