<?php
declare(strict_types=1);
mt_srand(20261212);
function u():float{return mt_rand()/mt_getrandmax();}
function p(float $a,float $d):float{return .25+.75/(1+exp($d-$a));}
function mean(array $a):float{return array_sum($a)/count($a);}
function hierarchical(array $areas):float{return mean(array_map('mean',$areas));}
$topics=json_decode(file_get_contents(__DIR__.'/../evidence/topics.json'),true,512,JSON_THROW_ON_ERROR);
$profiles=['Occasionale'=>[2.2,1,'random'],'Specialista'=>[2.2,4,'specialist'],'Esperto diffuso'=>[2.2,30,'random'],'Mediocre attivo'=>[-.7,100,'random'],'Preparato occasionale'=>[1.4,10,'random'],'Casuale'=>[-100,100,'random'],'Esperto completo'=>[3,100,'random'],'Selezione facile'=>[.8,12,'easy'],'Selezione facile estesa'=>[.8,30,'easy'],'Selezione facile esperta'=>[2.2,12,'easy'],'Eterogeneo completo'=>[1.4,100,'weak'],'Eterogeneo selettivo'=>[1.4,30,'weakavoid']];
$grid=range(-4,4,.25);$trials=250;$all=[];$sessions=0;$checks=0;$calErr=0;$calN=0;$omission=[];
// Posterior conservative estimate on common difficulty anchors; known guessing floor.
function posterior(array $ll,array $grid):float{
 $weights=[];foreach($grid as $j=>$a)$weights[]=($ll[$j]??0)-$a*$a/(2*1.5**2);$max=max($weights);$weights=array_map(fn($x)=>exp($x-$max),$weights);$sum=array_sum($weights);$mu=0;$sq=0;
 foreach($grid as $j=>$a){$v=mean(array_map(fn($d)=>p($a,$d),[-2,-1,0,1,2]));$w=$weights[$j]/$sum;$mu+=$w*$v;$sq+=$w*$v*$v;}
 return 100*max(.25,$mu-.5*sqrt(max(0,$sq-$mu*$mu)));
}
function metrics(array $rows,array $grid):array{
 $r02=[];$low=[];$logs=[];$oracle=[];$n=0;$c=0;$covered=0;$active=[];$areaN=[];$areaM=[];$areaTopics=[];
 foreach($rows as $r){$a=$r['area'];$x=$r['n'];$y=$r['c'];$m=$r['count'];$n+=$x;$c+=$y;$areaN[$a]=($areaN[$a]??0)+$x;$areaM[$a]=($areaM[$a]??0)+$m;if($x){$covered++;$active[$a]=1;$areaTopics[$a]=($areaTopics[$a]??0)+1;}$k=5*(1-$x/$m);$r02[$a][]=100*($y+.5*$k)/($x+$k);$low[$a][]=100*($y+.25*($m-$x))/$m;
 if(!isset($logs[$a])){$logs[$a]=array_fill(0,count($grid),0.);$oracle[$a]=$logs[$a];}
 foreach($r['results'] as [$item,$ok]){foreach($grid as $j=>$ability){$q=p($ability,$item[1]);$z=p($ability,$item[0]);$logs[$a][$j]+=log($ok?$q:1-$q);$oracle[$a][$j]+=log($ok?$z:1-$z);}}
 }
 $est=[];$truth=[];$hybrid=[];$local=[];foreach($logs as $a=>$ll){$est[$a]=posterior($ll,$grid);$truth[$a]=posterior($oracle[$a],$grid);$local[$a]=$est[$a]*(.8+.2*$areaN[$a]/($areaN[$a]+10));$coverage=$areaN[$a]/$areaM[$a];$hybrid[$a]=25+($est[$a]-25)*sqrt($coverage);}
 return ['n'=>$n,'topics'=>$covered,'accuracy'=>$n?100*$c/$n:0,'r02'=>hierarchical($r02),'coverage25'=>hierarchical($low),'irt'=>mean($est),'irt_oracle'=>mean($truth),'hybrid'=>mean($hybrid),'new_global'=>mean($est)*(.8+.2*$n/($n+30)),'new_local'=>mean($local),'qualified'=>count(array_filter($areaN,fn($v)=>$v>=20))===3&&count(array_filter($areaTopics,fn($v)=>$v>=2))===3,'eligible'=>$n>=30&&$covered>=6&&count($active)===count($r02)];
}
for($trial=0;$trial<$trials;$trial++){
 $base=[];foreach($topics as $t){$d=4*u()-2;$items=[];for($j=0;$j<$t['count'];$j++){$actual=$d+1.4*u()-.7;$c=0;for($h=0;$h<80;$h++)$c+=(int)(u()<p(0,$actual));$q=max(.27,min(.98,($c+2)/84));$s=($q-.25)/.75;$estimated=max(-4,min(4,log((1-$s)/$s)));$calErr+=abs($actual-$estimated);$calN++;$items[]=[$actual,$estimated];}$base[]=$t+['difficulty'=>$d,'items'=>$items,'n'=>0,'c'=>0,'results'=>[]];}
 foreach($profiles as $name=>[$ability,$budget,$policy]){
  $rows=$base;$order=array_keys($rows);shuffle($order);if($policy==='easy')usort($order,fn($i,$j)=>$rows[$i]['difficulty']<=>$rows[$j]['difficulty']);if($policy==='specialist')$order=array_slice(array_values(array_filter($order,fn($i)=>$rows[$i]['area']===1)),0,3);
  if($policy==='weakavoid')usort($order,fn($i,$j)=>($rows[$i]['area']===3)<=>($rows[$j]['area']===3));
  foreach($order as $i)shuffle($rows[$i]['items']);
  while($budget-->0){$available=array_values(array_filter($order,fn($i)=>$rows[$i]['n']<$rows[$i]['count']));if(!$available)break;$i=in_array($policy,['easy','weakavoid'],true)?$available[0]:$available[mt_rand(0,count($available)-1)];$r=&$rows[$i];$size=min(10,$r['count']-$r['n']);$sessions++;
   for($j=0;$j<$size;$j++){$item=$r['items'][$r['n']++];$a=$ability-((in_array($policy,['weak','weakavoid'],true)&&$r['area']===3)?4:0);$ok=(int)(u()<p($a,$item[0]));$r['c']+=$ok;$r['results'][]=[$item,$ok];}unset($r);
  }
  foreach($rows as $r){if($r['n']>$r['count']||$r['c']>$r['n']||count($r['results'])!==$r['n'])throw new RuntimeException('capacity');$checks++;}
  $all[$name][]=metrics($rows,$grid);
 }
 // Paired counterfactual: both eligible, two weak-area topics completed before stopping.
 $rows=$base;$weakFirst=0;foreach($rows as &$r){if($r['area']===3&&$weakFirst>=2)continue;if($r['area']===3)$weakFirst++;foreach($r['items'] as $item){$ok=(int)(u()<p($r['area']===3?-2.6:1.4,$item[0]));$r['n']++;$r['c']+=$ok;$r['results'][]=[$item,$ok];}}unset($r);$before=metrics($rows,$grid);
 foreach($rows as &$r){if($r['area']!==3||$r['n']>0)continue;foreach($r['items'] as $item){$ok=(int)(u()<p(-2.6,$item[0]));$r['n']++;$r['c']+=$ok;$r['results'][]=[$item,$ok];}}unset($r);$after=metrics($rows,$grid);
 if(!$before['qualified']||!$after['qualified'])throw new RuntimeException('paired eligibility');foreach(['r02','coverage25','irt','hybrid','new_global','new_local'] as $key){$omission[$key]['gain_if_omit'][]=$before[$key]-$after[$key];}
}
$summary=[];foreach($all as $name=>$rows)foreach(array_keys($rows[0]) as $key)$summary[$name][$key]=round(mean(array_column($rows,$key)),3);
$comparisons=[];foreach(['accuracy','r02','coverage25','irt','irt_oracle','hybrid','new_global','new_local'] as $key)foreach(['Mediocre attivo','Selezione facile','Selezione facile estesa','Selezione facile esperta'] as $other){$wins=0;$pairs=0;foreach($all['Esperto diffuso'] as $i=>$a){$b=$all[$other][$i];if(!$a['qualified']||!$b['qualified'])continue;$pairs++;$wins+=(int)($a[$key]>$b[$key]);}$comparisons[$key][$other]=['wins'=>$wins,'pairs'=>$pairs,'rate'=>$pairs?round(100*$wins/$pairs,2):null];}
foreach($omission as $key=>$v)$omission[$key]=['mean_gain'=>round(mean($v['gain_if_omit']),3),'positive'=>count(array_filter($v['gain_if_omit'],fn($x)=>$x>0)),'trials'=>$trials,'note'=>'Both eligible; two weak-area topics completed before stopping; same responses on shared items.'];
$out=['seed'=>20261212,'trials'=>$trials,'players'=>$trials*count($profiles),'sessions'=>$sessions,'checks'=>$checks,'calibration_items'=>$calN,'calibration_responses'=>$calN*80,'difficulty_mae'=>round($calErr/$calN,4),'summary'=>$summary,'comparisons'=>$comparisons,'omission'=>$omission];
if(count($topics)!==43||array_sum(array_column($topics,'count'))!==501||$summary['Occasionale']['eligible']!=0||$summary['Esperto completo']['n']!=501)throw new RuntimeException('baseline invariant');
$json=json_encode($out,JSON_PRETTY_PRINT|JSON_UNESCAPED_UNICODE|JSON_THROW_ON_ERROR).PHP_EOL;file_put_contents(__DIR__.'/../evidence/simulation-r03a2.json',$json);echo $json;
