"""Synthetic ranking stress tests, actual PHP policy and actual SQL. No DB writes to disk."""
import argparse, collections, contextlib, hashlib, json, math, pathlib, random, sqlite3, statistics, subprocess
ROOT=pathlib.Path(__file__).resolve().parents[1]
SEED=20261212; REPS=10000; VERSIONS=('local-cold-v1','local-cold-v2'); NOW='2026-12-12T12:00:00Z'
checks=[]
def check(label,ok):
    if not ok: raise AssertionError(label)
    checks.append(label)
def php(cases):
    p=subprocess.run(['php',str(ROOT/'tools/ranking-probe-r09c5d1.php')],input=json.dumps(cases),text=True,capture_output=True,check=True)
    return json.loads(p.stdout)
def score(n,c): return 100*c/n*(1-2/(n+10)) if n else 0
def row(a,t,m,n,c): return dict(area_id=a,topic_id=t,available=m,attempted=n,correct=c)
def summarize(xs):
    s=sorted(xs);return {'mean':round(statistics.mean(s),6),'sd':round(statistics.pstdev(s),6),'p05':round(s[int(.05*len(s))],6),'p95':round(s[int(.95*len(s))],6)}
def comparison(a,b):
    return {'mean_difference':round(statistics.mean(x-y for x,y in zip(a,b)),6),'win_pct':round(100*sum(x>y+1e-8 for x,y in zip(a,b))/len(a),3),'tie_pct':round(100*sum(abs(x-y)<=1e-8 for x,y in zip(a,b))/len(a),3)}
