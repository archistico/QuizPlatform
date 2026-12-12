"""Supplement frozen F1 inventory from exact EPUB editions. Read-only, no publication."""
import argparse, collections, contextlib, hashlib, html, json, pathlib, re, sqlite3, subprocess
import importlib
f=importlib.import_module('audit-typography-r09c4f');a=f.a;ROOT=f.ROOT

def slice_match(chars, pattern):
    m=re.fullmatch(pattern,f.plain(chars))
    return chars[m.start(1):m.end(1)] if m else None

def unique(items):
    hits=[v for v in items if v is not None]
    return hits[0] if len(hits)==1 else None

def special_marks(r, chars):
    n=r['number'];p=r['prompt'];opts=r['opts'];kind=r['kind']
    if kind=='true_false':
        q=unique(slice_match(v,rf'{n}\)\s*({re.escape(p)})') for v in chars)
        return [f.markup(q),None,None] if q is not None else None
    if kind=='intruder':
        m=re.fullmatch(r'Quale film non ha diretto (.+)\?',p)
        if not m:return None
        q=unique(slice_match(v,rf'{n}\)\s*({re.escape(m[1])})') for v in chars)
        pat=r'\s*•\s*'.join('('+re.escape(o)+')' for o in opts)
        matches=[(v,re.fullmatch(pat,f.plain(v))) for v in chars];matches=[(v,m) for v,m in matches if m]
        if q is None or len(matches)!=1:return None
        v,m=matches[0];return [f.markup([*[(c,()) for c in 'Quale film non ha diretto '],*q,('?',())]),*[f.markup(v[m.start(i):m.end(i)]) for i in range(1,len(opts)+1)]]
    if kind=='matching':
        prefixes=['Quali ruoli ha interpretato ','A quale film appartiene questa frase di lancio? ','Qual è il titolo italiano di questo film? ','Quale film racconta questa storia? ','In quale film appare questo luogo? ','A quale serie appartiene questo colpo di scena? ']
        prefix=next((x for x in prefixes if p.startswith(x)),None)
        if prefix is None:return None
        suffix='?' if prefix==prefixes[0] else '';body=p[len(prefix):len(p)-len(suffix) if suffix else None]
        q=unique(slice_match(v,rf'{n}\)\s*({re.escape(body)})') for v in chars)
        if q is None:return None
        # All shared alternatives are matched as an ordered group, with explicit original letters.
        merged=f.clean([x for v in chars for x in [*v,(' ',())]])
        pat=r'\s+'.join(re.escape(k)+r'\)\s*('+re.escape(o)+')' for k,o in zip(f.cin.LETTERS,opts))
        hits=list(re.finditer(r'(?<!\S)'+pat+r'(?=\s|$)',f.plain(merged)))
        if len(hits)!=1:return None
        m=hits[0];return [f.markup([*[(c,()) for c in prefix],*q,*[(c,()) for c in suffix]]),*[f.markup(merged[m.start(i):m.end(i)]) for i in range(1,len(opts)+1)]]
    return None

