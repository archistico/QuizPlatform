<?php
declare(strict_types=1);
// R01: deterministic synthetic comparison, not calibrated psychometrics.
$topics=json_decode(file_get_contents(__DIR__.'/../evidence/topics.json'),true,512,JSON_THROW_ON_ERROR);
function bayes(int $c,int $n,float $k=20):float{return 100*($c+$k*.5)/($n+$k);}
function wilson(int $c,int $n):float{if(!$n)return 0; $p=$c/$n;$z=1.96;return 100*($p+$z*$z/(2*$n)-$z*sqrt(($p*(1-$p)+$z*$z/(4*$n))/$n))/(1+$z*$z/$n);}
function score(array $rows):array{
 $c=array_sum(array_column($rows,'c'));$n=array_sum(array_column($rows,'n'));
 $areas=[];foreach($rows as $r){$areas[$r['area']][]=bayes($r['c'],$r['n'],5);}
 $balanced=array_sum(array_map(fn($a)=>array_sum($a)/count($a),$areas))/count($areas);
 $covered=count(array_filter($rows,fn($r)=>$r['n']>0));$active=count(array_unique(array_column(array_filter($rows,fn($r)=>$r['n']>0),'area')));
 return ['n'=>$n,'c'=>$c,'topics'=>$covered,'areas'=>$active,'accuracy'=>$n?100*$c/$n:0,'bayes'=>bayes($c,$n),'wilson'=>wilson($c,$n),'balanced'=>$balanced,'eligible'=>$n>=30&&$covered>=6&&$active===3];
}
$profiles=[ 'Occasionale perfetto'=>[1,1.0,10], 'Specialista'=>[3,1.0,100], 'Esperto diffuso'=>[43,.9,300], 'Molto attivo medio'=>[43,.6,501], 'Preparato diffuso'=>[43,.85,100], 'Casuale'=>[43,.25,501], 'Esperto completo'=>[43,.95,501], 'Nuovo'=>[0,0,0], 'Solo temi facili'=>[6,1.0,60] ];
$results=[];
foreach($profiles as $name=>[$limit,$accuracy,$budget]){
 $rows=array_map(fn($t)=>['area'=>$t['area'],'capacity'=>$t['count'],'n'=>0,'c'=>0],$topics);
 // Interleave macroareas for broad profiles, concentrate first topics for specialists.
 $indices=array_keys($rows);if($limit===43||$name==='Solo temi facili'){$groups=[];foreach($indices as $i)$groups[$rows[$i]['area']][]=$i;$indices=[];while(array_sum(array_map('count',$groups))){foreach($groups as &$g)if($g)$indices[]=array_shift($g);unset($g);}}
 $indices=array_slice($indices,0,$limit);$remaining=$budget;
 while($remaining>0){$changed=false;foreach($indices as $i){if($rows[$i]['n']<$rows[$i]['capacity']&&$remaining){$rows[$i]['n']++;$remaining--;$changed=true;}}if(!$changed)break;}
 // Deterministic cumulative allocation avoids per-topic rounding inflation.
 $seen=0;$correct=0;foreach($rows as &$r){$seen+=$r['n'];$target=(int)round($seen*$accuracy);$r['c']=$target-$correct;$correct=$target;}unset($r);
 $results[$name]=score($rows);
}
function check(bool $ok,string $label):void{if(!$ok)throw new RuntimeException($label);echo "PASS $label\n";}
check(count($topics)===43,'43 topics');check(array_sum(array_column($topics,'count'))===501,'501 questions');check(!$results['Occasionale perfetto']['eligible'],'10 perfect answers not eligible');check(!$results['Specialista']['eligible'],'specialist not general eligible');check($results['Esperto diffuso']['balanced']>$results['Molto attivo medio']['balanced'],'broad expert above high-volume mediocre');check($results['Esperto diffuso']['balanced']>$results['Solo temi facili']['balanced'],'broad expert above narrow perfect');check($results['Esperto completo']['balanced']>$results['Esperto diffuso']['balanced'],'complete expert above broad expert');check(!$results['Nuovo']['eligible'],'new account not ranked');
foreach($results as $name=>$r){printf("%-25s %3d %3d %2d %2d %6.2f %6.2f %6.2f %6.2f %s\n",$name,$r['n'],$r['c'],$r['topics'],$r['areas'],$r['accuracy'],$r['bayes'],$r['wilson'],$r['balanced'],$r['eligible']?'YES':'NO');}
file_put_contents(__DIR__.'/../evidence/simulation.json',json_encode($results,JSON_PRETTY_PRINT|JSON_UNESCAPED_UNICODE|JSON_THROW_ON_ERROR));
