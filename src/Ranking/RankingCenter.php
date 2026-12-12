<?php
declare(strict_types=1);
namespace App\Ranking;
use Doctrine\DBAL\Connection;

/** Read-only directory of public boards; the ranking formula and snapshot policy remain unchanged. */
final class RankingCenter
{
    public function __construct(private Connection $db) {}
    public function rows(?int $viewer, ?\DateTimeImmutable $now=null): array
    {
        return $this->db->transactional(fn()=> $this->read($viewer,$now,[]));
    }
    public function board(int $book,?int $topic,?int $viewer): ?array
    {
        return $this->db->transactional(fn()=> $this->read($viewer,null,['selected_book'=>$book,'selected_topic'=>$topic??0])[0]??null);
    }
    private function read(?int $viewer,?\DateTimeImmutable $now,array $selection): array
    {
        $now ??= new \DateTimeImmutable('now',new \DateTimeZone('UTC'));
        $now=$now->setTimezone(new \DateTimeZone('UTC'));
        $format='Y-m-d\TH:i:s\Z';
        $sql=file_get_contents(__DIR__.'/../../database/ranking/center.sql');
        if($sql===false) throw new \RuntimeException('Ranking center SQL unavailable');
        if($selection)$sql.=' WHERE b.book_id=CAST(:selected_book AS INTEGER) AND b.topic_id=CAST(:selected_topic AS INTEGER)';
        return $this->db->fetchAllAssociative($sql,[
            'viewer'=>$viewer??0,
            'now'=>$now->format($format),'day'=>$now->modify('-24 hours')->format($format),'week'=>$now->modify('-7 days')->format($format),
        ]+RankingPolicy::bindings(RankingPolicy::active($this->db))+$selection);
    }
}
