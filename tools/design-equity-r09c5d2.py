"""Offline design probe, not a runtime ranking policy. No writes to the dev DB."""
import argparse
import collections
import contextlib
import hashlib
import importlib.util
import json
import math
import pathlib
import random
import sqlite3
import statistics

ROOT = pathlib.Path(__file__).resolve().parents[1]
SEED = 20261213
REPS = 10000
checks = []


def check(name, condition):
    if not condition:
        raise AssertionError(name)
    checks.append(name)


def quotas(capacities, minimum=2):
    """Fixed area budget. Tie break by canonical topic order, never by player outcomes."""
    if minimum < 1 or any(type(m) is not int or m < 0 for m in capacities):
        raise ValueError('Invalid capacity/minimum')
    q = [min(minimum, m) for m in capacities]
    budget = min(sum(capacities), max(20, sum(q)))
    while sum(q) < budget:
        i = min((i for i, m in enumerate(capacities) if q[i] < m), key=lambda i: (q[i], i))
        q[i] += 1
    return q


def score(n, correct):
    return 100 * correct/n * (1-2/(n+10)) if n else 0


def panel(q, events, unseen, pending=None):
    """Events are chronological valid competitive outcomes per topic (0/1).
    Not a database mutation. Invalidated evidence is excluded before this function.
    A pending exposure is potential, never counted as a resolved outcome.
    """
    if pending is None:
        pending = [0]*len(q)
    if not (len(q)==len(events)==len(unseen)==len(pending)):
        raise ValueError('Mismatched topics')
    used = [min(k, len(e)) for k, e in zip(q, events)]
    need = [k-n for k,n in zip(q,used)]
    impossible = [i for i,(r,u,p) in enumerate(zip(need,unseen,pending)) if r>u+p]
    qualified = sum(q)>0 and not any(need)
    return dict(qualified=qualified, impossible_topics=impossible, remaining=sum(need),
                score=round(score(sum(q),sum(sum(e[:k]) for k,e in zip(q,events))),6) if qualified else None)


def tests():
    for caps in ([10],[100,100],[1,100],[0,2,100],[1,1,1], [10]*48,[1,2,3,4,50],[0,0],[]):
        for k in (1,2,5):
            q=quotas(caps,k)
            check(f'quota invariants {caps} k={k}', sum(q)==min(sum(caps),max(20,sum(min(k,m) for m in caps))) and all(min(k,m)<=x<=m for x,m in zip(q,caps)))
    check('balanced 20',[10,10]==quotas([100,100]))
    check('small topic saturates',[1,19]==quotas([1,100]))
    check('48 topics all represented',[2]*48==quotas([10]*48))
    check('no reordering on surplus outcomes',panel([2,2],[[0,1,1,1],[1,0,1,1]],[0,0])['score']==round(score(4,2),6))
    check('omission counts zero',panel([2],[[1,0]],[0])['score']==round(score(2,1),6))
    check('pending not scored',panel([2],[[1]],[0],[1])==dict(qualified=False,impossible_topics=[],remaining=1,score=None))
    check('training does not become evidence',panel([2],[[1]],[0])['impossible_topics']==[0])
    check('invalidated panel replaceable with unseen',panel([2],[[1]],[1])['impossible_topics']==[])
    check('invalidated panel no replacement',panel([2],[[1]],[0])['impossible_topics']==[0])
    check('no personal denominator shrink',not panel([2],[[1]],[0])['qualified'])
    check('empty area blocks',not panel([],[],[])['qualified'])
    check('surplus evidence replacement deterministic',panel([2],[[0,1,1]],[0])['score']==round(score(2,1),6))
    check('later correction excludes invalid only',panel([2],[[1,1]],[0])['score']==round(score(2,2),6))
    check('10-question book loses qualification after one invalidation without unseen',panel([10],[[1]*9],[0])['impossible_topics']==[0])
    check('10-question book remains qualified after equivalent revision',panel([10],[[1]*10],[0])['qualified'])
    check('20 vs 100 no selective prefix',panel([10,10],[[0]*10+[1]*90,[1]*10+[0]*90],[0,0])['score']==round(score(20,10),6))


