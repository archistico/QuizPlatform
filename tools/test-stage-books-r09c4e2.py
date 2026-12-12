"""Frozen staging integrity. Optional exact EPUB replay with --sources."""
import argparse, hashlib, json, pathlib, re, subprocess, tempfile, sys
root=pathlib.Path(__file__).resolve().parents[1];p=argparse.ArgumentParser();p.add_argument('--sources',type=pathlib.Path);args=p.parse_args()
e=root/'evidence/r09c4e2';v=root/'data/staging/vacanza';s=json.loads((e/'summary.json').read_text(encoding='utf-8'));d=json.loads((v/'source.json').read_text(encoding='utf-8'));r=json.loads((e/'ripam-comparison.json').read_text(encoding='utf-8'));n=0
def check(ok,label):
 global n
 if not ok:raise AssertionError(label)
 n+=1;print('PASS',label)
check(len(s['sources'])==3 and all(re.fullmatch('[a-f0-9]{64}',x) for x in s['sources'].values()),'three exact source identities')
check(len(r)==800 and [x['number'] for x in r]==list(range(1,801)) and all(x['equal'] for x in r),'RIPAM 800 identical ordered records')
check(s['ripam']['duplicate_options']==18 and s['ripam']['decision']=='no duplicate import','existing review flags retained')
check(s['school']['spine_documents']==148 and len(s['school']['references_to_100_quizzes'])==2 and not s['school']['paragraph_pattern_candidates'],'school external supplement references')
check(d['status']=='staged_not_playable' and d['source_sha256']==s['sources']['Vacanza.epub'],'private staging only')
check([q['number'] for q in d['quizzes']]==list(range(1,167)),'all 166 groups')
check(sorted({q['block'] for q in d['quizzes']})==list(range(1,17)),'all 16 source blocks')
check([q['number'] for q in d['answers']]==list(range(1,224)),'all 223 solutions')
refs=[x['answer_ref'] for q in d['quizzes'] for x in q['elements'] if 'answer_ref' in x];check(len(refs)==222 and len(set(refs))==222 and set(refs)==set(range(1,224))-{5},'222 exact unique references; answer 5 not guessed')
check(all(q['elements'] and [x['element'] for x in q['elements']]==sorted({x['element'] for x in q['elements']}) for q in d['quizzes']+d['answers']),'original element ordering')
check(sum(any(x['images'] for x in q['elements']) for q in d['quizzes'])==149,'149 groups containing images')
check(sum(len(x['images']) for q in d['quizzes'] for x in q['elements'])==158,'158 question image references')
check(sum(len(x['images']) for q in d['answers'] for x in q['elements'])==30,'30 solution image references')
check({im for q in d['quizzes']+d['answers'] for x in q['elements'] for im in x['images']}==set(d['media']),'all referenced media accounted for')
check(len(d['media'])==188 and all(m['file']=='media/'+m['sha256']+'.jpg' for m in d['media'].values()),'188 content addressed private assets')
check(all((v/m['file']).is_file() and (v/m['file']).stat().st_size==m['bytes'] and hashlib.sha256((v/m['file']).read_bytes()).hexdigest()==m['sha256'] for m in d['media'].values()),'asset integrity')
check({x.name for x in (v/'media').iterdir()}=={pathlib.Path(m['file']).name for m in d['media'].values()},'no unreferenced staged files')
check(not (root/'public/data/staging').exists() and s['db_mutations']==s['new_playable_questions']==0,'no public staging path or claimed import')
if args.sources:
 with tempfile.TemporaryDirectory() as t:
  target=pathlib.Path(t);subprocess.run([sys.executable,str(root/'tools/stage-books-r09c4e2.py'),str(args.sources.resolve()),str(target)],check=True,stdout=subprocess.DEVNULL)
  for a,b in [(target/'summary.json',e/'summary.json'),(target/'ripam-comparison.json',e/'ripam-comparison.json'),(target/'vacanza/source.json',v/'source.json')]:check(a.read_bytes()==b.read_bytes(),'exact replay '+a.name)
  check(all((target/'vacanza'/m['file']).read_bytes()==(v/m['file']).read_bytes() for m in d['media'].values()),'exact media replay')
print(f'{n}/{n} checks passed')
