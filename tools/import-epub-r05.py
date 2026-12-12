"""Adapter for the supplied edition. Draft-only normalized JSON and review report."""
import argparse, collections, hashlib, html, json, pathlib, re, zipfile
import lxml.etree as E
SECTIONS=list(range(6,21))+list(range(22,33))+list(range(34,51))
AREAS=['Le regole della lingua italiana','La lingua parlata','La letteratura e la poesia']
STYLES={'CharOverride-8':'<em>','CharOverride-9':'<span class="small-caps">','CharOverride-11':'<strong><em>','CharOverride-12':'<em><span class="small-caps">'}
CLOSE={'CharOverride-8':'</em>','CharOverride-9':'</span>','CharOverride-11':'</em></strong>','CharOverride-12':'</span></em>'}
def norm(t): return ' '.join(t.split())
def render(p, pattern=None):
    # Strip numbering from text nodes before generating restricted HTML.
    raw=''.join(p.itertext()); m=re.match(pattern,raw) if pattern else None
    remaining=len(m.group()) if m else 0
    def txt(s):
        nonlocal remaining
        s=s or ''; n=min(remaining,len(s)); remaining-=n
        return html.escape(s[n:])
    def walk(el):
        tag=E.QName(el).localname; c=el.get('class'); body=txt(el.text)
        for child in el: body+=walk(child)+txt(child.tail)
        if tag=='br': return '<br>'
        if tag=='span' and c in STYLES:return STYLES[c]+body+CLOSE[c]
        if tag in ('p','span','a'):return body
        raise ValueError(f'Unsupported inline element: {tag}')
    return walk(p).strip()
def parse(z,i):
    path=f'OEBPS/Text/Section{i:04}.xhtml'; info=z.getinfo(path)
    if info.file_size>2_000_000:raise ValueError('Section too large')
    root=E.fromstring(z.read(path), E.XMLParser(resolve_entities=False,no_network=True,load_dtd=False))
    title=None; qs={}
    for p in root.xpath('//*[local-name()="p"]'):
        classes=(p.get('class') or '').split(); raw=''.join(p.itertext()).strip()
        if 'titolo' in classes:title=norm(' '.join(p.itertext()))
        if 'domanda' in classes:
            pat=r'^\s*(\d+)\s*\.\s*'; m=re.match(pat,raw)
            if not m or int(m[1]) in qs:raise ValueError(f'Invalid question at {path}')
            q={'number':int(m[1]),'prompt':norm(raw[m.end():]),'prompt_html':render(p,pat),'options':[]};qs[q['number']]=q
        if 'elenco-domande' in classes:
            pat=r'^\s*([A-D])\s*\.\s*';m=re.match(pat,raw)
            if not m or not qs:raise ValueError(f'Invalid option at {path}')
            q['options'].append({'source_label':m[1],'text':norm(raw[m.end():]),'html':render(p,pat)})
    if not title or not qs:raise ValueError(f'Empty section {path}')
    return title,qs

def extract(path):
    areas=[{'title':a,'topics':[]} for a in AREAS]; issues=[]; numbers=[]
    with zipfile.ZipFile(path) as z:
        for i in SECTIONS:
            a=0 if i<=20 else 1 if i<=32 else 2; j=i+[46,45,44][a]; title,qs=parse(z,i); _,answers=parse(z,j)
            if list(qs)!=list(answers):raise ValueError(f'Question/solution numbering mismatch: {i}')
            topic={'title':title,'source_section':i,'solution_section':j,'questions':[]};areas[a]['topics'].append(topic)
            for n,q in qs.items():
                numbers.append(n); flags=[]; opts=q['options']; sol=answers[n]['options']; q['source_solution']=sol; q['solution_prompt']=answers[n]['prompt'];q['status']='draft'
                if [x['source_label'] for x in opts]!=list('ABCD'): flags.append('option_labels')
                if len(sol)!=1:flags.append('solution_count')
                matches=[idx+1 for idx,o in enumerate(opts) if len(sol)==1 and o['source_label']==sol[0]['source_label']]
                exact=[idx+1 for idx,o in enumerate(opts) if len(sol)==1 and o['text']==sol[0]['text']]
                if len(matches)!=1:flags.append('ambiguous_solution_label')
                if matches!=exact:flags.append('solution_text_mismatch')
                if q['prompt']!=q['solution_prompt']:flags.append('prompt_difference')
                q['correct_position']=matches[0] if len(matches)==1 and matches==exact else None
                q['review_flags']=flags
                if flags:issues.append({'number':n,'flags':flags})
                topic['questions'].append(q)
    if numbers!=list(range(1,502)):raise ValueError('Unexpected edition numbering')
    return {'format_version':1,'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'book':{'title':'501 quiz sulla lingua italiana','author':'Saro Trovato','slug':'501-quiz-lingua-italiana','status':'draft'},'areas':areas}, {'questions':len(numbers),'topics':len(SECTIONS),'issues':issues,'flag_counts':dict(collections.Counter(f for x in issues for f in x['flags']))}
def main():
    p=argparse.ArgumentParser();p.add_argument('epub',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args(); data,report=extract(a.epub);a.output.mkdir(parents=True,exist_ok=True)
    for name,obj in [('catalog.json',data),('review.json',report)]: (a.output/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='issues'},ensure_ascii=False))
if __name__=='__main__':main()