def read_catalog():
    path=ROOT/'var/app.db';digest=hashlib.sha256(path.read_bytes()).hexdigest()
    sql=(ROOT/'database/ranking/evidence.sql').read_text()
    out=[]
    spec=importlib.util.spec_from_file_location('loader',ROOT/'tools/load-books-r09c4d.py')
    loader=importlib.util.module_from_spec(spec);spec.loader.exec_module(loader)
    with contextlib.closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)) as original, contextlib.closing(sqlite3.connect(':memory:')) as db:
        original.backup(db);db.execute('PRAGMA foreign_keys=ON')
        actual={r[0] for r in db.execute("SELECT slug FROM book WHERE status='published'")}
        sources=loader.load_inputs()
        missing=[s for s in sources if s['book']['slug'] not in {r[0] for r in db.execute('SELECT slug FROM book')}]
        if missing: loader.import_batch(db,missing,True)
        # The same eligible set as the runtime SQL. Include zero-capacity areas.
        for b,slug in db.execute("SELECT id,slug FROM book WHERE status='published' ORDER BY id").fetchall():
            areas=collections.defaultdict(list)
            for a,t,m,_,_ in db.execute(sql,{'book':b,'user':-1}):
                if t is not None and m: areas[a].append((t,m))
                else: areas[a]
            out.append(dict(slug=slug, scope='database' if slug in actual else 'simulated_import',areas=[dict(id=a,topics=[dict(id=t,capacity=m) for t,m in v]) for a,v in areas.items()]))
        # Existing user's valid, pending and unexposed counts, current books only. No identifying data in output.
        user_stats=[]
        eligible_sql=sql.split('), evidence AS')[0]+') SELECT id,topic_id FROM eligible'
        for u, in db.execute('SELECT id FROM app_user ORDER BY id').fetchall():
            for book in out:
                if book['scope']!='database':continue
                bid=db.execute('SELECT id FROM book WHERE slug=?',(book['slug'],)).fetchone()[0]
                eligible=collections.defaultdict(list)
                for question,topic in db.execute(eligible_sql,{'book':bid}):eligible[topic].append(question)
                event_rows=db.execute('''SELECT f.question_id,s.mode,z.outcome,r.status,s.status,sq.exposed_at,
                    (SELECT COUNT(*) FROM answer_option o WHERE o.revision_id=r.id),
                    (SELECT COUNT(*) FROM answer_option o WHERE o.revision_id=r.id AND o.is_correct=1)
                    FROM first_exposure f JOIN session_question sq ON sq.id=f.session_question_id AND sq.question_id=f.question_id
                    JOIN quiz_session s ON s.id=sq.session_id AND s.user_id=f.user_id
                    JOIN question_revision r ON r.id=sq.revision_id
                    LEFT JOIN quiz_response z ON z.session_question_id=sq.id AND z.revision_id=sq.revision_id
                    WHERE f.user_id=? ORDER BY f.id''',(u,)).fetchall()
                events={r[0]:r[1:] for r in event_rows}; stats=[]
                official={t:(n,c) for a,t,m,n,c in db.execute(sql,{'book':bid,'user':u}) if t is not None}
                for area in book['areas']:
                    ts=area['topics'];q=quotas([t['capacity'] for t in ts]);ev=[];un=[];pend=[]
                    for t in ts:
                        ids=set(eligible[t['id']]);seen=[v for k,v in events.items() if k in ids]
                        good=[v for v in seen if v[0]=='competitive' and v[1] is not None and v[2]=='published' and v[4] is not None and v[5]>=2 and v[6]==1]
                        p=[v for v in seen if v[0]=='competitive' and v[1] is None and v[2]=='published' and v[3]=='open' and v[4] is not None and v[5]>=2 and v[6]==1]
                        outcomes=[int(v[1]=='correct') for v in good]
                        check(f'live evidence parity book={bid} topic={t["id"]} account-index={len(user_stats)}',official[t['id']]==(len(outcomes),sum(outcomes)))
                        ev.append(outcomes);un.append(len(ids)-len(seen));pend.append(len(p))
                    stats.append(panel(q,ev,un,pend))
                user_stats.append(dict(book=book['slug'],remaining=sum(x['remaining'] for x in stats),qualified=all(x['qualified'] for x in stats),blocked_topics=sum(len(x['impossible_topics']) for x in stats)))
        check('simulated import integrity',db.execute('PRAGMA integrity_check').fetchone()[0]=='ok' and not db.execute('PRAGMA foreign_key_check').fetchall())
    check('reference DB unchanged',digest==hashlib.sha256(path.read_bytes()).hexdigest())
    return out,user_stats,digest


def risk(caps,q,p):
    # Independent hypothetical prior practice probability p for each question.
    # No previously valid competitive outcomes. Need >= q unseen from M.
    prob=1.0
    for m,k in zip(caps,q):
        if k:
            # Probability of insufficient unseen capacity; k typically small.
            logs=[math.lgamma(m+1)-math.lgamma(i+1)-math.lgamma(m-i+1)+i*math.log1p(-p)+(m-i)*math.log(p) for i in range(k)]
            prob*=max(0.,1.-min(1.,sum(math.exp(x) for x in logs)))
    return prob


