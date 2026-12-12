<?php
declare(strict_types=1);
require __DIR__.'/../src/Editorial/RevisionInput.php';require __DIR__.'/../src/Editorial/EditorialAccess.php';
use App\Editorial\{RevisionInput,EditorialAccess};
$n=0;function check(bool $ok,string $label):void{global $n;if(!$ok)throw new RuntimeException($label);echo 'PASS '.$label.PHP_EOL;$n++;}
foreach([['123','123',true],['123',' 456, 123 ',true],['123','1234',false],['','',false],['123','',false],['ABC','abc',false]] as [$s,$c,$expected])check(EditorialAccess::allowed($s,$c)===$expected,'allowlist '.json_encode([$s,$c]));
$v=RevisionInput::validate(' Test ',' ',[' uno ','due'],2);check($v===['prompt'=>'Test','explanation'=>null,'options'=>['uno','due'],'correct'=>2],'normalization');
foreach([['','',['a','b'],1],['x','',['a'],1],['x','',['a','b'],0],['x','',['a','b'],3],['x','',['a',' '],1],['x','',['a','a'],1],['x','',['a',2],1],['x','',array_map(fn($i)=>(string)$i,range(1,51)),1]] as $args){try{RevisionInput::validate(...$args);throw new RuntimeException('Invalid input accepted');}catch(DomainException){check(true,'reject '.json_encode($args));}}
echo "$n checks passed\n";
