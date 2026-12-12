<?php
declare(strict_types=1);
require __DIR__.'/../src/Identity/IdentityVerificationException.php';
require __DIR__.'/../src/Identity/OidcChecks.php';
use App\Identity\OidcChecks as C;
$n=0;function check(bool $ok):void{global $n;if(!$ok)throw new RuntimeException('check failed');$n++;}function reject(callable $f):void{try{$f();}catch(DomainException){check(true);return;}throw new RuntimeException('expected rejection');}
check(C::nickname('Dante_23')==='dante_23');foreach(['admin','a','A B','<script>','àbc',str_repeat('a',25)] as $v)reject(fn()=>C::nickname($v));
check(C::challenge('dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk')==='E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM');
$f=['state'=>'s','nonce'=>'n','verifier'=>'v','time'=>100];C::state($f,'s',101);check(true);reject(fn()=>C::state($f,'x',101));reject(fn()=>C::state($f,'s',701));reject(fn()=>C::state([], 's',101));
$c=['iss'=>'https://accounts.google.com','aud'=>'client','sub'=>'123','nonce'=>'n','iat'=>100,'exp'=>200];check(C::subject($c,'client','n',101)==='123');foreach(['iss'=>'bad','aud'=>'other','nonce'=>'x','exp'=>101,'iat'=>1000,'sub'=>'','azp'=>'other'] as $k=>$v)reject(fn()=>C::subject(array_replace($c,[$k=>$v]),'client','n',101));echo "$n identity checks passed\n";
