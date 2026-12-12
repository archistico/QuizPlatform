<?php
declare(strict_types=1);
namespace App\Ranking;
use Doctrine\DBAL\Connection;
use App\Infrastructure\SqliteWrite;

final class RankingEngine
{
    public function __construct(private Connection $db, private LocalRanking $strategy) {}
    public function calculate(int $user,int $book): array
    {
        return $this->db->transactional(fn()=> $this->calculateFor($user,$book,RankingPolicy::active($this->db)));
    }
    private function calculateFor(int $user,int $book,string $code): array
    {
        $sql=file_get_contents(__DIR__.'/../../database/ranking/evidence.sql');
        if ($sql===false) throw new \RuntimeException('Ranking SQL unavailable');
        return $this->strategy->calculate($this->db->fetchAllAssociative($sql,['user'=>$user,'book'=>$book]),$code);
    }
    private function versionId(string $code,string $now): int
    {
        $parameters=RankingPolicy::bindings($code)['parameters'];
        $this->db->executeStatement('INSERT INTO ranking_version(code,parameters,created_at) VALUES(?,?,?) ON CONFLICT(code) DO NOTHING',[$code,$parameters,$now]);
        $version=$this->db->fetchAssociative('SELECT id,parameters FROM ranking_version WHERE code=?',[$code]);
        if ($version['parameters']!==$parameters) throw new \LogicException('Ranking version parameters changed');
        return (int)$version['id'];
    }
    private function store(int $user,int $book,int $version,array $r,string $now): void
    {
        $this->db->executeStatement('DELETE FROM ranking_snapshot WHERE user_id=? AND book_id=? AND ranking_version_id=?',[$user,$book,$version]);
        if ($r['attempted']) $this->db->insert('ranking_snapshot',['user_id'=>$user,'book_id'=>$book,'ranking_version_id'=>$version,'score'=>$r['score'],'qualified'=>(int)$r['qualified'],'calculated_at'=>$now]);
    }
    /** Same DBAL connection/outer transaction as the quiz mutation. */
    public function afterQuizMutation(int $user,int $session,callable $mutation): void
    {
        SqliteWrite::run($this->db,function () use ($user,$session,$mutation) {
            $mutation();
            $book=$this->db->fetchOne("SELECT a.book_id FROM quiz_session s JOIN topic t ON t.id=s.topic_id JOIN macro_area a ON a.id=t.macro_area_id JOIN book b ON b.id=a.book_id AND b.status='published' WHERE s.id=? AND s.user_id=? AND s.mode='competitive'",[$session,$user]);
            if ($book===false) return;
            $code=RankingPolicy::active($this->db);$now=gmdate('Y-m-d\TH:i:s\Z');
            $this->store($user,(int)$book,$this->versionId($code,$now),$this->calculateFor($user,(int)$book,$code),$now);
        });
    }
    private function rebuildFor(int $book,string $code,int $id,string $now): int
    {
        if (!$this->db->fetchOne("SELECT id FROM book WHERE id=? AND status='published'",[$book])) throw new \DomainException('Published book required');
        $this->db->executeStatement('DELETE FROM ranking_snapshot WHERE book_id=? AND ranking_version_id=?',[$book,$id]);
        $users=$this->db->fetchFirstColumn("SELECT DISTINCT s.user_id FROM quiz_session s JOIN topic t ON t.id=s.topic_id JOIN macro_area a ON a.id=t.macro_area_id WHERE a.book_id=? AND s.mode='competitive'",[$book]);
        $count=0;
        foreach ($users as $user) {
            $r=$this->calculateFor((int)$user,$book,$code);
            if (!$r['attempted']) continue;
            $this->db->insert('ranking_snapshot',['user_id'=>$user,'book_id'=>$book,'ranking_version_id'=>$id,'score'=>$r['score'],'qualified'=>(int)$r['qualified'],'calculated_at'=>$now]);
            $count++;
        }
        return $count;
    }
    public function rebuild(int $book): int
    {
        return SqliteWrite::run($this->db,function () use ($book) {
            $code=RankingPolicy::active($this->db);$now=gmdate('Y-m-d\TH:i:s\Z');
            return $this->rebuildFor($book,$code,$this->versionId($code,$now),$now);
        });
    }
    /** Rebuild every published book under a writer lock, then switch the active policy atomically. */
    public function activate(string $code): array
    {
        LocalRanking::parameters($code);
        return SqliteWrite::run($this->db,function()use($code){
            $previous=RankingPolicy::active($this->db);$now=gmdate('Y-m-d\TH:i:s\Z');
            $id=$this->versionId($code,$now);$books=$this->db->fetchFirstColumn("SELECT id FROM book WHERE status='published' ORDER BY id");$count=0;
            foreach($books as $book)$count+=$this->rebuildFor((int)$book,$code,$id,$now);
            $this->db->update('ranking_policy',['code'=>$code],['id'=>1]);
            return ['previous'=>$previous,'active'=>$code,'books'=>count($books),'snapshots'=>$count];
        });
    }
}
