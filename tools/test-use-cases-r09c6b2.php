<?php
declare(strict_types=1);
// Isolated collaboration test: doubles only, not a DBAL/Symfony integration test.
namespace App\Quiz {
    final class SessionEngine {
        public array $calls=[];
        public function start(int $u,int $t,string $m):int {$this->calls[]=['start',$u,$t,$m];return 10;}
        public function startReview(int $u,int $t):int {$this->calls[]=['review',$u,$t];return 11;}
        public function answer(int $u,int $s,int $q,int $o):array {$this->calls[]=['answer',$u,$s,$q,$o];return [];}
        public function abandon(int $u,int $s):void {$this->calls[]=['abandon',$u,$s];}
        public function switchSession(int $u,int $s,int $t,string $m,callable $close):int {
            $this->calls[]=['switch',$u,$s,$t,$m];$close();$this->calls[]=['replacement'];return 12;
        }
    }
}
namespace App\Ranking {
    final class RankingEngine {
        public array $calls=[]; public bool $fail=false;
        public function afterQuizMutation(int $u,int $s,callable $mutation):void {
            $this->calls[]=['before',$u,$s];if($this->fail)throw new \DomainException('test');
            $mutation();$this->calls[]=['after',$u,$s];
        }
    }
}
namespace Doctrine\DBAL {
    final class Connection {
        public bool $active=false;public array $rows=[];public bool $fail=false;
        public function isTransactionActive():bool {return $this->active;}
        public function insert(string $table,array $row):int {if($this->fail)throw new \RuntimeException('audit failed');$this->rows[]=[$table,$row];return 1;}
    }
}
namespace {
    require __DIR__.'/../src/Quiz/QuizPlay.php';
    require __DIR__.'/../src/Editorial/EditorialAudit.php';
    $n=0;
    function check(bool $ok,string $label):void {global $n;if(!$ok)throw new RuntimeException($label);++$n;echo "PASS $label\n";}
    $s=new App\Quiz\SessionEngine();$r=new App\Ranking\RankingEngine();$p=new App\Quiz\QuizPlay($s,$r);
    check($p->start(1,2,'competitive')===10 && $s->calls===[['start',1,2,'competitive']],'competitive delegates');
    check($p->start(1,2,'review')===11 && end($s->calls)===['review',1,2],'review delegates');
    check($r->calls===[],'start has no ranking mutation');
    $p->answer(1,10,20,30);
    check(end($s->calls)===['answer',1,10,20,30] && $r->calls===[['before',1,10],['after',1,10]],'answer inside ranking callback');
    $p->abandon(1,10);check(end($s->calls)===['abandon',1,10] && end($r->calls)===['after',1,10],'abandon inside ranking callback');
    check($p->switchSession(1,10,3,'practice')===12 && array_slice($s->calls,-3)===[['switch',1,10,3,'practice'],['abandon',1,10],['replacement']],'switch closes expected session before replacement');
    check(end($r->calls)===['after',1,10],'switch ranks old session');
    $before=$s->calls;$r->fail=true;
    try{$p->answer(1,10,20,30);throw new RuntimeException('expected error');}catch(DomainException $e){check($e->getMessage()==='test' && $s->calls===$before,'wrapper failure propagated without mutation');}
    $db=new Doctrine\DBAL\Connection();
    try{App\Editorial\EditorialAudit::record($db,1,2,3,4,'save');throw new RuntimeException('expected error');}catch(LogicException){check($db->rows===[],'audit outside transaction refused');}
    $db->active=true;App\Editorial\EditorialAudit::record($db,1,2,3,4,'save');
    [$table,$row]=$db->rows[0];$time=$row['recorded_at'];unset($row['recorded_at']);
    check($table==='editorial_audit' && $row===['actor_id'=>1,'book_id'=>2,'question_id'=>3,'revision_id'=>4,'action'=>'save'],'audit fields unchanged');
    check((bool)preg_match('/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+00:00$/',$time),'UTC audit timestamp format');
    App\Editorial\EditorialAudit::record($db,1,2,null,null,'publish_book');check($db->rows[1][1]['question_id']===null && $db->rows[1][1]['revision_id']===null,'book audit null references');
    $db->fail=true;try{App\Editorial\EditorialAudit::record($db,1,2,3,4,'retire');throw new LogicException('expected error');}catch(RuntimeException $e){check($e->getMessage()==='audit failed' && count($db->rows)===2,'audit failure propagates');}
    echo "$n collaboration checks passed (doubles)\n";
}
