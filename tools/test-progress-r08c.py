import runpy
from pathlib import Path
f=runpy.run_path(str(Path(__file__).with_name('test-ranking-sql-r08a.py')))
db=f['db']; root=f['root']; insert=f['insert']; question=f['question']; attempt=f['attempt']; u=f['u']; u2=f['u2']; b=f['b']; b2=f['b2']; bd=f['bd']; a=f['a']
# Independent topic, with deterministic latest-response ordering.
t=insert('topic',macro_area_id=a,title='progress',position=4)
items=[question(t,i) for i in range(1,7)]
sql=(root/'database/progress/topics.sql').read_text(); hist=(root/'database/progress/history.sql').read_text()
checks=0
def check(name,condition):
 global checks
 assert condition,name
 checks+=1;print('PASS',name)
def rows(book=b,user=u):return [dict(x) for x in db.execute(sql,{'user':user,'book':book})]
def counts(user=u):
 r=next(x for x in rows(user=user) if x['topic_id']==t)
 return tuple(r[k] for k in ('available','answered','correct','errors','recovered','exposed'))
def history(user=u,before=2**63-1):return [dict(x) for x in db.execute(hist,{'user':user,'before':before})]
check('initial',counts()==(6,0,0,0,0,0))
attempt(items[0],'competitive','incorrect');check('first error',counts()==(6,1,0,1,0,1))
attempt(items[0],'practice','correct',first=False);check('recovered distinct',counts()==(6,1,1,0,1,1))
attempt(items[0],'practice','correct',first=False);check('repeat no inflation',counts()==(6,1,1,0,1,1))
attempt(items[0],'practice','omitted',first=False);check('omission preserves latest actual answer',counts()==(6,1,1,0,1,1))
attempt(items[0],'practice','incorrect',first=False);check('relapse',counts()==(6,1,0,1,0,1))
attempt(items[1],'practice','correct');check('practice counts for learning',counts()==(6,2,1,1,0,2))
attempt(items[2],'competitive','omitted');check('omission not answered',counts()==(6,2,1,1,0,3))
attempt(items[3],'competitive',None);check('exposure not answered',counts()==(6,2,1,1,0,4))
attempt(items[4],'practice','correct',user=u2);check('user isolation',counts()==(6,2,1,1,0,4) and counts(u2)==(6,1,1,0,0,1))
check('book isolation',all(x['topic_id']!=t for x in rows(b2)))
check('draft excluded',rows(bd)==[])
f['revision'](items[5][0],2,flags=(1,1));check('invalid latest excluded',counts()[0]==5)
db.execute("UPDATE question_revision SET status='retired' WHERE id=?",(items[1][1],));check('retired only removed',counts()==(4,1,0,1,0,3))
check('no answer text',set(next(x for x in rows() if x['topic_id']==t))=={'area_id','area_title','topic_id','topic_title','available','answered','correct','errors','recovered','exposed'})
for i in range(30):attempt(items[0],'practice','correct',first=False)
h=history();check('history bounded',len(h)==21);check('history descending',all(x['id']>y['id'] for x,y in zip(h,h[1:])))
page2=history(before=h[19]['id']);check('keyset no overlap',not set(x['id'] for x in h[:20])&set(x['id'] for x in page2));check('keyset no gap',page2[0]['id']==h[20]['id'])
check('history user isolation',not set(x['id'] for x in history(u2))&set(x['id'] for x in h))
check('history outcome totals',all(x['assigned']==x['correct']+x['errors']+x['omitted']+x['pending']+x['invalidated'] and x['resolved']==x['correct']+x['errors']+x['omitted'] for x in h+page2))
# Verify the new topic retains original competitive error and omission after practice repetitions.
r=next(x for x in f['read']() if x['topic_id']==t);check('competitive independence',r['attempted']==2 and r['correct']==0)
print(f'R08C {checks}/{checks} checks passed')
