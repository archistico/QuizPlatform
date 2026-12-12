"""Edition-specific offline adapters. Never publish or guess an answer."""
import argparse, collections, hashlib, html as H, json, pathlib, posixpath, re, zipfile
from lxml import etree as E, html

def norm(t): return ' '.join(t.split())
def open_epub(path):
    z=zipfile.ZipFile(path); parser=E.XMLParser(resolve_entities=False,no_network=True,load_dtd=False)
    op=E.fromstring(z.read('META-INF/container.xml'),parser).xpath('//*[local-name()="rootfile"]')[0].get('full-path')
    r=E.fromstring(z.read(op),parser); mp={i.get('id'):i.get('href') for i in r.xpath('//*[local-name()="manifest"]/*')}
    paths=[posixpath.normpath(posixpath.join(posixpath.dirname(op),mp[i.get('idref')])) for i in r.xpath('//*[local-name()="spine"]/*')]
    return z,paths

def paras(z,paths,indices):
    for i in indices:
        h=html.fromstring(z.read(paths[i]),parser=html.HTMLParser(encoding='utf-8',no_network=True));
        for p in h.xpath('//p'):
            if norm(p.text_content()): yield p

def question(n,p,opts,key,loc,explanation=None,flags=None):
    flags=list(flags or []); opts=[norm(o) for o in opts]; p=norm(p)
    if len(opts)<2 or len(opts)>50 or not p or any(not o for o in opts): raise ValueError(f'Invalid structure {loc}')
    if len(set(opts))!=len(opts): flags.append('duplicate_options')
    if key is None: flags.append('unresolved_solution')
    return {'number':n,'source_location':loc,'prompt':p,'options':[{'text':o} for o in opts], 'correct_position':None if flags else key,'source_solution_position':key,'explanation':explanation,'review_flags':flags}

