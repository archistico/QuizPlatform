<?php
declare(strict_types=1);
mt_srand(20261213);
function u():float{return mt_rand()/mt_getrandmax();}
function p(float $a,float $d):float{return .25+.75/(1+exp($d-$a));}
function avg(array $v):float{return array_sum($v)/count($v);}
function estimate(array $rows,bool $cold=false):array{
 $ll=[];$values=[];for($a=-4;$a<=4;$a+=.25){$l=-$a*$a/(2*1.5**2);foreach($rows as [$d,$ok]){$q=p($a,$cold?0:$d);$l+=log($ok?$q:1-$q);} $ll[]=$l;$values[]=avg(array_map(fn($d)=>p($a,$d),[-2,-1,0,1,2]));}
 $max=max($ll);$weights=array_map(fn($x)=>exp($x-$max),$ll);$sum=array_sum($weights);$mu=0;$sq=0;foreach($values as $i=>$v){$w=$weights[$i]/$sum;$mu+=$w*$v;$sq+=$w*$v*$v;}return [100*$mu,100*sqrt(max(0,$sq-$mu*$mu))];
}
function score(array $stats,float $w,int $k,float $z=.5):float{return avg(array_map(fn($r)=>max(25,$r[0]-$z*$r[1])*(1-$w*$k/($r[2]+$k)),$stats));}
function stats(array $areas,bool $cold=false):array{return array_map(fn($r)=>[...estimate($r,$cold),count($r)],$areas);}
function gather(array $catalog,array $ability,string $policy,int $quota):array{
 $areas=[];foreach($catalog as $a=>$topics){$order=array_keys($topics);shuffle($order);if($policy==='easy')usort($order,fn($i,$j)=>$topics[$i][0]<=>$topics[$j][0]);$rows=[];foreach($order as $i){$items=$topics[$i][1];shuffle($items);foreach($items as [$d,$e]){if(count($rows)>=$quota)break 2;$rows[]=[$e,(int)(u()<p($ability[$a],$d))];}}$areas[$a]=$rows;}return $areas;
}
function add(?array &$arr,string $key,float $x):void{$arr[$key][]=$x;}
$topics=json_decode(file_get_contents(__DIR__.'/../evidence/topics.json'),true,512,JSON_THROW_ON_ERROR);
$trials=500;$grid=[];foreach([0,.1,.2,.3] as $w)foreach([5,10,20,40] as $k)$grid["w{$w}_k{$k}"]=[$w,$k];$out=[];$samples=[];$checks=0;
for($t=0;$t<$trials;$t++){
 $catalog=[];foreach($topics as $topic){$d=4*u()-2;$items=[];for($j=0;$j<$topic['count'];$j++){$actual=$d+1.4*u()-.7;$items[]=[$actual,$actual+(.8*u()-.4)];}$catalog[$topic['area']][]=[$d,$items];}
 $expert=[1=>2.2,2=>2.2,3=>2.2];$medium=[1=>-.7,2=>-.7,3=>-.7];$weak=[1=>1.4,2=>1.4,3=>-2.6];$opportunist=[1=>.8,2=>.8,3=>.8];
 $e=stats(gather($catalog,$expert,'random',30));$m=stats(gather($catalog,$medium,'random',1000));$o=stats(gather($catalog,$opportunist,'easy',100));$q=stats(gather($catalog,$expert,'random',20));$q2=stats(gather($catalog,$expert,'random',20));$qe=stats(gather($catalog,$opportunist,'random',20));
 $all=gather($catalog,$weak,'easy',1000);$short=$all;$short[3]=array_slice($all[3],0,20);$before=stats($short);$after=stats($all);
 foreach($grid as $key=>[$w,$k]){add($out[$key],'expert_over_active',score($e,$w,$k)>score($m,$w,$k)?1:0);add($out[$key],'expert_over_easy',score($e,$w,$k)>score($o,$w,$k)?1:0);$gain=score($before,$w,$k)-score($after,$w,$k);add($out[$key],'omission_gain',$gain);add($out[$key],'omission_positive',$gain>0?1:0);add($out[$key],'repeat_abs_delta',abs(score($q,$w,$k)-score($q2,$w,$k)));add($out[$key],'assigned_expert_over_medium',score($q,$w,$k)>score($qe,$w,$k)?1:0);$checks+=6;}
 // Fixed assigned sample, cold start vs estimated difficulty: distinct random draws, potentially overlapping items.
 $raw=gather($catalog,$expert,'random',20);$raw2=gather($catalog,$opportunist,'random',20);$cold=score(stats($raw,true),.2,10);$cold2=score(stats($raw2,true),.2,10);add($samples,'cold_expert_win',$cold>$cold2?1:0);add($samples,'calibrated_expert_win',score(stats($raw),.2,10)>score(stats($raw2),.2,10)?1:0);
}
foreach($out as &$r)foreach($r as &$v)$v=round(avg($v),4);unset($r,$v);foreach($samples as &$v)$v=round(avg($v),4);unset($v);
$result=['seed'=>20261213,'trials'=>$trials,'parameter_sets'=>count($grid),'comparisons'=>$checks,'grid'=>$out,'cold_start'=>$samples,'limitations'=>'Synthetic difficulty; bounded uniform error, not empirical calibration. Random sample repeats may overlap. Quota sample may truncate a topic; operational session contract not tested. Paired omission uses same responses.'];
$json=json_encode($result,JSON_PRETTY_PRINT|JSON_UNESCAPED_UNICODE|JSON_THROW_ON_ERROR).PHP_EOL;file_put_contents(__DIR__.'/../evidence/simulation-r03a3.json',$json);echo $json;
