"""Read-only second pass for the exact Cinema edition; no inferred answer changes."""
import argparse, csv, hashlib, json, pathlib, re, sqlite3, contextlib, collections as C, posixpath, importlib.util
ROOT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('audit4e',ROOT/'tools/audit-catalog-r09c4e.py');a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
PAGE_GROUPS={14:[4,4,5,6,7,8,9,10,11,11],29:list(range(17,27)),43:list(range(31,41)),57:list(range(45,55)),72:list(range(60,70)),87:list(range(75,85)),101:[90,90,*range(91,99)],116:list(range(104,114)),132:list(range(119,129)),145:list(range(133,143))}
# Explicit printed-number anomalies: keep the original label and flag the positional association.
MISNUMBER={(107,'A Tutto Gossip!',15):13}
SPLIT_NUMBER={(11,'IL GRANDE LEBOWSKI',15):5,(38,'CATE BLANCHETT',13):3}
LETTERS='ABCDEFGHILMNOPQ'

def paragraphs(z,ps,i):return [a.norm(x.text_content()) for x in a.doc(z,ps[i]).xpath('//p')]
def standard(z,ps):
 out=[];missing=[]
 for end,pages in PAGE_GROUPS.items():
  keygroups=[];current=None
  for e in a.doc(z,ps[end]).xpath('//h1|//h2|//h3|//p'):
   t=a.norm(e.text_content())
   if e.tag!='p':
    current=(t,{}) if e.get('class')=='block_15' and t else None
    if current:keygroups.append(current)
   elif current:
    for n,k in re.findall(r'(?<!\d)(\d+)\)\s*([ABC])(?=\s*[;,.]|\s*$)',t):
     assert int(n) not in current[1];current[1][int(n)]=ord(k)-64
  assert len(keygroups)==10 and all(set(k)==set(range(1,16)) for _,k in keygroups)
  groups=[]
  for i in dict.fromkeys(pages):
   raw=paragraphs(z,ps,i)
   # Explicit paragraph split across a number and its closing parenthesis in Chaplin.
   if i==26:
    hits=[j for j,t in enumerate(raw) if t.startswith('C)') and t.endswith(' 3') and j+1<len(raw) and raw[j+1].startswith(') ')]
    assert len(hits)==1;j=hits[0];raw[j]=raw[j][:-2];raw[j+1]='3'+raw[j+1]
   # Two more split numbers: a leading digit migrated into the previous C alternative.
   for (page,topic,number),tail in SPLIT_NUMBER.items():
    if i!=page:continue
    hits=[j for j,t in enumerate(raw) if t.startswith('C)') and t.endswith(' 1') and j+1<len(raw) and raw[j+1].startswith(f'{tail}) ')]
    assert len(hits)==1;j=hits[0];raw[j]=raw[j][:-2];raw[j+1]='1'+raw[j+1]
   pg=[];g=[];pending=None
   for t in raw:
    if not re.match(r'^(?:\d+\s*|[ABC])\)',t):continue
    # Source conversion joins numbered prompts and ordered alternatives in a paragraph.
    parts=re.split(r'\s+(?=[ABC]\)\s*|\d+\s*\)\s*\S)',t)
    for part in parts:
     q=re.match(r'^(\d+)\s*\)\s*(\S.*)',part);o=re.match(r'^([ABC])\)\s*(.*)',part)
     if q:
      if pending:g.append(pending)
      if int(q[1])==1 and g:pg.append(g);g=[]
      pending=[i,int(q[1]),q[2],[]]
     elif o and pending:pending[3].append((o[1],o[2]))
   if pending:g.append(pending)
   if g:pg.append(g)
   assert len(pg)==pages.count(i),(i,len(pg));groups.extend(pg)
  for (title,keys),g in zip(keygroups,groups):
   nums=[q[1] for q in g];canonical=list(nums)
   for j,(i,printed,p,opts) in enumerate(g):
    expected=j+1
    if (i,title,expected) in MISNUMBER:
     assert printed==MISNUMBER[i,title,expected];canonical[j]=expected
   assert len(set(canonical))==len(canonical) and canonical==sorted(canonical) and set(canonical)<=set(keys),(title,canonical)
   for n in sorted(set(keys)-set(canonical)):missing.append({'topic':title,'page':ps[g[0][0]],'number':n,'source_key':keys[n],'reason':'key_without_prompt'})
   for (i,printed,p,opts),n in zip(g,canonical):
    flags=[]
    if printed!=n:flags.append('source_number_typo_positional_key')
    if (i,title,n) in SPLIT_NUMBER:flags.append('source_number_split_reconstructed')
    if (i,title,n+1) in SPLIT_NUMBER:flags.append('source_option_trailing_number_split')
    if [k for k,_ in opts]!=list('ABC'):flags.append('source_option_labels')
    if len(set(v for _,v in opts))!=len(opts):flags.append('duplicate_options')
    out.append(dict(a.rec(f'{ps[i]} / {title} / {n}',p,[v for _,v in opts],keys[n],flags),topic=title,number=n,printed_number=SPLIT_NUMBER.get((i,title,n),printed),kind='standard'))
 return out,missing