def catalog(path,title,author,slug,areas):
    qs=[q for a in areas for t in a['topics'] for q in t['questions']]
    if [q['number'] for q in qs]!=list(range(1,len(qs)+1)): raise ValueError('Nonsequential internal ids')
    return {'format_version':1,'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'book':{'title':title,'author':author,'slug':slug,'status':'draft'},'areas':areas}

def defense(path):
    z,paths=open_epub(path); areas={}; n=0
    # Source batteries have four profiles; internal numbers are assigned after grouping, source labels remain explicit.
    for b in range(1,21):
        ps=list(paras(z,paths,[37+b])); k=next(i for i,p in enumerate(ps) if norm(p.text_content()).startswith(f'BATTERIA {b} ')); title=norm(ps[k].text_content()); profile=re.search(r'PROFILO (.+?) \(',title)[1].title()
        text=' '.join(norm(p.text_content()) for p in ps[k+1:] if not re.fullmatch(r'\d+',norm(p.text_content())))
        starts=list(re.finditer(r'(?<!\S)(\d{1,2})\s*[-–]\s+',text)); selected=[]; cursor=0
        for num in range(1,41):
            hits=[m for m in starts if int(m[1])==num and m.start()>=cursor]
            if not hits: raise ValueError(f'Defense battery {b}: missing {num}')
            m=hits[0];selected.append(m);cursor=m.end()
        key={}
        for p in paras(z,paths,[38+b]):
            if norm(p.text_content()).startswith('BATTERIA '):break
            m=re.fullmatch(r'(\d+)\s+([A-D])',norm(p.text_content()))
            if m:
                if int(m[1]) in key:raise ValueError('Duplicate key')
                key[int(m[1])]=ord(m[2])-64
        assert set(key)==set(range(1,41)),(b,len(key))
        qs=[]
        for j,m in enumerate(selected):
            segment=text[m.end():selected[j+1].start() if j<39 else len(text)]
            labels=list(re.finditer(r'(?<!\S)([A-D])\)\s*',segment))
            if [x[1] for x in labels]!=list('ABCD'):raise ValueError(f'Defense {b}/{j+1}: {[x[1] for x in labels]}')
            opts=[segment[x.end():labels[i+1].start() if i<3 else len(segment)] for i,x in enumerate(labels)]
            qs.append(question(0,segment[:labels[0].start()],opts,key[j+1],f'{paths[37+b]} / batteria {b} / {j+1}'))
        areas.setdefault(profile,[]).append({'title':f'Batteria {b}','questions':qs})
    a=[{'title':p,'topics':ts} for p,ts in areas.items()]
    for ar in a:
        for t in ar['topics']:
            for q in t['questions']: n+=1;q['number']=n
    return catalog(path,'Concorso RIPAM Ministero della Difesa 1100 Assistenti','Edizioni Concorsi','concorso-ripam-difesa-assistenti',a)

def styled_lines(p):
    out=[[]]
    styles={'class_s3RS':('strong',),'class_s3RU':('em',),'class_s3RY':('strong','em'),'class_s3RT':('u',),'class_s3RX':('strong',),'class_s3S2':('em',),'class_s3S5':('strong',),'class_s3S9':('strong',)}
    def add(text,active):
        if text:out[-1].extend((c,active) for c in text)
    def walk(el,active=()):
        tags={'b':'strong','strong':'strong','i':'em','em':'em','u':'u','sub':'sub','sup':'sup'}
        local=styles.get(el.get('class'),(tags[el.tag],) if el.tag in tags else ())
        active=tuple(dict.fromkeys(active+local));add(el.text,active)
        for child in el:
            if child.tag=='br':out.append([])
            else:walk(child,active)
            add(child.tail,active)
    walk(p);return out

def lines(p):return [norm(''.join(c for c,_ in line)) for line in styled_lines(p)]
def fragment(line,pattern):
    raw=''.join(c for c,_ in line);m=re.match(pattern,raw)
    if not m:return None
    chars=line[m.end():];chunks=[]
    for tags,group in __import__('itertools').groupby(chars,key=lambda x:x[1]):
        text=H.escape(''.join(c for c,_ in group));chunks.append(''.join('<'+t+'>' for t in tags)+text+''.join('</'+t+'>' for t in reversed(tags)))
    return ''.join(chunks).strip() if any(tags for _,tags in chars) else None

def docente(path):
    z,paths=open_epub(path); areas=[];n=0
    for ids,sol,title in [([115,116],117,'Pedagogia, psicologia e didattica'),([118],119,'Normativa scolastica'),([120],121,'Domande disciplinari')]:
        keys={}
        for p in paras(z,paths,[sol]):
            text=' '.join(lines(p));m=re.match(r'^(\d+)\s*[–-]\s*([A-D])\.\s*(.*)$',text)
            if m:
                assert int(m[1]) not in keys;keys[int(m[1])]=(ord(m[2])-64,norm(m[3]))
        assert set(keys)==set(range(1,101)),(title,len(keys))
        qs=[]
        for p in paras(z,paths,ids):
            ls=lines(p);m=re.match(r'^(\d+)\.\s*(.+)$',ls[0]);
            if not m:continue
            j=int(m[1]);assert j==len(qs)+1 and len(ls)==5,(title,j,ls)
            opts=[]
            for i,s in enumerate(ls[1:]):
                o=re.match(r'^([A-D])\.\s*(.*)$',s);assert o and o[1]=='ABCD'[i],(j,s);opts.append(o[2])
            n+=1;q=question(n,m[2],opts,keys[j][0],f'{title} / {j}',keys[j][1]);sl=styled_lines(p)
            q['prompt_html']=fragment(sl[0],r'^\s*\d+\.\s*')
            for i,o in enumerate(q['options']):o['html']=fragment(sl[i+1],r'^\s*[A-D]\.\s*')
            qs.append(q)
        assert len(qs)==100;areas.append({'title':title,'topics':[{'title':title,'questions':qs}]})
    return catalog(path,'Nuovo Concorso Scuola 2026 PNRR3','CoreTest Academy','concorso-scuola-2026-pnrr3',areas)

def funzionari(path):
    z,paths=open_epub(path); n=0; areas=[]
    for title,ids,sol,expected in [('Logica matematica',[4],[4],None),('Logica verbale',[5],[6],332),('Logica attitudinale',[7],[8],252),('Diritto amministrativo',range(9,17),range(17,21),1647),('Diritto costituzionale',range(21,25),range(25,27),900)]:
        qs=[]; q=None
        for p in paras(z,paths,ids):
            s=norm(p.text_content())
            if s.lower().startswith('soluzioni '): break
            m=re.match(r'^(\d+)\.\s*(.+)$',s);o=re.match(r'^([A-E])\)\s*(.*)$',s)
            if m:
                q={'num':int(m[1]),'prompt':m[2],'opts':[],'labels':[]};qs.append(q)
            elif o and q is not None:q['opts'].append(o[2]);q['labels'].append(o[1])
            elif q is not None:raise ValueError(f'Unexpected paragraph {title}/{q["num"]}: {s[:100]}')
        keys={}; math=title=='Logica matematica'
        for p in paras(z,paths,sol):
            s=norm(p.text_content());m=re.fullmatch(r'(\d+)\s+([A-E])',s) if math else re.match(r'^(\d+)\.\s*(.+)$',s)
            if m:
                j=int(m[1]);assert j not in keys,(title,j);keys[j]=m[2]
        if expected is not None:assert len(qs)==expected,(title,len(qs))
        assert [q['num'] for q in qs]==list(range(1,len(qs)+1)),(title,len(qs))
        assert set(keys)==set(range(1,len(qs)+1)),(title,len(keys),len(qs))
        out=[]
        for q in qs:
            j=q['num']; opts=q['opts']; labels=q['labels']; flags=[]
            if labels!=list('ABCDE'[:len(opts)]):flags.append('option_labels')
            if math:matches=[i+1 for i,x in enumerate(labels) if x==keys[j]]
            else:
                full=keys[j]; prefix=q['prompt']; matches=[]
                if full.startswith(prefix):
                    answer=norm(full[len(prefix):]);matches=[i+1 for i,o in enumerate(opts) if norm(o)==answer]
                else:flags.append('solution_prompt_difference')
            n+=1;out.append(question(n,q['prompt'],opts,matches[0] if len(matches)==1 else None,f'{title} / {j}',flags=flags))
        areas.append({'title':title,'topics':[{'title':title,'questions':out}]})
    return catalog(path,'Concorso 2329 Funzionari del Ministero della Giustizia – Quiz RIPAM (Volume 2)','Concorsi P.A.','concorso-2329-funzionari-giustizia-volume-2',areas)

ADAPTERS={'ConcorsoDifesaepub':defense,'Docente':docente,'Funzionari':funzionari}
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    for name,fn in ADAPTERS.items():
        d=fn(a.source/(name+'.epub'));qs=[q for ar in d['areas'] for t in ar['topics'] for q in t['questions']];out=a.output/(d['book']['slug']+'.json');out.write_text(json.dumps(d,ensure_ascii=False,separators=(',',':')),encoding='utf-8');print(name,len(qs),sum(q['correct_position'] is not None for q in qs),collections.Counter(f for q in qs for f in q['review_flags']))
if __name__=='__main__':main()
