"""Verify actual batch importer against isolated SQLite databases, no local DB mutation."""
import contextlib,hashlib,importlib.util,pathlib,sqlite3,tempfile,subprocess,sys
root=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('loader',root/'tools/load-books-r09c4d.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
ds=m.load_inputs();n=0
def check(ok,label):
    global n
    assert ok,label;n+=1;print('PASS',label)
def fresh():
    c=sqlite3.connect(':memory:');c.execute('PRAGMA foreign_keys=ON')
    for f in ('schema-r04.sql','schema-r09b.sql','schema-r09c3a2.sql','schema-r09c4.sql'):c.executescript((root/'database'/f).read_text())
    return c
def snapshot(c,tables):return {t:c.execute(f'SELECT * FROM {t} ORDER BY id').fetchall() for t in tables}
with contextlib.closing(fresh()) as c:
    c.execute("INSERT INTO book(title,slug,author,status) VALUES ('Existing','existing','Test','published')");c.commit();c.execute('BEGIN IMMEDIATE');r=m.import_batch(c,ds);c.commit()
    check(sum(x[1] for x in r)==4562 and sum(x[2] for x in r)==0,'default import draft only')
    check(c.execute("SELECT COUNT(*) FROM book WHERE status='published'").fetchone()==(1,),'existing published book only')
    check(c.execute('SELECT COUNT(*) FROM question_revision WHERE explanation IS NOT NULL').fetchone()==(300,),'300 source explanations preserved')
    check(c.execute('SELECT COUNT(*) FROM question_revision WHERE prompt_markup IS NOT NULL').fetchone()[0]+c.execute('SELECT COUNT(*) FROM answer_option WHERE label_markup IS NOT NULL').fetchone()[0]==289,'289 source typography fields persisted')
    before=snapshot(c,['book','question','question_revision','answer_option','editorial_audit']);c.execute('BEGIN IMMEDIATE')
    try:m.import_batch(c,ds);raise AssertionError('duplicate accepted')
    except ValueError:c.rollback()
    check(snapshot(c,before)==before,'duplicate slug rejected without changes')
with contextlib.closing(fresh()) as c:
    c.execute('BEGIN IMMEDIATE');r=m.import_batch(c,ds,True);c.commit()
    check(sum(x[2] for x in r)==4544,'development publication excludes 18 flagged questions')
    check(c.execute("SELECT COUNT(*) FROM question_revision WHERE status='draft'").fetchone()==(18,),'18 questions preserved as drafts')
    check(c.execute("SELECT COUNT(*) FROM question_revision r WHERE status='published' AND (SELECT SUM(is_correct) FROM answer_option o WHERE o.revision_id=r.id)<>1").fetchone()==(0,),'published solutions unique')
    check(c.execute('SELECT COUNT(*) FROM editorial_audit').fetchone()==(4562+4544+3,),'offline editorial audit records')
    check(not c.execute('PRAGMA foreign_key_check').fetchall(),'foreign keys')
    check(c.execute('PRAGMA integrity_check').fetchone()==('ok',),'integrity')
    for slug,total,valid in r:
        rows=c.execute((root/'database/catalog/topics.sql').read_text(),{'slug':slug}).fetchall()
        check(sum(x[-1] for x in rows)==valid,f'public catalog count {slug}')
with contextlib.closing(fresh()) as c:
    c.execute("CREATE TRIGGER reject_test BEFORE INSERT ON question WHEN NEW.source_number=200 BEGIN SELECT RAISE(ABORT,'forced failure'); END");c.commit();c.execute('BEGIN IMMEDIATE')
    try:m.import_batch(c,ds,True);raise AssertionError('failure not triggered')
    except sqlite3.IntegrityError:c.rollback()
    check(c.execute('SELECT COUNT(*) FROM book').fetchone()==(0,) and c.execute('SELECT COUNT(*) FROM editorial_audit').fetchone()==(0,),'batch failure rolls back books and audit')
path=root/'var/app.db';h=hashlib.sha256(path.read_bytes()).hexdigest()
with contextlib.closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as src,contextlib.closing(sqlite3.connect(':memory:')) as c:
    src.backup(c);c.execute('PRAGMA foreign_keys=ON')
    if 'prompt_markup' not in {r[1] for r in c.execute('PRAGMA table_info(question_revision)')}:c.executescript((root/'database/schema-r09c4.sql').read_text())
    present=[s for s in m.SLUGS if c.execute('SELECT 1 FROM book WHERE slug=?',(s,)).fetchone()]
    if not present:
        tables=['book','macro_area','topic','question','question_revision','answer_option','app_user','external_identity','quiz_session','session_question','quiz_response','first_exposure','ranking_version','ranking_snapshot','editorial_audit'];before=snapshot(c,tables);c.execute('BEGIN IMMEDIATE');m.import_batch(c,ds,True);c.commit()
        after=snapshot(c,tables)
        check(all(after[t][:len(before[t])]==before[t] for t in tables),'all previous rows preserved')
        check(all(after[t]==before[t] for t in ['app_user','external_identity','quiz_session','session_question','quiz_response','first_exposure','ranking_version','ranking_snapshot']),'all player/ranking rows identical')
        print('Catalog after import:',c.execute('SELECT COUNT(*) FROM book').fetchone()[0],'books;',c.execute('SELECT COUNT(*) FROM question').fetchone()[0],'questions;',c.execute("SELECT COUNT(*) FROM question_revision WHERE status='published'").fetchone()[0],'published revisions')
        check(c.execute('PRAGMA integrity_check').fetchone()==('ok',) and not c.execute('PRAGMA foreign_key_check').fetchall(),'real catalog shadow integrity')
    else:print('SKIP real catalog import shadow: one or more slugs already present')
check(h==hashlib.sha256(path.read_bytes()).hexdigest(),'original database unchanged')
print(f'{n}/{n} checks passed')
