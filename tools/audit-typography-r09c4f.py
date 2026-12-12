"""Edition-pinned, read-only typography inventory. No DB writes or automatic publication."""
import argparse, collections, contextlib, hashlib, html, itertools, json, pathlib, re, sqlite3, subprocess
import importlib.util
ROOT=pathlib.Path(__file__).resolve().parents[1]
def mod(name):
 s=importlib.util.spec_from_file_location(name,ROOT/'tools'/f'{name}.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
a=mod('audit-catalog-r09c4e');cin=mod('audit-cinema-r09c4e1')
TAG={'b':'strong','strong':'strong','i':'em','em':'em','u':'u','sub':'sub','sup':'sup'}
ORDER=('strong','em','u','small-caps','sub','sup')
def sha(x):return hashlib.sha256(x).hexdigest()
def digest(x):return sha(json.dumps(x,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode())
def norm(x):return ' '.join(x.split())
def css_rules(z):
 # Only simple class selectors on inline elements; not a CSS cascade engine.
 rules={}
 for path in z.namelist():
  if not path.endswith('.css'):continue
  css=re.sub(r'/\*.*?\*/','',z.read(path).decode('utf-8-sig'),flags=re.S)
  for selector,body in re.findall(r'([^{}]+)\{([^{}]*)\}',css):
   m=re.fullmatch(r'\s*(?:span)?\.([\w-]+)\s*',selector)
   if not m:continue
   props={k.strip().lower():v.strip().lower() for k,v in (s.split(':',1) for s in body.split(';') if ':' in s)}
   rules.setdefault(m[1],{}).update(props)
 return rules

def styled(el,rules,exclude=()):
 out=[]
 def add(t,active):
  if t:out.extend((c,tuple(x for x in ORDER if x in active)) for c in t)
 def walk(e,active):
  if not isinstance(e.tag,str) or e.tag in exclude:return
  active=set(active)
  if e.tag in TAG:active.add(TAG[e.tag])
  if e.tag=='span':
   for cl in (e.get('class') or '').split():
    p=rules.get(cl,{})
    for key,tag,yes,no in [('font-weight','strong',('bold','600','700','800','900'),('normal','400')),('font-style','em',('italic','oblique'),('normal',)),('text-decoration','u',('underline',),('none',)),('font-variant','small-caps',('small-caps',),('normal',))]:
     v=p.get(key)
     if v in yes:active.add(tag)
     elif v in no:active.discard(tag)
    if p.get('vertical-align') in ('sub','super'):active.add('sub' if p['vertical-align']=='sub' else 'sup')
  if e.tag=='br':add(' ',active)
  add(e.text,active)
  for child in e:
   walk(child,active);add(child.tail,active)
 walk(el,set());return out

def clean(chars):
 out=[];space=False
 for c,t in chars:
  if c.isspace():space=bool(out);continue
  if space:out.append((' ',tuple(x for x in t if x in out[-1][1])));space=False
  out.append((c,t))
 return out

def plain(chars):return ''.join(c for c,_ in chars)
def markup(chars):
 # Whole-field bold is retained when explicit inline source markup supplies it.
 if not any(t for c,t in chars if not c.isspace()):return None
 out=[]
 for tags,g in itertools.groupby(chars,key=lambda x:x[1]):
  text=html.escape(''.join(c for c,_ in g));out.append(''.join('<span class="small-caps">' if t=='small-caps' else '<'+t+'>' for t in tags)+text+''.join('</span>' if t=='small-caps' else '</'+t+'>' for t in reversed(tags)))
 return ''.join(out)

def group_match(chars,number,fields,number_pattern,option_pattern):
 # Require one whole ordered group including original numeric and letter markers.
 chars,text=chars;prefix=rf'(?<!\S){number}{number_pattern}$'
 pattern='('+re.escape(fields[0])+')'
 for i,f in enumerate(fields[1:]):pattern+=r'\s+'+option_pattern.format(letter=chr(65+i))+'('+re.escape(f)+')'
 pattern+=r'(?=\s|$)'
 hits=[];start=0
 while True:
  pos=text.find(fields[0],start)
  if pos<0:break
  start=pos+1
  if not re.search(prefix,text[max(0,pos-32):pos]):continue
  m=re.compile(pattern).match(text,pos)
  if m:hits.append(m)
 if len(hits)!=1:return None
 m=hits[0];return [markup(chars[m.start(i):m.end(i)]) for i in range(1,len(fields)+1)]

def record_fields(r):return [r['prompt'],*r['opts']]
def flat(d):return [q for ar in d['areas'] for t in ar['topics'] for q in t['questions']]
def read_book(name,source):
 path=source/name;z,ps=a.imp.open_epub(path)
 with z:
  rules=css_rules(z);pages={};docs={}
  def doc(page):
   if page not in docs:docs[page]=a.doc(z,page)
   return docs[page]
  def pagechars(page):
   if page not in pages:
    raw=[]
    for e in doc(page).xpath('//p'):
     raw+=styled(e,rules)+[(' ',())]
    v=clean(raw);pages[page]=(v,plain(v))
   return pages[page]
  if name=='501-quiz.epub':
   d,_=a.old.extract(path);rs=a.flatten(d);ms=[[q['prompt_html'],*[o['html'] for o in q['options']]] for q in flat(d)];mode='ordinal'
  elif name=='501-libri.epub':
   rs=a.libri(path);ms=[];mode='ordinal'
   for r in rs:
    pg,n=r['loc'].split('#');q=doc(pg).xpath('//li[contains(concat(" ",normalize-space(@class)," ")," DOMANDE ")]')[int(n)-1]
    chars=[clean(styled(q,rules,('ol',))),*[clean(styled(o,rules)) for o in q.xpath('./ol/li')]]
    ms.append([markup(v) for v in chars] if [plain(v) for v in chars]==record_fields(r) else None)
  elif name=='Carabinieri.epub':
   rs=a.carabinieri(path);ms=[];mode='ordinal';index={}
   for r in rs:
    pg,n=r['loc'].split('#')
    if pg not in index:
     index[pg]={norm(tr[0].text_content()):tr for tr in doc(pg).xpath('//tr') if len(tr.xpath('./td'))==6 and norm(tr[0].text_content()).isdigit()}
    tr=index[pg][n];cells=tr.xpath('./td');chars=[clean(styled(e,rules)) for e in [cells[1],*cells[2:]]]
    ms.append([markup(v) for v in chars] if [plain(v) for v in chars]==record_fields(r) else None)
  elif name=='MIC.epub':
   rs=a.mic(path);ms=[];mode='match';inds=[4,6,8,10,11,13,15,17,19,21]
   for r in rs:
    ch,n=re.fullmatch(r'capitolo (\d+)/(\d+)',r['loc']).groups();ms.append(group_match(pagechars(ps[inds[int(ch)-1]]),n,record_fields(r),r'\.\s*',r'{letter}\)\s*'))
  elif name=='Cinema.epub':
   st,_=cin.standard(z,ps);rs=st+cin.special(z,ps);ms=[];mode='cinema'
   for r in rs:
    pg=r['loc'].split(' / ')[0];ms.append(group_match(pagechars(pg),r['printed_number'],record_fields(r),r'\s*\)\s*',r'{letter}\)\s*') if r['kind']=='standard' else None)
  else:
   d=a.imp.ADAPTERS[path.stem](path);rs=a.flatten(d);mode='new';ms=[]
   for r,q in zip(rs,flat(d)):
    if name=='Docente.epub':ms.append([q.get('prompt_html'),*[o.get('html') for o in q['options']]])
    elif name=='ConcorsoDifesaepub.epub':
     pg,b,n=r['loc'].split(' / ');ms.append(group_match(pagechars(pg),n,record_fields(r),r'\s*[-–]\s*',r'{letter}\)\s*'))
    else:
     title,n=r['loc'].split(' / ');idx={'Logica matematica':[4],'Logica verbale':[5],'Logica attitudinale':[7],'Diritto amministrativo':range(9,17),'Diritto costituzionale':range(21,25)}[title]
     hits=[h for i in idx if (h:=group_match(pagechars(ps[i]),n,record_fields(r),r'\.\s*',r'{letter}\)\s*')) is not None];ms.append(hits[0] if len(hits)==1 else None)
  return rs,ms,mode

def run(source,db,out):
 inv=json.loads((ROOT/'data/imports/inventory.json').read_text(encoding='utf-8'));hashes=inv['source_sha256'];assert all(sha((source/f).read_bytes())==h for f,h in hashes.items()),'Source edition mismatch'
 original=sha(db.read_bytes());result=[];summaries=[];batch=[];refs=[]
 specs=[('501-quiz.epub','501-quiz-lingua-italiana'),('501-libri.epub','501-quiz-per-veri-amanti-dei-libri'),('Carabinieri.epub','allievi-carabinieri-2020-volume-2'),('MIC.epub','quiz-concorso-mic'),('Cinema.epub','il-grande-libro-dei-quiz-sul-cinema'),*[(n+'.epub',s) for n,s in zip(a.imp.ADAPTERS,a.loader.SLUGS)]]
 with contextlib.closing(sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)) as disk,contextlib.closing(sqlite3.connect(':memory:')) as c:
  disk.backup(c);c.execute('PRAGMA foreign_keys=ON');present={r[0] for r in c.execute('SELECT slug FROM book')}
  pending=[d for d in a.loader.load_inputs() if d['book']['slug'] not in present];a.loader.import_batch(c,pending,True)
  for name,slug in specs:
   print("Processing",name,flush=True);rs,ms,mode=read_book(name,source);print("Extracted",len(rs),flush=True);ds=a.dbrows(c,slug);byid={d['id']:d for d in ds};
   if mode=='cinema':
    topics=dict(c.execute('select q.id,t.title from question q join topic t on t.id=q.topic_id'));[d.update(topic=topics[d['id']]) for d in ds];rows=cin.reconcile(rs,ds)
   else:rows=a.compare(rs,ds,mode)
   counts=collections.Counter();counts['source_questions']=len(rs)
   for r,marks,row in zip(rs,ms,rows):
    assert row['source']==r['loc'];d=byid.get(row['db_id']);rec={'book':slug,'source':r['loc'],'number':d['num'] if d else None,'scope':'existing' if slug in present else 'pending_import','status':'','source_key':r['key'],'flags':row['flags'].split(';') if row['flags'] else [],'fields':[]};counts['examined']+=1
    if row['flags'] or not d:rec['status']='editorial_hold'
    elif marks is None:rec['status']='markup_alignment_unresolved'
    else:
     old=c.execute('select prompt,prompt_markup,explanation,explanation_markup from question_revision where id=?',(d['rid'],)).fetchone();opts=c.execute('select label,label_markup,is_correct from answer_option where revision_id=? order by position',(d['rid'],)).fetchall();fields=[old[0],*[o[0] for o in opts]];existing=[old[1],*[o[1] for o in opts]]
     if mode=='cinema' and norm(fields[0])!=r['prompt'] and '\n' in fields[0] and norm(fields[0].split('\n',1)[1])==r['prompt']:
      if marks[0]:marks[0]=html.escape(fields[0].split('\n',1)[0])+'\n'+marks[0]
     rec['content_sha256']=digest([fields,old[2],d['keys']]);rec['markup_before_sha256']=digest([existing,old[3]]);rec['revision']=d['rid'] if slug in present else None
     # PHP validation returns canonical markup or null; no change to authoritative text.
     for i,(p,m,e) in enumerate(zip(fields,marks,existing)):
      if m is not None:batch.append([p,m]);refs.append((rec,i,e))
     rec['status']='matched'
    result.append(rec);counts[rec['status']]+=1
   summaries.append({'file':name,'book':slug,'scope':'existing' if slug in present else 'pending_import',**counts})
  assert c.execute('pragma integrity_check').fetchone()==('ok',) and not c.execute('pragma foreign_key_check').fetchone()
 # Validate individually on fallback if a batch contains an incompatible field; fail closed at question level.
 def validate(items):
  p=subprocess.run(['php',str(ROOT/'tools/test-inline-r09c4.php'),'--batch'],input=json.dumps(items,ensure_ascii=False),encoding='utf-8',capture_output=True)
  if p.returncode==0:return [(True,v) for v in json.loads(p.stdout)]
  if len(items)==1:return [(False,None)]
  mid=len(items)//2;return validate(items[:mid])+validate(items[mid:])
 for (ok,v),(rec,i,old) in zip(validate(batch),refs):
  if not ok:rec['status']='php_validation_hold'
  elif v is not None:
   if old is not None and old!=v:rec['status']='existing_markup_conflict'
   elif old is None:rec['fields'].append({'position':i,'markup':v,'kind':'layout_bold' if i==0 and re.fullmatch(r'<strong>[^<>]+</strong>',v) else 'inline_emphasis'})
   else:rec['already_formatted']=rec.get('already_formatted',0)+1
 for rec in result:
  if rec['status']=='matched':rec['status']=('candidate' if any(f['kind']=='inline_emphasis' for f in rec['fields']) else 'layout_only') if rec['fields'] else ('already_formatted' if rec.get('already_formatted') else 'no_new_markup')
  if rec['status'] not in ('candidate','layout_only'):rec['fields']=[]
 for s in summaries:
  subset=[r for r in result if r['book']==s['book']];s['statuses']=dict(collections.Counter(r['status'] for r in subset));s['candidate_fields']=sum(f['kind']=='inline_emphasis' for r in subset for f in r['fields']);s['layout_fields']=sum(f['kind']=='layout_bold' for r in subset for f in r['fields']);s.pop('matched',None);s.pop('editorial_hold',None);s.pop('markup_alignment_unresolved',None)
 assert original==sha(db.read_bytes());out.mkdir(parents=True,exist_ok=True)
 summary={'db_sha256':original,'sources':hashes,'scope':'read-only; missing imports evaluated on memory copy; inline simple class rules only; no explanation recovery or special Cinema exercises','books':summaries,'php_fields_checked':len(batch),'candidate_questions':sum(r['status']=='candidate' for r in result),'candidate_fields':sum(f['kind']=='inline_emphasis' for r in result for f in r['fields']),'layout_fields':sum(f['kind']=='layout_bold' for r in result for f in r['fields'])}
 for path,obj in [('summary.json',summary),('plan.json',result)]: (out/path).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('sources',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);p.add_argument('--db',type=pathlib.Path,default=ROOT/'var/app.db');args=p.parse_args();run(args.sources,args.db,args.output)
