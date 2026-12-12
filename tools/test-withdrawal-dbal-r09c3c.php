<?php
declare(strict_types=1);
require dirname(__DIR__).'/vendor/autoload.php';
use App\Editorial\{EditorialAccess,EditorialCatalog};
use App\Ranking\{RankingEngine,LocalRanking};
use App\Quiz\SessionEngine;
$db=\Doctrine\DBAL\DriverManager::getConnection(['driver'=>'pdo_sqlite','memory'=>true]);
$db->executeStatement('PRAGMA foreign_keys=ON');
foreach(['schema-r04','schema-r09b','schema-r09c3a2'] as $name) foreach(explode(';',file_get_contents(dirname(__DIR__).'/database/'.$name.'.sql')) as $sql) if(trim($sql)!=='') $db->executeStatement($sql);
$db->executeStatement("INSERT INTO book VALUES(1,'Book','book','Author','published')");
$db->executeStatement("INSERT INTO macro_area VALUES(1,1,'Area',1)");
$db->executeStatement("INSERT INTO topic VALUES(1,1,'Topic',1),(2,1,'Single',2)");
$db->executeStatement("INSERT INTO app_user VALUES(1,'Editor','editor','2026'),(2,'Player','player','2026'),(3,'Other','other','2026')");
$db->executeStatement("INSERT INTO external_identity VALUES(1,1,'google','editor-sub')");
for($i=1;$i<=5;$i++){
 $db->executeStatement('INSERT INTO question VALUES(?,?,?)',[$i,$i===5?2:1,$i]);
 $db->executeStatement("INSERT INTO question_revision VALUES(?,?,1,'Prompt','Explanation','published')",[$i,$i]);
 $db->executeStatement("INSERT INTO answer_option VALUES(?,?,1,'A',1),(?,?,2,'B',0)",[$i*10+1,$i,$i*10+2,$i]);
}
$rank=new RankingEngine($db,new LocalRanking());$rank->activate('local-cold-v2');
foreach(explode(';',file_get_contents(dirname(__DIR__).'/database/schema-r09c4.sql')) as $sql)if(trim($sql)!=='')$db->executeStatement($sql);
foreach(explode('-- statement',file_get_contents(dirname(__DIR__).'/database/schema-r09c4g1.sql')) as $sql)if(trim($sql)!=='')$db->executeStatement($sql);
$editor=new EditorialCatalog($db,$rank,new EditorialAccess($db,'editor-sub'));$engine=new SessionEngine($db);$n=0;
function check(bool $ok,string $label):void{global $n;if(!$ok)throw new RuntimeException($label);echo 'PASS '.$label.PHP_EOL;$n++;}
function reject(callable $f):bool{try{$f();return false;}catch(DomainException|\Symfony\Component\HttpKernel\Exception\AccessDeniedHttpException){return true;}}
$s=$engine->start(2,1,'competitive');$q=$engine->current(2,$s);$question=(int)$db->fetchOne('SELECT question_id FROM session_question WHERE id=?',[$q['id']]);
$rank->afterQuizMutation(2,$s,fn()=>$engine->answer(2,$s,$q['id'],(int)$q['options'][0]['id']));
check($engine->results(2,$s)['competitiveEvidence']===1,'initial evidence');
$next=$engine->current(2,$s);$qn=(int)$db->fetchOne('SELECT question_id FROM session_question WHERE id=?',[$next['id']]);
check(reject(fn()=>$editor->retire(3,$qn,$qn)),'noneditor rejected');
$editor->retire(1,$question,$question);
check($engine->results(2,$s)['counts']['invalidated']===1 && $engine->results(2,$s)['competitiveEvidence']===0,'historic evidence neutral');
check($engine->correction(2,$s,$q['id'])['correctOptions']===[],'historical correction hides solution');
check((int)$db->fetchOne('SELECT COUNT(*) FROM quiz_response')===1 && (int)$db->fetchOne('SELECT COUNT(*) FROM ranking_snapshot')===0,'response retained and snapshot rebuilt');
$editor->retire(1,$qn,$qn);
check($engine->exposedQuestion(2,$s)===null,'GET does not expose next question');
$f=$engine->answer(2,$s,$next['id'],(int)$next['options'][0]['id']);
check($f['outcome']==='invalidated' && $f['correctOptions']===[] && $f['explanation']===null,'stale answer neutral');
check(reject(fn()=>$engine->answer(3,$s,$next['id'],(int)$next['options'][0]['id'])),'ownership on stale answer');
check((int)$db->fetchOne('SELECT COUNT(*) FROM quiz_response')===1,'no synthetic response');
check($engine->correction(2,$s,$next['id'])['outcome']==='invalidated','neutral PRG correction');
$remaining=$engine->current(2,$s);check($remaining['position']===3,'continue on next valid question');
$engine->abandon(2,$s);check($engine->results(2,$s)['counts']['omitted']===1,'only valid exposed question omitted');
$single=$engine->start(3,2,'competitive');$last=$engine->current(3,$single);
$db->executeStatement("CREATE TRIGGER reject_retire_audit BEFORE INSERT ON editorial_audit WHEN NEW.action='retire' BEGIN SELECT RAISE(ABORT,'synthetic audit failure'); END");
$rolled=false;try{$editor->retire(1,5,5);}catch(\Doctrine\DBAL\Exception){$rolled=true;}
check($rolled && $engine->openSession(3)===$single && $db->fetchOne('SELECT status FROM question_revision WHERE id=5')==='published','audit failure rolls back retirement and closure');
$db->executeStatement('DROP TRIGGER reject_retire_audit');$editor->retire(1,5,5);
check($engine->openSession(3)===null && $engine->results(3,$single)['status']==='completed','exhausted session closes');
check($engine->answer(3,$single,$last['id'],(int)$last['options'][0]['id'])['status']==='completed','stale last answer neutral');
check($engine->results(3,$single)['counts']['invalidated']===1 && $engine->results(3,$single)['counts']['omitted']===0,'no omission for last withdrawal');
$id=$editor->save(1,5,5,'New','',['A','B'],2);$editor->publishRevision(1,5,$id);
check(reject(fn()=>$engine->start(3,2,'competitive')),'retired exposure retained after republish');
$p=$engine->start(3,2,'practice');check($engine->current(3,$p)['prompt']==='New','new revision available for practice');
check($db->fetchAllAssociative('PRAGMA foreign_key_check')===[],'foreign keys preserved');
echo "$n checks passed\n";
