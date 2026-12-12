<?php
declare(strict_types=1);
require dirname(__DIR__).'/vendor/autoload.php';
use App\Ranking\{RankingEngine,LocalRanking,RankingPolicy,Leaderboard,RankingCenter};
use App\Quiz\SessionEngine;
$db=\Doctrine\DBAL\DriverManager::getConnection(['driver'=>'pdo_sqlite','memory'=>true]);$db->executeStatement('PRAGMA foreign_keys=ON');
foreach(['schema-r04.sql','schema-r09b.sql','schema-r09c3a2.sql'] as $file)foreach(explode(';',file_get_contents(dirname(__DIR__).'/database/'.$file)) as $sql)if(trim($sql)!=='')$db->executeStatement($sql);
$db->executeStatement("INSERT INTO book VALUES(1,'Short','short','Author','published'),(2,'Large','large','Author','published'),(3,'Empty','empty','Author','published')");
$db->executeStatement("INSERT INTO macro_area VALUES(1,1,'Area',1),(2,2,'Area',1),(3,3,'Empty',1)");
$db->executeStatement("INSERT INTO topic VALUES(1,1,'Short',1),(2,2,'Large',1)");
$db->executeStatement("INSERT INTO app_user VALUES(1,'One','one','2026')");
for($i=1;$i<=147;$i++){
 $db->insert('question',['id'=>$i,'topic_id'=>$i<=10?1:2,'source_number'=>$i]);
 $db->insert('question_revision',['id'=>$i,'question_id'=>$i,'revision'=>1,'prompt'=>'Question '.$i,'status'=>'published']);
 foreach([0,1] as $v)$db->insert('answer_option',['revision_id'=>$i,'position'=>$v+1,'label'=>'Option '.$v,'is_correct'=>$v]);
}
foreach(explode(';',file_get_contents(dirname(__DIR__).'/database/schema-r09c4.sql')) as $sql)if(trim($sql)!=='')$db->executeStatement($sql);
$engine=new SessionEngine($db);$rank=new RankingEngine($db,new LocalRanking());$board=new Leaderboard($db,$rank);$center=new RankingCenter($db);$n=0;
function check(bool $ok,string $label):void{global $n;if(!$ok)throw new RuntimeException($label);echo "PASS $label\n";$n++;}
function play(int $topic,int $count):int{global $engine,$rank,$db;$s=$engine->start(1,$topic,'competitive');for($i=0;$i<$count;$i++){$q=$engine->current(1,$s);$right=(int)$db->fetchOne('SELECT id FROM answer_option WHERE revision_id=(SELECT revision_id FROM session_question WHERE id=?) AND is_correct=1',[$q['id']]);$rank->afterQuizMutation(1,$s,fn()=>$engine->answer(1,$s,$q['id'],$right));}return $s;}
check(RankingPolicy::active($db)===LocalRanking::CODE,'migration default v1');play(1,10);play(2,10);
check($board->book(1)===[]&&count($board->topic(2,2))===1,'v1 short blocked, large topic qualifies');
$old=$db->fetchAllAssociative('SELECT * FROM ranking_snapshot ORDER BY id');
// Abort after target rebuild begins, to exercise real DBAL transaction rollback.
$db->executeStatement("CREATE TRIGGER reject_v2 BEFORE INSERT ON ranking_snapshot WHEN NEW.book_id=2 AND NEW.ranking_version_id IN (SELECT id FROM ranking_version WHERE code='local-cold-v2') BEGIN SELECT RAISE(ABORT,'forced activation failure'); END");
try{$rank->activate(LocalRanking::ADAPTIVE_CODE);throw new LogicException('Expected activation failure');}catch(\Doctrine\DBAL\Exception $e){check(true,'activation failure detected');}
check(RankingPolicy::active($db)===LocalRanking::CODE&&$db->fetchAllAssociative('SELECT * FROM ranking_snapshot ORDER BY id')===$old&&!$db->fetchOne("SELECT id FROM ranking_version WHERE code='local-cold-v2'"),'atomic rollback leaves v1 intact');
$db->executeStatement('DROP TRIGGER reject_v2');$report=$rank->activate(LocalRanking::ADAPTIVE_CODE);
check($report['books']===3&&$report['snapshots']===2&&RankingPolicy::active($db)===LocalRanking::ADAPTIVE_CODE,'activate all published books');
check($db->fetchAllAssociative('SELECT s.* FROM ranking_snapshot s JOIN ranking_version v ON v.id=s.ranking_version_id WHERE v.code=? ORDER BY s.id',[LocalRanking::CODE])===$old,'v1 snapshots preserved');
check(count($board->book(1))===1&&$board->topic(2,2)===[],'new qualification rules selected together');
$c=$board->context($center,1,null,1,'mine');check((int)$c['info']['required']===10&&$c['detail']['mine']['position']===1,'short book center and detail agree');
$c=$board->context($center,2,2,1,'1');check((int)$c['info']['required']===12&&$c['detail']['total']===0,'large theme threshold 12');
check(!$board->journey(1,3)['result']['qualified']&&!$center->board(3,null,1)['qualifiable'],'empty area blocked');
play(2,10);check(count($board->topic(2,2))===1&&count($board->book(2))===1,'new evidence updates v2');
check($db->fetchAllAssociative('SELECT s.* FROM ranking_snapshot s JOIN ranking_version v ON v.id=s.ranking_version_id WHERE v.code=? ORDER BY s.id',[LocalRanking::CODE])===$old,'inactive snapshots frozen');
$rank->activate(LocalRanking::CODE);check(RankingPolicy::active($db)===LocalRanking::CODE&&$board->book(1)===[]&&count($board->topic(2,2))===1,'explicit rollback rebuilds v1');
check((int)$db->fetchOne("SELECT COUNT(*) FROM ranking_snapshot s JOIN ranking_version v ON v.id=s.ranking_version_id WHERE v.code='local-cold-v2'")===2,'v2 snapshots retained on rollback');
check(!$db->fetchAllAssociative('PRAGMA foreign_key_check'),'referential integrity');
echo "$n/$n integration checks passed\n";
