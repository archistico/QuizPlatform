"""Offline development catalog import. Requires migrated DB. Defaults to preview; no web endpoint."""
import argparse, contextlib, datetime, hashlib, json, pathlib, sqlite3, subprocess, sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
SLUGS=('concorso-ripam-difesa-assistenti','concorso-scuola-2026-pnrr3','concorso-2329-funzionari-giustizia-volume-2')
EXPECTED={SLUGS[0]:(800,782),SLUGS[1]:(300,300),SLUGS[2]:(3462,3462)}
def load_inputs(root=ROOT):
    paths=[root/'data/imports'/f'{s}.json' for s in SLUGS]
    inventory=json.loads((root/'data/imports/inventory.json').read_text(encoding='utf-8'))
    for p in paths:
        if hashlib.sha256(p.read_bytes()).hexdigest()!=inventory['normalized_sha256'][p.name]:raise ValueError(f'Catalog checksum mismatch: {p.name}')
    ds=[json.loads(p.read_text(encoding='utf-8')) for p in paths]
    for d,slug in zip(ds,SLUGS):
        if d['format_version']!=1 or d['book']['slug']!=slug:raise ValueError('Unexpected edition')
        qs=[q for a in d['areas'] for t in a['topics'] for q in t['questions']]
        if [q['number'] for q in qs]!=list(range(1,len(qs)+1)):raise ValueError('Numbering mismatch')
        for q in qs:
            labels=[o['text'] for o in q['options']];key=q['correct_position'];flags=q['review_flags']
            if not isinstance(q['prompt'],str) or not q['prompt'].strip() or not 2<=len(labels)<=50 or not all(isinstance(s,str) and s.strip() for s in labels):raise ValueError('Invalid question')
            if bool(flags)!=(key is None) or (key is not None and (type(key)!=int or not 1<=key<=len(labels) or len(set(labels))!=len(labels))):raise ValueError('Invalid solution or review state')
        if (len(qs),sum(q['correct_position'] is not None for q in qs))!=EXPECTED[slug]:raise ValueError('Unexpected inventory')
    subprocess.run(['php',str(root/'tools/validate-import-r09c4d.php'),*map(str,paths)],check=True)
    return ds

def insert(c,table,values):
    return c.execute(f'INSERT INTO {table} ({",".join(values)}) VALUES ({",".join("?" for _ in values)})',tuple(values.values())).lastrowid

def import_batch(c,ds,publish=False):
    # Caller owns one transaction. No existing book/revision/response is ever updated.
    for d in ds:
        if c.execute('SELECT 1 FROM book WHERE slug=?',(d['book']['slug'],)).fetchone():raise ValueError('Book already exists; no batch changes applied: '+d['book']['slug'])
    now=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')
    result=[]
    for d in ds:
        b=d['book'];bid=insert(c,'book',dict(title=b['title'],author=b['author'],slug=b['slug'],status='draft'));count=published=0
        for ai,a in enumerate(d['areas'],1):
            aid=insert(c,'macro_area',dict(book_id=bid,title=a['title'],position=ai))
            for ti,t in enumerate(a['topics'],1):
                tid=insert(c,'topic',dict(macro_area_id=aid,title=t['title'],position=ti))
                for q in t['questions']:
                    qid=insert(c,'question',dict(topic_id=tid,source_number=q['number']))
                    status='published' if publish and q['correct_position'] is not None else 'draft'
                    rid=insert(c,'question_revision',dict(question_id=qid,revision=1,prompt=q['prompt'],prompt_markup=q.get('prompt_html'),explanation=q.get('explanation'),explanation_markup=q.get('explanation_html'),status=status))
                    for i,o in enumerate(q['options'],1):insert(c,'answer_option',dict(revision_id=rid,position=i,label=o['text'],label_markup=o.get('html'),is_correct=int(i==q['correct_position'])))
                    insert(c,'editorial_audit',dict(actor_id=None,book_id=bid,question_id=qid,revision_id=rid,action='save',recorded_at=now))
                    if status=='published':
                        insert(c,'editorial_audit',dict(actor_id=None,book_id=bid,question_id=qid,revision_id=rid,action='publish_revision',recorded_at=now));published+=1
                    count+=1
        if publish:
            c.execute("UPDATE book SET status='published' WHERE id=?",(bid,));insert(c,'editorial_audit',dict(actor_id=None,book_id=bid,question_id=None,revision_id=None,action='publish_book',recorded_at=now))
        result.append((b['slug'],count,published))
    if c.execute('PRAGMA foreign_key_check').fetchone():raise ValueError('Foreign key check failed')
    return result

def connect(path):
    if not path.is_file():raise ValueError('Existing DB required')
    c=sqlite3.connect(path.resolve().as_uri()+'?mode=rw',uri=True,timeout=5);c.execute('PRAGMA foreign_keys=ON');return c

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--db',type=pathlib.Path,default=ROOT/'var/app.db');p.add_argument('--apply',action='store_true');p.add_argument('--publish-development',action='store_true',help='Explicitly publish structurally valid new questions for local development only');a=p.parse_args()
    if a.publish_development and not a.apply:p.error('--publish-development requires --apply')
    ds=load_inputs();path=a.db.resolve()
    with contextlib.closing(connect(path)) as c:
        versions={r[0] for r in c.execute('SELECT version FROM doctrine_migration_versions')}
        if 'DoctrineMigrations\\Version20261212000905' not in versions:raise ValueError('Run doctrine:migrations:migrate before import')
        if c.execute('PRAGMA integrity_check').fetchall()!=[('ok',)] or c.execute('PRAGMA foreign_key_check').fetchone():raise ValueError('Database integrity check failed')
        if not a.apply:
            for s in SLUGS: print(s,EXPECTED[s], 'already present' if c.execute('SELECT 1 FROM book WHERE slug=?',(s,)).fetchone() else 'new')
            print('Preview only: no writes');return
        for s in SLUGS:
            if c.execute('SELECT 1 FROM book WHERE slug=?',(s,)).fetchone():raise ValueError('Existing slug: '+s)
        backup=path.with_name(path.name+'.before-r09c4d-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.bak')
        with contextlib.closing(sqlite3.connect(backup)) as b:c.backup(b)
        print('Backup:',backup)
        try:
            c.execute('BEGIN IMMEDIATE');result=import_batch(c,ds,a.publish_development);c.commit()
        except BaseException:c.rollback();raise
        for row in result:print(*row)
        print('Imported',sum(r[1] for r in result),'Published',sum(r[2] for r in result))
if __name__=='__main__':main()
