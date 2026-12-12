<?php
declare(strict_types=1);
// Integration gate: requires Composer and pdo_sqlite.
require dirname(__DIR__).'/vendor/autoload.php';
$db=\Doctrine\DBAL\DriverManager::getConnection(['driver'=>'pdo_sqlite','memory'=>true]);
$db->executeStatement('PRAGMA foreign_keys=ON');
foreach(explode(';',file_get_contents(dirname(__DIR__).'/database/schema-r04.sql')) as $sql)if(trim($sql)!=='')$db->executeStatement($sql);
foreach(explode(';',file_get_contents(dirname(__DIR__).'/database/schema-r09c3a2.sql')) as $sql)if(trim($sql)!=='')$db->executeStatement($sql);
$db->executeStatement("INSERT INTO book VALUES(1,'Book','book','Author','published')");
$db->executeStatement("INSERT INTO macro_area VALUES(1,1,'Area',1)");
$db->executeStatement("INSERT INTO topic VALUES(1,1,'First',1),(2,1,'Second',2)");
$db->executeStatement("INSERT INTO app_user VALUES(1,'One','one','2026')");
for($i=1;$i<=20;$i++){
 $db->insert('question',['id'=>$i,'topic_id'=>$i<=10?1:2,'source_number'=>$i]);
 $db->insert('question_revision',['id'=>$i,'question_id'=>$i,'revision'=>1,'prompt'=>'Question '.$i,'status'=>'published']);
 foreach([0,1] as $v)$db->insert('answer_option',['revision_id'=>$i,'position'=>$v+1,'label'=>'Option '.$v,'is_correct'=>$v]);
}
foreach(explode(';',file_get_contents(dirname(__DIR__).'/database/schema-r09c4.sql')) as $sql)if(trim($sql)!=='')$db->executeStatement($sql);
$engine=new \App\Quiz\SessionEngine($db);$ranking=new \App\Ranking\RankingEngine($db,new \App\Ranking\LocalRanking());$board=new \App\Ranking\Leaderboard($db,$ranking);$n=0;
function check(bool $ok,string $label):void{global $n;if(!$ok)throw new RuntimeException($label);echo 'PASS '.$label.PHP_EOL;$n++;}
$s=$engine->start(1,1,'competitive');$q=$engine->current(1,$s);$right=(int)$db->fetchOne('SELECT id FROM answer_option WHERE revision_id=(SELECT revision_id FROM session_question WHERE id=?) AND is_correct=1',[$q['id']]);
try{$ranking->afterQuizMutation(1,$s,function()use($engine,$s,$q,$right){$engine->answer(1,$s,$q['id'],$right);throw new LogicException('forced rollback');});throw new RuntimeException('Expected rollback');}catch(LogicException $ex){if($ex->getMessage()!=='forced rollback')throw $ex;}
check((int)$db->fetchOne('SELECT COUNT(*) FROM quiz_response')===0,'outer rollback removes response');
for($t=1;$t<=2;$t++){
 if($t===2)$s=$engine->start(1,2,'competitive');
 for($i=0;$i<10;$i++){
  $q=$engine->current(1,$s);$right=(int)$db->fetchOne('SELECT id FROM answer_option WHERE revision_id=(SELECT revision_id FROM session_question WHERE id=?) AND is_correct=1',[$q['id']]);
  $ranking->afterQuizMutation(1,$s,fn()=>$engine->answer(1,$s,$q['id'],$right));
 }
 if($t===1){check($board->book(1)===[],'pending excluded');check(count($board->topic(1,1))===1,'topic qualifies');}
}
check(count($board->book(1))===1,'automatic book publication');check(abs((float)$board->book(1)[0]['score']-93.333333)<1e-6,'book score');check($board->journey(1,1)['result']['level']==='platinum','journey');
$ranking->afterQuizMutation(1,$s,fn()=>$engine->answer(1,$s,$q['id'],$right));check((int)$db->fetchOne('SELECT COUNT(*) FROM ranking_snapshot')===1,'retry snapshot unique');
check($ranking->rebuild(1)===1,'full rebuild');check(abs((float)$board->book(1)[0]['score']-93.333333)<1e-6,'rebuild parity');
// UX03: actual DBAL directory and parity with both board queries.
$center=new \App\Ranking\RankingCenter($db);
$rows=$center->rows(1);check(count($rows)===3,'center board count');
foreach($rows as $row){check((int)$row['my_position']===1 && (int)$row['participants']===1,'center position and population');check((int)$row['active24']===1 && (int)$row['active7']===1,'center activity');}
check(count(array_filter($center->rows(null),fn($r)=>$r['my_position']!==null))===0,'anonymous center has no personal positions');
// UX04: actual DBAL pagination, exact score and private personal selection.
$version=(int)$db->fetchOne('SELECT id FROM ranking_version WHERE code=?',[\App\Ranking\LocalRanking::CODE]);
for($i=2;$i<=106;$i++){
 $db->insert('app_user',['id'=>$i,'nickname'=>'Player'.$i,'nickname_key'=>'player'.$i,'created_at'=>'now']);
 $db->insert('ranking_snapshot',['user_id'=>$i,'book_id'=>1,'ranking_version_id'=>$version,'score'=>95,'qualified'=>1,'calculated_at'=>'now']);
}
$d=$board->detail(1,null,1,'1');check($d['total']===106 && count($d['rows'])===25 && $d['mine']['position']===106 && $d['tie_next'],'detail beyond first 100 and tie boundary');
$d=$board->detail(1,null,1,'mine');check($d['page']===5 && $d['my_page']===5 && end($d['rows'])['is_me'],'jump to own page');
$d=$board->detail(1,null,null,'2');check($d['page']===2 && $d['mine']===null && $d['tie_previous'],'anonymous page and tie continuation');
$d=$board->detail(1,1,1,'1');check($d['total']===1 && $d['mine']['score']===90.0,'topic detail parity');
$context=$board->context($center,1,1,1,'1');check($context['info']['my_position']==1 && $context['detail']['mine']['position']===1,'consistent detail context');
// UX06A: the general board has a synthetic topic_id=0, not a table-column ID.
$context=$board->context($center,1,null,1,'1');check($context!==null && $context['info']['my_position']==106 && $context['detail']['mine']['position']===106,'general board context with authenticated viewer');
$context=$board->context($center,1,null,null,'1');check($context!==null && $context['info']['my_position']===null && $context['detail']['total']===106,'general board context anonymous');
check($center->board(999999,null,1)===null && $center->board(1,999999,1)===null,'unknown board rejected');
echo "$n integration checks passed\n";
