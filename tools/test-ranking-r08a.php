<?php
declare(strict_types=1);
require __DIR__.'/../src/Ranking/LocalRanking.php';
use App\Ranking\LocalRanking;
$r=new LocalRanking(); $checks=0;
function check(bool $ok,string $name):void {global $checks;if(!$ok)throw new RuntimeException($name);$checks++;echo "PASS $name\n";}
function rows(int $n,int $c,int $m=100):array {return array_map(fn($i)=>['area_id'=>intdiv($i,2)+1,'topic_id'=>$i+1,'available'=>$m,'attempted'=>$n,'correct'=>$c],range(0,5));}
function near(float $a,float $b):bool{return abs($a-$b)<.000001;}
check(!$r->calculate([])['qualified'],'empty book');
$x=$r->calculate(rows(10,9));check($x['qualified']&&$x['attempted']===60,'qualification 60');check(near($x['score'],84),'90% at 20 per area');check($x['level']==='bronze','bronze');
check(!$r->calculate(rows(5,5))['qualified'],'30 insufficient');
$y=rows(10,10);$y[1]['attempted']=$y[1]['correct']=0;$y[0]['attempted']=$y[0]['correct']=20;check(!$r->calculate($y)['qualified'],'one topic insufficient');
$y=rows(10,10);$y[4]['attempted']=$y[4]['correct']=$y[5]['attempted']=$y[5]['correct']=0;check(!$r->calculate($y)['qualified'],'missing area');check($r->calculate($y)['areas'][3]['competence']===null,'unobserved not competence zero');
check($r->calculate(rows(15,14,50))['level']==='silver','silver boundary');check($r->calculate(rows(30,25,50))['level']==='gold','gold boundary');check($r->calculate(rows(50,0,50))['level']==='platinum','completion independent of correctness');
check($r->calculate(rows(10,9))['score']>$r->calculate(rows(80,48))['score'],'expert beats volume');
check($r->calculate(rows(10,9))['score']<$r->calculate(rows(20,18))['score'],'equal accuracy more evidence');
check($r->calculate(rows(10,0))['qualified']&&$r->calculate(rows(10,0))['score']===0.0,'beginner admitted');
$y=rows(10,9);$y[]=['area_id'=>4,'topic_id'=>null,'available'=>0,'attempted'=>0,'correct'=>0];check(!$r->calculate($y)['qualified']&&!$r->calculate($y)['areas'][4]['qualifiable'],'empty area blocks');
try{$r->calculate([rows(10,9)[0],rows(10,9)[0]]);check(false,'duplicate');}catch(InvalidArgumentException){check(true,'duplicate rejected');}
try{$r->calculate(rows(10,11));check(false,'invalid');}catch(InvalidArgumentException){check(true,'invalid rejected');}
check($r->calculate(rows(10,9))===$r->calculate(rows(10,9)),'deterministic');
foreach(range(0,100) as $n){$last=-1;foreach(range(0,$n) as $c){$s=$r->calculate(rows($n,$c))['score'];if($s<$last||$s<0||$s>100)throw new RuntimeException('range');$last=$s;}}check(true,'5151 monotonic bounded score cases');
echo "$checks/$checks checks passed\n";
