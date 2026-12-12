"""Read-only aggregate validation of existing revisions with more than ten alternatives."""
import sqlite3, json, subprocess
from pathlib import Path
from contextlib import closing
root=Path(__file__).resolve().parents[1]
with closing(sqlite3.connect((root/'var/app.db').resolve().as_uri()+'?mode=ro',uri=True)) as db:
    rows=db.execute('''SELECT r.id,r.prompt,coalesce(r.explanation,'') FROM question_revision r JOIN answer_option o ON o.revision_id=r.id GROUP BY r.id HAVING count(*)>10 ORDER BY r.id''').fetchall()
    records=[]
    for id,p,e in rows:
        opts=db.execute('SELECT label,is_correct FROM answer_option WHERE revision_id=? ORDER BY position',(id,)).fetchall()
        correct=[i for i,(_,c) in enumerate(opts,1) if c]
        records.append([p,e,[x[0] for x in opts],correct[0] if len(correct)==1 else 0])
    print('Revisioni con oltre 10 alternative:',len(records))
    print('Massimo alternative nel catalogo:',db.execute('SELECT max(n) FROM (SELECT count(*) n FROM answer_option GROUP BY revision_id)').fetchone()[0])
    code='''require 'src/Editorial/RevisionInput.php'; $rows=json_decode(stream_get_contents(STDIN),true,512,JSON_THROW_ON_ERROR); $ok=0;$fail=[]; foreach($rows as $r){try{App\\Editorial\\RevisionInput::validate(...$r);$ok++;}catch(DomainException $e){$m=$e->getMessage();$fail[$m]=($fail[$m]??0)+1;}} echo json_encode(['accepted'=>$ok,'rejected'=>$fail],JSON_UNESCAPED_UNICODE);'''
    p=subprocess.run(['php','-r',code],cwd=root,input=json.dumps(records,ensure_ascii=False),text=True,capture_output=True,check=True)
    print('Validazione PHP:',p.stdout)
    print('Integrity:',db.execute('PRAGMA integrity_check').fetchone()[0]);print('Foreign key violations:',len(db.execute('PRAGMA foreign_key_check').fetchall()))
