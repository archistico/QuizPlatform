"""Offline staging of explicitly reviewed closed adaptations. Never publishes or invents choices."""
import argparse,contextlib,datetime,hashlib,importlib.util,json,pathlib,re,sqlite3,subprocess,unicodedata
ROOT=pathlib.Path(__file__).resolve().parents[1]
STAGE=ROOT/'data/staging/cinema'
PINNED_MANIFEST='28c07df840478fbd4741d30dfa3eda0750e72bb605d88a511df4a3e557e475b9'
spec=importlib.util.spec_from_file_location('loader',ROOT/'tools/load-books-r09c4d.py');loader=importlib.util.module_from_spec(spec);spec.loader.exec_module(loader)

def sha(b):return hashlib.sha256(b).hexdigest()
def canon(s):return ' '.join(unicodedata.normalize('NFC',s).split()).casefold()
def require(ok,message):
 if not ok:raise ValueError(message)
def load_plan(review_path=None):
 raw=(STAGE/'source.json').read_bytes();require(sha(raw)==PINNED_MANIFEST,'Staging manifest changed')
 m=json.loads(raw);assets={};validation=[]
 for digest,a in m['media'].items():
  require(re.fullmatch('[a-f0-9]{64}',digest) and a['file']==f'media/{digest}.png' and a['sha256']==digest,'Asset identity invalid')
  path=STAGE/a['file'];b=path.read_bytes();require(sha(b)==digest and len(b)==a['bytes'],'Asset bytes changed')
  assets[digest]=b;validation.append(dict(path=str(path),meta={k:a[k] for k in ('mime','width','height','sha256')}))
 plan=[]
 if review_path is not None:
  r=json.loads(review_path.read_text(encoding='utf-8'));require(r['format_version']==1 and r['source_sha256']==m['source_sha256'] and r['manifest_sha256']==PINNED_MANIFEST,'Review source mismatch')
  eligible={q['id']:q for q in m['exercises'] if q['status']=='requires_editorial_closed_adaptation'};seen=set()
  for item in r['items']:
   i=item['id'];require(i in eligible and i not in seen and type(item['approved']) is bool,'Unknown, held or duplicate review item');seen.add(i)
   if not item['approved']:continue
   q=eligible[i];opts=item['options'];alts=item['image_alt'];require(isinstance(opts,list) and 2<=len(opts)<=50 and all(isinstance(s,str) and s.strip() and s==s.strip() and len(s.encode('utf-8'))<=16000 for s in opts),'Invalid options '+i)
   require(len({canon(s) for s in opts})==len(opts),'Duplicate options '+i)
   matches=[j+1 for j,s in enumerate(opts) if canon(s)==canon(q['source_solution']['title'])];require(len(matches)==1,'Exactly one source title required '+i)
   require(isinstance(alts,list) and len(alts)==len(q['images']) and all(isinstance(s,str) and s.strip() and len(s.encode('utf-8'))<=500 for s in alts),'One reviewed alt per image required '+i)
   # Alternative texts and alt descriptions are editorial additions, not part of the EPUB.
   plan.append(dict(source=q,prompt=q['prompt'],explanation='',options=opts,correct=matches[0],image_alt=alts))
 # Validate exact runtime classes even for preview. No dependency on a running Symfony kernel.
 subprocess.run(['php',str(ROOT/'tools/validate-cinema-r09c4g2.php')],input=json.dumps(dict(assets=validation,questions=[{k:p[k] for k in ('prompt','explanation','options','correct')} for p in plan]),ensure_ascii=False).encode(),check=True)
 return m,assets,plan

def targets(c,m,plan):
 b=c.execute('SELECT id,status FROM book WHERE slug=?',(m['book_slug'],)).fetchone();require(b is not None and b[1]=='published','Published source book required')
 result=[]
 for p in plan:
  q=p['source'];a=c.execute('SELECT id,title FROM macro_area WHERE book_id=? AND position=?',(b[0],q['area_position'])).fetchone();require(a is not None and a[1]==q['area_title'],'Macroarea changed '+q['id'])
  topics=c.execute('SELECT title,position FROM topic WHERE macro_area_id=?',(a[0],)).fetchall();require(not any(canon(t)==canon(q['topic_title']) for t,_ in topics),'Existing illustrated topic: stop without duplicates')
  result.append((b[0],a[0],max([pos for _,pos in topics],default=0)+1))
 return result

def stage_drafts(c,m,assets,plan):
 """Caller owns transaction; no existing record changed. Drafts only, no ranking rebuild."""
 t=targets(c,m,plan);now=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z');new=[]
 for p,(book,area,pos) in zip(plan,t):
  q=p['source'];tid=loader.insert(c,'topic',dict(macro_area_id=area,title=q['topic_title'],position=pos));qid=loader.insert(c,'question',dict(topic_id=tid,source_number=1));rid=loader.insert(c,'question_revision',dict(question_id=qid,revision=1,prompt=p['prompt'],explanation=None,status='draft'))
  for j,label in enumerate(p['options'],1):loader.insert(c,'answer_option',dict(revision_id=rid,position=j,label=label,is_correct=int(j==p['correct'])))
  for ref,alt in zip(q['images'],p['image_alt']):
   digest=ref['media_sha256'];a=m['media'][digest];loader.insert(c,'revision_media',dict(revision_id=rid,option_id=None,slot='prompt',position=ref['position'],alt=alt,content=assets[digest],**{k:a[k] for k in ('mime','width','height','sha256')}))
  loader.insert(c,'editorial_audit',dict(actor_id=None,book_id=book,question_id=qid,revision_id=rid,action='save',recorded_at=now));new.append(qid)
 require(not c.execute('PRAGMA foreign_key_check').fetchall(),'Foreign key error');return new

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--review',type=pathlib.Path);p.add_argument('--db',type=pathlib.Path,default=ROOT/'var/app.db');p.add_argument('--apply',action='store_true');a=p.parse_args()
 if a.apply and a.review is None:p.error('--apply requires an explicitly completed review JSON')
 m,assets,plan=load_plan(a.review);db=a.db.resolve();require(db.is_file(),'Database required')
 with contextlib.closing(sqlite3.connect(db.as_uri()+'?mode='+('rw' if a.apply else 'ro'),uri=True,timeout=5)) as c:
  c.execute('PRAGMA foreign_keys=ON');require(c.execute('PRAGMA integrity_check').fetchall()==[('ok',)] and not c.execute('PRAGMA foreign_key_check').fetchall(),'Invalid DB');require(c.execute("SELECT 1 FROM doctrine_migration_versions WHERE version=?",('DoctrineMigrations\\Version20261212000906',)).fetchone(),'Media migration required');targets(c,m,plan)
  print('Source recognition:',len(m['exercises']),'review-approved:',len(plan),'assets:',len(assets))
  if not a.apply:print('Preview only: no writes');return
  require(bool(plan),'No approved adaptation; nothing to import')
  backup=db.with_name(db.name+'.before-r09c4g2-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.bak')
  with contextlib.closing(sqlite3.connect(backup)) as b:c.backup(b)
  try:c.execute('BEGIN IMMEDIATE');new=stage_drafts(c,m,assets,plan);c.commit()
  except BaseException:c.rollback();raise
  print('Backup:',backup,'drafts:',len(new),'published: 0')
if __name__=='__main__':main()
