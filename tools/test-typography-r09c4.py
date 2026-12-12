"""Read-only migration verification; optional EPUB/catalog typography audit via actual PHP parser."""
import argparse, collections, importlib.util, json, pathlib, sqlite3, subprocess
from contextlib import closing
root=pathlib.Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--epub',type=pathlib.Path);a=p.parse_args()
checks=0
def check(ok,label):
    global checks
    assert ok,label
    checks+=1;print('PASS',label)
with closing(sqlite3.connect(f'{(root/"var/app.db").as_uri()}?mode=ro',uri=True)) as src, closing(sqlite3.connect(':memory:')) as db:
    src.backup(db)
    before={t:db.execute(f'SELECT * FROM {t} ORDER BY rowid').fetchall() for t in ('question_revision','answer_option','quiz_response','session_question','first_exposure','ranking_snapshot')}
    # The included baseline is unmodified. Also allow a developer's locally migrated copy.
    columns={r[1] for r in db.execute('PRAGMA table_info(question_revision)')}
    if 'prompt_markup' not in columns: db.executescript((root/'database/schema-r09c4.sql').read_text())
    check({'prompt_markup','explanation_markup'}<={r[1] for r in db.execute('PRAGMA table_info(question_revision)')},'revision markup columns')
    check('label_markup' in {r[1] for r in db.execute('PRAGMA table_info(answer_option)')},'option markup column')
    for t,rows in before.items():
        after=db.execute(f'SELECT * FROM {t} ORDER BY rowid').fetchall();check([r[:len(rows[0])] for r in after]==rows if rows else not after,t+' original data preserved')
    check(db.execute('PRAGMA integrity_check').fetchone()==('ok',),'migration integrity')
    check(not db.execute('PRAGMA foreign_key_check').fetchall(),'migration foreign keys')
    if a.epub:
        spec=importlib.util.spec_from_file_location('adapter',root/'tools/import-epub-r05.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);x,_=m.extract(a.epub)
        qs=[q for area in x['areas'] for topic in area['topics'] for q in topic['questions']]
        fields=[];matched=styled_matches=styled_questions=0
        for q in qs:
            pairs=[(q['prompt'],q['prompt_html'])]+[(o['text'],o['html']) for o in q['options']];fields.extend(pairs)
            styled=any('<' in h for _,h in pairs);styled_questions+=styled
            row=db.execute("SELECT r.id,r.prompt FROM question_revision r JOIN question q ON q.id=r.question_id JOIN topic t ON t.id=q.topic_id JOIN macro_area a ON a.id=t.macro_area_id JOIN book b ON b.id=a.book_id WHERE b.slug=? AND q.source_number=? ORDER BY r.revision DESC LIMIT 1",(x['book']['slug'],q['number'])).fetchone()
            if row and row[1]==q['prompt'] and [o[0] for o in db.execute('SELECT label FROM answer_option WHERE revision_id=? ORDER BY position',(row[0],))]==[o['text'] for o in q['options']]:
                matched+=1;styled_matches+=styled
        result=subprocess.run(['php',str(root/'tools/test-inline-r09c4.php'),'--batch'],input=json.dumps(fields,ensure_ascii=False),encoding='utf-8',capture_output=True,check=True)
        html=json.loads(result.stdout)
        check(len(html)==len(fields)==2505,'all 2505 source fragments validated in PHP')
        check(sum(h is not None for h in html)==336,'336 formatted fields preserved')
        print(json.dumps({'questions':len(qs),'styled_questions':styled_questions,'exact_text_matches':matched,'styled_exact_matches':styled_matches},ensure_ascii=False))
        # Matching is an audit, not a gate: locally revised texts must not be overwritten.
print(f'{checks}/{checks} checks passed')
