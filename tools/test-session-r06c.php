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
$s=$e->start(1,1,'competitive');
$q=$e->current(1,$s);
$wrong=(int)$q['options'][0]['id']; $right=(int)$q['options'][1]['id'];
$next=(int)$db->fetchOne('SELECT id FROM session_question WHERE session_id=? AND position=2',[$s]);
check(rejects(fn()=>$e->answer(2,$s,$q['id'],$wrong)),'ownership');
check(rejects(fn()=>$e->answer(1,$s,$next,$wrong)),'cannot skip');
check(rejects(fn()=>$e->answer(1,$s,$q['id'],99999)),'foreign option');
$f=$e->answer(1,$s,$q['id'],$wrong);
check($f['outcome']==='incorrect' && (int)$f['correctOptions'][0]['id']===$right,'feedback');
check($e->answer(1,$s,$q['id'],$wrong)===$f,'exact retry');
check(rejects(fn()=>$e->answer(1,$s,$q['id'],$right)),'immutable');
check($e->results(1,$s)['counts']['incorrect']===1,'result recorded');
$q2=$e->current(1,$s); check($q2['id']===$next,'advance');
$e->abandon(1,$s);
$r=$e->results(1,$s); check($r['counts']===['correct'=>0,'incorrect'=>1,'omitted'=>1,'unanswered'=>8,'invalidated'=>0],'abandoned summary');
check($r['competitiveEvidence']===2,'competitive evidence');
check(rejects(fn()=>$e->results(2,$s)),'result ownership');
$p=$e->startReview(1,1); $qr=$e->current(1,$p);
check($qr['total']===1 && $qr['prompt']===$q['prompt'],'review only errors');
$f=$e->answer(1,$p,$qr['id'],(int)$qr['options'][1]['id']);
check($f['status']==='completed','last answer completes');
check($e->results(1,$p)['competitiveEvidence']===0,'review no competitive effect');
check(rejects(fn()=>$e->startReview(1,1)),'corrected error excluded');
check(rejects(fn()=>$e->current(1,$p)),'closed current rejected');
echo "$n checks passed\n";