def paragraphs(z,page,rules):return [f.clean(f.styled(e,rules)) for e in a.doc(z,page).xpath('//p|//div[@class="block_13"]')]
def explanations(sources):
    out={}
    for name,slug,indices,pattern in [('MIC.epub','quiz-concorso-mic',[5,7,9,10,12,14,16,18,20,22],r'(\d+)\.\s*(?:(?:\d+)\s*[–-]\s*)?([A-D])\)?\s*(?:[–-]\s*|(?=\())(.*)'),('Docente.epub','concorso-scuola-2026-pnrr3',[117,119,121],r'(\d+)\s*[–-]\s*([A-D])\.\s*(.*)')]:
        z,ps=a.imp.open_epub(sources/name)
        with z:
            rules=f.css_rules(z)
            for ch,idx in enumerate(indices,1):
                for v in paragraphs(z,ps[idx],rules):
                    # MiC chapter 2 groups 100 solutions into two paragraphs.
                    # Split on numbered key markers only; each explanation still requires exact DB equality.
                    if name=='MIC.epub' and ch==2:
                        starts=[m.start() for m in re.finditer(r'(?<!\S)\d+\.\s*[A-D]\s*[–-]\s*',f.plain(v))]
                        segments=[f.clean(v[i:j]) for i,j in zip(starts,[*starts[1:],len(v)])]
                    else:segments=[v]
                    for v in segments:
                        m=re.fullmatch(pattern,f.plain(v))
                        if not m:continue
                        loc=f'capitolo {ch}/{m[1]}' if name=='MIC.epub' else f'{["Pedagogia, psicologia e didattica","Normativa scolastica","Domande disciplinari"][ch-1]} / {m[1]}'
                        k=(slug,loc);item=(ord(m[2])-64,m[3],f.markup(v[m.start(3):m.end(3)]))
                        if k in out:out[k]=None # ambiguous, never choose
                        else:out[k]=item
    return out

def meaningful(m):
    if m is None:return False
    # Ignore emphasis applied exclusively to whitespace (no visible styled glyph).
    from lxml import html as lh
    node=lh.fragment_fromstring(m,create_parent='div')
    return any(e.tag=='br' or bool(e.text_content().strip()) for e in node.iterdescendants())

