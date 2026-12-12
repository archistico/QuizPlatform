<?php
declare(strict_types=1);
require __DIR__.'/../src/Content/InlineText.php';
require __DIR__.'/../src/Editorial/RevisionInput.php';
use App\Content\InlineText as T;
use App\Editorial\RevisionInput;
$n=0;
function check(bool $ok,string $label):void {global $n;if(!$ok)throw new RuntimeException($label);echo "PASS $label\n";++$n;}
function reject(callable $f,string $label):void {try{$f();}catch(DomainException){check(true,$label);return;}throw new RuntimeException('Unexpected acceptance: '.$label);}
if (($argv[1]??'')==='--batch') {
    $fields=json_decode(stream_get_contents(STDIN),true,512,JSON_THROW_ON_ERROR);
    $res=[];foreach($fields as [$plain,$markup])$res[]=T::verified($plain,$markup);
    echo json_encode($res,JSON_THROW_ON_ERROR|JSON_UNESCAPED_UNICODE);exit;
}
check(T::parse('A &amp; B')===['plain'=>'A & B','html'=>null],'plain entity decoding');
check(T::parse('<em>caffè</em> &lt; 3')===['plain'=>'caffè < 3','html'=>'<em>caffè</em> &lt; 3'],'italic and literal comparison');
check(T::parse('<strong><em>x</em></strong><br/>H<sub>2</sub>O e x<sup>2</sup>')['plain']==="x\nH2O e x2",'nested, line break, subscript and superscript');
check(T::parse('<span class="small-caps">Roma</span>')['html']==='<span class="small-caps">Roma</span>','small caps');
check(T::parse('<u>testo</u>')['html']==='<u>testo</u>','underline');
check(T::verified('a b','<em>a</em>  b')==='<em>a</em>  b','normalized whitespace parity');
check(T::render('<script>alert(1)</script>',null)==='&lt;script&gt;alert(1)&lt;/script&gt;','legacy literal HTML escaped');
check(T::render('x','<img src=x onerror=alert(1)>')==='x','malicious stored fragment fails closed');
check(T::render('real','<em>fake</em>')==='real','mismatched stored fragment fails closed');
check(T::render('A < B','<em>A</em> &lt; B')==='<em>A</em> &lt; B','verified render');
check(T::parse(T::render('A &amp; B < C',null))['plain']==='A &amp; B < C','legacy editor roundtrip including literal entity');
check(T::parse('&lt;script&gt;')['plain']==='<script>','encoded markup is literal');
check(T::render('<script>','<em>&lt;script&gt;</em>')==='<em>&lt;script&gt;</em>','encoded dangerous text stays escaped');
foreach(['<script>x</script>','<svg/onload=alert(1)>','<em onclick="x">a</em>','<a href="javascript:alert(1)">x</a>','<span class="small-caps" style="x">a</span>','<span>a</span>','<EM>x</EM>','<!--x-->','<em>x','<em><u>x</em></u>','</textarea>','a < b','<br onload=x>','<!DOCTYPE x>','<iframe>','<em>'.str_repeat('<u>',17).str_repeat('</u>',17).'</em>',"x\0y", "\xff"] as $i=>$bad)reject(fn()=>T::parse($bad),'reject unsafe or malformed fragment '.$i);
reject(fn()=>T::verified('a','<em>b</em>'),'import mismatch rejected');
$v=RevisionInput::formatted('<em>Domanda</em>','<strong>Spiegazione</strong>',['<u>uno</u>','due'],2);
check($v['prompt']==='Domanda' && $v['prompt_markup']==='<em>Domanda</em>' && $v['option_markup']===['<u>uno</u>',null] && $v['correct']===2,'editor plain and markup separated');
reject(fn()=>RevisionInput::formatted('x','',['<em>a</em>','a'],1),'formatting cannot disguise duplicate alternatives');
reject(fn()=>RevisionInput::formatted('<em></em>','',['a','b'],1),'empty visible prompt rejected');
reject(fn()=>RevisionInput::formatted('x','',['a','<u> </u>'],1),'empty visible option rejected');
reject(fn()=>RevisionInput::formatted('&nbsp;','',['a','b'],1),'nonbreaking space alone is not a question');
reject(fn()=>RevisionInput::formatted('x','',['a','&nbsp;'],1),'nonbreaking space alone is not an alternative');
echo "$n/$n checks passed\n";
