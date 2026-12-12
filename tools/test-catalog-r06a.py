"""Exercise the exact SQL used by PublicCatalog, with synthetic records only."""
import sqlite3
from pathlib import Path
root=Path(__file__).resolve().parents[1]
db=sqlite3.connect(':memory:'); db.row_factory=sqlite3.Row
db.execute('PRAGMA foreign_keys=ON'); db.executescript((root/'database/schema-r04.sql').read_text())
def run(name,slug=None):
 return [dict(r) for r in db.execute((root/f'database/catalog/{name}.sql').read_text(),{} if slug is None else {'slug':slug})]
def book(slug,status):
 b=db.execute('INSERT INTO book(title,slug,author,status) VALUES(?,?,?,?)',(slug,slug,'Autore demo',status)).lastrowid
 a=db.execute('INSERT INTO macro_area(book_id,title,position) VALUES(?,?,1)',(b,'Area')).lastrowid
 return db.execute('INSERT INTO topic(macro_area_id,title,position) VALUES(?,?,1)',(a,'Tema')).lastrowid
def question(t,n): return db.execute('INSERT INTO question(topic_id,source_number) VALUES(?,?)',(t,n)).lastrowid
def revision(q,n,status,flags):
 r=db.execute('INSERT INTO question_revision(question_id,revision,prompt,status) VALUES(?,?,?,?)',(q,n,'Demo',status)).lastrowid
 for i,f in enumerate(flags,1): db.execute('INSERT INTO answer_option(revision_id,position,label,is_correct) VALUES(?,?,?,?)',(r,i,'Demo',f))
def count(slug): return sum(r['question_count'] for r in run('topics',slug))
checks=[]
def check(name,result):
 assert result,name
 checks.append(name); print('PASS',name)
check('empty catalog',not run('books'))
t=book('public','published'); d=book('draft','draft'); a=book('archive','archived'); t2=book('other','published')
for x in [d,a,t2]: revision(question(x,1),1,'published',[1,0])
check('published books only',[r['slug'] for r in run('books')]==['other','public'])
check('draft direct access denied',not run('book','draft'))
check('archive direct access denied',not run('book','archive'))
check('draft topics hidden',not run('topics','draft'))
check('archive topics hidden',not run('topics','archive'))
check('missing book',not run('book','missing'))
check('bound slug',not run('book',"' OR 1=1 --"))
check('empty topics hidden',not run('topics','public'))
q=question(t,1); revision(q,1,'draft',[1,0]); check('draft revision excluded',count('public')==0)
revision(q,2,'published',[1,0]); check('valid revision counted',count('public')==1)
revision(q,3,'draft',[1,0]); check('new draft does not hide published',count('public')==1)
revision(q,4,'published',[0,1]); check('multiple published revisions counted once',count('public')==1)
revision(q,5,'published',[0,0]); check('invalid latest published fails closed',count('public')==0)
revision(question(t,2),1,'published',[1,1]); check('multiple correct excluded',count('public')==0)
revision(question(t,3),1,'published',[1]); check('single option excluded',count('public')==0)
revision(question(t,4),1,'retired',[1,0]); check('retired excluded',count('public')==0)
revision(question(t,5),1,'published',[1,0]); check('valid question only',count('public')==1)
check('book isolation',count('other')==1)
check('no solution or prompt in public payload',set(run('topics','public')[0])=={'id','title','position','area_id','area_title','question_count'})
print(f'{len(checks)}/{len(checks)} checks passed')
