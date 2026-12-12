<?php
declare(strict_types=1);
require dirname(__DIR__).'/src/Ranking/CenterFilter.php';
use App\Ranking\CenterFilter;
$checks=0;
function check(string $name,bool $ok):void {global $checks;if(!$ok)throw new RuntimeException($name);++$checks;echo "PASS $name\n";}
function row(int $id,array $data=[]):array {return $data+['book_id'=>1,'topic_id'=>$id,'kind'=>'topic','title'=>'Tema '.$id,'book_title'=>'Lingua','author'=>'Autore','area_title'=>'Area','slug'=>'lingua','participants'=>0,'active24'=>0,'active7'=>0,'my_position'=>null,'my_attempted'=>0,'qualifiable'=>1];}
$rows=[row(1,['title'=>'Città','my_position'=>3,'participants'=>5,'active7'=>2,'active24'=>1]),row(2,['title'=>'Cinema','participants'=>8,'active7'=>4]),row(3,['title'=>'Storia','active7'=>1,'my_attempted'=>2]),row(4,['kind'=>'book','topic_id'=>0,'book_id'=>2,'slug'=>'altro','book_title'=>'Altro','title'=>'Altro','my_attempted'=>3,'qualifiable'=>0])];
function view(array $input=[],bool $auth=true):array {global $rows;return CenterFilter::apply($rows,$input,$auth);}
check('hot order default',view()['rows'][0]['title']==='Cinema');
check('global summary',view()['summary']===['all'=>4,'mine'=>1,'populated'=>2,'hot'=>3,'empty'=>2,'pending'=>1,'today'=>1]);
check('own boards',view(['view'=>'mine'])['total']===1);
check('qualified filter',view(['view'=>'populated'])['total']===2);
check('active without qualifiers',view(['view'=>'hot'])['total']===3);
check('empty boards',view(['view'=>'empty'])['total']===2);
check('pending excludes impossible',view(['view'=>'pending'])['total']===1);
check('unicode case insensitive',view(['q'=>'CITTÀ'])['total']===1);
check('regex characters treated literally',view(['q'=>'.*'])['total']===0);
check('book and kind filters combined',view(['book'=>'altro','kind'=>'book'])['total']===1);
check('incompatible filters',view(['book'=>'altro','kind'=>'topic'])['total']===0);
check('anonymous personal filter disabled',view(['view'=>'mine','sort'=>'position'],false)['filters']['view']==='all'&&view(['sort'=>'position'],false)['filters']['sort']==='hot');
check('invalid inputs normalized',view(['view'=>'bad','book'=>'bad','sort'=>'bad','kind'=>'bad'])['filters']===['q'=>'','book'=>'','kind'=>'','view'=>'all','sort'=>'hot']);
check('position ordering',view(['sort'=>'position'])['rows'][0]['title']==='Città');
$rows=[];for($i=1;$i<=50;$i++)$rows[]=row($i);
$one=view(['sort'=>'name']);$two=view(['sort'=>'name','page'=>2]);$three=view(['sort'=>'name','page'=>99]);
check('pagination size and clamping',count($one['rows'])===24&&count($two['rows'])===24&&count($three['rows'])===2&&$three['page']===3);
check('pagination no overlap',count(array_unique(array_column(array_merge($one['rows'],$two['rows'],$three['rows']),'topic_id')))===50);
check('empty results page',view(['q'=>'unknown','page'=>100])['page']===1);
echo "UX03 filters: $checks/$checks checks passed\n";