def simulate():
    rng=random.Random(SEED); data=collections.defaultdict(list)
    for _ in range(REPS):
        # Two independent areas; each has easy and hard topics. Common random draws
        # across strategies isolate the sampling/stopping effect (not real users).
        vals=collections.defaultdict(list); curves=[]
        for area in range(2):
            easy=[rng.random() for _ in range(100)];hard=[rng.random() for _ in range(100)]
            for name,ne,nh,pe,ph in [('balanced20',10,10,.9,.5),('selective20',19,1,.9,.5),('min5_selective20',15,5,.9,.5),('balanced100',50,50,.9,.5),('strong_balanced20',10,10,.95,.7),('weaker_selective20',19,1,.8,.4),('equal20',10,10,.7,.7),('equal100',50,50,.7,.7)]:
                c=sum(x<pe for x in easy[:ne])+sum(x<ph for x in hard[:nh]);vals[name].append(score(ne+nh,c))
            # After mandatory 20, choose best of five checkpoints (20..100).
            curve=[score(n,sum(x<.7 for x in easy[:n//2])+sum(x<.7 for x in hard[:n//2])) for n in (20,40,60,80,100)]
            curves.append(curve);vals['fixed100'].append(curve[-1]);vals['best_checkpoint_area_oracle'].append(max(curve))
            vals['omission_one'].append(score(20, sum(x<.7 for x in easy[:10])+sum(x<.7 for x in hard[:9])))
        for name,v in vals.items():data[name].append(sum(v)/2)
        bookcurve=[sum(x)/2 for x in zip(*curves)]
        ix=next((i for i,x in enumerate(bookcurve) if x>=75),4)
        data['stop_at_75'].append(bookcurve[ix]); data['stop_attempted_per_area'].append((ix+1)*20)
    # The per-area oracle is deliberately an upper bound, not a practical stopping rule.
    pairs={'selection_vs_balanced':('selective20','balanced20'),'min5_vs_balanced':('min5_selective20','balanced20'),'feasible_stop_vs_fixed100':('stop_at_75','fixed100'),'weaker_selective_vs_stronger_balanced':('weaker_selective20','strong_balanced20'),'volume_equal_probability':('equal100','equal20'),'oracle_vs_fixed100':('best_checkpoint_area_oracle','fixed100'),'omission_vs_answer':('omission_one','equal20')}
    check('selection advantage with equal latent probabilities',statistics.mean(data['selective20'])>statistics.mean(data['balanced20'])+15)
    check('omission cannot improve fixed attempted score',all(x<=y+1e-8 for x,y in zip(data['omission_one'],data['equal20'])))
    check('oracle bound',all(x>=y-1e-8 for x,y in zip(data['best_checkpoint_area_oracle'],data['fixed100'])))
    return {'seed':SEED,'replications':REPS,'areas':2,'statistics':{k:summarize(v) for k,v in sorted(data.items())},'comparisons':{k:comparison(data[a],data[b]) for k,(a,b) in pairs.items()}}
def catalog():
    path=ROOT/'var/app.db';before=hashlib.sha256(path.read_bytes()).hexdigest()
    with contextlib.closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)) as db:
        books=db.execute("SELECT id,slug FROM book WHERE status='published' ORDER BY id").fetchall();sql=(ROOT/'database/ranking/evidence.sql').read_text();out=[]
        for b,slug in books:
            rows=db.execute(sql,{'book':b,'user':-1}).fetchall();areas=collections.defaultdict(list)
            for a,t,m,_,_ in rows:
                if m:areas[a].append(m)
                else:areas[a]
            out.append({'book':slug,'areas':len(areas),'eligible':sum(sum(v) for v in areas.values()),'topics':sum(len(v) for v in areas.values()),'areas_allow_19_plus_1':sum(len(v)>=2 and max(v)>=19 for v in areas.values()),'areas_allow_19_plus_1_with_other_topics':sum(len(v)>=3 and max(v)>=19 for v in areas.values()),'largest_topic':max((m for v in areas.values() for m in v),default=0)})
        policy=db.execute('SELECT code FROM ranking_policy WHERE id=1').fetchone()[0]
        users=db.execute('SELECT COUNT(*) FROM app_user').fetchone()[0]
        responses=db.execute('SELECT COUNT(*) FROM quiz_response').fetchone()[0]
        check('development database integrity',db.execute('PRAGMA integrity_check').fetchone()[0]=='ok' and not db.execute('PRAGMA foreign_key_check').fetchall())
    check('database bytes unchanged',before==hashlib.sha256(path.read_bytes()).hexdigest())
    return {'policy':policy,'users':users,'responses':responses,'books':out}
def sql_probe():
    db=sqlite3.connect(':memory:');db.row_factory=sqlite3.Row;db.execute('PRAGMA foreign_keys=ON');db.executescript((ROOT/'database/schema-r04.sql').read_text())
    def ins(table,**kw):return db.execute(f'INSERT INTO {table}({",".join(kw)}) VALUES({",".join("?" for _ in kw)})',tuple(kw.values())).lastrowid
    def qsql(name,**args):return [dict(x) for x in db.execute((ROOT/'database/ranking'/name).read_text(),args)]
    b=ins('book',title='Synthetic',slug='synthetic',author='Synthetic',status='published');a=ins('macro_area',book_id=b,title='Area',position=1)
    t=ins('topic',macro_area_id=a,title='Topic',position=1);t2=ins('topic',macro_area_id=a,title='Second',position=2)
    qs=[]
    def rev(q,n,correct):
        r=ins('question_revision',question_id=q,revision=n,prompt='Synthetic',status='published');o=[ins('answer_option',revision_id=r,position=i,label=str(i),is_correct=int(i==correct)) for i in (1,2)];return r,o
    for i in range(1,145):
        q=ins('question',topic_id=t,source_number=i);r,o=rev(q,1,1);qs.append((q,r,o))
    q2=ins('question',topic_id=t2,source_number=1);rev(q2,1,1)
    cases=[];users=[]
    for idx,(n,c) in enumerate([(9,9),(10,10),(11,11),(12,12),(12,12),(12,6),(20,19),(40,38),(100,90),(144,144),(20,0),(20,10),(20,20),(21,20),(40,20)]):
        u=ins('app_user',nickname=f'u{idx:02}',nickname_key=f'u{idx:02}',created_at=NOW);users.append((u,n,c))
        s=ins('quiz_session',user_id=u,topic_id=t,mode='competitive',status='completed',created_at=NOW)
        for j,(q,r,o) in enumerate(qs[:n]):
            sq=ins('session_question',session_id=s,question_id=q,revision_id=r,position=j+1,exposed_at=NOW);ins('first_exposure',user_id=u,question_id=q,session_question_id=sq)
            outcome='correct' if j<c else ('omitted' if j==n-1 else 'incorrect');ins('quiz_response',session_question_id=sq,revision_id=r,option_id=o[0] if outcome=='correct' else o[1] if outcome=='incorrect' else None,outcome=outcome,recorded_at=NOW)
        actual=qsql('evidence.sql',book=b,user=u);check(f'evidence u{idx:02}',[(x['attempted'],x['correct']) for x in actual]==[(n,c),(0,0)])
        for v in VERSIONS:cases.append({'rows':[row(a,t,144,n,c)],'version':v})
    results=php(cases);parity=0
    for vi,v in enumerate(VERSIONS):
        board=qsql('topic-board.sql',book=b,topic=t,version=v);expected=[]
        for idx,(u,n,c) in enumerate(users):
            if n>=(10 if vi==0 else 12):expected.append((f'u{idx:02}',results[2*idx+vi]['score'],n))
        expected.sort(key=lambda x:(-x[1],x[0]));actual=[(r['nickname'],r['score'],r['attempted']) for r in board];check('topic PHP/SQL '+v,actual==expected)
        for i,r in enumerate(board):
            check('rank tie '+v+' '+r['nickname'],r['position']==1+sum(x['score']>r['score'] for x in board))
        for u,n,c in users:
            center=qsql('center.sql',version=v,parameters='{}',viewer=u,now=NOW,day='2026-12-11T12:00:00Z',week='2026-12-05T12:00:00Z');r=next(x for x in center if x['kind']=='topic' and x['topic_id']==t);name=db.execute('SELECT nickname FROM app_user WHERE id=?',(u,)).fetchone()[0];match=next((x for x in board if x['nickname']==name),None)
            check('center parity '+v+' '+name,(r['my_score'],r['my_position'],r['my_attempted'],r['required'])==((match['score'] if match else None),(match['position'] if match else None),n,10 if vi==0 else 12));parity+=1
    u=users[0][0];q,r,o=qs[0];before=qsql('evidence.sql',book=b,user=u);rev(q,2,2);after=qsql('evidence.sql',book=b,user=u);check('A05 existing changed key preserves old evidence',before==after)
    db.execute("UPDATE question_revision SET status='retired' WHERE id=?",(r,));retired=qsql('evidence.sql',book=b,user=u);check('retirement excludes response but preserves eligibility',retired[0]['attempted']==before[0]['attempted']-1 and retired[0]['correct']==before[0]['correct']-1 and retired[0]['available']==before[0]['available']);check('historical exposure retained',db.execute('SELECT COUNT(*) FROM first_exposure WHERE user_id=? AND question_id=?',(u,q)).fetchone()[0]==1)
    # A10 cascade + re-registration with the same synthetic identity.
    ins('external_identity',user_id=u,provider='google',subject='synthetic-sub');db.execute('DELETE FROM app_user WHERE id=?',(u,));new=ins('app_user',nickname='new',nickname_key='new',created_at=NOW);ins('external_identity',user_id=new,provider='google',subject='synthetic-sub');check('A10 re-registration starts without exposures',not db.execute('SELECT 1 FROM first_exposure WHERE user_id=?',(new,)).fetchone());check('fixture foreign keys',not db.execute('PRAGMA foreign_key_check').fetchall());db.close()
    return {'php_cases':len(cases),'center_comparisons':parity,'topic_board_versions':2,'A05':{'before':before[0],'new_published':after[0],'old_retired':retired[0]},'A10':'reset reproduced on synthetic identity'}
def run():
    # Independent deterministic boundary cases through actual PHP implementation.
    cases=[]
    for v in VERSIONS:
        for n,c in [(20,20),(100,95),(100,90),(1000,900),(20,14),(100,70),(20,0),(20,19)]:
            cases.append({'version':v,'rows':[row(1,1,1000,n-1,max(0,c-1)),row(1,2,1000,1,int(c>0))] if c else [row(1,1,1000,n-1,0),row(1,2,1000,1,0)]})
    results=php(cases)
    for i,(case,result) in enumerate(zip(cases,results)):
        n=sum(r['attempted'] for r in case['rows']);c=sum(r['correct'] for r in case['rows']);check('formula '+str(i),abs(result['score']-score(n,c))<.00000051 and result['qualified'])
    result={'simulation':simulate(),'catalog':catalog(),'sql':sql_probe(),'boundary_cases':[{'version':case['version'],'n':sum(r['attempted'] for r in case['rows']),'c':sum(r['correct'] for r in case['rows']),'score':r['score']} for case,r in zip(cases,results)],'checks':checks}
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=pathlib.Path);args=p.parse_args();result=run();data=json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+'\n'
    if args.output:args.output.write_text(data,encoding='utf-8',newline='\n')
    print(f'{len(checks)}/{len(checks)} checks passed');print(json.dumps(result['simulation']['comparisons'],indent=2));print(json.dumps(result['catalog'],indent=2))
