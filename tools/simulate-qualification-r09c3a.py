"""Read-only qualification study. No application rules, snapshots or schema modified."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
import hashlib
import json
import math
from pathlib import Path
import random
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261212
MODELS = ('current', 'bounded', 'sqrt', 'percent')
TRIALS = 300


def area_rule(available, topics, model):
    if model == 'current':
        return 20, 2, available >= 20 and topics >= 2
    return min(20, available), min(2, topics), available > 0 and topics > 0


def topic_rule(m, model):
    if m <= 0:
        return 0
    if model in ('current', 'bounded'):
        return min(m, 10)
    if model == 'sqrt':
        return min(m, max(10, math.isqrt(m - 1) + 1))
    if model == 'percent':
        return min(m, max(10, min(50, (m + 9) // 10)))
    raise ValueError(model)


def score(n, correct):
    return 100 * correct / n * (0.8 + 0.2 * n / (n + 10)) if n else 0


def self_test():
    checks = 0
    def check(v):
        nonlocal checks
        assert v
        checks += 1
    check(area_rule(10, 1, 'current') == (20, 2, False))
    check(area_rule(10, 1, 'bounded') == (10, 1, True))
    check(area_rule(483, 1, 'sqrt') == (20, 1, True))
    check(area_rule(0, 0, 'sqrt') == (0, 0, False))
    check(area_rule(20, 2, 'sqrt') == (20, 2, True))
    check(area_rule(2, 2, 'sqrt') == (2, 2, True))
    for model in MODELS:
        check(topic_rule(0, model) == 0)
        last = 0
        for m in range(1, 10001):
            v = topic_rule(m, model)
            check(1 <= v <= m and v >= last and v >= min(m, 10))
            last = v
    check(topic_rule(1370, 'sqrt') == 38)
    check(topic_rule(1370, 'percent') == 50)
    check(abs(score(10, 10) - 90) < 1e-10)
    return checks


def study(db, trials):
    # Reuse the production eligibility and evidence CTEs to avoid silently widening the catalog.
    source = (ROOT / 'database/ranking/center.sql').read_text()
    prefix = source.split('), topic_totals AS (', 1)[0] + ')'
    books = [dict(r) for r in db.execute("SELECT id,title FROM book WHERE status='published' ORDER BY id")]
    areas = [dict(r) for r in db.execute("SELECT a.id,a.book_id,a.title FROM macro_area a JOIN book b ON b.id=a.book_id WHERE b.status='published' ORDER BY a.id")]
    topics = [dict(r) for r in db.execute(prefix + ''' SELECT e.topic_id AS id,e.area_id,e.book_id,t.title,COUNT(*) AS available
       FROM eligible e JOIN topic t ON t.id=e.topic_id GROUP BY e.topic_id ORDER BY e.topic_id''')]
    counts = defaultdict(list)
    for r in db.execute(prefix + ''' SELECT e.topic_id,(SELECT COUNT(*) FROM answer_option o WHERE o.revision_id=r.id) AS options
       FROM eligible e JOIN question_revision r ON r.question_id=e.id AND r.status='published'
       AND r.revision=(SELECT MAX(rr.revision) FROM question_revision rr WHERE rr.question_id=e.id AND rr.status='published') ORDER BY e.id'''):
        counts[r['topic_id']].append(r['options'])
    for t in topics:
        assert len(counts[t['id']]) == t['available']
        t['thresholds'] = {m: topic_rule(t['available'], m) for m in MODELS}
    by_area = defaultdict(list)
    for t in topics:
        by_area[t['area_id']].append(t)
    for a in areas:
        a['available'] = sum(t['available'] for t in by_area[a['id']])
        a['topics'] = len(by_area[a['id']])
        a['rules'] = {m: dict(zip(('questions', 'topics', 'possible'), area_rule(a['available'], a['topics'], m))) for m in MODELS}
    for b in books:
        aa = [a for a in areas if a['book_id'] == b['id']]
        b['available'] = sum(a['available'] for a in aa)
        b['areas'] = len(aa)
        b['rules'] = {m: {'questions': sum(a['rules'][m]['questions'] for a in aa), 'topics': sum(a['rules'][m]['topics'] for a in aa), 'possible': bool(aa) and all(a['rules'][m]['possible'] for a in aa)} for m in MODELS}
    # Existing competitive evidence, aggregated without exposing identities or question text.
    progress = defaultdict(dict)
    for r in db.execute(prefix + ' SELECT user_id,topic_id,COUNT(*) AS attempted FROM evidence GROUP BY user_id,topic_id'):
        progress[r['user_id']][r['topic_id']] = r['attempted']
    existing = {}
    for model in MODELS:
        tp = bk = 0
        for p in progress.values():
            tp += sum(p.get(t['id'], 0) >= t['thresholds'][model] for t in topics)
            for b in books:
                aa = [a for a in areas if a['book_id'] == b['id']]
                bk += bool(aa) and all(a['rules'][model]['possible'] and sum(p.get(t['id'], 0) for t in by_area[a['id']]) >= a['rules'][model]['questions'] and sum(p.get(t['id'], 0)>0 for t in by_area[a['id']]) >= a['rules'][model]['topics'] for a in aa)
        existing[model] = {'topic_memberships': tp, 'book_memberships': bk}
    # Paired simulations: same random question sequence and answer draws across candidate rules.
    # Each topic weighted equally in the summary, not by catalog size. Skill probabilities are assumptions.
    rng = random.Random(SEED)
    simulations = {m: Counter() for m in MODELS}
    large = {m: Counter() for m in MODELS}
    for t in topics:
        size = t['available']
        limits = t['thresholds']
        volume = {m: min(size, max(100, 4 * limits[m])) for m in MODELS}
        draw_count = max(volume.values())
        for _ in range(trials):
            options = rng.sample(counts[t['id']], draw_count)
            expert = [0]; casual = [0]; guess = [0]
            for o in options:
                expert.append(expert[-1] + (rng.random() < .90))
                casual.append(casual[-1] + (rng.random() < .70))
                guess.append(guess[-1] + (rng.random() < 1/o))
            for m in MODELS:
                n, v = limits[m], volume[m]
                es, cs = score(n, expert[n]), score(v, casual[v])
                for bucket in [simulations[m]] + ([large[m]] if size > 100 else []):
                    bucket['trials'] += 1
                    bucket['expert_wins'] += es > cs
                    bucket['ties'] += abs(es - cs) < 1e-10
                    bucket['guesser_90pct_accuracy'] += guess[n]*10 >= n*9
                    bucket['expert_score_sum'] += es
                    bucket['volume_score_sum'] += cs
    summary = {}
    for m in MODELS:
        vals = [t['thresholds'][m] for t in topics]
        summary[m] = {'qualifiable_books': sum(b['rules'][m]['possible'] for b in books),
                      'topics_changed': sum(t['thresholds'][m] != t['thresholds']['current'] for t in topics),
                      'max_topic_threshold': max(vals, default=0), 'total_topic_thresholds': sum(vals),
                      'topic_threshold_distribution': dict(sorted(Counter(vals).items())),
                      'existing': existing[m], 'simulation': dict(simulations[m]), 'large_topics_simulation': dict(large[m])}
    return {'seed': SEED, 'trials_per_topic': trials, 'books': books, 'areas': areas, 'topics': topics, 'summary': summary,
            'eligible_questions': sum(t['available'] for t in topics), 'topics_over_100': sum(t['available'] > 100 for t in topics),
            'competitive_users_with_evidence': len(progress), 'options_distribution': dict(sorted(Counter(o for v in counts.values() for o in v).items()))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, default=ROOT/'var/app.db')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--trials', type=int, default=TRIALS)
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    checks = self_test()
    print(f'{checks} threshold checks passed')
    if args.self_test:
        return
    if args.trials < 1:
        parser.error('trials must be positive')
    path = args.db.resolve()
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro', uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute('BEGIN')
        result = study(db, args.trials)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == before
    result['database_sha256'] = before
    result['threshold_checks'] = checks
    if args.output:
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(f"{len(result['books'])} books; {len(result['areas'])} areas; {len(result['topics'])} topics; {result['eligible_questions']} eligible questions")
    for name, row in result['summary'].items():
        print(name, json.dumps(row, ensure_ascii=False))
    print('Database unchanged')

if __name__ == '__main__':
    main()
