import importlib.util, pathlib, sys, re, json, sqlite3
p=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('adapter',p/'import-epub-r05.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
x,r=m.extract(pathlib.Path(sys.argv[1])); qs=[q for a in x['areas'] for t in a['topics'] for q in t['questions']]
checks={
 '501 questions':len(qs)==501,
 '43 topics':sum(len(a['topics']) for a in x['areas'])==43,
 '3 areas':len(x['areas'])==3,
 'unique sequence':[q['number'] for q in qs]==list(range(1,502)),
 '2004 alternatives':sum(len(q['options']) for q in qs)==2004,
 'all draft':all(q['status']=='draft' for q in qs),
 '37 review cases':len(r['issues'])==37,
 '10 unresolved':sum(q['correct_position'] is None for q in qs)==10,
 'duplicate labels preserved':[o['source_label'] for o in qs[229]['options']]==list('ABCB'),
 'safe markup':all(not re.search(r'<(?!/?(?:em|strong|span|br)\b)',s) for q in qs for s in [q['prompt_html']]+[o['html'] for o in q['options']]),
 'italic markup preserved':any('<em>' in o['html'] for q in qs for o in q['options']),
 'deterministic':m.extract(pathlib.Path(sys.argv[1]))==(x,r),
 'all resolved match source':all(q['correct_position'] is None or (q['options'][q['correct_position']-1]['text']==q['source_solution'][0]['text'] and q['options'][q['correct_position']-1]['source_label']==q['source_solution'][0]['source_label']) for q in qs),
}
for k,v in checks.items():print(('PASS' if v else 'FAIL')+' '+k)
assert all(checks.values());print(f'{len(checks)}/{len(checks)} checks passed')
