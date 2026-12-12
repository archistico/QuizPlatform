<?php
declare(strict_types=1);
require dirname(__DIR__).'/vendor/autoload.php';
use App\Content\RevisionMedia;
use App\Editorial\{EditorialAccess,EditorialCatalog};
use App\Ranking\{RankingEngine,LocalRanking};
use App\Quiz\SessionEngine;
$db=\Doctrine\DBAL\DriverManager::getConnection(['driver'=>'pdo_sqlite','memory'=>true]);$db->executeStatement('PRAGMA foreign_keys=ON');
foreach(['schema-r04.sql','schema-r09b.sql','schema-r09c3a2.sql','schema-r09c4.sql','schema-r09c4g1.sql'] as $f)foreach(explode($f==='schema-r09c4g1.sql'?'-- statement':';',file_get_contents(dirname(__DIR__).'/database/'.$f)) as $sql)if(trim($sql)!=='')$db->executeStatement($sql);
$n=0;function check(bool $ok,string $label):void{global $n;if(!$ok)throw new RuntimeException($label);echo "PASS $label\n";++$n;}
function reject(callable $f):bool{try{$f();return false;}catch(DomainException|\Symfony\Component\HttpKernel\Exception\AccessDeniedHttpException|\Doctrine\DBAL\Exception\ConstraintViolationException){return true;}}
foreach(["INSERT INTO book VALUES(1,'Book','book','Author','published')","INSERT INTO macro_area VALUES(1,1,'Area',1)","INSERT INTO topic VALUES(1,1,'Topic',1)","INSERT INTO app_user VALUES(1,'Editor','editor','2026'),(2,'Other','other','2026')","INSERT INTO external_identity VALUES(1,1,'google','editor-sub')","INSERT INTO question VALUES(1,1,1)","INSERT INTO question_revision(id,question_id,revision,prompt,status) VALUES(1,1,1,'Q','draft')","INSERT INTO answer_option(id,revision_id,position,label,is_correct) VALUES(1,1,1,'A',1),(2,1,2,'B',0)"] as $sql)$db->executeStatement($sql);
$access=new EditorialAccess($db,'editor-sub');$media=new RevisionMedia($db,$access);$rank=new RankingEngine($db,new LocalRanking());$editor=new EditorialCatalog($db,$rank,$access);$png=file_get_contents(__DIR__.'/fixtures/media-r09c4g1.png');
check(reject(fn()=>$media->attach(2,1,'prompt',null,1,'Diagram',$png)),'noneditor rejected');
check(reject(fn()=>$media->attach(1,1,'option',999,1,'Diagram',$png)),'unrelated option rejected');
$a=$media->attach(1,1,'prompt',null,1,'Prompt diagram',$png);$b=$media->attach(1,1,'option',1,1,'Option diagram',$png);$c=$media->attach(1,1,'explanation',null,1,'Explanation diagram',$png);
check((int)$db->fetchOne('SELECT COUNT(*) FROM revision_media')===3 && $db->fetchOne('SELECT typeof(content) FROM revision_media')==='blob','three attachments saved as BLOB');
check($editor->question(1,1)['has_media'] && reject(fn()=>$editor->save(1,1,1,'Q','',['A','B'],1)),'text-only editor cannot lose images');
check(reject(fn()=>$editor->publishRevision(1,1,1)),'text-only approval refused');$editor->publishRevision(1,1,1,true);check(reject(fn()=>$media->attach(1,1,'prompt',null,2,'Later',$png)),'published attachment rejected');
$engine=new SessionEngine($db);$sid=$engine->start(1,1,'competitive');$sq=(int)$db->fetchOne('SELECT id FROM session_question WHERE session_id=?',[$sid]);
check($media->read(1,$sid,$sq,$a)===null,'unexposed resource unavailable');$q=$engine->current(1,$sid);$m=$media->forQuestion(1,$sid,$sq);
check(count($m['prompt'])===1 && count($m['options'][1])===1 && !$m['explanation'] && !isset($m['prompt'][0]['content']),'question metadata only');
check($media->read(1,$sid,$sq,$c)===null && $media->read(2,$sid,$sq,$a)===null,'solution hidden and ownership enforced');
check($media->read(1,$sid,$sq,$a)['content']===$png,'authorized bytes match');
$engine->answer(1,$sid,$sq,2);$m=$media->forQuestion(1,$sid,$sq,true);
check(count($m['explanation'])===1 && count($m['options'][1])===1 && !$m['prompt'] && $media->read(1,$sid,$sq,$c)['content']===$png,'solution after confirmed answer');
$editor->retire(1,1,1);check($media->read(1,$sid,$sq,$a)===null && $media->read(1,$sid,$sq,$c)===null,'withdrawn media denied');
check((int)$db->fetchOne('SELECT COUNT(*) FROM revision_media')===3 && !$db->fetchAllAssociative('PRAGMA foreign_key_check'),'historical images retained with valid FKs');
echo "$n/$n checks passed\n";
