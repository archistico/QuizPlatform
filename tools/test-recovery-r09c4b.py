"""Read-only real catalog audit using PHP's actual recovery planner."""
import argparse, importlib.util, json, pathlib, sqlite3, subprocess
from contextlib import closing
root=pathlib.Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--epub',type=pathlib.Path,required=True);a=p.parse_args()
spec=importlib.util.spec_from_file_location('adapter',root/'tools/import-epub-r05.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);source,_=m.extract(a.epub)
with closing(sqlite3.connect((root/'var/app.db').as_uri()+'?mode=ro',uri=True)) as src, closing(sqlite3.connect(':memory:')) as db:
    src.backup(db);db.row_factory=sqlite3.Row
    if 'prompt_markup' not in {r[1] for r in db.execute('pragma table_info(question_revision)')}:db.executescript((root/'database/schema-r09c4.sql').read_text())
    rows={}
    for r in db.execute('SELECT q.id AS qid,q.source_number,r.* FROM question q JOIN topic t ON t.id=q.topic_id JOIN macro_area a ON a.id=t.macro_area_id JOIN book b ON b.id=a.book_id LEFT JOIN question_revision r ON r.question_id=q.id AND r.revision=(SELECT MAX(x.revision) FROM question_revision x WHERE x.question_id=q.id) WHERE b.slug=? ORDER BY q.source_number,q.id',(source['book']['slug'],)):
        r=dict(r);r['options']=[dict(o) for o in db.execute('SELECT id,position,label,label_markup,is_correct FROM answer_option WHERE revision_id=? ORDER BY position',(r['id'],))];rows.setdefault(r['source_number'],[]).append(r)
    proc=subprocess.run(['php',str(root/'tools/test-recovery-plan-r09c4b.php'),'--batch'],input=json.dumps({'source':source,'rows':rows},ensure_ascii=False),encoding='utf-8',capture_output=True,check=True)
    report=json.loads(proc.stdout);assert len(report['plan'])==116;assert report['counts'].get('source_review')==7
    print(json.dumps({'counts':report['counts'],'ready_fields':report['fields'],'manual_review':[r for r in report['plan'] if r['status']=='source_review']},ensure_ascii=False,indent=2));print('PASS 116 candidates; seven flagged excluded; real DB not modified')
