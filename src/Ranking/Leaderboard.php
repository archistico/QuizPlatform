<?php
declare(strict_types=1);
namespace App\Ranking;
use Doctrine\DBAL\Connection;
final class Leaderboard
{
    public function __construct(private Connection $db,private RankingEngine $engine) {}
    private function query(string $file,array $params): array
    {
        $sql=file_get_contents(__DIR__.'/../../database/ranking/'.$file.'.sql');
        if($sql===false) throw new \RuntimeException('Ranking SQL unavailable');
        return $this->db->fetchAllAssociative($sql,$params);
    }
    public function book(int $book): array {return $this->db->transactional(fn()=> $this->query('book-board',['book'=>$book]+RankingPolicy::bindings(RankingPolicy::active($this->db))));}
    public function topic(int $book,int $topic): array {return $this->db->transactional(fn()=> $this->query('topic-board',['book'=>$book,'topic'=>$topic,'version'=>RankingPolicy::active($this->db)]));}
    /** Full rank, fixed-size page and personal neighbourhood, without exposing user IDs. */
    public function detail(int $book,?int $topic,?int $viewer,string $requestedPage): array
    {
        return $this->db->transactional(fn()=> $this->readDetail($book,$topic,$viewer,$requestedPage));
    }
    private function readDetail(int $book,?int $topic,?int $viewer,string $requestedPage): array
    {
        $code=RankingPolicy::active($this->db);
        $file=$topic===null?'book-board':'topic-board';
        $source=file_get_contents(__DIR__.'/../../database/ranking/'.$file.'.sql');
        $suffix=file_get_contents(__DIR__.'/../../database/ranking/board-detail.sql');
        if($source===false||$suffix===false||!str_contains($source,"\n-- public preview\n")) throw new \RuntimeException('Ranking detail SQL unavailable');
        $params=['book'=>$book,'viewer'=>$viewer??0,'page'=>min(2147483647,max(1,(int)$requestedPage)),'mine_page'=>(int)($requestedPage==='mine')];
        if($topic===null) $params+=RankingPolicy::bindings($code);
        else $params+=['topic'=>$topic,'version'=>$code];
        $raw=$this->db->fetchAllAssociative(explode("\n-- public preview\n",$source,2)[0]."\n".$suffix,$params);
        $first=$raw[0];$rows=[];$nearby=[];$mine=null;$outside=false;$previousTie=false;$nextTie=false;
        foreach($raw as $row){
            if($row['row_no']===null)continue;
            $item=['position'=>(int)$row['position'],'nickname'=>$row['nickname'],'score'=>(float)$row['score'],'precision'=>(int)$row['precision'],'is_me'=>(bool)$row['is_me'],'attempted'=>$row['attempted']===null?null:(int)$row['attempted']];
            if($row['on_page'])$rows[]=$item;
            if($row['nearby']){$nearby[]=$item;$outside=$outside||!$row['on_page'];}
            if($row['is_me'])$mine=$item;
            $previousTie=$previousTie||(bool)$row['tie_from_previous'];$nextTie=$nextTie||(bool)$row['tie_to_next'];
        }
        return ['total'=>(int)$first['total'],'page'=>(int)$first['page'],'pages'=>(int)$first['pages'],'rows'=>$rows,'mine'=>$mine,
            'nearby'=>$outside?$nearby:[],'tie_previous'=>$previousTie,'tie_next'=>$nextTie,
            'my_page'=>$first['my_row']===null?null:intdiv((int)$first['my_row']-1,25)+1];
    }
    /** Both queries see the same SQLite read snapshot. */
    public function context(RankingCenter $center,int $book,?int $topic,?int $viewer,string $page): ?array
    {
        return $this->db->transactional(function()use($center,$book,$topic,$viewer,$page){
            $info=$center->board($book,$topic,$viewer);
            return $info===null?null:['info'=>$info,'detail'=>$this->detail($book,$topic,$viewer,$page)];
        });
    }
    public function journey(int $user,int $book): array
    {
        return $this->db->transactional(function()use($user,$book){
            $result=$this->engine->calculate($user,$book);
            $names=$this->db->fetchAllAssociative('SELECT id,title FROM macro_area WHERE book_id=? ORDER BY position',[$book]);
            foreach($names as &$area){$area['progress']=$result['areas'][(int)$area['id']]??null;}unset($area);
            return ['result'=>$result,'areas'=>$names];
        });
    }
}
