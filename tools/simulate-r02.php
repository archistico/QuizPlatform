<?php
declare(strict_types=1);
// Synthetic experiment: no difficulty estimate is inferred from the EPUB.
mt_srand(20261211);
$topics=json_decode(file_get_contents(__DIR__.'/../evidence/topics.json'),true,512,JSON_THROW_ON_ERROR);
function u():float{return mt_rand()/mt_getrandmax();}
function prob(float $a,float $d):float{return .25+.75/(1+exp(-($a-$d)));}
function scores(array $rows):array{
 $areas=[];$finite=[];$c=0;$n=0;$covered=0;$active=[];$diff=0;
 foreach($rows as $r){$a=$r['area'];$m=$r['count'];$x=$r['n'];$y=$r['c'];$c+=$y;$n+=$x;$diff+=$r['dtotal'];if($x){$covered++;$active[$a]=true;}
 $areas[$a][]=100*($y+2.5)/($x+5);
 $k=5*(1-$x/$m);$finite[$a][]=100*($y+.5*$k)/($x+$k);
 }
 $mean=fn($groups)=>array_sum(array_map(fn($g)=>array_sum($g)/count($g),$groups))/count($groups);
 return ['n'=>$n,'topics'=>$covered,'accuracy'=>$n?100*$c/$n:0,'bayes'=>100*($c+10)/($n+20),'r01'=>$mean($areas),'finite'=>$mean($finite),'eligible'=>$n>=30&&$covered>=6&&count($active)===count($areas),'difficulty'=>$n?$diff/$n:0];
}
$profiles=[ 'Occasionale'=>[2.2,1,'random'], 'Specialista'=>[2.2,4,'specialist'], 'Esperto diffuso'=>[2.2,30,'random'], 'Mediocre attivo'=>[-.7,100,'random'], 'Preparato occasionale'=>[1.4,10,'random'], 'Casuale'=>[-100,100,'random'], 'Esperto completo'=>[3,100,'random'], 'Selezione facile'=>[.8,12,'easy'], 'Selezione facile estesa'=>[.8,30,'easy'] ];
$all=[];$checks=0;$sessions=0;$counts=[];
for($trial=0;$trial<500;$trial++){
 $base=[];foreach($topics as $t){$d=4*u()-2;$items=[];for($j=0;$j<$t['count'];$j++)$items[]=$d+1.4*u()-.7;$base[]=$t+['difficulty'=>$d,'items'=>$items,'n'=>0,'c'=>0,'dtotal'=>0];}
 foreach($profiles as $name=>[$ability,$budget,$policy]){
  $rows=$base;$order=array_keys($rows);shuffle($order);if($policy==='easy')usort($order,fn($i,$j)=>$rows[$i]['difficulty']<=>$rows[$j]['difficulty']);
  if($policy==='specialist')$order=array_slice(array_values(array_filter($order,fn($i)=>$rows[$i]['area']===1)),0,3);
  foreach($order as $i)shuffle($rows[$i]['items']);
  while($budget>0){$available=array_values(array_filter($order,fn($i)=>$rows[$i]['n']<$rows[$i]['count']));if(!$available)break;
   $i=$policy==='easy'?$available[0]:$available[mt_rand(0,count($available)-1)];$r=&$rows[$i];$size=min(10,$r['count']-$r['n']);
   if($size<1||$size>10)throw new RuntimeException('size');$counts[$size]=($counts[$size]??0)+1;$sessions++;
   for($j=0;$j<$size;$j++){ $d=$r['items'][$r['n']++];$r['dtotal']+=$d;$r['c']+=(int)(u()<prob($ability,$d)); }
   unset($r);$budget--;
  }
  foreach($rows as $r){if($r['n']>$r['count']||$r['c']>$r['n'])throw new RuntimeException('capacity');$checks++;}
  $all[$name][]=scores($rows);
 }
}
$summary=[];foreach($all as $name=>$rows){foreach(['n','topics','accuracy','bayes','r01','finite','difficulty','eligible'] as $key)$summary[$name][$key]=round(array_sum(array_column($rows,$key))/count($rows),3);}
$comparisons=[];foreach(['accuracy','bayes','r01','finite'] as $metric){foreach(['Mediocre attivo','Selezione facile','Selezione facile estesa'] as $other){$wins=0;$eligible=0;foreach($all['Esperto diffuso'] as $i=>$a){$b=$all[$other][$i];if(!$a['eligible']||!$b['eligible'])continue;$eligible++;$wins+=(int)($a[$metric]>$b[$metric]);}$comparisons[$metric][$other]=['wins'=>$wins,'eligible_pairs'=>$eligible,'rate'=>$eligible?round(100*$wins/$eligible,2):null];}}
if(count($topics)!==43||array_sum(array_column($topics,'count'))!==501||$summary['Occasionale']['eligible']!=0||$summary['Esperto completo']['n']!=501||$summary['Casuale']['n']!=501)throw new RuntimeException('invariant');
$out=['seed'=>20261211,'trials'=>500,'players'=>500*count($profiles),'sessions'=>$sessions,'session_sizes'=>$counts,'topic_checks'=>$checks,'summary'=>$summary,'comparisons'=>$comparisons];
file_put_contents(__DIR__.'/../evidence/simulation-r02.json',json_encode($out,JSON_PRETTY_PRINT|JSON_UNESCAPED_UNICODE|JSON_THROW_ON_ERROR));echo json_encode($out,JSON_PRETTY_PRINT|JSON_UNESCAPED_UNICODE|JSON_THROW_ON_ERROR),PHP_EOL;
