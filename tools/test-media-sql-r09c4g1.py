"""Exercise the exact SQL used by runtime, with synthetic records; verify additive DB migration read-only."""
from pathlib import Path
import hashlib,sqlite3,contextlib
root=Path(__file__).resolve().parents[1]; n=0

def check(ok,label):
 global n
 assert ok,label
 n+=1;print('PASS',label)

def reject(c,sql,args=()):
 try:c.execute(sql,args)
 except sqlite3.IntegrityError:return True
 return False

with contextlib.closing(sqlite3.connect(':memory:')) as c:
 c.execute('PRAGMA foreign_keys=ON')
 for f in ('schema-r04.sql','schema-r09b.sql','schema-r09c3a2.sql','schema-r09c4.sql','schema-r09c4g1.sql'):c.executescript((root/'database'/f).read_text())
 c.executescript("""INSERT INTO book VALUES(1,'Book','book','Author','published');INSERT INTO macro_area VALUES(1,1,'Area',1);INSERT INTO topic VALUES(1,1,'Topic',1);
 INSERT INTO app_user VALUES(1,'One','one','2026'),(2,'Two','two','2026');INSERT INTO question VALUES(1,1,1),(2,1,2);
 INSERT INTO question_revision(id,question_id,revision,prompt,status) VALUES(1,1,1,'Q','draft'),(2,2,1,'Other','draft');
 INSERT INTO answer_option(id,revision_id,position,label,is_correct) VALUES(1,1,1,'A',1),(2,1,2,'B',0),(3,2,1,'A',1),(4,2,2,'B',0);""")
 png=(root/'tools/fixtures/media-r09c4g1.png').read_bytes();sha=hashlib.sha256(png).hexdigest()
 insert='INSERT INTO revision_media(revision_id,option_id,slot,position,mime,width,height,alt,sha256,content) VALUES(?,?,?,?,?,?,?,?,?,?)'
 def args(r=1,o=None,s='prompt',p=1):return (r,o,s,p,'image/png',640,180,'Diagram',sha,png)
 for a in [args(),args(o=1,s='option'),args(o=2,s='option'),args(s='explanation'),args(r=2)]:c.execute(insert,a)
 check(reject(c,insert,args(o=3,s='option',p=2)),'cross-revision option refused')
 check(reject(c,insert,args(o=1,s='prompt',p=2)) and reject(c,insert,args(s='option')),'slot constraints')
 check(reject(c,insert,args()),'duplicate position refused')
 check(reject(c,insert,args(p=21)),'position bound')
 check(reject(c,insert,(*args(p=2)[:-1],'not blob')),'binary storage enforced')
 check(reject(c,'UPDATE revision_media SET alt=? WHERE id=1',('Changed',)),'immutable asset')
 c.execute("UPDATE question_revision SET status='published'")
 check(reject(c,insert,args(p=2)),'cannot attach to published revision')
 check(reject(c,'DELETE FROM revision_media WHERE id=1'),'published asset cannot be deleted')
 check(reject(c,"INSERT INTO question_revision(question_id,revision,prompt,status) VALUES(1,2,'Q','draft')"),'text-only successor blocked')
 c.executescript("""INSERT INTO quiz_session VALUES(1,1,1,'competitive','open','2026'),(2,2,1,'competitive','open','2026');INSERT INTO session_question VALUES(1,1,1,1,1,NULL),(2,1,2,2,2,NULL),(3,2,1,1,1,NULL);""")
 sql=(root/'database/media/visible.sql').read_text();p={'user':1,'session':1,'assignment':1}
 def ids(**kw):return [r[0] for r in c.execute(sql+' ORDER BY m.id',p|kw)]
 check(ids()==[],'unexposed assignment denies all')
 c.execute("UPDATE session_question SET exposed_at='2026' WHERE id=1")
 check(ids()==[1,2,3],'prompt and all options visible, solution hidden')
 check(ids(user=2)==[] and ids(session=2)==[] and ids(assignment=2)==[],'owner, session and future assignment isolation')
 check(c.execute(sql+' AND m.id=:media',p|{'media':4}).fetchone() is None,'direct solution id denied')
 c.execute("INSERT INTO quiz_response(session_question_id,revision_id,option_id,outcome,recorded_at) VALUES(1,1,NULL,'omitted','2026')")
 check(ids()==[1,2,3],'omission never unlocks explanation')
 c.execute('DELETE FROM quiz_response');c.execute("INSERT INTO quiz_response(session_question_id,revision_id,option_id,outcome,recorded_at) VALUES(1,1,2,'incorrect','2026')")
 check(ids()==[1,2,3,4],'confirmed answer unlocks explanation')
 phase=" AND (m.slot='explanation' OR (m.slot='option' AND o.is_correct=1)) AND z.outcome IN ('correct','incorrect') ORDER BY m.position,m.id"
 check([r[0] for r in c.execute(sql+phase,p)]==[2,4],'correction contains correct option and explanation only')
 check(c.execute(sql.replace('m.sha256','m.sha256,m.content')+' AND m.id=:media',p|{'media':4}).fetchone()[-1]==png,'authorized exact bytes')
 c.execute("UPDATE book SET status='archived'");check(ids()==[],'archived book denied');c.execute("UPDATE book SET status='published'")
 c.execute("UPDATE question_revision SET status='retired' WHERE id=1");check(ids()==[],'retired revision denied')
 check(not c.execute('PRAGMA foreign_key_check').fetchall(),'synthetic FK integrity')
path=root/'var/app.db';h=hashlib.sha256(path.read_bytes()).hexdigest()
with contextlib.closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)) as src,contextlib.closing(sqlite3.connect(':memory:')) as c:
 src.backup(c);c.execute('PRAGMA foreign_keys=ON');tables=[r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")];before={t:c.execute('SELECT * FROM '+t+' ORDER BY rowid').fetchall() for t in tables}
 if 'revision_media' not in tables:c.executescript((root/'database/schema-r09c4g1.sql').read_text())
 check(all(c.execute('SELECT * FROM '+t+' ORDER BY rowid').fetchall()==rows for t,rows in before.items()),'all previous data preserved by schema migration')
 check(c.execute('PRAGMA integrity_check').fetchone()==('ok',) and not c.execute('PRAGMA foreign_key_check').fetchall(),'development copy integrity')
check(hashlib.sha256(path.read_bytes()).hexdigest()==h,'development DB unchanged by test')
print(f'{n}/{n} checks passed')
