import sqlite3
from pathlib import Path
root=Path(__file__).resolve().parents[1]
db=sqlite3.connect(':memory:'); db.row_factory=sqlite3.Row;db.execute('PRAGMA foreign_keys=ON');db.executescript((root/'database/schema-r04.sql').read_text())
def insert(table,**kw):return db.execute(f'INSERT INTO {table}({",".join(kw)}) VALUES({",".join("?" for _ in kw)})',tuple(kw.values())).lastrowid
def book(slug,status='published'):
 b=insert('book',title=slug,slug=slug,author='demo',status=status); a=insert('macro_area',book_id=b,title='area',position=1); t=insert('topic',macro_area_id=a,title='topic',position=1);return b,a,t
def revision(q,number=1,status='published',flags=(1,0)):
 r=insert('question_revision',question_id=q,revision=number,prompt='demo',status=status);opts=[insert('answer_option',revision_id=r,position=i,label='demo',is_correct=f) for i,f in enumerate(flags,1)];return r,opts
def question(t,n):
 q=insert('question',topic_id=t,source_number=n);r,o=revision(q);return q,r,o
u=insert('app_user',nickname='Demo',nickname_key='demo',created_at='now');u2=insert('app_user',nickname='Other',nickname_key='other',created_at='now');b,a,t=book('one');b2,a2,t2=book('two');bd,ad,td=book('draft','draft')
qs=[question(t,i) for i in range(1,9)];question(t2,1);question(td,1)
def attempt(item,mode,outcome,user=u,first=True,exposed=True):
 q,r,o=item;topic=db.execute('SELECT topic_id FROM question WHERE id=?',(q,)).fetchone()[0];s=insert('quiz_session',user_id=user,topic_id=topic,mode=mode,status='completed',created_at='now');sq=insert('session_question',session_id=s,question_id=q,revision_id=r,position=1,exposed_at='now' if exposed else None)
 if first:insert('first_exposure',user_id=user,question_id=q,session_question_id=sq)
 if outcome:insert('quiz_response',session_question_id=sq,revision_id=r,option_id=None if outcome=='omitted' else o[0 if outcome=='correct' else 1],outcome=outcome,recorded_at='now')
 return sq
sql=(root/'database/ranking/evidence.sql').read_text();checks=0
def read(book=b,user=u):return [dict(x) for x in db.execute(sql,{'book':book,'user':user})]
def check(name,condition):
 global checks
 assert condition,name
 checks+=1;print('PASS',name)
def counts():return tuple(read()[0][k] for k in ('available','attempted','correct'))
check('initial',counts()==(8,0,0));attempt(qs[0],'competitive','correct');check('correct',(8,1,1)==counts());attempt(qs[1],'competitive','incorrect');check('incorrect',counts()==(8,2,1));attempt(qs[2],'competitive','omitted');check('omitted',counts()==(8,3,1));attempt(qs[3],'practice','correct');check('practice excluded',counts()==(8,3,1));attempt(qs[3],'competitive','correct',first=False);check('seen practice excluded',counts()==(8,3,1));attempt(qs[1],'practice','correct',first=False);check('repeat no overwrite',counts()==(8,3,1));attempt(qs[4],'competitive',None);check('unanswered excluded',counts()==(8,3,1));attempt(qs[5],'competitive','correct',user=u2);check('user isolation',counts()==(8,3,1) and read(user=u2)[0]['correct']==1);check('book isolation',read(b2)[0]['attempted']==0);check('draft excluded',read(bd)==[]);revision(qs[0][0],2);check('new published revision no duplicate',counts()==(8,3,1));db.execute("UPDATE question_revision SET status='retired' WHERE id=?",(qs[0][1],));check('retired evidence excluded',counts()==(8,2,0));revision(qs[6][0],2,flags=(1,1));check('invalid latest excluded',counts()==(7,2,0));insert('macro_area',book_id=b,title='empty',position=2);check('empty area preserved',read()[1]['available']==0 and read()[1]['topic_id'] is None);check('no answer text returned',set(read()[0])=={'area_id','topic_id','available','attempted','correct'});print(f'{checks}/{checks} checks passed')
