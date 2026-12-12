<?php
declare(strict_types=1);
require __DIR__.'/../src/Editorial/RevisionInput.php';
use App\Editorial\RevisionInput;
$n=0;
function check(bool $ok,string $label): void {global $n;if(!$ok)throw new RuntimeException($label);echo "PASS $label\n";$n++;}
function reject(array $options,int $correct,string $label): void {try{RevisionInput::validate('Q','',$options,$correct);}catch(DomainException){check(true,$label);return;}throw new RuntimeException($label);}
$options=fn(int $count)=>array_map(fn($i)=>"Alternativa $i",range(1,$count));
foreach([2,10,11,15,50] as $count){$o=$options($count);$v=RevisionInput::validate(' Q ',' E ',$o,$count);check($v===['prompt'=>'Q','explanation'=>'E','options'=>$o,'correct'=>$count],"accept $count and last solution");}
$o=$options(15);$chosen=$o[14];array_unshift($o,array_pop($o));$v=RevisionInput::validate('Q','',$o,1);check($v['options'][$v['correct']-1]===$chosen,'reordered solution');
reject([],1,'zero options');reject(['A'],1,'one option');reject($options(51),1,'51 distinct options rejected');reject($options(15),0,'no solution');reject($options(15),16,'solution outside range');reject(['A',' A '],1,'duplicate after trim');reject(['A',' '],1,'blank option');reject(['A',['B']],1,'nested value');reject([1=>'A',2=>'B'],1,'non-list positions');reject(['A',str_repeat('x',16001)],1,'length limit');
check(RevisionInput::MIN_OPTIONS===2&&RevisionInput::MAX_OPTIONS===50,'shared boundaries');
echo "$n/$n checks passed\n";
