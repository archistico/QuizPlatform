<?php
declare(strict_types=1);
require __DIR__.'/../src/Ranking/LocalRanking.php';
use App\Ranking\LocalRanking as R;
$r=new R();$v=R::ADAPTIVE_CODE;$n=0;
function check(bool $ok,string $label):void{global $n;if(!$ok)throw new RuntimeException($label);$n++;echo "PASS $label\n";}
function row(int $m,int $n,int $t=1,int $a=1):array{return ['area_id'=>$a,'topic_id'=>$t,'available'=>$m,'attempted'=>$n,'correct'=>$n];}
check(!$r->calculate([row(10,10)])['qualified'],'v1 short book still blocked');
$x=$r->calculate([row(10,10)],$v);check($x['qualified']&&$x['level']==='platinum'&&$x['areas'][1]['requiredQuestions']===10&&$x['areas'][1]['requiredTopics']===1,'short book adaptive');
check(!$r->calculate([row(10,9)],$v)['qualified'],'short book incomplete');
check($r->calculate([row(483,20)],$v)['qualified'],'single large topic');
check(!$r->calculate([row(483,19)],$v)['qualified'],'large area incomplete');
check(!$r->calculate([row(100,20),row(100,0,2)],$v)['qualified'],'two available topics still required');
check($r->calculate([row(100,19),row(100,1,2)],$v)['qualified'],'two topics represented');
check(!$r->calculate([row(10,10),['area_id'=>2,'topic_id'=>null,'available'=>0,'attempted'=>0,'correct'=>0]],$v)['qualified'],'empty area blocks');
check(!$r->calculate([],$v)['qualified'],'empty book blocks');
check($r->calculate([row(10,10)],$v)['score']===$r->calculate([row(10,10)])['score'],'score unchanged');
check(R::topicRequired(1370,$v)===38&&R::topicRequired(1370,R::CODE)===10,'large topic rule');
for($m=0;$m<=10000;$m++)if(R::topicRequired($m,$v)!==min($m,max(10,(int)ceil(sqrt($m)))))throw new RuntimeException('threshold '.$m);
check(true,'10001 threshold cases');
check(R::topicRequired(PHP_INT_MAX,$v)===3037000500,'integer overflow guard on 64-bit');
try{R::parameters('unknown');check(false,'unknown policy');}catch(InvalidArgumentException){check(true,'unknown policy rejected');}
echo "$n/$n checks passed\n";
