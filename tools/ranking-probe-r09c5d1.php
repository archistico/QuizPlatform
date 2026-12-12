<?php
declare(strict_types=1);
require __DIR__.'/../src/Ranking/LocalRanking.php';
use App\Ranking\LocalRanking as R;
// Offline adapter to the real, dependency-free policy; never opens the database.
$input=json_decode(stream_get_contents(STDIN),true,512,JSON_THROW_ON_ERROR);
$r=new R();$output=[];
foreach($input as $case){
    $result=$r->calculate($case['rows'],$case['version']);
    $output[]=['score'=>$result['score'],'qualified'=>$result['qualified'],'level'=>$result['level'],'attempted'=>$result['attempted']];
}
echo json_encode($output,JSON_THROW_ON_ERROR);
