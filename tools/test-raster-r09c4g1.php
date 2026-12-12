<?php
declare(strict_types=1);
require dirname(__DIR__).'/src/Content/RasterMedia.php';
use App\Content\RasterMedia;
$n=0;function check(bool $ok,string $label):void{global $n;if(!$ok)throw new RuntimeException($label);echo "PASS $label\n";++$n;}
$png=file_get_contents(__DIR__.'/fixtures/media-r09c4g1.png');$jpeg=file_get_contents(__DIR__.'/fixtures/media-r09c4g1.jpg');
foreach([[$png,'image/png',640,180],[$jpeg,'image/jpeg',80,40]] as [$bytes,$mime,$w,$h]){check(RasterMedia::inspect($bytes)===['mime'=>$mime,'width'=>$w,'height'=>$h,'sha256'=>hash('sha256',$bytes)],$mime.' metadata/hash');}
foreach(['empty'=>'','html'=>'<script>alert(1)</script>','svg'=>'<svg xmlns="http://www.w3.org/2000/svg"/>','gif'=>base64_decode('R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7'),'png truncation'=>substr($png,0,-12),'jpeg truncation'=>substr($jpeg,0,-2),'png appended HTML'=>$png.'<html>','jpeg appended HTML'=>$jpeg.'<html>','size bound'=>str_repeat('x',5242881),'pixel bound'=>substr_replace($png,pack('N',4097),16,4)] as $label=>$bad){try{RasterMedia::inspect($bad);check(false,$label);}catch(DomainException){check(true,'reject '.$label);}}
echo "$n/$n checks passed\n";
