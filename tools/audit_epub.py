import sys,zipfile,lxml.etree as E,re,collections,csv,json,pathlib
z=zipfile.ZipFile(sys.argv[1]); out=pathlib.Path(__file__).resolve().parent.parent/'evidence'; topics=[]; issues=[]; data=[]; keys=[]
def parse(i):
 r=E.fromstring(z.read(f'OEBPS/Text/Section{i:04}.xhtml')); title=''; qs=[]
 for p in r.xpath('//*[local-name()="p"]'):
  c=(p.get('class') or '').split(); t=''.join(p.itertext()).strip()
  if 'titolo' in c:title=t
  if 'domanda' in c:
   m=re.match(r'(\d+)\s*\.',t)
   if m:qs.append([int(m[1]),[]])
   else:issues.append([i,'unparsed question',t[:40]])
  if 'elenco-domande' in c and qs:
   m=re.match(r'([A-D])\s*\.',t)
   if m:qs[-1][1].append(m[1])
   else:issues.append([i,'unparsed option',qs[-1][0]])
 return title,qs
for i in list(range(6,21))+list(range(22,33))+list(range(34,51)):
 t,q=parse(i); _,a=parse(i+46 if i<=20 else i+45 if i<=32 else i+44); data+=q;keys+=a
 topics.append(dict(id=i,area=1 if i<=20 else 2 if i<=32 else 3,title=t,count=len(q),first=q[0][0],last=q[-1][0]))
 if [x[0] for x in q]!=[x[0] for x in a]:issues.append([i,'number mismatch'])
for n,opts in data:
 if opts!=list('ABCD'):issues.append([n,'options',opts])
for n,opts in keys:
 if len(opts)!=1:issues.append([n,'keys',opts])
print(len(data),len(keys),collections.Counter(x['count'] for x in topics),issues); print('missing',set(range(1,502))-set(n for n,_ in data));print('duplicates', [n for n,c in collections.Counter(n for n,_ in data).items() if c>1]);print(collections.Counter(n for n,_ in keys).most_common(3))
(out/'topics.json').write_text(json.dumps(topics,ensure_ascii=False,indent=2));(out/'audit.json').write_text(json.dumps({'questions':len(data),'solutions':len(keys),'issues':issues,'missing_questions':sorted(set(range(1,502))-set(n for n,_ in data)),'missing_solutions':sorted(set(range(1,502))-set(n for n,_ in keys))},indent=2,ensure_ascii=False))