def plans(catalog):
    result=[]
    for b in catalog:
        caps=[[t['capacity'] for t in a['topics']] for a in b['areas']]
        variants={}
        for k in (1,2,5):
            qs=[quotas(v,k) for v in caps]
            flat=[m for v in caps for m in v];qflat=[n for q in qs for n in q]
            check(f"{b['slug']} k={k} feasible fresh account",all(sum(q)>0 and all(n<=m for n,m in zip(q,v)) for q,v in zip(qs,caps)))
            variants[str(k)]={'questions':sum(qflat),'single_topic_sessions_min':sum((n+9)//10 for n in qflat),'mixed_sessions_lower_bound':(sum(qflat)+9)//10,
                              'area_quotas':qs,'hypothetical_fresh_competitive_after_practice':{str(p):round(100*risk(flat,qflat,p),6) for p in (.1,.5,.9)}}
        result.append(dict(slug=b['slug'],scope=b['scope'],areas=len(caps),topics=sum(map(len,caps)),eligible=sum(map(sum,caps)),v2_min_questions=sum(min(20,sum(v)) for v in caps),variants=variants))
    return result


def simulations():
    rng=random.Random(SEED);res={}
    for name,caps,prob in [('two_equal',[100,100],[.9,.5]),('scarce_hard',[100,3],[.9,.5]),('48_topics',[10]*48,[.9]*24+[.5]*24)]:
        q=quotas(caps);v2n=min(20,sum(caps));bal=quotas(caps,2) if len(caps)<=2 else [1]*10+[0]*14+[1]*10+[0]*14
        # Worst/best selected topics under v2 qualification: at least two topics represented.
        def select(order):
            n=[0]*len(caps);n[order[0]]=1;n[order[1]]=1
            for i in order:
                n[i]+=min(caps[i]-n[i],v2n-sum(n))
            return n
        easy=select(sorted(range(len(caps)),key=lambda i:(-prob[i],i)))
        hard=select(sorted(range(len(caps)),key=lambda i:(prob[i],i)))
        variants={'v2_easy':easy,'v2_hard':hard,'fixed_panel':q}
        if sum(bal)==v2n:variants['v2_reference']=bal
        accum=collections.defaultdict(list);alt=[]
        for _ in range(REPS):
            draws=[[rng.random()<p for _ in range(m)] for m,p in zip(caps,prob)]
            for key,counts in variants.items():accum[key].append(score(sum(counts),sum(sum(d[:n]) for d,n in zip(draws,counts))))
            # Same outcome prefixes, regardless of optional extra thematic attempts.
            extra=[list(map(int,d)) for d in draws];prefix=[d[:n] for d,n in zip(extra,q)]
            p1=panel(q,prefix,[m-n for m,n in zip(caps,q)])['score'];p2=panel(q,extra,[0]*len(q))['score'];alt.append(p1==p2)
        check(name+' fixed prefix invariant all replications',all(alt))
        res[name]={'capacities':caps,'probabilities':prob,'variants':{key:dict(quotas=counts,mean=round(statistics.mean(accum[key]),6),sd=round(statistics.pstdev(accum[key]),6),analytic_mean=round(score(sum(counts),sum(n*p for n,p in zip(counts,prob))),6)) for key,counts in variants.items()},'prefix_comparisons':REPS}
        for key,x in res[name]['variants'].items():check(name+' '+key+' Monte Carlo check',abs(x['mean']-x['analytic_mean'])<0.6)
    return res


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=pathlib.Path);args=p.parse_args()
    tests();catalog,users,digest=read_catalog();data=plans(catalog);sim=simulations()
    out=dict(seed=SEED,replications_per_scenario=REPS,reference_db_sha256=digest,books=data,existing_account_book_projections=users,simulation=sim,checks=checks)
    if args.output:args.output.write_text(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf-8',newline='\n')
    print(f'{len(checks)}/{len(checks)} checks passed; {REPS*len(sim)} synthetic replications')
    for b in data:print(b['scope'],b['slug'],b['topics'],b['v2_min_questions'],*[b['variants'][str(k)]['questions'] for k in (1,2,5)])
    for name,s in sim.items():print(name,[(k,v['mean'],v['sd']) for k,v in s['variants'].items()])
    print('Existing account/book projections:',len(users),'blocked:',sum(x['blocked_topics']>0 for x in users),'qualified:',sum(x['qualified'] for x in users))

if __name__=='__main__':main()
