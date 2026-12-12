<?php
declare(strict_types=1);
// Doubles for the DBAL boundary; actual integration is test-concurrency-dbal-r09c5b.php.
namespace Doctrine\DBAL\Driver {interface Exception extends \Throwable {public function getSQLState();}}
namespace Doctrine\DBAL\Exception {
    interface RetryableException extends \Throwable {}
    class DriverException extends \RuntimeException implements \Doctrine\DBAL\Driver\Exception {
        public function __construct(\Doctrine\DBAL\Driver\Exception $e, mixed $query) {parent::__construct($e->getMessage(),$e->getCode(),$e);}
        public function getSQLState(){return $this->getPrevious()->getSQLState();}
    }
    class LockWaitTimeoutException extends DriverException implements RetryableException {}
}
namespace Doctrine\DBAL {
    class FakePdo extends \PDO {
        public bool $active=false; public int $rollbacks=0;
        public function __construct(){}
        public function inTransaction():bool{return $this->active;}
        public function rollBack():bool{$this->active=false;++$this->rollbacks;return true;}
    }
    class Connection {
        public FakePdo $native;
        public bool $active=false,$connected=true,$conversionFails=false;
        public int $begins=0,$closes=0,$conversions=0,$lockFailures=0;
        public ?\Throwable $lockError=null,$commitError=null;
        public function __construct(){$this->native=new FakePdo();}
        public function isTransactionActive():bool{return $this->active;}
        public function isConnected():bool{return $this->connected;}
        public function getNativeConnection():\PDO{return $this->native;}
        public function beginTransaction():void{++$this->begins;$this->active=$this->native->active=$this->connected=true;}
        public function executeStatement(string $sql):void{if($this->lockFailures>0){--$this->lockFailures;throw $this->lockError;}}
        public function rollBack():void{$this->active=false;$this->native->rollBack();}
        public function commit():void{$this->active=false;if($this->commitError)throw $this->commitError;$this->native->active=false;}
        public function close():void{++$this->closes;$this->connected=$this->active=false;}
        public function convertException(\Doctrine\DBAL\Driver\Exception $e):\Doctrine\DBAL\Exception\DriverException{
            ++$this->conversions;if($this->conversionFails)throw new \TypeError('synthetic converter error');
            return new \Doctrine\DBAL\Exception\DriverException($e,null);
        }
        public function transactional(callable $fn):mixed{return $fn();}
    }
}
namespace {
    use App\Infrastructure\{SqliteDriverFailure,SqliteWrite};
    use Doctrine\DBAL\Connection;
    use Doctrine\DBAL\Exception\{DriverException,LockWaitTimeoutException,RetryableException};
    require __DIR__.'/../src/Infrastructure/SqliteDriverFailure.php';
    require __DIR__.'/../src/Infrastructure/SqliteWrite.php';
    final class PdoFailure extends PDOException implements \Doctrine\DBAL\Driver\Exception {
        public function __construct(mixed $native, string $state='HY000') {parent::__construct('synthetic opaque/localized error');$this->code=$state;$this->errorInfo=[$state,$native];}
        public function getSQLState():?string{return $this->errorInfo[0];}
    }
    $n=0;
    function ck(bool $ok,string $label):void{global $n;if(!$ok)throw new RuntimeException($label);++$n;echo "PASS $label\n";}
    function caught(callable $fn):Throwable{try{$fn();}catch(Throwable $e){return $e;}throw new RuntimeException('Expected exception');}
    foreach([[5,true],[6,true],[261,true],[517,true],[262,true],['5',true],[19,false],[787,false],[10,false],[13,false],[null,false],['HY000',false]] as [$native,$busy]){
        $raw=new PdoFailure($native);$x=SqliteDriverFailure::from($raw);
        ck(is_int($x->getCode())&&$x->getSQLState()==='HY000'&&$x->getPrevious()===$raw&&$x->isLockContention()===$busy,'native code '.var_export($native,true).' normalized and classified');
    }
    $db=new Connection();$db->commitError=new PdoFailure(5);$calls=0;
    $e=caught(function()use($db,&$calls){SqliteWrite::run($db,function()use(&$calls){++$calls;});});
    ck($e instanceof LockWaitTimeoutException&&$e->getCode()===5&&$e->getSQLState()==='HY000','SQLSTATE string commit contention becomes retryable with integer code');
    ck($calls===1&&$db->begins===1&&$db->native->rollbacks===1&&!$db->native->active&&!$db->active&&$db->closes===1,'failed commit rolls back native transaction, closes, never replays');
    $db=new Connection();$db->commitError=new PdoFailure(787,'23000');$calls=0;
    $e=caught(function()use($db,&$calls){SqliteWrite::run($db,function()use(&$calls){++$calls;});});
    ck($e instanceof DriverException&&!($e instanceof RetryableException)&&$e->getCode()===787&&$e->getSQLState()==='23000','nonbusy commit failure remains nonretryable');
    ck($calls===1&&$db->native->rollbacks===1&&$db->closes===1,'nonbusy commit cleanup');
    $db=new Connection();$db->commitError=new PdoFailure(10);$db->conversionFails=true;
    $e=caught(fn()=>SqliteWrite::run($db,fn()=>null));
    ck($e instanceof TypeError&&$db->native->rollbacks===1&&!$db->native->active&&$db->closes===1,'cleanup precedes even a failing converter');
    $db=new Connection();$db->lockError=new PdoFailure(5);$db->lockFailures=1;$calls=0;
    $result=SqliteWrite::run($db,function()use(&$calls){++$calls;return 42;});
    ck($result===42&&$calls===1&&$db->begins===2&&$db->native->rollbacks===1,'only pre-lock contention retries');
    $db=new Connection();$db->lockError=new PdoFailure(5);$db->lockFailures=3;$calls=0;
    $e=caught(function()use($db,&$calls){SqliteWrite::run($db,function()use(&$calls){++$calls;});});
    ck($e instanceof RetryableException&&$calls===0&&$db->begins===2&&$db->native->rollbacks===2,'bounded pre-lock retry');
    $db=new Connection();$db->lockError=new PdoFailure(10);$db->lockFailures=1;
    $e=caught(fn()=>SqliteWrite::run($db,fn()=>null));
    ck($e instanceof DriverException&&!($e instanceof RetryableException)&&$db->begins===1&&$db->native->rollbacks===1,'nonbusy pre-lock failure never retries');
    $db=new Connection();$original=new LockWaitTimeoutException(SqliteDriverFailure::from(new PdoFailure(5)),null);$calls=0;
    $e=caught(function()use($db,$original,&$calls){SqliteWrite::run($db,function()use($original,&$calls){++$calls;throw $original;});});
    ck($e===$original&&$calls===1&&$db->conversions===0&&$db->native->rollbacks===1,'already converted exception identity preserved; no replay');
    echo "$n isolated DBAL boundary checks passed\n";
}
