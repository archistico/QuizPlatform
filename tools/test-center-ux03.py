"""Exercise the actual directory SQL against independent fixtures and existing board SQL."""
import runpy
from pathlib import Path
f=runpy.run_path(str(Path(__file__).with_name('test-ranking-r08b.py')))
db=f['db'];insert=f['insert'];question=f['question'];attempt=f['attempt'];b=f['b'];u=f['u'];u2=f['u2'];a=f['a'];b2=f['b2'];bd=f['bd'];tt=f['tt'];root=f['root'];t=f['t']
# R08B fixture has several valid, retired, practice and invalid revision cases.
params={'viewer':u,'version':'local-cold-v1','parameters':'test','now':'2026-12-12T12:00:00Z','day':'2026-12-11T12:00:00Z','week':'2026-12-05T12:00:00Z'}
sql=(root/'database/ranking/center.sql').read_text();checks=0
def read(**override):return {(r['kind'],r['book_id'],r['topic_id']):dict(r) for r in db.execute(sql,params|override)}
def get(kind='topic',book=b,topic=tt,**override):return read(**override)[kind,book,topic]
def check(name,value):
 global checks
 assert value,name
 checks+=1;print('PASS',name)
rows=read();key=('topic',b,tt)
check('one row per visible board',len(rows)==len(set(rows)) and key in rows)
check('draft book and topics excluded',all(r['book_id']!=bd for r in rows.values()))
check('retired empty topic excluded',('topic',b,f['short']) not in rows)
check('book snapshot exact parity',get('book',b,0)['participants']==len(f['board']()) and get('book',b,0)['my_position']==1)
check('topic score rank and count match board',get()['my_position']==2 and get()['my_score']==81 and get()['participants']==2 and get()['my_attempted']==10)
check('other viewer own rank',get(viewer=u2)['my_position']==1 and get(viewer=u2)['my_score']==90)
check('anonymous not ranked',all(r['my_position'] is None and r['my_score'] is None and r['my_attempted']==0 for r in read(viewer=0).values()))
check('wrong snapshot version excluded',get('book',b,0,parameters='wrong')['participants']==0)
check('isolation across book',get('book',b2,0)['my_attempted']==0)
check('unqualifiable book shown',get('book',b,0)['qualifiable']==0)
check('topic threshold',get()['required']==10)
# Precisely time valid competitive outcomes. One user repeated many times still counts once.
for uid,time in [(u,'2026-12-12T10:00:00Z'),(u2,'2026-12-08T10:00:00Z')]:
 db.execute('UPDATE quiz_response SET recorded_at=? WHERE session_question_id IN (SELECT sq.id FROM session_question sq JOIN quiz_session s ON s.id=sq.session_id WHERE s.topic_id=? AND s.user_id=?)',(time,tt,uid))
check('distinct activity and windows',get()['active24']==1 and get()['active7']==2)
check('book activity deduplicated',get('book',b,0)['active24']==1 and get('book',b,0)['active7']==2)
# activity by pending player even with zero qualified participants
new=insert('topic',macro_area_id=a,title='pending',position=4);items=[question(new,i) for i in range(1,11)]
sq=attempt(items[0],'competitive','correct');db.execute('UPDATE quiz_response SET recorded_at=? WHERE session_question_id=?',(params['day'],sq))
check('pending activity boundary inclusive',get(topic=new)['active24']==1 and get(topic=new)['participants']==0 and get(topic=new)['my_attempted']==1)
for i,mode,time in [(1,'practice',params['now']),(2,'competitive','2026-12-13T00:00:00Z'),(3,'competitive','2026-12-05T11:59:59Z')]:
 sq=attempt(items[i],mode,'correct',user=u2);db.execute('UPDATE quiz_response SET recorded_at=? WHERE session_question_id=?',(time,sq))
check('practice future and old activity excluded',get(topic=new)['active7']==1 and get(topic=new)['active24']==1)
check('pending activity not counted as participants',get(topic=new)['participants']==0 and get(topic=new,viewer=u2)['my_attempted']==2)
check('public data has no individual identities',not ({'user_id','nickname','subject','email','outcome','prompt'}&set(get())))
# More than 100 qualified players, viewer must have full rank, not rank within displayed top 100.
v=f['v'];
for i in range(105):
 player=insert('app_user',nickname=f'P{i}',nickname_key=f'p{i}',created_at='now');f['snap'](player,95)
check('rank computed before any display limit',get('book',b,0)['my_position']==106 and get('book',b,0)['participants']==108)
check('tied full rank',get('book',b,0,viewer=u2)['my_position']==106)
# Real book with enough questions in two topics and fully qualified viewer.
book3,area3,topic3=f['f']['book']('three');topic4=insert('topic',macro_area_id=area3,title='second',position=2)
for tid in (topic3,topic4):
 for i in range(1,11):attempt(question(tid,i),'competitive','correct')
r=get('book',book3,0);check('book progress and structure',r['qualifiable']==1 and r['ready_areas']==1 and r['areas']==1 and r['my_attempted']==20 and r['required']==20)
print(f'UX03 SQL: {checks}/{checks} checks passed')
