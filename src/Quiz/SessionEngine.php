<?php
declare(strict_types=1);
namespace App\Quiz;

use Doctrine\DBAL\Connection;
use App\Infrastructure\SqliteWrite;

/** Internal service: caller must supply the authenticated user ID, never a request parameter. */
final class SessionEngine
{
    public function __construct(private Connection $db) {}

    private function write(int $user, callable $operation): mixed
    {
        return SqliteWrite::run($this->db,function () use ($user, $operation) {
            if (!$this->db->fetchOne('SELECT id FROM app_user WHERE id=?', [$user])) {
                throw new \DomainException('Unknown user');
            }
            return $operation();
        });
    }

    private function now(): string { return gmdate('Y-m-d\TH:i:s\Z'); }

    private function owned(int $user, int $session): array
    {
        $row = $this->db->fetchAssociative('SELECT * FROM quiz_session WHERE id=? AND user_id=?', [$session,$user]);
        if (!$row) throw new \DomainException('Session unavailable');
        return $row;
    }

    public function start(int $user, int $topic, string $mode, bool $reviewOnly = false): int
    {
        if ($reviewOnly && $mode !== 'practice') throw new \InvalidArgumentException('Review requires practice');
        if (!in_array($mode, ['competitive','practice'], true)) throw new \InvalidArgumentException('Invalid mode');
        return $this->write($user, function () use ($user,$topic,$mode,$reviewOnly) {
            $open = $this->db->fetchAssociative("SELECT id,topic_id,mode FROM quiz_session WHERE user_id=? AND status='open' ORDER BY id LIMIT 1", [$user]);
            if ($open) {
                if (!$reviewOnly && (int)$open['topic_id']===$topic && $open['mode']===$mode) return (int)$open['id'];
                throw new ActiveSessionConflict('Resume or abandon the open session first');
            }
            $sql = "SELECT q.id AS question_id,r.id AS revision_id, f.id AS seen
                FROM question q JOIN topic t ON t.id=q.topic_id
                JOIN macro_area a ON a.id=t.macro_area_id JOIN book b ON b.id=a.book_id AND b.status='published'
                JOIN question_revision r ON r.question_id=q.id AND r.status='published'
                AND r.revision=(SELECT MAX(rr.revision) FROM question_revision rr WHERE rr.question_id=q.id AND rr.status='published')
                LEFT JOIN first_exposure f ON f.question_id=q.id AND f.user_id=?
                WHERE t.id=? AND (SELECT COUNT(*) FROM answer_option o WHERE o.revision_id=r.id)>=2
                AND (SELECT COUNT(*) FROM answer_option o WHERE o.revision_id=r.id AND o.is_correct=1)=1";
            if ($mode==='competitive') $sql .= ' AND f.id IS NULL';
            $params=[$user,$topic];
            if ($reviewOnly) {
                // Latest answered attempt (not an omission), across both modes.
                $sql .= " AND (SELECT z.outcome FROM quiz_response z JOIN session_question sq ON sq.id=z.session_question_id JOIN quiz_session qs ON qs.id=sq.session_id JOIN question_revision old ON old.id=sq.revision_id AND old.status='published' WHERE qs.user_id=? AND sq.question_id=q.id AND z.outcome IN ('correct','incorrect') ORDER BY z.id DESC LIMIT 1)='incorrect'";
                $params[]=$user;
            }
            $rows=$this->db->fetchAllAssociative($sql.' ORDER BY (f.id IS NOT NULL), RANDOM() LIMIT 10',$params);
            if (!$rows) throw new \DomainException('No eligible questions');
            $this->db->insert('quiz_session',['user_id'=>$user,'topic_id'=>$topic,'mode'=>$mode,'status'=>'open','created_at'=>$this->now()]);
            $id=(int)$this->db->lastInsertId();
            foreach ($rows as $i=>$row) $this->db->insert('session_question',['session_id'=>$id,'question_id'=>$row['question_id'],'revision_id'=>$row['revision_id'],'position'=>$i+1]);
            return $id;
        });
    }

    private function pending(int $session): array|false
    {
        return $this->db->fetchAssociative("SELECT s.* FROM session_question s JOIN question_revision qr ON qr.id=s.revision_id AND qr.status<>'retired' LEFT JOIN quiz_response r ON r.session_question_id=s.id WHERE s.session_id=? AND r.id IS NULL ORDER BY s.position LIMIT 1",[$session]);
    }

