"""Clean checkout and historical archive isolation; no user DB mutation."""
import hashlib,json,tempfile,zipfile
from pathlib import Path
from qa_archive import restore_inputs
root=Path(__file__).resolve().parents[1]
n=0
def check(ok,label):
    global n
    assert ok,label
    n+=1;print('PASS',label)
check(not (root/'data').exists() and not (root/'evidence').exists(),'clean project has no legacy directories')
flags=json.loads((root/'config/editorial-review-r05.json').read_text(encoding='utf-8'))
check(len(flags['issues'])==37 and all(set(x)=={'number','flags'} for x in flags['issues']),'37 original flag-only records')
check('config/editorial-review-r05.json' in (root/'src/Editorial/EditorialCatalog.php').read_text(),'editorial runtime uses configuration resource')
check(not any('evidence/' in p.read_text(encoding='utf-8') or 'data/staging/' in p.read_text(encoding='utf-8') for p in (root/'src').rglob('*.php')),'no historical directory dependency in PHP runtime')
with tempfile.TemporaryDirectory() as td:
    tmp=Path(td);data=b'fixture';sha=hashlib.sha256(data).hexdigest()
    def make(file,entries,manifest):
        with zipfile.ZipFile(file,'w') as z:
            for k,v in entries.items():z.writestr(k,v)
            z.writestr('SHA256SUMS',manifest)
    def rejected(name,entries,manifest):
        archive=tmp/(name+'.zip');dest=tmp/name;dest.mkdir();make(archive,entries,manifest)
        try:restore_inputs(archive,dest)
        except ValueError:check(True,name)
        else:raise AssertionError(name)
    arc=tmp/'valid.zip';dest=tmp/'valid';dest.mkdir();make(arc,{'data/sample.json':data,'evidence/sample.txt':data},f'{sha}  data/sample.json\n{sha}  evidence/sample.txt\n')
    check(restore_inputs(arc,dest)==2 and (dest/'data/sample.json').read_bytes()==data and (dest/'evidence/sample.txt').read_bytes()==data,'valid archive restores only in isolated destination')
    try:restore_inputs(arc,dest)
    except ValueError:check(True,'refuses overlay onto existing inputs')
    else:raise AssertionError('unsafe overwrite')
    rejected('traversal',{'data/../../outside':data},f'{sha}  data/../../outside\n')
    rejected('wrong-root',{'var/app.db':data},f'{sha}  var/app.db\n')
    rejected('hash-mismatch',{'evidence/a':b'wrong'},f'{sha}  evidence/a\n')
    rejected('unlisted-file',{'evidence/a':data,'data/b':data},f'{sha}  evidence/a\n')
    rejected('case-collision',{'data/A':data,'data/a':data},f'{sha}  data/A\n{sha}  data/a\n')
check(not (root/'data').exists() and not (root/'evidence').exists(),'project remains clean after restore tests')
print(f'{n}/{n} checks passed')
