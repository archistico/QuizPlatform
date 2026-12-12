"""SQLite concurrency/invariant regressions; no PHP/DBAL claims."""
import contextlib, hashlib, pathlib, sqlite3, tempfile, threading, queue
ROOT=pathlib.Path(__file__).resolve().parents[1]
SQL=(ROOT/'database/schema-r09c5b.sql').read_text(encoding='utf-8')
LOCK='UPDATE app_user SET id=id WHERE 0'
assert LOCK in (ROOT/'src/Infrastructure/SqliteWrite.php').read_text()
n=0
def check(ok,label):
 global n
 assert ok,label
 n+=1;print('PASS',label)
def scalar(c,s,p=()):return c.execute(s,p).fetchone()[0]
def fixture(c):
 c.executescript((ROOT/'database/schema-r04.sql').read_text(encoding='utf-8'))
 c.executescript("""INSERT INTO book VALUES(1,'Synthetic','synthetic','Synthetic','published');
 INSERT INTO macro_area VALUES(1,1,'Area',1); INSERT INTO topic VALUES(1,1,'Topic',1);
 INSERT INTO app_user VALUES(1,'First','first','now'),(2,'Second','second','now');""")
def migrate(c):
 c.execute('BEGIN IMMEDIATE')
 try:
  for stmt in SQL.split(';'):
   if stmt.strip():c.execute(stmt)
  c.commit()
 except BaseException:c.rollback();raise
def session(c,user,mode,status='open'):
 c.execute('INSERT INTO quiz_session(user_id,topic_id,mode,status,created_at) VALUES(?,1,?,?,\'now\')',(user,mode,status))
def rejects(f):
 try:f();return False
 except sqlite3.IntegrityError:return True
with contextlib.closing(sqlite3.connect(':memory:',isolation_level=None)) as c:
 c.execute('PRAGMA foreign_keys=ON');fixture(c);session(c,1,'practice');session(c,1,'competitive')
 before=list(c.execute('SELECT * FROM quiz_session'))
 check(rejects(lambda:migrate(c)),'migration refuses mixed duplicate without deleting history')
 check(list(c.execute('SELECT * FROM quiz_session'))==before,'failed migration leaves rows unchanged')
 check(scalar(c,"SELECT COUNT(*) FROM sqlite_master WHERE name='one_open_competitive'")==1 and scalar(c,"SELECT COUNT(*) FROM sqlite_master WHERE name='one_open_session'")==0,'failed migration leaves old index intact')
 c.execute("UPDATE quiz_session SET status='completed' WHERE mode='competitive'");migrate(c)
 check(rejects(lambda:session(c,1,'competitive')),'practice blocks competitive')
 check(rejects(lambda:session(c,1,'practice')),'practice blocks practice')
 session(c,2,'competitive');check(rejects(lambda:session(c,2,'practice')),'competitive blocks practice')
 check(rejects(lambda:session(c,2,'competitive')),'competitive blocks competitive')
 check(scalar(c,"SELECT COUNT(*) FROM quiz_session WHERE status='open'")==2,'different users independent')
 check(rejects(lambda:c.execute("UPDATE quiz_session SET status='open' WHERE status='completed'")),'status update also constrained')
 c.execute("UPDATE quiz_session SET status='abandoned' WHERE user_id=1 AND status='open'");session(c,1,'competitive');check(scalar(c,"SELECT COUNT(*) FROM quiz_session WHERE user_id=1 AND status='open'")==1,'closing permits new session')
 check(not list(c.execute('PRAGMA foreign_key_check')),'fixture foreign keys')
# Actual independent connections, both journal modes, coordinated via events.
for mode in ('DELETE','WAL'):
 with tempfile.TemporaryDirectory() as d:
  path=pathlib.Path(d)/'race.db'
  with contextlib.closing(sqlite3.connect(path,isolation_level=None)) as a:
   a.execute('PRAGMA journal_mode='+mode);fixture(a);migrate(a)
   a.execute('BEGIN');a.execute(LOCK)
   with contextlib.closing(sqlite3.connect(path,timeout=0,isolation_level=None)) as b:
    b.execute('BEGIN')
    try:b.execute(LOCK)
    except sqlite3.OperationalError as e:check(getattr(e,'sqlite_errorcode',0)&255==sqlite3.SQLITE_BUSY,mode+' no-row UPDATE obtains writer lock')
    else:raise AssertionError('second writer acquired lock')
    b.rollback()
   a.execute("INSERT INTO external_identity(user_id,provider,subject) VALUES(1,'google','race')")
   waiting=threading.Event();done=queue.Queue()
   def contender():
    try:
     with contextlib.closing(sqlite3.connect(path,timeout=5,isolation_level=None)) as b:
      b.execute('BEGIN');waiting.set();b.execute(LOCK)
      uid=scalar(b,"SELECT user_id FROM external_identity WHERE subject='race'");b.commit();done.put(uid)
    except BaseException as e:done.put(e)
   t=threading.Thread(target=contender);t.start();assert waiting.wait(3);a.commit();t.join(8)
   check(not t.is_alive() and done.get(timeout=1)==1,mode+' waiting writer reads committed identity')
   a.execute('BEGIN');a.execute(LOCK);session(a,1,'practice');a.rollback()
   check(scalar(a,'SELECT COUNT(*) FROM quiz_session')==0,mode+' rollback preserves state')
# A read lock can block COMMIT in rollback-journal mode, after a write.
with tempfile.TemporaryDirectory() as d:
 path=pathlib.Path(d)/'commit.db'
 with contextlib.closing(sqlite3.connect(path,isolation_level=None)) as a, contextlib.closing(sqlite3.connect(path,timeout=0,isolation_level=None)) as b:
  a.execute('PRAGMA journal_mode=DELETE');fixture(a);a.execute('BEGIN');a.execute('SELECT COUNT(*) FROM app_user').fetchone()
  b.execute('BEGIN');b.execute(LOCK);b.execute("UPDATE app_user SET nickname='Uncommitted' WHERE id=1")
  try:b.commit()
  except sqlite3.OperationalError as e:check(getattr(e,'sqlite_errorcode',0)&255==sqlite3.SQLITE_BUSY and b.in_transaction,'DELETE commit busy retains native transaction')
  else:raise AssertionError('commit unexpectedly succeeded')
  b.rollback();a.rollback();check(scalar(a,'SELECT nickname FROM app_user WHERE id=1')=='First','failed commit rollback preserves account')
# Verify distributed DB without writing.
p=ROOT/'var/app.db';h=hashlib.sha256(p.read_bytes()).hexdigest()
with contextlib.closing(sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)) as c:
 check(scalar(c,"SELECT COUNT(*) FROM sqlite_master WHERE name='one_open_session'")==1,'distributed new index')
 check(scalar(c,"SELECT COUNT(*) FROM sqlite_master WHERE name='one_open_competitive'")==0,'redundant old index removed')
 check(scalar(c,"SELECT COUNT(*) FROM doctrine_migration_versions WHERE version=?",('DoctrineMigrations\\Version20261212000907',))==1,'distributed migration recorded')
 check(scalar(c,'SELECT code FROM ranking_policy WHERE id=1')=='local-cold-v2','ranking v2 preserved')
 check(scalar(c,'PRAGMA integrity_check')=='ok' and not list(c.execute('PRAGMA foreign_key_check')),'distributed SQLite integrity')
check(hashlib.sha256(p.read_bytes()).hexdigest()==h,'read-only test preserves database bytes')
print(f'{n}/{n} checks passed')
