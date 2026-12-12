<?php
// Real DBAL/PDO integration test; run after composer install. No production data.
require dirname(__DIR__).'/vendor/autoload.php';
$db=\Doctrine\DBAL\DriverManager::getConnection(['driver'=>'pdo_sqlite','memory'=>true]);
$db->executeStatement('PRAGMA foreign_keys=ON');
foreach(explode(';',file_get_contents(dirname(__DIR__).'/database/schema-r04.sql')) as $sql) if(trim($sql)!=='') $db->executeStatement($sql);
$db->executeStatement("INSERT INTO book VALUES(1,'Book','book','Author','published'),(2,'Draft','draft','Author','draft')");
$db->executeStatement("INSERT INTO macro_area VALUES(1,1,'Area',1),(2,2,'Draft',1)");
$db->executeStatement("INSERT INTO topic VALUES(1,1,'Topic',1),(2,2,'Draft',1),(3,1,'Other',2)");
$db->executeStatement("INSERT INTO app_user VALUES(1,'One','one','2026'),(2,'Two','two','2026')");
for($i=1;$i<=14;$i++){
 $db->insert('question',['id'=>$i,'topic_id'=>$i===14?2:($i===13?3:1),'source_number'=>$i]);
 $db->insert('question_revision',['id'=>$i,'question_id'=>$i,'revision'=>1,'prompt'=>'Question '.$i,'status'=>'published']);
 foreach([0,1] as $v) $db->insert('answer_option',['revision_id'=>$i,'position'=>$v+1,'label'=>'Option '.$v,'is_correct'=>$v]);
}
foreach(explode(';',file_get_contents(dirname(__DIR__).'/database/schema-r09c4.sql')) as $sql)if(trim($sql)!=='')$db->executeStatement($sql);
$e=new \App\Quiz\SessionEngine($db); $n=0;
function check(bool $ok,string $label):void{global $n;if(!$ok)throw new RuntimeException($label);echo 'PASS '.$label.PHP_EOL;$n++;}
function rejects(callable $f):bool{try{$f();return false;}catch(DomainException|InvalidArgumentException){return true;}}
check(rejects(fn()=>$e->start(1,2,'competitive')),'draft blocked');
check(rejects(fn()=>$e->start(99,1,'competitive')),'unknown user');
check(rejects(fn()=>$e->start(1,1,'bad')),'mode validation');
$s=$e->start(1,1,'competitive');
check($e->start(1,1,'competitive')===$s,'start resumes');
check(rejects(fn()=>$e->start(1,3,'practice')),'no parallel practice');
check(rejects(fn()=>$e->current(2,$s)),'ownership');
check((int)$db->fetchOne('SELECT COUNT(*) FROM first_exposure')===0,'assignment not exposure');
$q=$e->current(1,$s);
check($q['total']===10,'ten questions');
check($q===$e->current(1,$s),'resume identical');
check(array_keys($q['options'][0])===['id','label','label_markup'],'no key disclosure');
check((int)$db->fetchOne('SELECT COUNT(*) FROM first_exposure')===1,'first exposure once');
$e->abandon(1,$s);$e->abandon(1,$s);
check((int)$db->fetchOne("SELECT COUNT(*) FROM quiz_response WHERE outcome='omitted'")===1,'abandon only exposed, idempotent');
check(rejects(fn()=>$e->current(1,$s)),'closed session');
$p=$e->start(1,3,'practice');$e->current(1,$p);$e->abandon(1,$p);
check(rejects(fn()=>$e->start(1,3,'competitive')),'practice exposure excludes competitive');
$s=$e->start(1,1,'competitive');$q=$e->current(1,$s);
check((int)$db->fetchOne('SELECT COUNT(*) FROM session_question s JOIN first_exposure f ON f.question_id=s.question_id AND f.user_id=1 WHERE s.session_id=? AND f.session_question_id<>s.id',[$s])===0,'previous exposure excluded');
$e->abandon(1,$s);
$s=$e->start(2,3,'competitive');check($e->current(2,$s)['total']===1,'short topic and independent user');
echo "$n checks passed\n";
