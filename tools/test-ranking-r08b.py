# Reuse R08A fixture and actual queries, then test public boards.
import runpy
from pathlib import Path
f=runpy.run_path(str(Path(__file__).with_name('test-ranking-sql-r08a.py')))
db=f['db']; insert=f['insert']; question=f['question']; attempt=f['attempt']; b=f['b']; t=f['t']; u=f['u']; u2=f['u2']; root=f['root']; b2=f['b2']; bd=f['bd']
book_sql=(root/'database/ranking/book-board.sql').read_text(); topic_sql=(root/'database/ranking/topic-board.sql').read_text()
checks=0
def check(name,condition):
 global checks
 assert condition,name
 checks+=1;print('PASS',name)
def board(book=b):return [dict(x) for x in db.execute(book_sql,{'book':book,'version':'local-cold-v1','parameters':'test'})]
def topic(book=b,topic=t):return [dict(x) for x in db.execute(topic_sql,{'book':book,'topic':topic,'version':'local-cold-v1'})]
v=insert('ranking_version',code='local-cold-v1',parameters='test',created_at='now'); old=insert('ranking_version',code='old',parameters='test',created_at='now')
def snap(user,score,qualified=1,book=b,version=v):return insert('ranking_snapshot',user_id=user,book_id=book,ranking_version_id=version,score=score,qualified=qualified,calculated_at='now')
check('empty board',board()==[]);snap(u,80);snap(u2,80);check('shared position',[x['position'] for x in board()]==[1,1]);check('public fields',set(board()[0])=={'position','nickname','score','calculated_at'});u3=insert('app_user',nickname='Third',nickname_key='third',created_at='now');snap(u3,70);check('rank gap',[x['position'] for x in board()]==[1,1,3]);u4=insert('app_user',nickname='Pending',nickname_key='pending',created_at='now');snap(u4,99,0);snap(u4,100,1,version=old);check('qualification and version',len(board())==3);snap(u,99,book=b2);snap(u,99,book=bd);check('book isolation',len(board(b2))==1 and len(board())==3);check('draft excluded',board(bd)==[]);check('wrong parameters excluded',not list(db.execute(book_sql,{'book':b,'version':'local-cold-v1','parameters':'other'})))
# Clean topic with 10 items, independent of prior fixture.
a=f['a']; tt=insert('topic',macro_area_id=a,title='new',position=2); items=[question(tt,i) for i in range(1,11)]
for item in items[:9]:attempt(item,'competitive','correct',user=u)
check('topic threshold',topic(topic=tt)==[]);attempt(items[9],'competitive','omitted',user=u);check('omission counts',topic(topic=tt)[0]['attempted']==10 and abs(topic(topic=tt)[0]['score']-81)<1e-6)
for item in items:attempt(item,'competitive','correct',user=u2)
check('topic ordering',[(r['nickname'],r['score']) for r in topic(topic=tt)]==[('Other',90),('Demo',81)]);check('cross book isolation',topic(b2,tt)==[])
short=insert('topic',macro_area_id=a,title='short',position=3);item=question(short,1);attempt(item,'practice','correct',user=u);check('practice excluded',topic(topic=short)==[]);attempt(item,'competitive','correct',user=u2);check('short topic qualifies',topic(topic=short)[0]['attempted']==1);db.execute("UPDATE question_revision SET status='retired' WHERE id=?",(item[1],));check('retired topic excluded',topic(topic=short)==[])
print(f'R08B {checks}/{checks} checks passed')
