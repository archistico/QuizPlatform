"""Read-only baseline inventory and isolated reproductions of R09C1 gaps.
Not a security pass/fail gate: confirmed gaps are deliberately reproduced.
No personal values, secrets, or question content are emitted.
"""
import contextlib, hashlib, json, pathlib, sqlite3, tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
DB=ROOT/'var/app.db'

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def scalar(c,s,p=()): return c.execute(s,p).fetchone()[0]
def fixture(c):
    c.execute('PRAGMA foreign_keys=ON')
    c.executescript((ROOT/'database/schema-r04.sql').read_text(encoding='utf-8'))
    c.executescript("""
INSERT INTO book VALUES(1,'Synthetic','synthetic','Synthetic','published');
INSERT INTO macro_area VALUES(1,1,'Area',1);
INSERT INTO topic VALUES(1,1,'Topic',1);
INSERT INTO question VALUES(1,1,1);
INSERT INTO question_revision VALUES(1,1,1,'Synthetic question',NULL,'published');
INSERT INTO answer_option VALUES(1,1,1,'A',1),(2,1,2,'B',0);
INSERT INTO app_user VALUES(1,'Synthetic','synthetic','now');
INSERT INTO external_identity VALUES(1,1,'google','synthetic-subject');
""")
def run():
    protected=[DB,ROOT/'.env.local',ROOT/'composer.lock']
    before={str(p.relative_to(ROOT)):sha(p) for p in protected if p.is_file()}
    with contextlib.closing(sqlite3.connect(DB.resolve().as_uri()+'?mode=ro',uri=True)) as c:
        inventory={'integrity':scalar(c,'PRAGMA integrity_check'),'foreign_key_violations':len(c.execute('PRAGMA foreign_key_check').fetchall()),'migration_count':scalar(c,'SELECT COUNT(*) FROM doctrine_migration_versions'),'ranking_policy':scalar(c,'SELECT code FROM ranking_policy WHERE id=1')}
        inventory['counts']={t:scalar(c,'SELECT COUNT(*) FROM '+t) for t in ('book','question','question_revision','answer_option','app_user','quiz_session','quiz_response','first_exposure','ranking_snapshot','revision_media')}
        inventory['multiple_open_users']=scalar(c,"SELECT COUNT(*) FROM (SELECT user_id FROM quiz_session WHERE status='open' GROUP BY user_id HAVING COUNT(*)>1)")
        inventory['published_multi_revision_questions']=scalar(c,"SELECT COUNT(*) FROM (SELECT question_id FROM question_revision WHERE status='published' GROUP BY question_id HAVING COUNT(*)>1)")
    probes={}
    with contextlib.closing(sqlite3.connect(':memory:')) as c:
        fixture(c)
        c.execute("INSERT INTO quiz_session VALUES(1,1,1,'competitive','open','now')")
        c.execute("INSERT INTO quiz_session VALUES(2,1,1,'practice','open','now')")
        c.execute("INSERT INTO quiz_session VALUES(3,1,1,'practice','open','now')")
        probes['A08_mixed_and_practice_duplicates_accepted']=scalar(c,"SELECT COUNT(*) FROM quiz_session WHERE status='open'")==3
        try: c.execute("INSERT INTO quiz_session VALUES(4,1,1,'competitive','open','now')")
        except sqlite3.IntegrityError: probes['A08_second_competitive_rejected']=True
        else: probes['A08_second_competitive_rejected']=False
        c.execute("UPDATE quiz_session SET status='completed' WHERE id=1")
        c.execute("INSERT INTO session_question VALUES(1,1,1,1,1,'now')")
        c.execute("INSERT INTO first_exposure VALUES(1,1,1,1)")
        c.execute("INSERT INTO quiz_response VALUES(1,1,1,1,'correct','now')")
        sql=(ROOT/'database/ranking/evidence.sql').read_text(encoding='utf-8')
        def evidence(): return list(c.execute(sql,{'user':1,'book':1}))[0][2:]
        probes['A05_original_evidence']=evidence()==(1,1,1)
        c.execute("INSERT INTO question_revision VALUES(2,1,2,'Synthetic question',NULL,'published')")
        c.execute("INSERT INTO answer_option VALUES(3,2,1,'A',0),(4,2,2,'B',1)")
        probes['A05_changed_key_old_score_retained']=evidence()==(1,1,1)
        c.execute("UPDATE question_revision SET status='retired' WHERE id=1")
        probes['A05_retirement_excludes_evidence']=evidence()==(1,0,0)
        probes['A05_first_exposure_remains']=scalar(c,'SELECT COUNT(*) FROM first_exposure WHERE user_id=1 AND question_id=1')==1
        results=(ROOT/'database/quiz/results.sql').read_text(encoding='utf-8')
        result=c.execute(results,(1,)).fetchone()
        probes['A13_withdrawal_neutral_in_results']=result[3]=='invalidated' and result[4] is None and result[5]==0
        c.execute('DELETE FROM app_user WHERE id=1')
        probes['A10_active_data_deleted']=all(scalar(c,'SELECT COUNT(*) FROM '+t)==0 for t in ('external_identity','quiz_session','session_question','quiz_response','first_exposure'))
        c.execute("INSERT INTO app_user VALUES(2,'New','new','now')")
        c.execute("INSERT INTO external_identity VALUES(2,2,'google','synthetic-subject')")
        probes['A10_same_subject_new_account_allowed']=scalar(c,'SELECT COUNT(*) FROM external_identity WHERE user_id=2')==1
    # Deterministic two-connection reproduction of read-before-write. WAL is a test
    # configuration, not an assertion about the deployed journal mode.
    with tempfile.TemporaryDirectory(prefix='quiz-c5a-') as td:
        path=pathlib.Path(td)/'race.db'
        with contextlib.closing(sqlite3.connect(path,timeout=0)) as a, contextlib.closing(sqlite3.connect(path,timeout=0)) as b:
            a.execute('PRAGMA journal_mode=WAL');fixture(a);a.commit()
            a.execute('BEGIN');probes['A07_initial_subject_missing']=scalar(a,"SELECT COUNT(*) FROM external_identity WHERE subject='race'")==0
            b.execute("INSERT INTO app_user VALUES(2,'Other','other','now')");b.execute("INSERT INTO external_identity VALUES(2,2,'google','race')");b.commit()
            try: a.execute("INSERT INTO app_user VALUES(3,'Race','race','now')")
            except sqlite3.OperationalError as e: probes['A07_stale_reader_write_busy']=getattr(e,'sqlite_errorcode',0)&255==sqlite3.SQLITE_BUSY
            else: probes['A07_stale_reader_write_busy']=False
            a.rollback()
            probes['A07_no_duplicate_committed']=scalar(b,"SELECT COUNT(*) FROM external_identity WHERE subject='race'")==1
    assert before=={str(p.relative_to(ROOT)):sha(p) for p in protected if p.is_file()},'Protected files changed'
    assert inventory['integrity']=='ok' and inventory['foreign_key_violations']==0
    return {'scope':'SQLite isolated reproduction; not Symfony HTTP or DBAL concurrency test','inventory':inventory,'probes':probes,'protected_files_unchanged':True}
if __name__=='__main__': print(json.dumps(run(),ensure_ascii=False,indent=2,sort_keys=True))
