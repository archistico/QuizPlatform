"""Frozen plan integrity, parser parity and optional exact source replay."""
import argparse, collections, contextlib, hashlib, importlib.util, json, pathlib, re, sqlite3, subprocess, sys, tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
def sha(data):return hashlib.sha256(data).hexdigest()
def digest(x):return sha(json.dumps(x,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode())
try:
 from lxml import html
except ImportError:
 html=None
m=None
if html is not None:
 spec=importlib.util.spec_from_file_location('typography_audit',ROOT/'tools/audit-typography-r09c4f.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
p=argparse.ArgumentParser();p.add_argument('--sources',type=pathlib.Path);args=p.parse_args();n=0
def check(ok,label):
 global n
 assert ok,label
 n+=1;print('PASS',label)
e=ROOT/'evidence/r09c4f1';s=json.loads((e/'summary.json').read_text(encoding='utf-8'));rows=json.loads((e/'plan.json').read_text(encoding='utf-8'));inv=json.loads((ROOT/'data/imports/inventory.json').read_text(encoding='utf-8'))
check(s['sources']==inv['source_sha256'],'eight exact source editions')
check(len(rows)==12465 and len({(r['book'],r['source']) for r in rows})==len(rows),'all source questions, including missing MiC record, unique')
check(len(s['books'])==8 and sum(b['source_questions'] for b in s['books'])==len(rows),'all books accounted for')
check(all(collections.Counter(r['status'] for r in rows if r['book']==b['book'])==b['statuses'] for b in s['books']),'per-book status counts')
check(sum(r['status']=='candidate' for r in rows)==s['candidate_questions']==808,'808 meaningful candidates')
check(sum(f['kind']=='inline_emphasis' for r in rows for f in r['fields'])==s['candidate_fields']==1364,'1364 meaningful fields')
check(sum(f['kind']=='layout_bold' for r in rows for f in r['fields'])==s['layout_fields']==4798,'4798 uniform bold fields separately classified')
check(all(not r['fields'] for r in rows if r['status'] not in ('candidate','layout_only')),'holds have no proposed updates')
check(all(not r['flags'] and r['source_key'] and r['content_sha256'] and r['markup_before_sha256'] for r in rows if r['fields']),'candidates have source key, clean evidence and fingerprints')
check(all(all(f['position']==0 and re.fullmatch(r'<strong>[^<>]+</strong>',f['markup']) for f in r['fields']) for r in rows if r['status']=='layout_only'),'layout-only not treated as meaningful')
check(all(r.get('revision') is None for r in rows if r['scope']=='pending_import'),'no temporary revision IDs exported')
check(sum(r['status']=='candidate' for r in rows if r['book']=='501-quiz-lingua-italiana')==109,'previous 109 language recovery candidates preserved')
check(sum(r['status']=='already_formatted' for r in rows if r['book']=='concorso-scuola-2026-pnrr3')==288,'already imported Docente typography not duplicated')
# Actual extraction helpers: boundaries and repeated groups, no arbitrary markup or attributes.
if m is not None:
 node=html.fromstring('<p>7. A <span class="x">red fox</span><br/>A) one<br/>B) <i>two</i></p>');v=m.clean(m.styled(node,{'x':{'font-weight':'bold'}}));g=(v,m.plain(v));f=['A red fox','one','two']
 check(m.group_match(g,7,f,r'\.\s*',r'{letter}\)\s*')==['A <strong>red fox</strong>',None,'<em>two</em>'],'ordered group inline recovery')
 check(m.group_match(g,8,f,r'\.\s*',r'{letter}\)\s*') is None,'wrong question number rejected')
 check(m.group_match(g,7,['A red fox','two','one'],r'\.\s*',r'{letter}\)\s*') is None,'changed option order rejected')
 v2=v+[(' ',())]+v;check(m.group_match((v2,m.plain(v2)),7,f,r'\.\s*',r'{letter}\)\s*') is None,'ambiguous repeated group rejected')
 check(m.markup(m.clean(m.styled(html.fromstring('<p><span class="x" onclick="bad()">A &lt; B</span></p>'),{'x':{'font-style':'italic'}})))=='<em>A &lt; B</em>','source attrs never copied; literal text escaped')
else:print('Optional extraction helper fixtures skipped (install lxml for source replay)')
# Verify the frozen plan against the exact reference database. A changed local DB is not an error;
# its live preview must be regenerated rather than blindly applying a frozen plan.
db=ROOT/'var/app.db';before=sha(db.read_bytes());pairs=[]
if before==s['db_sha256']:
 with contextlib.closing(sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)) as c:
  for r in rows:
   if not r['fields'] or r['scope']!='existing':continue
   rid=r['revision'];q=c.execute('select prompt,prompt_markup,explanation,explanation_markup,status from question_revision where id=?',(rid,)).fetchone();assert q[-1]=='published'
   opts=c.execute('select label,label_markup,is_correct from answer_option where revision_id=? order by position',(rid,)).fetchall();fields=[q[0],*[o[0] for o in opts]];keys=[i+1 for i,o in enumerate(opts) if o[2]]
   assert keys==[r['source_key']] and digest([fields,q[2],keys])==r['content_sha256'] and digest([[q[1],*[o[1] for o in opts]],q[3]])==r['markup_before_sha256']
   pairs.extend((fields[f['position']],f['markup']) for f in r['fields'])
  check(c.execute('pragma integrity_check').fetchone()==('ok',) and not c.execute('pragma foreign_key_check').fetchone(),'reference DB integrity')
 check(bool(pairs),'existing revision fingerprints and source keys verified')
else:print('Reference DB changed locally: frozen revision check not applicable; regenerate live audit with --sources')
for slug in ('concorso-ripam-difesa-assistenti','concorso-scuola-2026-pnrr3','concorso-2329-funzionari-giustizia-volume-2'):
 d=json.loads((ROOT/'data/imports'/f'{slug}.json').read_text(encoding='utf-8'));qs={q['number']:q for q in [q for a in d['areas'] for t in a['topics'] for q in t['questions']]}
 for r in rows:
  if r['book']!=slug or r['scope']!='pending_import' or not r['fields']:continue
  q=qs[r['number']];fields=[q['prompt'],*[o['text'] for o in q['options']]];keys=[q['correct_position']];assert keys==[r['source_key']] and digest([fields,q.get('explanation'),keys])==r['content_sha256'];assert digest([[q.get('prompt_html'),*[o.get('html') for o in q['options']]],q.get('explanation_html')])==r['markup_before_sha256'];pairs.extend((fields[f['position']],f['markup']) for f in r['fields'])
check(bool(pairs),'pending import fingerprints verified against normalized source data')
php=subprocess.run(['php',str(ROOT/'tools/test-inline-r09c4.php'),'--batch'],input=json.dumps(pairs,ensure_ascii=False),encoding='utf-8',capture_output=True,check=True);check(json.loads(php.stdout)==[v for _,v in pairs],f'{len(pairs)} proposed fields canonical in actual PHP parser')
check(sha(db.read_bytes())==before,'development database unchanged')
if args.sources:
 if m is None:raise ValueError('Install lxml for EPUB source replay')
 if before!=s['db_sha256']:raise ValueError('Frozen replay requires the exact reference DB; use audit-typography-r09c4f.py for a changed DB')
 with tempfile.TemporaryDirectory() as t:
  m.run(args.sources,db,pathlib.Path(t));check(all((pathlib.Path(t)/x).read_bytes()==(e/x).read_bytes() for x in ('summary.json','plan.json')),'exact source replay byte for byte')
print(f'{n}/{n} checks passed')
