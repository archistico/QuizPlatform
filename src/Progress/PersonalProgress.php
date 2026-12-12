<?php
declare(strict_types=1);
namespace App\Progress;
use Doctrine\DBAL\Connection;
use App\Ranking\RankingEngine;
final class PersonalProgress
{
    public function __construct(private Connection $db,private RankingEngine $ranking) {}
    private function query(string $name,array $params): array
    {
        $sql=file_get_contents(__DIR__.'/../../database/progress/'.$name.'.sql');
        if($sql===false) throw new \RuntimeException('Progress SQL unavailable');
        return $this->db->fetchAllAssociative($sql,$params);
    }
    public function book(int $user,int $book): array
    {
        return $this->db->transactional(function()use($user,$book){
            $rows=$this->query('topics',['user'=>$user,'book'=>$book]);
            $total=array_fill_keys(['available','answered','correct','errors','recovered','exposed'],0);
            $areas=[];
            foreach($rows as $row){
                $id=(int)$row['area_id'];
                $areas[$id]??=['title'=>$row['area_title'],'totals'=>array_fill_keys(array_keys($total),0),'topics'=>[]];
                foreach($total as $key=>$v){$total[$key]+=(int)$row[$key];$areas[$id]['totals'][$key]+=(int)$row[$key];}
                $areas[$id]['topics'][]=$row;
            }
            $competitive=$this->ranking->calculate($user,$book);
            foreach($areas as $id=>&$area){$area['competitive']=$competitive['areas'][$id]??null;}unset($area);
            return ['totals'=>$total,'areas'=>$areas,'competitive'=>$competitive];
        });
    }
    public function history(int $user,int $before=PHP_INT_MAX): array
    {
        $rows=$this->query('history',['user'=>$user,'before'=>$before]);
        $more=count($rows)>20;$rows=array_slice($rows,0,20);
        return ['rows'=>$rows,'next'=>$more?(int)$rows[19]['id']:null];
    }
}