def keys_letters(z,ps,i,n):
 keys={}
 for t in paragraphs(z,ps,i):
  for num,k in re.findall(r'(?<!\d)(\d+)[.)]\s*([A-Q])(?=\s*[;,.]|\s*$)',t):
   assert int(num) not in keys;keys[int(num)]=k
 assert set(keys)==set(range(1,n+1)),(i,keys);return keys

def special(z,ps):
 out=[]
 def add(i,topic,n,p,opts,key,kind):
  flags=[]
  if len(set(opts))!=len(opts):flags.append('duplicate_options')
  out.append(dict(a.rec(f'{ps[i]} / {topic} / {n}',p,opts,key,flags),topic=topic,number=n,printed_number=n,kind=kind))
 # True/false prompts are div elements, not paragraphs.
 q={};k={}
 for e in a.doc(z,ps[13]).xpath('//div[@class="block_13"]'):
  m=re.fullmatch(r'(\d+)\)\s*(.+)',a.norm(e.text_content()));assert m;assert int(m[1]) not in q;q[int(m[1])]=m[2]
 for t in paragraphs(z,ps,15):
  m=re.match(r'^(\d+)\.\s*(vero|falso)\b',t,re.I)
  if m:assert int(m[1]) not in k;k[int(m[1])]=1 if m[2].lower()=='vero' else 2
 assert set(q)==set(k)==set(range(1,16))
 for n,p in q.items():add(13,'Vero o falso?',n,p,['Vero','Falso'],k[n],'true_false')
 # Intruder: compare literal answer text case-insensitively, never infer from film knowledge.
 q={};k={};p=paragraphs(z,ps,28)
 for j,t in enumerate(p):
  m=re.fullmatch(r'(\d+)\)\s*(.+)',t)
  if m:assert int(m[1]) not in q;q[int(m[1])]=(m[2],[a.norm(x) for x in p[j+1].split('•')])
 for t in paragraphs(z,ps,30):
  m=re.match(r'^(\d+)\.\s*(.+)',t)
  if m:assert int(m[1]) not in k;k[int(m[1])]=m[2].rstrip(';.').casefold()
 assert set(q)==set(k)==set(range(1,16))
 for n,(name,opts) in q.items():
  hits=[j+1 for j,o in enumerate(opts) if o.rstrip(';.').casefold()==k[n]]
  assert len(opts)==3 and len(hits)==1,(n,opts,k[n]);add(28,'Trova l’intruso',n,f'Quale film non ha diretto {name}?',opts,hits[0],'intruder')
 # Matching exercises: explicit source alphabet skips J and K. All alternatives retained in source order.
 for i,si,topic,n,prefix,suffix in [(42,44,'GIOCO DI RUOLI',15,'Quali ruoli ha interpretato ','?'),(56,58,'GIOCO DI RUOLI',15,'Quali ruoli ha interpretato ','?'),(71,73,'Le Parole Famose',15,'A quale film appartiene questa frase di lancio? ',''),(86,88,'Lost In Translation',15,'Qual è il titolo italiano di questo film? ',''),(100,102,'B-MOVIE MANIA',10,'Quale film racconta questa storia? ',''),(115,117,'Luoghi Cinematografici e Dove Trovarli',15,'In quale film appare questo luogo? ',''),(144,146,'Spoiler Alert!',15,'A quale serie appartiene questo colpo di scena? ','')]:
  q={};opts={}
  for t in paragraphs(z,ps,i):
   m=re.fullmatch(r'(\d+)\)\s*(.+)',t)
   if m:assert int(m[1]) not in q;q[int(m[1])]=m[2];continue
   if re.match(r'^[A-Q]\)\s*',t):
    for part in re.split(r'\s+(?=[A-Q]\)\s*)',t):
     m=re.fullmatch(r'([A-Q])\)\s*(.+)',part);assert m,(i,part);assert m[1] not in opts;opts[m[1]]=m[2]
  k=keys_letters(z,ps,si,n);alphabet=LETTERS[:n]
  assert set(q)==set(range(1,n+1)) and list(opts)==list(alphabet),(i,q.keys(),opts.keys())
  assert set(k.values())==set(alphabet),(si,k)
  for num,text in q.items():add(i,topic,num,prefix+text+suffix,list(opts.values()),alphabet.index(k[num])+1,'matching')
 return out

