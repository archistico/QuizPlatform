"""Check consistency of the frozen audit evidence; optional actual EPUB replay."""
import argparse, collections, csv, hashlib, json, pathlib, subprocess, sys, tempfile
root=pathlib.Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--sources',type=pathlib.Path);a=p.parse_args()
e=root/'evidence/r09c4e';report=json.loads((e/'summary.json').read_text(encoding='utf-8'));rows=list(csv.DictReader((e/'questions.csv').open(encoding='utf-8-sig',newline='')));n=0
def check(ok,label):
 global n
 assert ok,label;n+=1;print('PASS',label)
check(len(report['books'])==8,'eight editions')
check(report['source_sha256']==json.loads((root/'data/imports/inventory.json').read_text())['source_sha256'],'source edition identity')
check(len(rows)==12466,'complete audit ledger')
check(sum(bool(r['db_id']) for r in rows)==12464,'every non-demo catalog question represented')
check(len({r['db_id'] for r in rows if r['db_id']})==12464,'no reused database identity')
check(sum(bool(r['source']) and bool(r['db_id']) for r in rows)==12283,'matched count')
check(sum(not r['flags'] for r in rows)==12153,'unflagged count')
check(all(r['source'] and r['db_id'] and r['source_key']==r['db_keys'] for r in rows if not r['flags']),'clean entries require key agreement')
check(sum('source_without_db_match' in r['flags'] for r in rows)==2,'unmatched source records')
check(sum('db_without_source_match' in r['flags'] for r in rows)==181,'unresolved database records')
check(sum('source_key_held_for_review' in r['flags'] for r in rows)==18,'defense drafts distinguished from discrepancies')
check([(r['db_number'],r['source_key'],r['db_keys']) for r in rows if 'db_key_difference' in r['flags']]==[('445','1','2'),('447','1','3')],'two literary key discrepancies')
check([r['source'] for r in rows if r['book']=='quiz-concorso-mic' and 'source_without_db_match' in r['flags']]==['capitolo 9/14'],'missing MIC candidate')
check(sum(x['db_questions'] for x in report['books'])==12464 and sum(x['matched'] for x in report['books'])==12283 and sum(x['clean'] for x in report['books'])==12153,'book totals agree')
check(next(x for x in report['media_inventory'] if x['file']=='Cinema.epub')['spine_image_references']==70,'cinema image references including SVG')
if a.sources:
 with tempfile.TemporaryDirectory() as td:
  d=pathlib.Path(td);subprocess.run([sys.executable,str(root/'tools/audit-catalog-r09c4e.py'),str(a.sources.resolve()),str(d)],check=True)
  check((d/'summary.json').read_bytes()==(e/'summary.json').read_bytes(),'actual source replay summary exact')
  check((d/'questions.csv').read_bytes()==(e/'questions.csv').read_bytes(),'actual source replay ledger exact')
print(f'{n}/{n} checks passed')
