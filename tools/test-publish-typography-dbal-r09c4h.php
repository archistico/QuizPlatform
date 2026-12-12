<?php
declare(strict_types=1);
require dirname(__DIR__).'/vendor/autoload.php';require __DIR__.'/fixtures/multi-typography.php';
use App\Content\MultiTypographyRecovery;
use App\Editorial\EditorialAccess;
use App\Ranking\{RankingEngine,LocalRanking,Leaderboard};
$db=\Doctrine\DBAL\DriverManager::getConnection(['driver'=>'pdo_sqlite','memory'=>true]);$db->executeStatement('PRAGMA foreign_keys=ON');
foreach(['schema-r04.sql','schema-r09b.sql','schema-r09c3a2.sql','schema-r09c4.sql','schema-r09c4g1.sql'] as $f)foreach(explode($f==='schema-r09c4g1.sql'?'-- statement':';',file_get_contents(dirname(__DIR__).'/database/'.$f)) as $sql)if(trim($sql)!=='')$db->executeStatement($sql);
$db->executeStatement("INSERT INTO book VALUES(1,'Synthetic','synthetic','Synthetic','published'),(2,'Second','second','Synthetic','published')");$db->executeStatement("INSERT INTO macro_area VALUES(1,1,'Area',1),(2,2,'Area',1)");$db->executeStatement("INSERT INTO topic VALUES(1,1,'Topic',1),(2,2,'Topic',1)");
$db->executeStatement("INSERT INTO app_user VALUES(1,'Editor','editor','2026'),(2,'Player','player','2026')");$db->executeStatement("INSERT INTO external_identity VALUES(1,1,'google','editor-sub')");$cs=[];
foreach(range(1,6) as $i){$r=multiRow($i);$book=$i===2?2:1;$db->insert('question',['id'=>$i,'topic_id'=>$book,'source_number'=>$i]);$db->insert('question_revision',['id'=>$i,'question_id'=>$i,'revision'=>1,'prompt'=>$r['prompt'],'explanation'=>$r['explanation'],'status'=>$i===4?'draft':'published']);foreach($r['options'] as $o)$db->insert('answer_option',['revision_id'=>$i,'position'=>$o['position'],'label'=>$o['label'],'is_correct'=>$o['is_correct']]);$cs[]=multiCandidate($r,$book===2?'second':'synthetic');}
$cs[2]['fields'][]=['position'=>1,'markup'=>'<em>A</em>','kind'=>'inline_emphasis'];
// A published illustrated revision and an unrelated draft must stay out of the batch.
$db->update('question_revision',['status'=>'draft'],['id'=>5]);
$access=new EditorialAccess($db,'editor-sub');$media=new \App\Content\RevisionMedia($db,$access);$media->attach(1,5,'prompt',null,1,'Diagram',file_get_contents(__DIR__.'/fixtures/media-r09c4g1.png'));$db->update('question_revision',['status'=>'published'],['id'=>5]);
$s=multiSource($cs);$rank=new RankingEngine($db,new LocalRanking());$rank->activate('local-cold-v2');
$engine=new \App\Quiz\SessionEngine($db);$sid=$engine->start(2,1,'competitive');$q=$engine->current(2,$sid);$rank->afterQuizMutation(2,$sid,fn()=>$engine->answer(2,$sid,$q['id'],(int)$q['options'][0]['id']));$next=$engine->current(2,$sid);
$tables=['question_revision','answer_option','session_question','quiz_response','first_exposure','ranking_snapshot','editorial_audit','quiz_session','revision_media','ranking_policy','ranking_version'];$snapshot=fn()=>array_map(fn($t)=>$db->fetchAllAssociative('SELECT * FROM '.$t.' ORDER BY id'),$tables);$before=$snapshot();
$svc=new MultiTypographyRecovery($db,$access);$p=$svc->preview($s);$n=0;function ck($ok,$msg){global $n;if(!$ok)throw new RuntimeException($msg);++$n;echo "PASS $msg\n";}
ck($p['counts']['ready']===3&&$p['counts']['editorial_review']===1&&$p['counts']['draft_conflict']===1&&$p['counts']['media_review']===1,'preview isolates ready, alternatives, drafts and media');
ck($snapshot()===$before,'preview read only');ck($p['digest']!==$p['publish_digest'],'distinct operation digests');
try{$svc->publish($s,2,$p['publish_digest']);throw new RuntimeException('unauthorized');}catch(\Symfony\Component\HttpKernel\Exception\AccessDeniedHttpException){ck($snapshot()===$before,'unauthorized rollback');}
try{$svc->publish($s,1,$p['digest']);throw new RuntimeException('stage digest accepted');}catch(DomainException){ck($snapshot()===$before,'stage digest cannot publish');}
$db->executeStatement("UPDATE question_revision SET explanation='Changed' WHERE id=2");$changed=$snapshot();try{$svc->publish($s,1,$p['publish_digest']);throw new RuntimeException('stale accepted');}catch(DomainException){ck($snapshot()===$changed,'changed revision rejects prior approval');}$db->executeStatement("UPDATE question_revision SET explanation='Historical explanation' WHERE id=2");
$db->executeStatement("CREATE TRIGGER fail_second BEFORE UPDATE ON question_revision WHEN NEW.question_id=2 AND NEW.revision=2 AND NEW.status='published' BEGIN SELECT RAISE(ABORT,'test rollback'); END");try{$svc->publish($s,1,$p['publish_digest']);throw new RuntimeException('failure not triggered');}catch(\Doctrine\DBAL\Exception){ck($snapshot()===$before,'publication failure rolls back whole batch');}$db->executeStatement('DROP TRIGGER fail_second');
$board=new Leaderboard($db,$rank);$rankState=fn()=>[$rank->calculate(2,1),$rank->calculate(2,2),$board->book(1),$board->book(2),$board->topic(1,1),$board->topic(2,2)];$rankBefore=$rankState();
$result=$svc->publish($s,1,$p['publish_digest']);ck(count($result['published'])===3,'three explicitly approved revisions');$after=$snapshot();foreach([2,3,4,5,7,8,9,10] as $i)ck($after[$i]===$before[$i],$tables[$i].' preserved');ck(array_slice($after[0],0,6)===$before[0]&&array_slice($after[1],0,12)===$before[1],'historical content immutable');ck(count($after[6])===count($before[6])+6,'save and publication audited');
foreach($result['published'] as $id){$r=$db->fetchAssociative('SELECT * FROM question_revision WHERE id=?',[$id]);ck($r['status']==='published'&&$r['prompt_markup']==='<em>Question</em> '.$r['question_id'],'published markup');}
ck($rankState()===$rankBefore,'ranking and boards identical');ck($engine->current(2,$sid)===$next,'already assigned question unchanged');
$p2=$svc->preview($s);ck(($p2['counts']['ready']??0)===0&&$p2['counts']['already_formatted']===3,'repeat excludes published candidates');$repeat=$svc->publish($s,1,$p2['publish_digest']);ck($repeat['published']===[]&&$snapshot()===$after,'repeat no-op');ck($db->fetchAllAssociative('PRAGMA foreign_key_check')===[],'foreign keys');echo "$n/$n integration checks passed\n";
