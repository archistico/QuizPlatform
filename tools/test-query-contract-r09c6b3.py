"""Check current-catalog eligibility parity, with real read-only data and edge fixtures.
The SQL selection base is executed without the production random sample/limit to
compare its whole population, not to simulate a complete SessionEngine call.
"""
import hashlib, sqlite3
from contextlib import closing
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def sql(name): return (root/'database'/f'{name}.sql').read_text(encoding='utf-8')
selection=sql('quiz/select-questions')
count=0
def check(ok,label):
    global count
    assert ok,label
    count+=1;print('PASS',label,flush=True)
check(hashlib.sha256(selection.encode()).hexdigest()=='f625c828606b4bf36e2cb3cb9a49a061ed264b181e2ea81c34b8d771b7318b29','extracted selection identical to B2 SQL string')
source=(root/'src/Quiz/SessionEngine.php').read_text(encoding='utf-8')
check('SqlQuery::QuizSelectQuestions->read(' in source and " AND f.id IS NULL" in source and 'ORDER BY (f.id IS NOT NULL), RANDOM() LIMIT 10' in source,'runtime preserves mode filter and sample boundary')
def compare(db,user):
    db.row_factory=sqlite3.Row
    book_count=topic_count=question_count=0
    for b in db.execute('SELECT id,slug,status FROM book ORDER BY id').fetchall():
        bid,slug,status=b
        cat={r['id']:r['question_count'] for r in db.execute(sql('catalog/topics'),{'slug':slug})}
        progress={r['topic_id']:r['available'] for r in db.execute(sql('progress/topics'),{'book':bid,'user':user})}
        evidence={r['topic_id']:r['available'] for r in db.execute(sql('ranking/evidence'),{'book':bid,'user':user}) if r['available']}
        topics=[r[0] for r in db.execute('SELECT t.id FROM topic t JOIN macro_area a ON a.id=t.macro_area_id WHERE a.book_id=?',(bid,))]
        expected={}
        for tid in topics:
            allrows=list(db.execute(selection,(user,tid)))
            competitive=list(db.execute(selection+' AND f.id IS NULL',(user,tid)))
            # Exact subset of unseen candidates; no duplicates by question.
            assert len({r['question_id'] for r in allrows})==len(allrows)
            assert {r['question_id'] for r in competitive}=={r['question_id'] for r in allrows if r['seen'] is None}
            if allrows:expected[tid]=len(allrows)
        assert expected==cat==progress==evidence,(bid,expected,cat,progress,evidence)
        if status!='published':assert not expected
        book_count+=1;topic_count+=len(topics);question_count+=sum(expected.values())
    return book_count,topic_count,question_count
# Full schema including ranking policy, no media required for these reads.
with closing(sqlite3.connect(':memory:')) as db:
    db.execute('PRAGMA foreign_keys=ON')
    db.executescript(sql('schema-r04'))
    def add(table,**kw):return db.execute(f'INSERT INTO {table}({",".join(kw)}) VALUES({",".join("?" for _ in kw)})',tuple(kw.values())).lastrowid
    def book(slug,status='published'):
        b=add('book',title=slug,slug=slug,author='QA',status=status);a=add('macro_area',book_id=b,title='Area',position=1);return add('topic',macro_area_id=a,title='Tema',position=1)
    t=book('main');other=book('other');draft=book('draft','draft');arch=book('arch','archived')
    def q(t,n):return add('question',topic_id=t,source_number=n)
    def rev(q,n,status,flags):
        r=add('question_revision',question_id=q,revision=n,prompt='QA',status=status)
        for i,f in enumerate(flags,1):add('answer_option',revision_id=r,position=i,label=str(i),is_correct=f)
        return r
    a=q(t,1);a1=rev(a,1,'published',[1,0]);rev(a,2,'draft',[1,0])
    b=q(t,2);rev(b,1,'published',[1,0]);rev(b,2,'published',[1,1])
    c=q(t,3);rev(c,1,'published',[1]);d=q(t,4);rev(d,1,'retired',[1,0]);e=q(t,5);rev(e,1,'draft',[1,0])
    f=q(t,6);rev(f,1,'published',[1,0]);f2=rev(f,2,'published',[0,1]);g=q(t,7);rev(g,1,'published',[0,0]);h=q(t,8);rev(h,1,'published',[])
    for topic in (other,draft,arch):rev(q(topic,1),1,'published',[1,0])
    u=add('app_user',nickname='QA',nickname_key='qa',created_at='now');ss=add('quiz_session',user_id=u,topic_id=t,mode='practice',status='completed',created_at='now');sq=add('session_question',session_id=ss,question_id=a,revision_id=a1,position=1,exposed_at='now');add('first_exposure',user_id=u,question_id=a,session_question_id=sq)
    check({(r[0],r[1]) for r in db.execute(selection,(u,t))}=={(a,a1),(f,f2)},'draft ignored; newest published valid; invalid latest fails closed; no retired or invalid options')
    check([r[0] for r in db.execute(selection+' AND f.id IS NULL',(u,t))]==[f],'prior practice exposure excluded from competitive selection')
    check({r[0] for r in db.execute(selection+' AND f.id IS NULL',(0,t))}=={a,f},'exposure is user specific')
    check(compare(db,u)==(4,4,3),'four read models agree on edge fixture, including hidden books')
    db.execute("UPDATE question_revision SET status='retired' WHERE id=?",(f2,))
    check(compare(db,u)==(4,4,3),'retiring latest published allows remaining published revision consistently')
    check(db.execute('PRAGMA foreign_key_check').fetchall()==[],'fixture foreign keys')
path=root/'var/app.db';before=hashlib.sha256(path.read_bytes()).digest()
with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)) as db:
    user=db.execute('SELECT COALESCE(MIN(id),0) FROM app_user').fetchone()[0]
    result=compare(db,user)
    check(compare(db,0)==result,f'real catalog parity for anonymous and existing viewer: {result[0]} books, {result[1]} topics, {result[2]} eligible questions')
    db.row_factory=sqlite3.Row
    params={'viewer':user,'version':'local-cold-v2','parameters':'qa','now':'2026-12-12T00:00:00Z','day':'2026-12-11T00:00:00Z','week':'2026-12-05T00:00:00Z'}
    center={r['topic_id']:r['available'] for r in db.execute(sql('ranking/center'),params) if r['kind']=='topic'}
    expected={}
    for b in db.execute("SELECT slug FROM book WHERE status='published'"):
        expected.update({r['id']:r['question_count'] for r in db.execute(sql('catalog/topics'),{'slug':b[0]})})
    check(center==expected,f'ranking center topic population parity ({len(expected)} topics)')
check(before==hashlib.sha256(path.read_bytes()).digest(),'development database unchanged')
print(f'{count}/{count} query contract checks passed')
