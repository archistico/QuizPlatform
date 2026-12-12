"""Read-only aggregate inventory for C6A. No secrets, question text or user IDs."""
import ast
import hashlib
import json
from pathlib import Path
import re
import sqlite3
from contextlib import closing

ROOT = Path(__file__).resolve().parents[1]

def paths(folder, pattern):
    return sorted(p.relative_to(ROOT).as_posix() for p in (ROOT/folder).rglob(pattern) if p.is_file())

def main():
    protected = [ROOT / x for x in ('var/app.db', '.env.local', 'composer.lock')]
    def fingerprints():
        return [hashlib.sha256(p.read_bytes()).digest() for p in protected]
    before = fingerprints()
    docs = paths('docs', '*.md')
    index = (ROOT/'docs/INDICE_DOCUMENTAZIONE.md').read_text(encoding='utf-8')
    indexed = sorted('docs/'+x for x in re.findall(r'\]\(([^()]+\.md)\)', index))
    assert indexed == docs, 'Index missing or duplicating documentation'
    current = ['ROADMAP','STATO_PROGETTO','ARCHITETTURA','OPERAZIONI','INDICE_DOCUMENTAZIONE']
    for name in current:
        assert (ROOT/'docs'/f'{name}.md').is_file()
    state = (ROOT/'docs/STATO_PROGETTO.md').read_text(encoding='utf-8')
    rows = re.findall(r'^\| (A\d\d) \| (P\d) \| (Chiuso|Parziale|Aperto) \|',state,re.M)
    assert [r[0] for r in rows] == [f'A{i:02}' for i in range(1,19)]
    gate_counts = {status: sum(r[2]==status for r in rows) for status in ('Chiuso','Parziale','Aperto')}
    runner = ast.parse((ROOT/'tools/test-all.py').read_text(encoding='utf-8'))
    suites = {}
    for n in runner.body:
        if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('python_tests','php_tests','integration'):
            entries = ast.literal_eval(n.value)
            assert len(entries)==len(set(entries)) and all((ROOT/'tools'/e).is_file() for e in entries)
            suites[n.targets[0].id]=entries
    assert len(suites)==3
    src=paths('src','*.php')
    routes=[]
    for p in paths('src/Controller','*.php'):
        text=(ROOT/p).read_text(encoding='utf-8')
        routes.extend({'name':x,'controller':p} for x in re.findall(r"#\[Route\([^\n]*?name\s*:\s*['\"]([^'\"]+)['\"]",text))
    assert len(routes)==len({r['name'] for r in routes})
    commands=[]
    for p in paths('src/Command','*.php'):
        text=(ROOT/p).read_text(encoding='utf-8')
        commands.extend(re.findall(r"#\[AsCommand\(name\s*:\s*['\"]([^'\"]+)['\"]",text))
    with closing(sqlite3.connect((ROOT/'var/app.db').as_uri()+'?mode=ro', uri=True)) as c:
        assert c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]
        assert c.execute('PRAGMA foreign_key_check').fetchall()==[]
        tables=[r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        counts={t:c.execute('SELECT count(*) FROM "'+t.replace('"','""')+'"').fetchone()[0] for t in tables}
        policy=c.execute('SELECT code FROM ranking_policy WHERE id=1').fetchone()[0]
        assert c.execute("SELECT count(*) FROM (SELECT user_id FROM quiz_session WHERE status='open' GROUP BY user_id HAVING count(*)>1)").fetchone()[0]==0
        assert c.execute("SELECT count(*) FROM sqlite_master WHERE type='index' AND name='one_open_session'").fetchone()[0]==1
        revisions=dict(c.execute('SELECT status,count(*) FROM question_revision GROUP BY status'))
    assert before==fingerprints(), 'Development files modified'
    result={'document_count':len(docs),'current_documents':current,'gate_counts':gate_counts,
            'php_sources':len(src),'source_groups':{d.name:len(list(d.rglob('*.php'))) for d in sorted((ROOT/'src').iterdir()) if d.is_dir()},
            'routes':routes,'commands':sorted(commands),'templates':paths('templates','*.twig'),
            'sql_files':paths('database','*.sql'),'migrations':paths('migrations','*.php'),
            'runner_group_counts':{k:len(v) for k,v in suites.items()},
            'database_counts':counts,'revision_statuses':revisions,'ranking_policy':policy,
            'integrity':'ok','foreign_key_violations':0,'protected_files_unchanged':True,
            'scope':'static inventory and read-only database checks; not full Symfony/HTTP/security audit'}
    print(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True))

if __name__=='__main__':
    main()