    /** Mutating operation: expose only the current unanswered question; never send answer keys. */
    public function current(int $user,int $session): array
    {
        return $this->write($user,function () use ($user,$session) {
            $s=$this->owned($user,$session);
            if ($s['status']!=='open') throw new \DomainException('Session closed');
            $q=$this->pending($session);
            if (!$q) throw new \DomainException('No pending question');
            $payload=$this->questionPayload($q,$session);
            if ($q['exposed_at']===null) {
                $this->db->executeStatement('UPDATE session_question SET exposed_at=? WHERE id=?',[$this->now(),$q['id']]);
                $this->db->executeStatement('INSERT INTO first_exposure(user_id,question_id,session_question_id) VALUES(?,?,?) ON CONFLICT(user_id,question_id) DO NOTHING',[$user,$q['question_id'],$q['id']]);
            }
            return $payload;
        });
    }

    private function questionPayload(array $q,int $session): array
    {
        $revision=$this->db->fetchAssociative("SELECT r.prompt,r.prompt_markup FROM question_revision r JOIN question q ON q.id=r.question_id JOIN topic t ON t.id=q.topic_id JOIN macro_area a ON a.id=t.macro_area_id JOIN book b ON b.id=a.book_id WHERE r.id=? AND r.status='published' AND b.status='published'",[$q['revision_id']]);
        if (!$revision) throw new \DomainException('Question withdrawn; editorial resolution required');
        return ['id'=>(int)$q['id'],'position'=>(int)$q['position'],'total'=>(int)$this->db->fetchOne('SELECT COUNT(*) FROM session_question WHERE session_id=?',[$session]),'prompt'=>$revision['prompt'],'prompt_markup'=>$revision['prompt_markup'],'options'=>$this->db->fetchAllAssociative('SELECT id,label,label_markup FROM answer_option WHERE revision_id=? ORDER BY position',[$q['revision_id']])];
    }

    /** Read-only: never reveal an unexposed or already answered question. */
    public function exposedQuestion(int $user,int $session): ?array
    {
        return $this->db->transactional(function () use ($user,$session) {
            $s=$this->owned($user,$session);
            if ($s['status']!=='open') return null;
            $q=$this->pending($session);
            if (!$q || $q['exposed_at']===null) return null;
            return $this->questionPayload($q,$session);
        });
    }

    public function activeSummary(int $user): ?array
    {
        $sql=file_get_contents(dirname(__DIR__,2).'/database/quiz/active.sql');
        if ($sql===false) throw new \RuntimeException('Active session SQL unavailable');
        $row=$this->db->fetchAssociative($sql,['user'=>$user]);
        return $row===false?null:$row;
    }

    public function topicSummary(int $topic): ?array
    {
        $row=$this->db->fetchAssociative("SELECT t.id,t.title AS topic_title,b.title AS book_title,b.slug AS book_slug FROM topic t JOIN macro_area a ON a.id=t.macro_area_id JOIN book b ON b.id=a.book_id WHERE t.id=? AND b.status='published'",[$topic]);
        return $row===false?null:$row;
    }

    /** Close only the session explicitly confirmed; rollback if the next quiz cannot start. */
    public function switchSession(int $user,int $expected,int $topic,string $mode,callable $close): int
    {
        return $this->write($user,function () use ($user,$expected,$topic,$mode,$close) {
            if ($this->openSession($user)!==$expected) throw new ActiveSessionConflict('Active session changed');
            $close();
            return $mode==='review'?$this->startReview($user,$topic):$this->start($user,$topic,$mode);
        });
    }

    public function openSession(int $user): ?int
    {
        $id=$this->db->fetchOne("SELECT id FROM quiz_session WHERE user_id=? AND status='open' ORDER BY id LIMIT 1",[$user]);
        return $id===false?null:(int)$id;
    }

    public function correction(int $user,int $session,int $question): array
    {
        return $this->db->transactional(function () use ($user,$session,$question) {
            $this->owned($user,$session);
            $q=$this->db->fetchAssociative("SELECT sq.*,r.outcome,r.option_id,qr.status AS revision_status FROM session_question sq JOIN question_revision qr ON qr.id=sq.revision_id LEFT JOIN quiz_response r ON r.session_question_id=sq.id WHERE sq.session_id=? AND sq.id=? AND sq.exposed_at IS NOT NULL AND (qr.status='retired' OR r.outcome IN ('correct','incorrect'))",[$session,$question]);
            if (!$q) throw new \DomainException('Correction unavailable');
            return $q['revision_status']==='retired'?$this->feedback($q,'invalidated',$session):$this->feedback($q,$q['outcome'],$session);
        });
    }

    public function startReview(int $user,int $topic): int
    {
        return $this->start($user,$topic,'practice',true);
    }

