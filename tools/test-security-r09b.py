import sqlite3
from pathlib import Path
root=Path(__file__).resolve().parents[1]
c=sqlite3.connect(':memory:');c.execute('PRAGMA foreign_keys=ON')
for f in ['schema-r04.sql','schema-r09b.sql']:c.executescript((root/'database'/f).read_text())
c.executescript('''INSERT INTO book VALUES(1,'Book','book','Author','published'); INSERT INTO macro_area VALUES(1,1,'Area',1); INSERT INTO topic VALUES(1,1,'Topic',1); INSERT INTO question VALUES(1,1,1); INSERT INTO question_revision VALUES(1,1,1,'Q',NULL,'published'); INSERT INTO answer_option VALUES(1,1,1,'A',1); INSERT INTO app_user VALUES(1,'Editor','editor','2026'),(2,'Reader','reader','2026'); INSERT INTO external_identity VALUES(1,1,'google','editor-sub'),(2,2,'google','reader-sub'); INSERT INTO quiz_session VALUES(1,1,1,'competitive','completed','2026'); INSERT INTO session_question VALUES(1,1,1,1,1,'2026'); INSERT INTO quiz_response VALUES(1,1,1,1,'correct','2026'); INSERT INTO first_exposure VALUES(1,1,1,1); INSERT INTO ranking_version VALUES(1,'v1','{}','2026'); INSERT INTO ranking_snapshot VALUES(1,1,1,1,90,1,'2026'); INSERT INTO editorial_audit VALUES(1,1,1,1,1,'publish_revision','2026');''')
n=0
def check(ok,label):
 global n
 assert ok,label
 n+=1; print('PASS',label)
def count(table):return c.execute('SELECT count(*) FROM '+table).fetchone()[0]
check(c.execute("SELECT count(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchone()[0]==15,'15 tables')
try:c.execute("UPDATE app_user SET nickname_key='reader' WHERE id=1")
except sqlite3.IntegrityError:check(True,'nickname collision refused')
else:raise AssertionError('collision')
c.commit();c.execute('DELETE FROM app_user WHERE id=1')
for t in ['quiz_session','session_question','quiz_response','first_exposure','ranking_snapshot']:check(count(t)==0,t+' deleted')
check(count('external_identity')==1,'other identity preserved');check(count('app_user')==1,'other account preserved');check(count('question_revision')==1,'revision preserved');check(c.execute('SELECT actor_id FROM editorial_audit').fetchone()==(None,),'audit actor detached');check(count('editorial_audit')==1,'audit retained');check(not c.execute('PRAGMA foreign_key_check').fetchall(),'foreign keys consistent')
c.rollback();check(count('app_user')==2 and count('quiz_response')==1,'delete rollback');check(c.execute('SELECT actor_id FROM editorial_audit').fetchone()==(1,),'audit rollback')
print(f'{n} SQLite checks passed')
