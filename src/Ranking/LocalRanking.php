<?php
declare(strict_types=1);
namespace App\Ranking;

/** Cold-start heuristic, not a calibrated probability or psychometric estimate. */
final class LocalRanking
{
    public const CODE = 'local-cold-v1';
    public const PARAMETERS = ['w'=>0.2,'k'=>10,'minQuestions'=>20,'minTopics'=>2,'areaWeight'=>'equal','precisionDigits'=>6,'retiredEvidence'=>'exclude','emptyArea'=>'block'];

    public const ADAPTIVE_CODE = 'local-cold-v2';
    public const ADAPTIVE_PARAMETERS = ['w'=>0.2,'k'=>10,'minQuestions'=>20,'minTopics'=>2,'areaWeight'=>'equal','precisionDigits'=>6,'retiredEvidence'=>'exclude','emptyArea'=>'block','areaThreshold'=>'bounded','topicThreshold'=>'ceil-sqrt-min10'];

    public static function parameters(string $code): array
    {
        return match($code) {self::CODE=>self::PARAMETERS,self::ADAPTIVE_CODE=>self::ADAPTIVE_PARAMETERS,default=>throw new \InvalidArgumentException('Unknown ranking version')};
    }
    public static function topicRequired(int $available,string $code): int
    {
        self::parameters($code);
        if($available<0) throw new \InvalidArgumentException('Negative availability');
        if($available<=10 || $code===self::CODE) return min(10,$available);
        // Binary search using ceil(M/n), without floating-point sqrt or overflow.
        $lo=10;$hi=$available;
        while($lo<$hi){$mid=$lo+intdiv($hi-$lo,2);$q=intdiv($available,$mid)+(int)($available%$mid!==0);if($mid >= $q)$hi=$mid;else $lo=$mid+1;}
        return $lo;
    }
    public function calculate(array $rows,string $code=self::CODE): array
    {
        self::parameters($code);
        $areas=[]; $seen=[];
        foreach ($rows as $row) {
            $a=(int)$row['area_id']; $t=$row['topic_id']===null?null:(int)$row['topic_id'];
            $m=(int)$row['available']; $n=(int)$row['attempted']; $c=(int)$row['correct'];
            if ($a<1 || $c<0 || $n<$c || $m<$n || ($t===null && $m!==0) || isset($seen[$a.':'.$t])) throw new \InvalidArgumentException('Invalid ranking evidence');
            $seen[$a.':'.$t]=true;
            $areas[$a]??=['available'=>0,'attempted'=>0,'correct'=>0,'topics'=>0,'availableTopics'=>0];
            $areas[$a]['available']+=$m; $areas[$a]['attempted']+=$n; $areas[$a]['correct']+=$c;
            $areas[$a]['topics']+=(int)($n>0); $areas[$a]['availableTopics']+=(int)($m>0);
        }
        $qualified=count($areas)>0; $sum=0.0; $total=0; $silver=$gold=$platinum=true;
        foreach ($areas as &$a) {
            $n=$a['attempted']; $m=$a['available']; $total+=$n;
            $a['competence']=$n?100*$a['correct']/$n:null;
            $a['reliability']=$n/($n+self::PARAMETERS['k']);
            $a['score']=$n?$a['competence']*(1-self::PARAMETERS['w']*(1-$a['reliability'])):null;
            $adaptive=$code===self::ADAPTIVE_CODE;
            $a['requiredQuestions']=$adaptive?min(self::PARAMETERS['minQuestions'],$m):self::PARAMETERS['minQuestions'];
            $a['requiredTopics']=$adaptive?min(self::PARAMETERS['minTopics'],$a['availableTopics']):self::PARAMETERS['minTopics'];
            $a['qualifiable']=$m>0 && $a['availableTopics']>0 && $m>=$a['requiredQuestions'] && $a['availableTopics']>=$a['requiredTopics'];
            $a['qualified']=$a['qualifiable'] && $n>=$a['requiredQuestions'] && $a['topics']>=$a['requiredTopics'];
            $qualified=$qualified&&$a['qualified']; $sum+=$a['score']??0;
            $a['coverage']=$m?$n/$m:0;
            $silver=$silver&&$a['coverage']>=.3; $gold=$gold&&$a['coverage']>=.6; $platinum=$platinum&&$m>0&&$n===$m;
        }
        unset($a);
        // Missing areas are zero for provisional internal snapshots, never public ranking.
        $score=count($areas)?round($sum/count($areas),self::PARAMETERS['precisionDigits']):0.0;
        return ['score'=>$score,'qualified'=>$qualified,'attempted'=>$total,'areas'=>$areas,'level'=>!$qualified?'pending':($platinum?'platinum':($gold?'gold':($silver?'silver':'bronze')))];
    }
}
