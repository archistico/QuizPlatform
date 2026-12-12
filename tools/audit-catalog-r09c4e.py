"""Read-only edition audit; source and DB identities, never a repair or factual verification."""
import argparse, collections as C, csv, hashlib, importlib.util, json, pathlib, re, sqlite3, contextlib, unicodedata
from lxml import html
ROOT=pathlib.Path(__file__).resolve().parents[1]
def mod(name):
 s=importlib.util.spec_from_file_location(name,ROOT/'tools'/f'{name}.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
imp=mod('import-books-r09c4d'); old=mod('import-epub-r05');loader=mod('load-books-r09c4d')
def norm(s):return ' '.join(unicodedata.normalize('NFC',s or '').split())
def doc(z,p):return html.fromstring(z.read(p),parser=html.HTMLParser(encoding='utf-8',no_network=True))
def rec(loc,p,opts,key,flags=(),ex=None):return dict(loc=loc,prompt=norm(p),opts=[norm(x) for x in opts],key=key,flags=list(flags),explanation=ex)
def flatten(d):
 return [rec(q.get('source_location',str(q['number'])),q['prompt'],[o['text'] for o in q['options']],q.get('source_solution_position',q['correct_position']),q['review_flags'],q.get('explanation')) for a in d['areas'] for t in a['topics'] for q in t['questions']]
def libri(path):
 z,ps=imp.open_epub(path);out=[]
 for i in range(3,51):
  h=doc(z,ps[i]);sol=doc(z,ps[i+49]);qs=h.xpath('//li[contains(concat(" ",normalize-space(@class)," ")," DOMANDE ")]'); ss=sol.xpath('//li[contains(concat(" ",normalize-space(@class)," ")," RISPOSTE ")]'); answers=[norm(x.text_content()) for x in sol.xpath('//p') if re.match(r'^\s*[A-D]\.',x.text_content())]
  if not len(qs)==len(ss)==len(answers):raise ValueError((ps[i],len(qs),len(ss),len(answers)))
  for j,(q,s,a) in enumerate(zip(qs,ss,answers),1):
   opts=[norm(x.text_content()) for x in q.xpath('./ol/li')];prompt=norm((q.text or '')+''.join(x.text_content()+(x.tail or '') for x in q if x.tag!='ol')); flags=[];key=ord(a[0])-64
   if norm(s.text_content())!=prompt:flags.append('source_prompt_difference')
   if not 1<=key<=len(opts) or opts[key-1]!=norm(a[2:]):flags.append('source_solution_text_difference')
   if len(set(opts))!=len(opts):flags.append('duplicate_options')
   out.append(rec(f'{ps[i]}#{j}',prompt,opts,key,flags))
 return out
def carabinieri(path):
 z,ps=imp.open_epub(path);out=[]
 for start,end in [(4,54),(55,69),(70,91),(92,112),(113,137),(138,154),(155,174),(175,177)]:
  keys={};
  for p in doc(z,ps[end]).xpath('//p'):
   m=re.fullmatch(r'(\d+)\s+([A-D])',norm(p.text_content()))
   if m:
    n=int(m[1]);assert n not in keys;keys[n]=ord(m[2])-64
  nums=[]
  for i in range(start,end):
   for tr in doc(z,ps[i]).xpath('//tr'):
    cells=[norm(t.text_content()) for t in tr.xpath('./td')]
    if len(cells)!=6 or not cells[0].isdigit():continue
    n=int(cells[0]);nums.append(n);flags=[]
    if len(set(cells[2:]))!=4:flags.append('duplicate_options')
    if tr.xpath('.//img'):flags.append('source_image')
    out.append(rec(f'{ps[i]}#{n}',cells[1],cells[2:],keys.get(n),flags))
  assert nums==list(range(1,len(nums)+1)) and set(nums)==set(keys),(start,end,len(nums),len(keys))
 return out
def mic(path):
 z,ps=imp.open_epub(path);out=[]
 for chap,(qi,si) in enumerate([(4,5),(6,7),(8,9),(10,10),(11,12),(13,14),(15,16),(17,18),(19,20),(21,22)],1):
  keys={};qs={};
  for p in doc(z,ps[qi]).xpath('//p'):
   ls=imp.lines(p)
   if ls[0].lower().startswith('soluzioni'):break
   m=re.match(r'^(\d+)\.\s*(.+)',ls[0]);
   if not m:continue
   n=int(m[1]);opts=[]
   for l in ls[1:]:
    x=re.match(r'^([A-D])\)\s*(.*)',l)
    if x:opts.append((x[1],x[2]))
   assert n not in qs;qs[n]=(m[2],opts)
  started=qi!=si
  for p in doc(z,ps[si]).xpath('//p'):
   for l in imp.lines(p):
    if l.lower().startswith('soluzioni'):started=True;continue
    if not started:continue
    x=re.match(r'^(\d+)\.\s*(?:(\d+)\s*[–-]\s*)?([A-D])(?:\))?\s*(?:[–-]|\()',l)
    if x:
     n=int(x[1]);assert n not in keys and (x[2] is None or int(x[2])==n);keys[n]=ord(x[3])-64
  assert set(qs)==set(range(1,101)),(chap,len(qs));assert set(keys)==set(qs),(chap,len(keys),set(qs)-set(keys))
  for n,(p,opts) in qs.items():
   flags=[]
   if [a for a,_ in opts]!=list('ABCD'):flags.append('source_option_labels')
   if len(set(o for _,o in opts))!=len(opts):flags.append('duplicate_options')
   out.append(rec(f'capitolo {chap}/{n}',p,[o for _,o in opts],keys[n],flags))
 return out
def cinema(path):
 z,ps=imp.open_epub(path);out=[];special=[]
 # Standard chapters: keys are ordered by explicit heading, 15 numbered keys each.
 for start,end in [(4,14),(17,29),(31,43),(45,57),(60,72),(75,87),(90,101),(104,116),(119,132),(133,145)]:
  # First 10 source topic headings in answer page. Map question blocks by reset of numbering, not DB ordinal.
  groups=[];keygroups=[];current=None
  for e in doc(z,ps[end]).xpath('//h1|//h2|//h3|//p'):
   t=norm(e.text_content());
   if e.tag!='p':
    if e.get('class')=='block_15' and t:current=[t,{}];keygroups.append(current)
    else:current=None
   elif current:
    for n,k in re.findall(r'(?<!\d)(\d+)\)\s*([ABC])(?=\s*[;,.]|\s*$)',t):
     n=int(n);assert n not in current[1];current[1][n]=ord(k)-64
  assert len(keygroups)==10 and all(set(k)==set(range(1,16)) for _,k in keygroups),(end,[(t,len(k)) for t,k in keygroups])
  # Edition-specific page map; double pages contain two headings in the same file.
  page_groups={14:[4,4,5,6,7,8,9,10,11,11],29:list(range(17,27)),43:list(range(31,41)),57:list(range(45,55)),72:list(range(60,70)),87:list(range(75,85)),101:[90,90,*range(91,99)],116:list(range(104,114)),132:list(range(119,129)),145:list(range(133,143))}[end]
  groups=[]
  for i in dict.fromkeys(page_groups):
   pg=[];pending=None; group=[]
   for e in doc(z,ps[i]).xpath('//p'):
    t=norm(e.text_content()); parts=[t]
    # Conversion sometimes joins C and the immediately following numbered question into one paragraph.
    if pending and t.startswith('C)') and pending[1]<15:
     n=pending[1]+1;hits=list(re.finditer(rf'(?<!\S){n}\)\s*(?=\S)',t[2:]))
     if len(hits)==1:
      k=hits[0].start()+2;parts=[t[:k].rstrip(),t[k:]]
    for t in parts:
     q=re.match(r'^(\d+)\)\s*(\S.*)',t);o=re.match(r'^([ABC])\)\s*(.*)',t)
     if q:
      if pending:group.append(pending)
      if int(q[1])==1 and group:pg.append(group);group=[]
      pending=[i,int(q[1]),q[2],[]]
     elif o and pending:pending[3].append((o[1],o[2]))
   if pending:group.append(pending)
   if group:pg.append(group)
   expected=page_groups.count(i)
   if len(pg)!=expected:
    special.append({'page':ps[i],'reason':'unresolved_group_count','expected':expected,'actual':len(pg)});groups.extend([[]]*expected)
   else:groups.extend(pg)
  assert len(groups)==len(keygroups)
  for (title,keys),g in zip(keygroups,groups):
   nums=[q[1] for q in g]
   if len(set(nums))!=len(nums) or any(n not in keys for n in nums) or nums!=sorted(nums):
    special.append({'topic':title,'reason':'unresolved_numbering','numbers':nums});continue
   if nums!=list(range(1,16)):special.append({'topic':title,'reason':'missing_numbered_questions','numbers':sorted(set(keys)-set(nums))})
   for i,n,p,opts in g:
    flags=[]
    if [a for a,_ in opts]!=list('ABC'):flags.append('source_option_labels')
    out.append(rec(f'{ps[i]} / {title} / {n}',p,[o for _,o in opts],keys[n],flags))
 return out,special

def dbrows(c,slug):
 rows=[]
 for qid,num,rid,p,status in c.execute('''select q.id,q.source_number,r.id,r.prompt,r.status from book b join macro_area a on a.book_id=b.id join topic t on t.macro_area_id=a.id join question q on q.topic_id=t.id join question_revision r on r.question_id=q.id where b.slug=? and r.revision=(select max(revision) from question_revision where question_id=q.id) order by q.source_number,q.id''',(slug,)):
  opts=c.execute('select label,is_correct from answer_option where revision_id=? order by position',(rid,)).fetchall();keys=[i+1 for i,(_,k) in enumerate(opts) if k];rows.append(dict(id=qid,num=num,rid=rid,prompt=norm(p),raw=p,opts=[norm(o) for o,_ in opts],keys=keys,status=status))
 return rows

def compare(src,db,mode):
 # All modes use exact NFC/whitespace equality. Cinema strips only existing context heading.
 index=C.defaultdict(list);pindex=C.defaultdict(list)
 for d in db:
  p=norm(d['raw'].split('\n',1)[-1]) if mode=='cinema' and '\n' in d['raw'] else d['prompt']
  index[(p,tuple(d['opts']))].append(d);pindex[p].append(d)
 number_index=C.defaultdict(list)
 for d in db:number_index[d['num']].append(d)
 used=set();result=[]
 for i,s in enumerate(src,1):
  if mode in ('ordinal','new'):hits=number_index[i]
  else:
   hits=index[(s['prompt'],tuple(s['opts']))];hits=hits or pindex[s['prompt']]
  hits=[d for d in hits if d['id'] not in used];flags=list(s['flags']);d=hits[0] if len(hits)==1 else None
  if d:
   used.add(d['id']);p=norm(d['raw'].split('\n',1)[-1]) if mode=='cinema' and '\n' in d['raw'] else d['prompt']
   if p!=s['prompt']:flags.append('db_prompt_difference')
   if d['opts']!=s['opts']:flags.append('db_options_difference')
   if s['key'] is None:flags.append('source_key_unresolved')
   elif d['keys']!=[s['key']]:
    if mode=='new' and s['flags'] and not d['keys'] and d['status']=='draft':flags.append('source_key_held_for_review')
    else:flags.append('db_key_difference')
   if d['status']!='published':flags.append('not_published')
  else:flags.append('ambiguous_db_match' if hits else 'source_without_db_match')
  result.append(dict(source=s['loc'],source_ordinal=i,db_id=d['id'] if d else None,db_number=d['num'] if d else None,revision_id=d['rid'] if d else None,source_key=s['key'],db_keys=','.join(map(str,d['keys'])) if d else '',flags=';'.join(dict.fromkeys(flags))))
 for d in db:
  if d['id'] not in used:result.append(dict(source='',source_ordinal=None,db_id=d['id'],db_number=d['num'],revision_id=d['rid'],source_key=None,db_keys=','.join(map(str,d['keys'])),flags='db_without_source_match'))
 return result

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('sources',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);p.add_argument('--db',type=pathlib.Path,default=ROOT/'var/app.db');a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
 inv=json.loads((ROOT/'data/imports/inventory.json').read_text()); hashes={f:hashlib.sha256((a.sources/f).read_bytes()).hexdigest() for f in inv['source_sha256']};assert hashes==inv['source_sha256'],'Source edition mismatch'; original=hashlib.sha256(a.db.read_bytes()).hexdigest()
 with contextlib.closing(sqlite3.connect(a.db.resolve().as_uri()+'?mode=ro',uri=True)) as disk, contextlib.closing(sqlite3.connect(':memory:')) as c:
  disk.backup(c);c.execute('PRAGMA foreign_keys=ON');
  # Baseline DB intentionally predates migration. Apply only additive markup columns on memory copy for staged import.
  if 'prompt_markup' not in [r[1] for r in c.execute('pragma table_info(question_revision)')]:
   for table,col in [('question_revision','prompt_markup'),('question_revision','explanation_markup'),('answer_option','label_markup')]:c.execute(f'alter table {table} add column {col} TEXT')
  ds=loader.load_inputs();present=[bool(c.execute('select 1 from book where slug=?',(d['book']['slug'],)).fetchone()) for d in ds]
  if not any(present):loader.import_batch(c,ds,True)
  elif not all(present):raise ValueError('Partial new-book batch; audit requires all or none')
  summaries=[];allrows=[];special=[];media=[]
  for name in hashes:
   z,paths=imp.open_epub(a.sources/name)
   with z:
    refs=[(p,x.get('src') or x.get('href') or x.get('{http://www.w3.org/1999/xlink}href')) for p in paths for x in doc(z,p).xpath('//img|//*[local-name()="image"]')]
    media.append(dict(file=name,spine_image_references=len(refs),spine_pages_with_images=len(set(p for p,_ in refs))))
  specs=[('501-quiz.epub','501-quiz-lingua-italiana',lambda p:flatten(old.extract(p)[0]),'ordinal'),('501-libri.epub','501-quiz-per-veri-amanti-dei-libri',libri,'ordinal'),('Carabinieri.epub','allievi-carabinieri-2020-volume-2',carabinieri,'ordinal'),('MIC.epub','quiz-concorso-mic',mic,'match'),('Cinema.epub','il-grande-libro-dei-quiz-sul-cinema',cinema,'cinema')]
  for name,fn in imp.ADAPTERS.items():
   path=a.sources/(name+'.epub');d=fn(path);stored=next(x for x in ds if x['book']['slug']==d['book']['slug']);assert d==stored,'Normalized extraction mismatch';specs.append((name+'.epub',d['book']['slug'],lambda p,d=d:flatten(d),'new'))
  for name,slug,fn,mode in specs:
   s=fn(a.sources/name)
   if mode=='cinema':s,special=s
   expected={'501-quiz.epub':501,'501-libri.epub':501,'Carabinieri.epub':4272,'MIC.epub':1000,'ConcorsoDifesaepub.epub':800,'Docente.epub':300,'Funzionari.epub':3462}
   if name in expected:assert len(s)==expected[name],(name,len(s))
   db=dbrows(c,slug);rows=compare(s,db,mode);counts=C.Counter(f for r in rows for f in r['flags'].split(';') if f);summary=dict(file=name,source_extracted=len(s),db_questions=len(db),matched=sum(bool(r['db_id']) and bool(r['source']) for r in rows),clean=sum(not r['flags'] for r in rows),flags=dict(counts));summaries.append(summary);allrows.extend(dict(book=slug,**r) for r in rows);print(json.dumps(summary,ensure_ascii=False))
  assert c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchone()
 assert original==hashlib.sha256(a.db.read_bytes()).hexdigest()
 result=dict(source_sha256=hashes,baseline_db_sha256=original,scope='structural source parity, latest revisions; new imports staged in memory if absent',books=summaries,cinema_unresolved_chapters=special,media_inventory=media)
 (a.output/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
 with (a.output/'questions.csv').open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=list(allrows[0]));w.writeheader();w.writerows(allrows)
if __name__=='__main__':main()