    /** Exact retry is safe; a different option never overwrites a committed answer. */
    public function answer(int $user,int $session,int $sessionQuestion,int $option): array
    {
        return $this->write($user,function () use ($user,$session,$sessionQuestion,$option) {
            $s=$this->owned($user,$session);
            $q=$this->db->fetchAssociative('SELECT * FROM session_question WHERE id=? AND session_id=?',[$sessionQuestion,$session]);
            if (!$q) throw new \DomainException('Question unavailable');
            // A stale form may refer to a question withdrawn after it was displayed.
            if ($this->db->fetchOne('SELECT status FROM question_revision WHERE id=?',[$q['revision_id']])==='retired') {
                if ($q['exposed_at']===null || !$this->db->fetchOne('SELECT id FROM answer_option WHERE id=? AND revision_id=?',[$option,$q['revision_id']])) throw new \DomainException('Question unavailable');
                return $this->feedback($q,'invalidated',$session);
            }
            $existing=$this->db->fetchAssociative('SELECT option_id,outcome FROM quiz_response WHERE session_question_id=?',[$sessionQuestion]);
            if ($existing) {
                if ($existing['option_id']===null || (int)$existing['option_id']!==$option) throw new \DomainException('Answer already final');
                return $this->feedback($q,$existing['outcome'],$session);
            }
            $pending=$this->pending($session);
            if ($s['status']!=='open' || !$pending || (int)$pending['id']!==$sessionQuestion || $q['exposed_at']===null) throw new \DomainException('Not the exposed current question');
            $valid=$this->db->fetchOne("SELECT r.id FROM question_revision r JOIN question q ON q.id=r.question_id JOIN topic t ON t.id=q.topic_id JOIN macro_area a ON a.id=t.macro_area_id JOIN book b ON b.id=a.book_id WHERE r.id=? AND r.status='published' AND b.status='published' AND (SELECT COUNT(*) FROM answer_option WHERE revision_id=r.id AND is_correct=1)=1",[$q['revision_id']]);
            if (!$valid) throw new \DomainException('Question withdrawn or invalid');
            $o=$this->db->fetchAssociative('SELECT is_correct FROM answer_option WHERE id=? AND revision_id=?',[$option,$q['revision_id']]);
            if (!$o) throw new \DomainException('Invalid option');
            $outcome=(int)$o['is_correct']===1?'correct':'incorrect';
            $this->db->insert('quiz_response',['session_question_id'=>$sessionQuestion,'revision_id'=>$q['revision_id'],'option_id'=>$option,'outcome'=>$outcome,'recorded_at'=>$this->now()]);
            if (!$this->pending($session)) $this->db->executeStatement("UPDATE quiz_session SET status='completed' WHERE id=?",[$session]);
            return $this->feedback($q,$outcome,$session);
        });
    }

    private function feedback(array $q,string $outcome,int $session): array
    {
        if ($outcome==='invalidated') return ['id'=>(int)$q['id'],'outcome'=>$outcome,'correctOptions'=>[],'explanation'=>null,'status'=>$this->db->fetchOne('SELECT status FROM quiz_session WHERE id=?',[$session])];
        return ['id'=>(int)$q['id'],'outcome'=>$outcome,'correctOptions'=>$this->db->fetchAllAssociative('SELECT id,label,label_markup FROM answer_option WHERE revision_id=? AND is_correct=1',[$q['revision_id']]),'explanation'=>$this->db->fetchOne('SELECT explanation FROM question_revision WHERE id=?',[$q['revision_id']]),'explanation_markup'=>$this->db->fetchOne('SELECT explanation_markup FROM question_revision WHERE id=?',[$q['revision_id']]),'status'=>$this->db->fetchOne('SELECT status FROM quiz_session WHERE id=?',[$session])];
    }

    public function results(int $user,int $session): array
    {
        return $this->db->transactional(function () use ($user,$session) {
            $s=$this->owned($user,$session);
            $sql=file_get_contents(dirname(__DIR__,2).'/database/quiz/results.sql');
            if ($sql===false) throw new \RuntimeException('Results SQL unavailable');
            $rows=$this->db->fetchAllAssociative($sql,[$session]);
            $counts=['correct'=>0,'incorrect'=>0,'omitted'=>0,'unanswered'=>0,'invalidated'=>0];
            $competitive=0;
            foreach ($rows as $row) { $counts[$row['outcome']??'unanswered']++; $competitive+=(int)$row['competitive']; }
            return ['status'=>$s['status'],'mode'=>$s['mode'],'total'=>count($rows),'counts'=>$counts,'competitiveEvidence'=>$competitive,'questions'=>$rows];
        });
    }

    public function abandon(int $user,int $session): void
    {
        $this->write($user,function () use ($user,$session) {
            $s=$this->owned($user,$session);
            if ($s['status']==='abandoned') return;
            if ($s['status']!=='open') throw new \DomainException('Session closed');
            $q=$this->pending($session);
            if ($q && $q['exposed_at']!==null) $this->db->insert('quiz_response',['session_question_id'=>$q['id'],'revision_id'=>$q['revision_id'],'option_id'=>null,'outcome'=>'omitted','recorded_at'=>$this->now()]);
            $this->db->executeStatement("UPDATE quiz_session SET status='abandoned' WHERE id=?",[$session]);
        });
    }
}
