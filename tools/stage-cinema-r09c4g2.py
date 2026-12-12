"""Exact-edition private staging for Cinema illustrated exercises; no new answer choices."""
import argparse, csv, hashlib, io, json, pathlib, posixpath, warnings, zipfile
from PIL import Image
from lxml import html
ROOT=pathlib.Path(__file__).resolve().parents[1]
# Page pairs and literal answer spans were inspected against the original XHTML.
MAP=[(12,'Pagina015.html','ILLUSTRAFILM','Forrest Gump di Robert Zemeckis','Forrest Gump',1),
 (27,'Section0002.html','ILLUSTRAFILMINCEPTION',None,'INCEPTION',2),
 (39,'Section0004.html','ILLUSTRAFILM','Thelma & Louise di Ridley Scott','Thelma & Louise',3),
 (51,'Pagina053.html','ILLUSTRAFILM','Scarface di Brian De Palma','Scarface',4),
 (65,'Pagina068.html','ILLUSTRAFILM','US di Jordan Peele','US',5),
 (80,'Pagina083.html','ILLUSTRAFILM - Parasite','di Bong Joon-ho','Parasite',6),
 (94,'Pagina097.html','ILLUSTRAFILM KING KONG','di Merian C. Cooper ed Ernest B. Schoedsack','KING KONG',7),
 (109,'Section0007.html','Illustrafilm BOHEMIAN','RAPSODY di Bryan Singer','BOHEMIAN RAPSODY',8),
 (122,None,None,None,None,9),
 (136,'Pagina139.html','ILLUSTRAserie DEXTER','di James Manos Jr','DEXTER',10)]
AREAS=['I film cult','I grandi registi','Le grandi attrici','I grandi attori','Quel genere di film','Cinema dal mondo','Remote correnti e nuove mode','Cinema babilonia','Film per ragazze e ragazzi eccezionali','Le serie tv']
SOURCE_HASH='138ad01e15dc4c5382e5c28a05a05a197c9e90e547c261ad92b6bd7cbaa6d74b'
def sha(b):return hashlib.sha256(b).hexdigest()
def norm(t):return ' '.join(t.split())
def dump(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def stage(epub,out):
 if sha(epub.read_bytes())!=SOURCE_HASH:raise ValueError('Unexpected edition')
 if out.exists() and any(out.iterdir()):raise ValueError('Use a new empty staging directory')
 out.mkdir(parents=True,exist_ok=True);(out/'media').mkdir()
 audit=list(csv.DictReader((ROOT/'evidence/r09c4e1/cinema-media.csv').open(encoding='utf-8-sig')))
 with zipfile.ZipFile(epub) as z:
  def path(name):
   hits=[p for p in z.namelist() if posixpath.basename(p)==name]
   if len(hits)!=1:raise ValueError('Ambiguous source path '+name)
   return hits[0]
  def doc(name):return html.fromstring(z.read(path(name)),parser=html.HTMLParser(encoding='utf-8',no_network=True))
  assets={}
  def images(page):
   refs=[]
   for i,e in enumerate(doc(page).xpath('//img'),1):
    p=posixpath.normpath(posixpath.join(posixpath.dirname(path(page)),e.get('src')))
    raw=z.read(p);hits=[r for r in audit if r['page']==page and int(r['ordinal'])==i]
    if len(hits)!=1 or hits[0]['sha256']!=sha(raw):raise ValueError('Image not matched to audit')
    with warnings.catch_warnings():
     warnings.simplefilter('error',Image.DecompressionBombWarning)
     with Image.open(io.BytesIO(raw)) as im:
      if im.format not in ('PNG','JPEG','GIF') or getattr(im,'n_frames',1)!=1:raise ValueError('Unsupported original raster')
      if max(im.size)>4096 or im.width*im.height>12000000:raise ValueError('Image bounds')
      fmt=im.format;im.load();rgba=im.convert('RGBA');pixels=rgba.tobytes();clean=Image.frombytes('RGBA',im.size,pixels)
      b=io.BytesIO();clean.save(b,format='PNG',compress_level=9);png=b.getvalue()
      if len(png)>5242880:raise ValueError('PNG too large')
      with Image.open(io.BytesIO(png)) as chk:
       assert chk.convert('RGBA').tobytes()==pixels and chk.size==im.size
      digest=sha(png);(out/'media'/f'{digest}.png').write_bytes(png)
      meta=dict(file=f'media/{digest}.png',sha256=digest,bytes=len(png),width=im.width,height=im.height,mime='image/png',pixel_sha256=sha(pixels));assets[digest]=meta
    refs.append(dict(position=i,source_path=p,source_sha256=sha(raw),source_format=fmt,media_sha256=digest))
   return refs
  exercises=[]
  for n,sp,heading,following,title,area in MAP:
   qp=f'Pagina{n:03}.html';h=doc(qp);prompt=[norm(e.text_content()) for e in h.xpath('//p') if norm(e.text_content())];assert len(prompt)==1 and prompt[0].startswith('Indovina ')
   source=None
   if sp:
    found=[e for e in doc(sp).xpath('//h1|//h2|//h3') if norm(e.text_content())==heading];assert len(found)==1,(sp,heading)
    if following is not None:assert norm(found[0].getnext().text_content())==following
    source=dict(page=sp,heading=heading,following=following,title=title)
   refs=images(qp);assert len(refs)==(5 if n in (12,80) else 1)
   exercises.append(dict(id=f'cinema-illustrato-{n:03}',kind='recognition',page=qp,area_position=area,area_title=AREAS[area-1],topic_title='Illustraserie' if area==10 else 'Illustrafilm',prompt=prompt[0],source_options=[],source_solution=source,images=refs,status='missing_source_solution' if not source else 'source_title_review' if n==109 else 'requires_editorial_closed_adaptation'))
  qp='Pagina123.html';sp='Pagina124.html';cross=dict(kind='crossword',page=qp,solution_page=sp,paragraphs=[norm(e.text_content()) for e in doc(qp).xpath('//p') if norm(e.text_content())],images=images(qp),solution_images=images(sp),status='unsupported_interaction')
  manifest=dict(format_version=1,source_sha256=SOURCE_HASH,book_slug='il-grande-libro-dei-quiz-sul-cinema',status='private_staging_not_playable',exercises=exercises,crossword=cross,media=assets)
  dump(out/'source.json',manifest)
  review=dict(format_version=1,source_sha256=SOURCE_HASH,manifest_sha256=sha((out/'source.json').read_bytes()),items=[dict(id=q['id'],approved=False,options=[],image_alt=[]) for q in exercises if q['status']=='requires_editorial_closed_adaptation'])
  dump(out/'review-template.json',review)
  return manifest
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('epub',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args();d=stage(a.epub,a.output);print('Recognition exercises:',len(d['exercises']),'source solutions:',sum(x['source_solution'] is not None for x in d['exercises']),'unique sanitized assets:',len(d['media']));print('Private staging only; no database writes')
