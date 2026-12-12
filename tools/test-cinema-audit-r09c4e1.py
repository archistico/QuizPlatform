"""Frozen evidence consistency + optional replay of exact source editions against reference DB."""
import argparse, csv, json, pathlib, tempfile, subprocess, sys, collections as C
root=pathlib.Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--sources',type=pathlib.Path);p.add_argument('--db',type=pathlib.Path,default=root/'var/app.db');args=p.parse_args()
e=root/'evidence/r09c4e1';s=json.loads((e/'summary.json').read_text(encoding='utf-8'))
def read(name):
 with (e/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
r=read('cinema-questions.csv');m=read('cinema-media.csv');n=0
def check(ok,label):
 global n
 assert ok,label;n+=1;print('PASS',label)
old=json.loads((root/'evidence/r09c4e/summary.json').read_text(encoding='utf-8'))
check(s['source_sha256']=={k:old['source_sha256'][k] for k in s['source_sha256']},'exact source identities')
check(s['baseline_db_sha256']==old['baseline_db_sha256'],'same reference DB')
check(len(r)==s['matched']==s['db_questions']==1629,'all database records matched')
check(len({x['db_id'] for x in r})==1629 and all(x['db_id'] and x['source'] for x in r),'bijection no reused IDs')
check(len({x['source'] for x in r})==1629,'unique source locators')
check(C.Counter(x['kind'] for x in r)=={'standard':1499,'matching':100,'true_false':15,'intruder':15},'all four exercise kinds')
check(sum(not x['flags'] for x in r)==s['clean']==1623,'clean count')
check(all(x['source_key']==x['db_keys'] for x in r if not x['flags']),'clean means same key')
check(dict(C.Counter(f for x in r for f in x['flags'].split(';') if f))==s['flags'],'flag totals')
check([(x['topic'],x['number'],x['source_key'],x['db_keys']) for x in r if 'db_key_difference' in x['flags']]==[('CATE BLANCHETT','13','3','1')],'one remaining source key discrepancy')
check({(x['topic'],x['number']) for x in r if 'db_options_difference' in x['flags']}=={('IL GRANDE LEBOWSKI','14'),('CATE BLANCHETT','12')},'two option contamination cases')
check(s['missing_standard']==[dict(topic='SOPHIA LOREN',page='Pagina029.html',number=2,source_key=2,reason='key_without_prompt')],'missing source prompt not fabricated')
check([(x['number'],x['source_letter'],x['source_text_matches'],x['db_keys']) for x in s['libri_conflicts']]==[(445,1,[2],[2]),(447,1,[3],[3])],'literary key text evidence')
check(s['mic_missing']['location']=='capitolo 9/14' and s['mic_missing']['image_refs_in_question']==[] and s['mic_missing']['key']==2,'MIC missing visual context retained')
check(len(m)==s['media_resolved']==s['media_references']==70 and all(len(x['sha256'])==64 and int(x['bytes'])>0 for x in m),'media targets resolved including SVG cover')
check(sum(x['kind']=='visual_recognition' for x in s['unimported_exercises'])==10 and sum(x['kind']=='crossword' for x in s['unimported_exercises'])==1,'unimported exercise inventory')
check(sum(x['solution_page'] is None for x in s['unimported_exercises'])==1,'unlocated visual solution not guessed')
# Earlier audit is kept as historical evidence, but current reconciliation accounts for every previous DB ID.
with (root/'evidence/r09c4e/questions.csv').open(encoding='utf-8-sig',newline='') as f:prior=[x for x in csv.DictReader(f) if x['book']=='il-grande-libro-dei-quiz-sul-cinema' and x['db_id']]
check({x['db_id'] for x in prior}=={x['db_id'] for x in r},'same reference population as R09C4E')
check(sum(x['flags']=='db_without_source_match' for x in prior)==181,'181 unresolved identities now reconciled')
if args.sources:
 with tempfile.TemporaryDirectory() as td:
  d=pathlib.Path(td);subprocess.run([sys.executable,str(root/'tools/audit-cinema-r09c4e1.py'),str(args.sources.resolve()),str(d),'--db',str(args.db.resolve())],check=True,stdout=subprocess.DEVNULL)
  for name in ('summary.json','cinema-questions.csv','cinema-media.csv'):check((d/name).read_bytes()==(e/name).read_bytes(),'actual source replay '+name)
print(f'{n}/{n} checks passed')
