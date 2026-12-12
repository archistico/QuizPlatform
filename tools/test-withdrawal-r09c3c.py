"""Exercise the production SQL on isolated fixtures, not a PHP/DBAL integration test."""
from pathlib import Path
import sqlite3
root=Path(__file__).resolve().parents[1]
checks=0
def check(ok,label):
    global checks
    assert ok,label
    checks+=1; print('PASS',label)
def sql(name):return (root/'database'/name).read_text()
with sqlite3.connect(':memory:') as db:
    db.row_factory=sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    db.executescript(sql('schema-r04.sql'))
    db.executescript('''INSERT INTO book VALUES(1,'Book','book','Author','published');
    INSERT INTO macro_area VALUES(1,1,'Area',1);
    INSERT INTO topic VALUES(1,1,'Topic',1);
    INSERT INTO app_user VALUES(1,'One','one','2026'),(2,'Two','two','2026'),(3,'Three','three','2026');
    INSERT INTO quiz_session VALUES(1,1,1,'competitive','open','2026'),(2,2,1,'practice','open','2026'),(3,3,1,'competitive','abandoned','2026');''')
    for i in range(1,5):
        db.execute('INSERT INTO question VALUES(?,?,?)',(i,1,i))
        db.execute("INSERT INTO question_revision VALUES(?,?,1,'Q','Explanation','published')",(i,i))
        for j in (1,2):db.execute('INSERT INTO answer_option VALUES(?,?,?,?,?)',(i*10+j,i,j,str(j),int(j==1)))
    db.executescript('''INSERT INTO session_question VALUES(1,1,1,1,1,'2026'),(2,1,2,2,2,'2026'),(3,1,3,3,3,NULL),(4,1,4,4,4,NULL),(5,2,2,2,1,NULL),(6,3,1,1,1,'2026');
    INSERT INTO first_exposure VALUES(1,1,1,1),(2,1,2,2),(3,3,1,6);
    INSERT INTO quiz_response VALUES(1,1,1,11,'correct','2026'),(2,6,1,NULL,'omitted','2026');''')
    def results(s=1):return [dict(x) for x in db.execute(sql('quiz/results.sql'),(s,))]
    def history(u=1):return dict(db.execute(sql('progress/history.sql'),{'user':u,'before':999}).fetchone())
    def active(u=1):return db.execute(sql('quiz/active.sql'),{'user':u}).fetchone()
    def evidence():return db.execute(sql('ranking/evidence.sql'),{'user':1,'book':1}).fetchone()
    check(results()[0]['competitive']==1 and evidence()['attempted']==1,'initial competitive evidence')
    db.execute("UPDATE question_revision SET status='retired' WHERE id IN (1,2,3)")
    db.execute(sql('quiz/close-withdrawn.sql'))
    check([x['outcome'] for x in results()]==['invalidated','invalidated','invalidated',None],'answered exposed and unseen withdrawal neutral')
    check(results()[0]['option_id'] is None,'invalidated option not returned')
    check(sum(x['competitive'] for x in results())==0 and evidence()['attempted']==0,'ranking and session evidence agree')
    check(active()['invalidated']==3 and active()['answered']==0 and active()['pending_exposed']==0,'active summary excludes retired')
    check(active(2) is None,'exhausted session closed')
    check(db.execute('SELECT status FROM quiz_session WHERE id=1').fetchone()[0]=='open','valid remaining session stays open')
    check(db.execute('SELECT status FROM quiz_session WHERE id=3').fetchone()[0]=='abandoned','abandoned status preserved')
    check(history()['assigned']==4 and history()['invalidated']==3 and history()['pending']==1 and history()['resolved']==0,'history partition')
    check(history(3)['omitted']==0 and history(3)['invalidated']==1,'historical omission neutral')
    check(db.execute('SELECT COUNT(*) FROM quiz_response').fetchone()[0]==2,'original responses retained')
    check(db.execute('SELECT COUNT(*) FROM first_exposure').fetchone()[0]==3,'first exposures retained')
    db.execute("INSERT INTO question_revision VALUES(5,1,2,'New','New','published')")
    db.execute("INSERT INTO answer_option VALUES(51,5,1,'A',1),(52,5,2,'B',0)")
    progress=db.execute(sql('progress/topics.sql'),{'user':1,'book':1}).fetchone()
    check(progress['available']==2 and progress['answered']==0 and progress['exposed']==1,'republish does not revive invalidated learning result or reset exposure')
    check(results()[0]['outcome']=='invalidated' and evidence()['attempted']==0,'republish does not revive ranking evidence')
    db.execute("UPDATE question_revision SET status='retired' WHERE id=4")
    db.execute(sql('quiz/close-withdrawn.sql'));db.execute(sql('quiz/close-withdrawn.sql'))
    check(active() is None and all(x['outcome']=='invalidated' for x in results()),'all retired session closes idempotently')
    check(db.execute('PRAGMA foreign_key_check').fetchall()==[],'foreign keys preserved')
print(f'{checks}/{checks} checks passed')