def reconcile(src,db):
 # Exact normalized prompt, options, and topic are required for an unflagged match.
 by_topic=C.defaultdict(list)
 for d in db:by_topic[d['topic'].casefold()].append(d)
 used=set();rows=[]
 for s in src:
  cand=[d for d in by_topic[s['topic'].casefold()] if d['id'] not in used and (d['prompt']==s['prompt'] if s['kind']!='standard' else a.norm(d['raw'].split('\n',1)[-1])==s['prompt'])]
  exact=[d for d in cand if d['opts']==s['opts']];hits=exact or cand;d=hits[0] if len(hits)==1 else None;flags=list(s['flags'])
  if d:
   used.add(d['id'])
   if d['opts']!=s['opts']:flags.append('db_options_difference')
   if d['keys']!=[s['key']]:flags.append('db_key_difference')
   if d['status']!='published':flags.append('not_published')
  else:flags.append('ambiguous_db_match' if hits else 'source_without_db_match')
  rows.append(dict(source=s['loc'],kind=s['kind'],topic=s['topic'],number=s['number'],printed_number=s['printed_number'],db_id=d['id'] if d else None,db_number=d['num'] if d else None,revision_id=d['rid'] if d else None,source_key=s['key'],db_keys=','.join(map(str,d['keys'])) if d else '',flags=';'.join(flags)))
 for d in db:
  if d['id'] not in used:rows.append(dict(source='',kind='',topic=d['topic'],number=None,printed_number=None,db_id=d['id'],db_number=d['num'],revision_id=d['rid'],source_key=None,db_keys=','.join(map(str,d['keys'])),flags='db_without_source_match'))
 return rows

