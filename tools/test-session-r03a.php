<?php
declare(strict_types=1);
// Pure in-memory contract prototype, not a Symfony implementation.
final class Session {
 public array $answers=[];public int $cursor=0;public bool $shown=false;public bool $closed=false;
 public function __construct(public readonly array $ids,private array $correct){}
 public function show():int{if($this->closed)throw new LogicException('closed');$this->shown=true;return $this->ids[$this->cursor];}
 public function answer(int $id,int $choice):void{if(isset($this->answers[$id]))throw new LogicException('duplicate');if($this->closed||!$this->shown||$id!==$this->ids[$this->cursor])throw new LogicException('invalid');$this->answers[$id]=(int)($choice===$this->correct[$id]);$this->advance();}
 private function advance():void{$this->shown=false;$this->cursor++;$this->closed=$this->cursor===count($this->ids);}
 public function abandon():void{if($this->closed)return;if($this->shown)$this->answers[$this->ids[$this->cursor]]=0;$this->closed=true;}
}
$n=0;function check(bool $v,string $name):void{global $n;if(!$v)throw new RuntimeException($name);$n++;echo "PASS $name\n";}
function rejects(callable $f):bool{try{$f();return false;}catch(LogicException){return true;}}
$s=new Session([1,2,3],[1=>2,2=>3,3=>1]);check($s->show()===1,'first exposure');check($s->show()===1,'resume same question');check(rejects(fn()=>$s->answer(2,3)),'cannot skip');$s->answer(1,2);check($s->answers===[1=>1],'persist confirmed');check(rejects(fn()=>$s->answer(1,2)),'duplicate rejected');check($s->show()===2,'next');$s->abandon();check($s->answers===[1=>1,2=>0],'abandon exposed only');check(!isset($s->answers[3]),'unseen not penalized');check(rejects(fn()=>$s->show()),'closed cannot resume');$s->abandon();check(count($s->answers)===2,'abandon idempotent');$t=new Session([4],[4=>1]);$t->abandon();check($t->answers===[],'unseen session no penalty');$t=new Session([4],[4=>1]);$t->show();$t->answer(4,0);check($t->closed&&$t->answers===[4=>0],'final answer closes');echo "$n checks passed\n";
