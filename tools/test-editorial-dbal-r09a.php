<?php
declare(strict_types=1);
require dirname(__DIR__).'/vendor/autoload.php';
use App\Editorial\{EditorialAccess,EditorialCatalog};use App\Ranking\{RankingEngine,LocalRanking};
$db=\Doctrine\DBAL\DriverManager::getConnection(['driver'=>'pdo_sqlite','memory'=>true]);$db->executeStatement('PRAGMA foreign_keys=ON');foreach(explode(';',file_get_contents(dirname(__DIR__).'/database/schema-r04.sql')) as $sql)if(trim($sql)!=='')$db->executeStatement($sql);
foreach(explode(';',file_get_contents(dirname(__DIR__).'/database/schema-r09b.sql')) as $sql)if(trim($sql)!=='')$db->executeStatement($sql);
foreach(explode(';',file_get_contents(dirname(__DIR__).'/database/schema-r09c3a2.sql')) as $sql)if(trim($sql)!=='')$db->executeStatement($sql);
$db->executeStatement("INSERT INTO book VALUES(1,'Book','book','Author','draft')");$db->executeStatement("INSERT INTO macro_area VALUES(1,1,'Area',1)");$db->executeStatement("INSERT INTO topic VALUES(1,1,'Topic',1)");$db->executeStatement("INSERT INTO question VALUES(1,1,1)");$db->executeStatement("INSERT INTO question_revision VALUES(1,1,1,'Original',NULL,'draft')");$db->executeStatement("INSERT INTO answer_option VALUES(1,1,1,'A',0),(2,1,2,'B',0)");$db->executeStatement("INSERT INTO app_user VALUES(1,'Editor','editor','2026'),(2,'Reader','reader','2026')");$db->executeStatement("INSERT INTO external_identity VALUES(1,1,'google','editor-sub'),(2,2,'google','reader-sub')");
foreach(explode(';',file_get_contents(dirname(__DIR__).'/database/schema-r09c4.sql')) as $sql)if(trim($sql)!=='')$db->executeStatement($sql);
foreach(explode('-- statement',file_get_contents(dirname(__DIR__).'/database/schema-r09c4g1.sql')) as $sql)if(trim($sql)!=='')$db->executeStatement($sql);
$ranking=new RankingEngine($db,new LocalRanking());$e=new EditorialCatalog($db,$ranking,new EditorialAccess($db,'editor-sub'));$n=0;
function check(bool $ok,string $label):void{global $n;if(!$ok)throw new RuntimeException($label);echo 'PASS '.$label.PHP_EOL;$n++;}
function reject(callable $f,string $class):void{try{$f();}catch(Throwable $x){if($x instanceof $class){check(true,'reject '.$class);return;}throw $x;}throw new RuntimeException('Expected rejection');}
reject(fn()=>$e->books(2),\Symfony\Component\HttpKernel\Exception\AccessDeniedHttpException::class);reject(fn()=>$e->publishRevision(1,1,1),DomainException::class);reject(fn()=>$e->publishBook(1,1),DomainException::class);
$id=$e->save(1,1,1,'Corrected','Explanation',['A','B'],2);check($id===2,'new draft');reject(fn()=>$e->save(1,1,1,'Stale','',['A','B'],1),DomainException::class);$e->publishRevision(1,1,2);check($db->fetchOne('SELECT status FROM book WHERE id=1')==='draft','approval not public book');$e->publishBook(1,1);check($db->fetchOne('SELECT status FROM book WHERE id=1')==='published','book published');
$id=$e->save(1,1,2,'New','',['A','B'],1);$e->publishRevision(1,1,$id);check($db->fetchOne('SELECT prompt FROM question_revision WHERE id=2')==='Corrected','historical content unchanged');$e->retire(1,1,$id);check((int)$db->fetchOne("SELECT COUNT(*) FROM question_revision WHERE status='published'")===0,'no fallback to older revisions');
// R09C3B: exercise a real revision with 15 and 50 distinct alternatives.
$old=$id;$options=array_map(fn($i)=>'Option '.$i,range(1,15));
$id=$e->save(1,1,$old,'Fifteen','',$options,15);
$draft=$e->question(1,1);check(count($draft['options'])===15 && (int)$draft['options'][14]['is_correct']===1,'15 options saved with last correct');
check((int)$db->fetchOne('SELECT COUNT(*) FROM answer_option WHERE revision_id=?',[$old])===2,'previous revision options unchanged');
$e->publishRevision(1,1,$id);check($db->fetchOne('SELECT status FROM question_revision WHERE id=?',[$id])==='published','15 options published');
$prev=$id;$options=array_map(fn($i)=>'Option '.$i,range(1,50));$correct=$options[14];array_splice($options,14,1);array_unshift($options,$correct);
$id=$e->save(1,1,$prev,'Fifty','',$options,1);$draft=$e->question(1,1);check(count($draft['options'])===50 && $draft['options'][0]['label']===$correct && (int)$draft['options'][0]['is_correct']===1,'50 options reordered and saved');
reject(fn()=>$e->save(1,1,$id,'Invalid','',array_map(fn($i)=>'Option '.$i,range(1,51)),1),DomainException::class);
check((int)$e->question(1,1)['id']===$id,'invalid input creates no revision');
$e->publishRevision(1,1,$id);check($db->fetchOne('SELECT status FROM question_revision WHERE id=?',[$id])==='published','50 options published');
check((int)$db->fetchOne('SELECT COUNT(*) FROM answer_option WHERE revision_id=? AND is_correct=1 AND position=15',[$prev])===1,'historical solution preserved');
check($db->fetchAllAssociative('PRAGMA foreign_key_check')===[],'foreign keys consistent');
echo "$n checks passed\n";
