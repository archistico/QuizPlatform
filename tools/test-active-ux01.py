"""Exercise actual active-session summary SQL; all writes to a synthetic memory DB."""
import sqlite3
from pathlib import Path
root=Path(__file__).resolve().parents[1]
db=sqlite3.connect(':memory:'); db.row_factory=sqlite3.Row
db.executescript((root/'database/schema-r04.sql').read_text())
db.executescript("""
INSERT INTO book VALUES(1,'Book','book','Author','published');
INSERT INTO macro_area VALUES(1,1,'Area',1);
INSERT INTO topic VALUES(1,1,'Topic',1);
INSERT INTO app_user VALUES(1,'One','one','2026'),(2,'Two','two','2026');
INSERT INTO question VALUES(1,1,1),(2,1,2);
INSERT INTO question_revision(id,question_id,revision,prompt,status) VALUES(1,1,1,'Q1','published'),(2,2,1,'Q2','published');
INSERT INTO answer_option(id,revision_id,position,label,is_correct) VALUES(1,1,1,'A',1);
INSERT INTO quiz_session VALUES(1,1,1,'competitive','open','2026'),(2,2,1,'practice','completed','2026');
INSERT INTO session_question(id,session_id,question_id,revision_id,position,exposed_at) VALUES(1,1,1,1,1,'2026'),(2,1,2,2,2,NULL);
""")
sql=(root/'database/quiz/active.sql').read_text()
def active(user): return db.execute(sql,{'user':user}).fetchone()
def check(test,label):
    assert test,label
    print('PASS '+label)
a=active(1)
check(a['book_title']=='Book' and a['topic_title']=='Topic','book and topic')
check(a['mode']=='competitive','mode')
check(a['total']==2 and a['answered']==0,'assigned total')
check(a['pending_exposed']==1,'pending exposed')
check(active(2) is None,'completed other user excluded')
check(active(99) is None,'unknown user excluded')
db.execute("INSERT INTO quiz_response VALUES(1,1,1,1,'correct','2026')")
a=active(1)
check(a['answered']==1,'confirmed answers')
check(a['pending_exposed']==0,'answered not pending')
db.execute("UPDATE quiz_session SET status='abandoned' WHERE id=1")
check(active(1) is None,'closed excluded')
print('9/9 checks passed')