def run(sources,db,out):
    base=json.loads((ROOT/'evidence/r09c4f1/summary.json').read_text());rows=json.loads((ROOT/'evidence/r09c4f1/plan.json').read_text());assert f.sha(db.read_bytes())==base['db_sha256'],'Use the exact F1 DB for source replay; live staging checks current revisions.'
    assert all(f.sha((sources/n).read_bytes())==h for n,h in base['sources'].items())
    stats=collections.Counter();details=[];candidates=[];checks=[];before=f.sha(db.read_bytes());ex=explanations(sources)
    z,ps=a.imp.open_epub(sources/'Cinema.epub')
    with z:
        rules=f.css_rules(z);special={r['loc']:r for r in f.cin.special(z,ps)};pages={p:paragraphs(z,p,rules) for p in {r['loc'].split(' / ')[0] for r in special.values()}}
        extra={loc:special_marks(r,pages[loc.split(' / ')[0]]) for loc,r in special.items()}
    with contextlib.closing(sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)) as disk,contextlib.closing(sqlite3.connect(':memory:')) as c:
        disk.backup(c);c.execute('pragma foreign_keys=on');present={r[0] for r in c.execute('select slug from book')};a.loader.import_batch(c,[d for d in a.loader.load_inputs() if d['book']['slug'] not in present],True)
        c.row_factory=sqlite3.Row
        dbrows=collections.defaultdict(list)
        for r in c.execute('select b.slug,b.status book_status,q.source_number,q.id qid,r.* from book b join macro_area a on a.book_id=b.id join topic t on t.macro_area_id=a.id join question q on q.topic_id=t.id join question_revision r on r.question_id=q.id where r.revision=(select max(x.revision) from question_revision x where x.question_id=q.id)'):
            dbrows[(r['slug'],r['source_number'])].append(dict(r))
        for row in rows:
            key=(row['book'],row['source']);hits=dbrows[(row['book'],row['number'])];r=hits[0] if len(hits)==1 else None
            if not r or row['flags'] or r['status']!='published':continue
            opts=[dict(o) for o in c.execute('select position,label,label_markup,is_correct from answer_option where revision_id=? order by position',(r['id'],))];texts=[r['prompt'],*[o['label'] for o in opts]];old=[r['prompt_markup'],*[o['label_markup'] for o in opts]];keys=[o['position'] for o in opts if o['is_correct']];assert keys==[row['source_key']]
            content=f.digest([texts,r['explanation'],keys]);prior=f.digest([old,r['explanation_markup']]);fields=[dict(x) for x in row['fields'] if x['kind']=='inline_emphasis'];
            if row['status']=='markup_alignment_unresolved':
                marks=extra.get(row['source'])
                if marks is None:stats['alignment_remaining']+=1;details.append({'book':key[0],'source':key[1],'status':'alignment_remaining'})
                else:
                    assert row['book']=='il-grande-libro-dei-quiz-sul-cinema';assert all(f.norm(t)==s for t,s in zip(texts,f.record_fields(special[row['source']])))
                    stats['alignment_resolved']+=1;details.append({'book':key[0],'source':key[1],'status':'aligned_special'})
                    fields=[{'position':i,'markup':m,'kind':'inline_emphasis'} for i,m in enumerate(marks) if m is not None and old[i] is None]
            elif 'content_sha256' in row:assert content==row['content_sha256'] and prior==row['markup_before_sha256']
            if key[0] in ('quiz-concorso-mic','concorso-scuola-2026-pnrr3'):
                item=ex.get(key);stats['explanations_examined']+=1
                if item and item[0]==keys[0] and f.norm(r['explanation'] or '')==item[1]:
                    stats['explanations_matched']+=1
                    if item[2] and r['explanation_markup'] is None:fields.append({'position':-1,'markup':item[2],'kind':'inline_emphasis'})
                else:stats['explanations_unmatched']+=1;details.append({'book':key[0],'source':key[1],'status':'explanation_unmatched'})
            fields=[x for x in fields if meaningful(x['markup'])]
            if not fields:continue
            # Canonicalize through PHP before staging; never change text or an existing fragment.
            cand={'book':key[0],'source':key[1],'number':row['number'],'source_key':keys[0],'content_sha256':content,'markup_before_sha256':prior,'revision':r['id'] if key[0] in present else None,'fields':fields,'review':[]}
            # Any modification to an alternative requires explicit editorial review for possible cues.
            if any(x['position']>0 for x in fields):cand['review'].append('alternative_emphasis')
            for x in fields:checks.append((texts[x['position']] if x['position']>=0 else r['explanation'],x['markup'],x,cand))
            candidates.append(cand)
    # Batch and isolate failures, not silently accept the rest of the same question.
    def validate(items):
        if not items:return
        p=subprocess.run(['php',str(ROOT/'tools/test-inline-r09c4.php'),'--batch'],input=json.dumps([[x[0],x[1]] for x in items],ensure_ascii=False),encoding='utf-8',capture_output=True)
        if p.returncode==0:
            for item,m in zip(items,json.loads(p.stdout)):
                if m is None:item[3]['review'].append('php_validation_hold')
                else:item[2]['markup']=m
        elif len(items)==1:items[0][3]['review'].append('php_validation_hold')
        else:mid=len(items)//2;validate(items[:mid]);validate(items[mid:])
    validate(checks)
    for r in candidates:r['review']=sorted(set(r['review']))
    stats['candidates']=len(candidates);stats['fields']=sum(len(r['fields']) for r in candidates);stats['review_alternatives']=sum('alternative_emphasis' in r['review'] for r in candidates);stats['php_hold']=sum('php_validation_hold' in r['review'] for r in candidates);stats['explanation_fields']=sum(x['position']==-1 for r in candidates for x in r['fields']);stats['ready_candidates']=sum(not r['review'] for r in candidates)
    assert f.sha(db.read_bytes())==before
    out.mkdir(parents=True,exist_ok=True)
    data={'format_version':1,'sources':base['sources'],'candidates':candidates};summary={'stats':dict(stats),'books':dict(collections.Counter(r['book'] for r in candidates)),'db_sha256':before}
    for n,d in [('candidates.json',data),('summary.json',summary),('details.json',details)]: (out/n).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sources',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);p.add_argument('--db',type=pathlib.Path,default=ROOT/'var/app.db');args=p.parse_args();run(args.sources,args.db,args.output)