def run(sources,db):
 inv=json.loads((ROOT/'data/imports/inventory.json').read_text())['source_sha256'];hashes={f:hashlib.sha256((sources/f).read_bytes()).hexdigest() for f in ('Cinema.epub','MIC.epub','501-libri.epub')}
 if any(inv[f]!=h for f,h in hashes.items()):raise ValueError('Source edition mismatch')
 original=hashlib.sha256(db.read_bytes()).hexdigest()
 z,ps=a.imp.open_epub(sources/'Cinema.epub')
 with z:
  st,missing=standard(z,ps);sp=special(z,ps);media=[];extra=[]
  visual=[(12,15),(27,30),(41,44),(55,57),(70,73),(85,88),(99,102),(114,117),(129,None),(143,146)]
  for qi,si in visual:
   qh=a.doc(z,ps[qi]);heads=[a.norm(e.text_content()) for e in a.doc(z,ps[si]).xpath('//h1|//h2|//h3')] if si is not None else [];
   extra.append(dict(kind='visual_recognition',question_page=ps[qi],solution_page=ps[si] if si is not None else None,question_refs=len(qh.xpath('//img')),solution_headings=heads,disposition='requires_media_and_review' if si is not None else 'solution_location_not_identified'))
  extra.append(dict(kind='crossword',question_page=ps[130],solution_page=ps[131],question_refs=len(a.doc(z,ps[130]).xpath('//img')),disposition='separate_interaction_model'))
  for i,p in enumerate(ps):
   h=a.doc(z,p);refs=h.xpath('//img|//*[local-name()="image"]');heading=' '.join(a.norm(e.text_content()) for e in h.xpath('//h1|//h2')[:2]);
   for j,e in enumerate(refs,1):
    ref=e.get('src') or e.get('href') or e.get('{http://www.w3.org/1999/xlink}href') or e.get('xlink:href');target=posixpath.normpath(posixpath.join(posixpath.dirname(p),ref or ''));data=z.read(target) if target in z.namelist() else None
    media.append(dict(spine_index=i,page=p,heading=heading,ordinal=j,target=target,sha256=hashlib.sha256(data).hexdigest() if data is not None else '',bytes=len(data) if data is not None else 0))
 with contextlib.closing(sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)) as c:
  records=a.dbrows(c,'il-grande-libro-dei-quiz-sul-cinema');topics=dict(c.execute('select q.id,t.title from question q join topic t on t.id=q.topic_id'));[d.update(topic=topics[d['id']]) for d in records];rows=reconcile(st+sp,records)
  # The two contradictory letter/text keys: report the unique text match if any; no repair.
  libri=a.libri(sources/'501-libri.epub');ld=a.dbrows(c,'501-quiz-per-veri-amanti-dei-libri');conflicts=[]
  zz,pp=a.imp.open_epub(sources/'501-libri.epub')
  with zz:
   for n in (445,447):
    r=libri[n-1];page,j=r['loc'].split('#');si=pp.index(page)+49;answers=[a.norm(x.text_content()) for x in a.doc(zz,pp[si]).xpath('//p') if re.match(r'^\s*[A-D]\.',x.text_content())];ans=answers[int(j)-1];matches=[i+1 for i,o in enumerate(r['opts']) if o==a.norm(ans[2:])];d=next(x for x in ld if x['num']==n);conflicts.append(dict(number=n,source=r['loc'],source_letter=r['key'],source_text_matches=matches,db_keys=d['keys'],db_id=d['id'],disposition='manual_review_no_key_change'))
  mic=a.mic(sources/'MIC.epub');m=next(r for r in mic if r['loc']=='capitolo 9/14');md=a.dbrows(c,'quiz-concorso-mic');assert not any(d['prompt']==m['prompt'] for d in md)
  zz,pp=a.imp.open_epub(sources/'MIC.epub')
  with zz:
   h=a.doc(zz,pp[19]);p=next(e for e in h.xpath('//p') if re.match(r'^14\.\s',a.imp.lines(e)[0]));refs=[]
   for e in p.xpath('.//img'):
    target=posixpath.normpath(posixpath.join(posixpath.dirname(pp[19]),e.get('src')));data=zz.read(target);refs.append(dict(path=target,sha256=hashlib.sha256(data).hexdigest(),bytes=len(data)))
  assert c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchone()
 assert original==hashlib.sha256(db.read_bytes()).hexdigest()
 summary=dict(source_sha256=hashes,baseline_db_sha256=original,standard=len(st),special=len(sp),db_questions=len(records),matched=sum(bool(r['db_id']) and bool(r['source']) for r in rows),clean=sum(not r['flags'] for r in rows),flags=dict(C.Counter(f for r in rows for f in r['flags'].split(';') if f)),missing_standard=missing,libri_conflicts=conflicts,mic_missing=dict(location=m['loc'],key=m['key'],option_count=len(m['opts']),image_refs_in_question=refs,source_key_confirmed=True,disposition='missing_visual_context_in_source_no_automatic_import'),unimported_exercises=extra,media_references=len(media),media_resolved=sum(bool(r['sha256']) for r in media))
 return summary,rows,media

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('sources',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);p.add_argument('--db',type=pathlib.Path,default=ROOT/'var/app.db');args=p.parse_args();summary,rows,media=run(args.sources,args.db);args.output.mkdir(parents=True,exist_ok=True)
 (args.output/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 for name,data in [('cinema-questions.csv',rows),('cinema-media.csv',media)]:
  with (args.output/name).open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
 print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
