<?php
declare(strict_types=1);
require dirname(__DIR__).'/vendor/autoload.php';
use Doctrine\DBAL\{Configuration,DriverManager};
use Doctrine\DBAL\Exception\{RetryableException,UniqueConstraintViolationException};
use App\Infrastructure\{SqliteMiddleware,SqliteWrite};
use App\Identity\Accounts;
use App\Quiz\{SessionEngine,ActiveSessionConflict};
function connection(array $params): \Doctrine\DBAL\Connection {
    $cfg=new Configuration();$cfg->setMiddlewares([new SqliteMiddleware()]);
    return DriverManager::getConnection($params,$cfg);
}
function ck(bool $ok,string $label): void {global $n;if(!$ok)throw new RuntimeException($label);$n++;echo "PASS $label\n";}
function reject(callable $f,string $class): bool {try{$f();return false;}catch(Throwable $e){if(!$e instanceof $class)throw $e;return true;}}
// Isolated child process: same real service and separate connection, on Windows too.
if(($argv[1]??'')==='worker'){
    $db=connection(['driver'=>'pdo_sqlite','path'=>$argv[2]]);
    file_put_contents($argv[3],'ready');
    try {echo json_encode(['id'=>(new Accounts($db))->register($argv[4],$argv[5])],JSON_THROW_ON_ERROR);}
    catch(UniqueConstraintViolationException){echo '{"conflict":true}';}
    finally{$db->close();}
    exit;
}
$n=0;$path=tempnam(sys_get_temp_dir(),'quiz-c5b-');if($path===false)throw new RuntimeException('temp DB');
$a=$b=$mem=null;$proc=null;$ready=$path.'.ready';$primaryFailure=false;
try {
 $a=connection(['driver'=>'pdo_sqlite','path'=>$path]);$b=connection(['driver'=>'pdo_sqlite','path'=>$path]);$mem=connection(['driver'=>'pdo_sqlite','memory'=>true]);
 foreach([$a,$b,$mem] as $i=>$c)ck((int)$c->fetchOne('PRAGMA foreign_keys')===1&&(int)$c->fetchOne('PRAGMA busy_timeout')===5000,'middleware invariants connection '.$i);
 $b->close();ck((int)$b->fetchOne('PRAGMA foreign_keys')===1&&(int)$b->fetchOne('PRAGMA busy_timeout')===5000,'middleware reconnect');
 $a->fetchOne('PRAGMA journal_mode=WAL');
 foreach(['schema-r04.sql','schema-r09b.sql','schema-r09c3a2.sql','schema-r09c4.sql','schema-r09c4g1.sql','schema-r09c5b.sql'] as $f)foreach(explode($f==='schema-r09c4g1.sql'?'-- statement':';',file_get_contents(dirname(__DIR__).'/database/'.$f)) as $s)if(trim($s)!=='')$a->executeStatement($s);
 $accounts=new Accounts($a);$other=new Accounts($b);
 $id=$accounts->register('same','First');ck($other->register('same','Other')===$id,'same subject is idempotent');
 ck(reject(fn()=>$other->register('different','FIRST'),UniqueConstraintViolationException::class),'canonical nickname conflict');
 ck((int)$a->fetchOne('SELECT COUNT(*) FROM app_user')===1,'nickname conflict no orphan');
 $id2=$other->register('second','Second');
 ck(reject(fn()=>$other->rename($id2,'First'),UniqueConstraintViolationException::class),'rename collision');
 ck($other->profile($id2)['nickname']==='Second','rename rollback');
 // Hold writer lock; test exhausted contention without a ten-second delay.
 $b->executeStatement('PRAGMA busy_timeout=0');$a->beginTransaction();$a->executeStatement('UPDATE app_user SET id=id WHERE 0');$calls=0;
 ck(reject(function()use($b,&$calls){SqliteWrite::run($b,function()use(&$calls){$calls++;});},RetryableException::class),'DBAL contention classified as retryable');
 ck($calls===0&&!$b->isTransactionActive(),'lock failure never invokes mutation and rolls back');$a->rollBack();$b->executeStatement('PRAGMA busy_timeout=5000');
 // No replay when mutation itself raises a retryable exception, even after rollback.
 $calls=0;ck(reject(function()use($b,&$calls){SqliteWrite::run($b,function()use($b,&$calls){$calls++;$b->executeStatement("UPDATE app_user SET nickname='Temporary' WHERE id=1");throw new class('synthetic') extends RuntimeException implements RetryableException {};});},RetryableException::class),'post-lock retryable propagated');
 ck($calls===1&&$accounts->profile($id)['nickname']==='First','mutation not replayed; rollback complete');
 $run=function(string $sub,string $nick,string $expected)use($a,$path,$ready,&$proc){
  @unlink($ready);$proc=proc_open([PHP_BINARY,__FILE__,'worker',$path,$ready,$sub,$nick],[0=>['pipe','r'],1=>['pipe','w'],2=>['pipe','w']],$pipes);
  if(!is_resource($proc))throw new RuntimeException('proc_open unavailable');fclose($pipes[0]);
  try {$until=microtime(true)+5;while(!is_file($ready)&&microtime(true)<$until)usleep(10_000);if(!is_file($ready))throw new RuntimeException('child not ready');usleep(100_000);$a->commit();$out=stream_get_contents($pipes[1]);$err=stream_get_contents($pipes[2]);fclose($pipes[1]);fclose($pipes[2]);$code=proc_close($proc);$proc=null;ck($code===0&&$out===$expected,'parallel registration '.$sub);}
  finally{if(is_resource($proc)){proc_terminate($proc);foreach($pipes as $p)if(is_resource($p))fclose($p);proc_close($proc);$proc=null;}}
 };
 $a->beginTransaction();$a->executeStatement('UPDATE app_user SET id=id WHERE 0');$race=$accounts->register('race','Race');$run('race','Another',json_encode(['id'=>$race]));
 $a->beginTransaction();$a->executeStatement('UPDATE app_user SET id=id WHERE 0');$accounts->register('race-two','Taken');$run('race-three','Taken','{"conflict":true}');
 ck((int)$a->fetchOne("SELECT COUNT(*) FROM external_identity WHERE subject='race'")===1&&(int)$a->fetchOne("SELECT COUNT(*) FROM external_identity WHERE subject='race-three'")===0,'parallel identity and nickname atomic');
 $a->executeStatement("INSERT INTO book VALUES(1,'Book','book','Author','published'),(2,'Draft','draft','Author','draft')");$a->executeStatement("INSERT INTO macro_area VALUES(1,1,'Area',1),(2,2,'Area',1)");$a->executeStatement("INSERT INTO topic VALUES(1,1,'Topic',1),(2,2,'Topic',1)");$a->executeStatement("INSERT INTO question VALUES(1,1,1),(2,2,1)");$a->executeStatement("INSERT INTO question_revision(id,question_id,revision,prompt,status) VALUES(1,1,1,'Question','published'),(2,2,1,'Question','published')");$a->executeStatement("INSERT INTO answer_option(id,revision_id,position,label,is_correct) VALUES(1,1,1,'A',1),(2,1,2,'B',0),(3,2,1,'A',1),(4,2,2,'B',0)");
 $engine=new SessionEngine($a);$engine2=new SessionEngine($b);$sid=$engine->start($id,1,'practice');ck($engine2->start($id,1,'practice')===$sid,'same session resumes across connections');
 ck(reject(fn()=>$engine2->start($id,1,'competitive'),ActiveSessionConflict::class),'mixed session service conflict');
 ck(reject(fn()=>$b->executeStatement("INSERT INTO quiz_session(user_id,topic_id,mode,status,created_at) VALUES(?,1,'practice','open','now')",[$id]),UniqueConstraintViolationException::class),'database rejects second practice');
 ck($engine2->start($id2,1,'practice')!==$sid,'independent player session');
 $engine->abandon($id,$sid);ck($engine2->start($id,1,'competitive')!==$sid,'closed session permits new mode');
 $editorId=$accounts->register('editor','Editor');$access=new \App\Editorial\EditorialAccess($b,'editor');$ranking=new \App\Ranking\RankingEngine($b,new \App\Ranking\LocalRanking());$editor=new \App\Editorial\EditorialCatalog($b,$ranking,$access);
 $accounts->delete($editorId);ck(reject(fn()=>$editor->publishBook($editorId,2),\Symfony\Component\HttpKernel\Exception\AccessDeniedHttpException::class),'deleted editor cannot publish');
 ck($a->fetchOne('SELECT status FROM book WHERE id=2')==='draft','unauthorized publication unchanged');
 $accounts->delete($id2);ck($other->profile($id2)===null&&(int)$a->fetchOne('SELECT COUNT(*) FROM quiz_session WHERE user_id=?',[$id2])===0,'delete cascades with second connection');
 // In DELETE journal mode a reader can block COMMIT even after writer acquisition.
 $b->close();$a->fetchOne('PRAGMA journal_mode=DELETE');$b->fetchOne('PRAGMA foreign_keys');
 $a->beginTransaction();$a->fetchOne('SELECT COUNT(*) FROM app_user');$b->executeStatement('PRAGMA busy_timeout=0');$calls=0;
 ck(reject(function()use($b,&$calls,$id){SqliteWrite::run($b,function()use($b,&$calls,$id){$calls++;$b->executeStatement("UPDATE app_user SET nickname='NotCommitted' WHERE id=?",[$id]);});},RetryableException::class),'commit contention classified as retryable');
 $a->rollBack();ck($calls===1&&!$b->isTransactionActive()&&$other->profile($id)['nickname']==='First','failed commit rolls back and never replays');
 ck((int)$b->fetchOne('PRAGMA foreign_keys')===1&&(int)$b->fetchOne('PRAGMA busy_timeout')===5000,'connection restored after failed commit');
 // A separate writer must immediately acquire the lock; a read alone cannot prove cleanup.
 $a->executeStatement('PRAGMA busy_timeout=0');$a->beginTransaction();$a->executeStatement('UPDATE app_user SET id=id WHERE 0');$a->commit();
 ck(!$b->getNativeConnection()->inTransaction(),'no native transaction after reconnect; independent writer succeeds');
 $a->executeStatement('CREATE TABLE deferred_fixture(user_id INTEGER REFERENCES app_user(id) DEFERRABLE INITIALLY DEFERRED)');
 $calls=0;$failure=null;
 try {SqliteWrite::run($b,function()use($b,&$calls){$calls++;$b->executeStatement('INSERT INTO deferred_fixture VALUES(-1)');});}
 catch(\Doctrine\DBAL\Exception\DriverException $e){$failure=$e;}
 ck($failure!==null&&!($failure instanceof RetryableException),'deferred foreign key commit failure not retryable');
 unset($failure);
 ck($calls===1&&!$b->isTransactionActive()&&(int)$a->fetchOne('SELECT COUNT(*) FROM deferred_fixture')===0,'nonretryable commit rollback and no replay');
 $a->beginTransaction();$a->executeStatement('UPDATE app_user SET id=id WHERE 0');$a->commit();
 ck((int)$b->fetchOne('PRAGMA foreign_keys')===1,'reconnect after nonretryable commit');
 $a->executeStatement('DROP TABLE deferred_fixture');$a->executeStatement('PRAGMA busy_timeout=5000');
 // Actual framework subscriber response, isolated exception (not HTTP transport).
 foreach(['APP_ENV'=>'test','APP_DEBUG'=>'0','APP_SECRET'=>'synthetic-only','DATABASE_URL'=>'sqlite:///:memory:','GOOGLE_CLIENT_ID'=>'','GOOGLE_CLIENT_SECRET'=>'','GOOGLE_REDIRECT_URI'=>'http://localhost/auth/google/callback','EDITOR_GOOGLE_SUBJECTS'=>''] as $k=>$v){$_SERVER[$k]=$_ENV[$k]=$v;putenv($k.'='.$v);}
 $kernel=new \App\Kernel('test',true);$kernel->boot();
 $real=$kernel->getContainer()->get('doctrine')->getConnection();ck((int)$real->fetchOne('PRAGMA foreign_keys')===1&&(int)$real->fetchOne('PRAGMA busy_timeout')===5000,'configured Symfony middleware');
 $event=new \Symfony\Component\HttpKernel\Event\ExceptionEvent($kernel,\Symfony\Component\HttpFoundation\Request::create('/'),\Symfony\Component\HttpKernel\HttpKernelInterface::MAIN_REQUEST,new class('private SQL') extends RuntimeException implements RetryableException {});
 (new \App\Infrastructure\DatabaseBusyResponse())->handle($event);$res=$event->getResponse();ck($res!==null&&$res->getStatusCode()===503&&$res->headers->get('Retry-After')==='2'&&!str_contains($res->getContent(),'private SQL'),'busy response generic 503');$kernel->shutdown();
 ck($a->fetchAllAssociative('PRAGMA foreign_key_check')===[],'final foreign keys');
 echo "$n checks passed\n";
 } catch (Throwable $e) { $primaryFailure=true; throw $e; }
finally {
    // Close all connections and release references before deleting Windows files.
    $cleanupErrors=[];
    foreach([$a,$b,$mem] as $c) if($c){
        try {if($c->isTransactionActive())$c->rollBack();}
        catch(Throwable $e){$cleanupErrors[]='DBAL rollback: '.$e->getMessage();}
        finally {$c->close();}
    }
    unset($c,$a,$b,$mem,$accounts,$other,$engine,$engine2,$access,$ranking,$editor,$run,$e);
    gc_collect_cycles();
    foreach([$ready,$path,$path.'-wal',$path.'-shm',$path.'-journal'] as $f){
        // Bounded wait for file-handle release; do not silently pass a leaked fixture.
        for($i=0;$i<20&&is_file($f);$i++){if(@unlink($f))break;usleep(50_000);clearstatcache(true,$f);gc_collect_cycles();}
        if(is_file($f))$cleanupErrors[]='Temporary SQLite fixture not removed: '.basename($f);
    }
    if($cleanupErrors){
        $message=implode('; ',$cleanupErrors);
        if($primaryFailure)fwrite(STDERR,$message."\n");else throw new RuntimeException($message);
    }
}
