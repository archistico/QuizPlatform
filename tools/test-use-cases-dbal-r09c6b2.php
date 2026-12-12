<?php
declare(strict_types=1);
// Actual DBAL integration: fresh in-memory fixture, no development data.
require dirname(__DIR__).'/vendor/autoload.php';
$db=Doctrine\DBAL\DriverManager::getConnection(['driver'=>'pdo_sqlite','memory'=>true]);
$db->executeStatement('PRAGMA foreign_keys=ON');
foreach(['r04','r09b','r09c3a2','r09c4','r09c5b'] as $schema){
    foreach(explode(';',file_get_contents(dirname(__DIR__).'/database/schema-'.$schema.'.sql')) as $sql)if(trim($sql)!=='')$db->executeStatement($sql);
}
$db->executeStatement("INSERT INTO book VALUES(1,'Book','book','Author','published'),(2,'Draft','draft','Author','draft')");
$db->executeStatement("INSERT INTO macro_area VALUES(1,1,'Area',1),(2,2,'Draft',1)");
$db->executeStatement("INSERT INTO topic VALUES(1,1,'First',1),(2,1,'Second',2),(3,2,'Draft',1)");
$db->executeStatement("INSERT INTO app_user VALUES(1,'One','one','2026'),(2,'Two','two','2026')");
for($i=1;$i<=4;$i++){
    $db->insert('question',['id'=>$i,'topic_id'=>$i<=2?1:($i===3?2:3),'source_number'=>$i]);
    $db->insert('question_revision',['id'=>$i,'question_id'=>$i,'revision'=>1,'prompt'=>'Question '.$i,'status'=>'published']);
    foreach([0,1] as $v)$db->insert('answer_option',['revision_id'=>$i,'position'=>$v+1,'label'=>'Option '.$v,'is_correct'=>$v]);
}
$engine=new App\Quiz\SessionEngine($db);$rank=new App\Ranking\RankingEngine($db,new App\Ranking\LocalRanking());$play=new App\Quiz\QuizPlay($engine,$rank);$n=0;
function check(bool $ok,string $label):void{global $n;if(!$ok)throw new RuntimeException($label);++$n;echo "PASS $label\n";}
function reject(callable $f,string $class):void{try{$f();}catch(Throwable $e){if($e instanceof $class)return;throw $e;}throw new RuntimeException('Expected '.$class);}
$count=fn(string $t)=>(int)$db->fetchOne('SELECT COUNT(*) FROM '.$t);
$right=fn(int $id)=>(int)$db->fetchOne('SELECT id FROM answer_option WHERE revision_id=(SELECT revision_id FROM session_question WHERE id=?) AND is_correct=1',[$id]);
$s=$play->start(1,1,'competitive');$q=$engine->current(1,$s);
check($play->start(1,1,'competitive')===$s,'resume existing competitive session');
reject(fn()=>$play->answer(2,$s,$q['id'],$right($q['id'])),DomainException::class);check($count('quiz_response')===0,'ownership preserved');
$db->executeStatement("CREATE TRIGGER reject_snapshot BEFORE INSERT ON ranking_snapshot BEGIN SELECT RAISE(ABORT,'synthetic snapshot failure'); END");
reject(fn()=>$play->answer(1,$s,$q['id'],$right($q['id'])),Doctrine\DBAL\Exception::class);
check($count('quiz_response')===0 && $count('ranking_snapshot')===0 && $engine->exposedQuestion(1,$s)===$q,'snapshot failure rolls back answer');
$db->executeStatement('DROP TRIGGER reject_snapshot');
$play->answer(1,$s,$q['id'],$right($q['id']));check($count('quiz_response')===1 && $count('ranking_snapshot')===1,'answer and ranking committed');
$play->answer(1,$s,$q['id'],$right($q['id']));check($count('quiz_response')===1 && $count('ranking_snapshot')===1,'identical retry not duplicated');
$q2=$engine->current(1,$s);$before=$db->fetchAllAssociative('SELECT * FROM ranking_snapshot');
reject(fn()=>$play->switchSession(1,$s,3,'practice'),DomainException::class);
check($engine->openSession(1)===$s && $engine->exposedQuestion(1,$s)===$q2 && $count('quiz_response')===1,'failed switch restores session and omission');
check($db->fetchAllAssociative('SELECT * FROM ranking_snapshot')===$before,'failed switch restores exact snapshot');
$next=$play->switchSession(1,$s,2,'practice');check($engine->openSession(1)===$next && $engine->results(1,$s)['counts']['omitted']===1,'successful switch closes old session');
check($engine->exposedQuestion(1,$next)===null,'switch does not expose replacement');
$before=$db->fetchAllAssociative('SELECT * FROM ranking_snapshot');$q=$engine->current(1,$next);$play->answer(1,$next,$q['id'],$right($q['id']));
check($db->fetchAllAssociative('SELECT * FROM ranking_snapshot')===$before,'practice leaves ranking unchanged');
$s=$play->start(2,1,'competitive');$engine->current(2,$s);$play->abandon(2,$s);$play->abandon(2,$s);check($engine->results(2,$s)['counts']['omitted']===1,'abandon idempotent');
reject(fn()=>App\Editorial\EditorialAudit::record($db,1,1,1,1,'save'),LogicException::class);check($count('editorial_audit')===0,'audit requires transaction');
$db->transactional(fn()=>App\Editorial\EditorialAudit::record($db,1,1,1,1,'save'));check($count('editorial_audit')===1,'audit committed');
$db->executeStatement("CREATE TRIGGER reject_audit BEFORE INSERT ON editorial_audit BEGIN SELECT RAISE(ABORT,'synthetic audit failure'); END");
reject(fn()=>$db->transactional(function()use($db){$db->update('book',['title'=>'Changed'],['id'=>1]);App\Editorial\EditorialAudit::record($db,1,1,null,null,'publish_book');}),Doctrine\DBAL\Exception::class);
check($db->fetchOne('SELECT title FROM book WHERE id=1')==='Book' && $count('editorial_audit')===1,'audit failure rolls back content mutation');
check($db->fetchAllAssociative('PRAGMA foreign_key_check')===[],'foreign keys preserved');
echo "$n integration checks passed\n";
