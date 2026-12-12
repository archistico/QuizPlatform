"""Offline source acquisition. No database or public assets are modified."""
import argparse, hashlib, json, pathlib, posixpath, re, runpy, collections
from lxml import html, etree
ROOT=pathlib.Path(__file__).resolve().parents[1]
BASE=runpy.run_path(str(ROOT/'tools/import-books-r09c4d.py'))

def sha(b):return hashlib.sha256(b).hexdigest()
def norm(t):return ' '.join(t.split())
def write(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
def questions(d):return [q for a in d['areas'] for t in a['topics'] for q in t['questions']]
def page(z,p):return html.fromstring(z.read(p),parser=html.HTMLParser(encoding='utf-8',no_network=True))
def vacanza(path,out):
    z,paths=BASE['open_epub'](path); media={}; quizzes=[]; answers=[]
    def element(e,p,i):
        text=norm(e.text_content()); refs=[]
        for im in e.xpath('.//img'):
            src=im.get('src');target=posixpath.normpath(posixpath.join(posixpath.dirname(p),src));b=z.read(target)
            if not target.startswith('OEBPS/Images/') or not target.lower().endswith('.jpg') or not b.startswith(b'\xff\xd8'):raise ValueError('Unexpected media '+target)
            digest=sha(b);filename=digest+'.jpg';(out/'media').mkdir(parents=True,exist_ok=True);(out/'media'/filename).write_bytes(b)
            media[target]={'file':'media/'+filename,'sha256':digest,'bytes':len(b)};refs.append(target)
        if not text and not refs:return None
        match=re.fullmatch(r'Vedi risposta (\d+)\.',text)
        return {'element':i,'tag':e.tag,'text':text,'images':refs,**({'answer_ref':int(match[1])} if match else {})}
    for p in paths:
        m=re.search(r'/blocco(\d+)\.xhtml$',p);a=re.search(r'/risposte(\d+)\.xhtml$',p)
        if not (m or a):continue
        current=None
        for i,e in enumerate(page(z,p).xpath('//body/*'),1):
            title=re.fullmatch(r'Quiz (\d+)' if m else r'Risposta (\d+)',norm(e.text_content())) if e.tag==('h2' if m else 'h3') else None
            if title:
                current={'number':int(title[1]),'source':p,'heading_element':i,'elements':[]};(quizzes if m else answers).append(current)
                if m:current['block']=int(m[1])
            elif current is not None:
                item=element(e,p,i)
                if item:current['elements'].append(item)
    refs=[e['answer_ref'] for q in quizzes for e in q['elements'] if 'answer_ref' in e]
    assert [q['number'] for q in quizzes]==list(range(1,167));assert [q['number'] for q in answers]==list(range(1,224));assert len(refs)==len(set(refs))==222 and set(refs)==set(range(1,224))-{5}
    assert all(q['elements'] for q in quizzes+answers)
    data={'status':'staged_not_playable','source_sha256':sha(path.read_bytes()),'book':{'title':'Quiz da risolvere mentre sei in vacanza','slug':'quiz-da-risolvere-mentre-sei-in-vacanza'},'quizzes':quizzes,'answers':answers,'media':media,'unreferenced_answers':[5]}
    write(out/'source.json',data)
    return {'groups':len(quizzes),'blocks':len({q['block'] for q in quizzes}),'answer_refs':len(refs),'answers':len(answers),'unreferenced_answers':[5],'groups_with_images':sum(any(e['images'] for e in q['elements']) for q in quizzes),'question_image_refs':sum(len(e['images']) for q in quizzes for e in q['elements']),'answer_image_refs':sum(len(e['images']) for q in answers for e in q['elements']),'unique_source_media':len(media),'unique_files':len({m['file'] for m in media.values()})}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sources',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);args=p.parse_args();s=args.sources;o=args.output;o.mkdir(parents=True,exist_ok=True)
    rip=s/'ConcorsiRipam.epub';school=s/'ConcorsoScuola.epub';vac=s/'Vacanza.epub'
    d=BASE['defense'](rip);old=json.loads((ROOT/'data/imports/concorso-ripam-difesa-assistenti.json').read_text(encoding='utf-8'));a,b=questions(d),questions(old);assert len(a)==len(b)==800
    comparisons=[{'number':x['number'],'new_source':x['source_location'],'existing_source':y['source_location'],'equal':all(x[k]==y[k] for k in ('number','prompt','options','source_solution_position','review_flags'))} for x,y in zip(a,b)]
    assert all(x['equal'] for x in comparisons);write(o/'ripam-comparison.json',comparisons)
    z,paths=BASE['open_epub'](school);hits=[];candidate=[]
    for path in paths:
        h=page(z,path);t=norm(h.text_content())
        if '100 Quiz Commentati' in t:hits.append({'source':path,'download_section':'CONTENUTI AGGIUNTIVI DA SCARICARE' in t,'qr_image_refs':[x.get('src') for x in h.xpath('//img')]})
        for e in h.xpath('//p'):
            t=norm(e.text_content())
            if re.match(r'^(?:[A-D][.)]\s|\d+\s*[.)]\s+.*\?)',t):candidate.append({'source':path,'text':t})
    summary={'sources':{p.name:sha(p.read_bytes()) for p in (vac,rip,school)},'ripam':{'compared':800,'identical':sum(x['equal'] for x in comparisons),'duplicate_options':sum(bool(x['review_flags']) for x in a),'existing_slug':old['book']['slug'],'decision':'no duplicate import'},'school':{'spine_documents':len(paths),'references_to_100_quizzes':hits,'paragraph_pattern_candidates':candidate,'decision':'external supplements not acquired; no verified quiz battery'},'vacanza':vacanza(vac,o/'vacanza'),'db_mutations':0,'new_playable_questions':0}
    write(o/'summary.json',summary);print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
