<?php
declare(strict_types=1);
require __DIR__.'/../src/Infrastructure/AuthRateLimit.php';
require __DIR__.'/../src/Infrastructure/ProductionPolicy.php';
require __DIR__.'/../src/Identity/IdentityVerificationException.php';
require __DIR__.'/../src/Identity/OidcChecks.php';
use App\Infrastructure\{AuthRateLimit as L,ProductionPolicy as P};
use App\Identity\OidcChecks as O;
$n=0;
function check(bool $ok,string $label): void {global $n;if(!$ok)throw new RuntimeException($label);++$n;echo "PASS $label\n";}
function reject(callable $f,string $label): void {try{$f();}catch(RuntimeException|DomainException|JsonException){check(true,$label);return;}throw new RuntimeException($label);}
$dir=sys_get_temp_dir().'/quiz-rate-'.bin2hex(random_bytes(8));$s='synthetic-key-0123456789-abcdefgh';$l=new L($dir,$s);
try {
 check(L::applies('google_start','POST')&&!L::applies('google_start','GET')&&L::applies('google_callback','GET')&&!L::applies('google_callback','HEAD'),'route/method selection');
 check(!L::applies('quiz_answer','POST')&&!L::applies('account_settings','GET')&&!L::applies('logout','POST'),'ordinary gameplay and logout unaffected');
 for($i=0;$i<10;$i++)check($l->consume('google_start','192.0.2.1',601)===0,'start allowed '.($i+1));
 check($l->consume('google_start','192.0.2.1',601)===599,'quota and exact retry');
 check($l->consume('google_start','::ffff:192.0.2.1',601)===599,'mapped IPv4 same bucket');
 check($l->consume('google_start','192.0.2.2',601)===0,'different IP');
 check($l->consume('google_callback','192.0.2.1',601)===0,'separate scope');
 for($i=0;$i<5;$i++)check($l->consume('account_delete','2001:db8:0:1::1',601)===0,'delete allowed '.($i+1));
 check($l->consume('account_delete','2001:db8:0:1::2',601)===599,'IPv6 /64 same bucket');
 check($l->consume('account_delete','2001:db8:0:2::1',601)===0,'different IPv6 prefix');
 $raw=file_get_contents($dir.'/auth.json');check(!str_contains($raw,'192.0.2.')&&!str_contains($raw,'2001:db8')&&!str_contains($raw,$s),'no raw IP or key');
 check($l->consume('google_start','192.0.2.1',1199)===1,'last second');
 check($l->consume('google_start','192.0.2.1',1200)===0,'reset at window');
 check(count(json_decode(file_get_contents($dir.'/auth.json'),true)['counts'])===1,'expired window replaced');
 reject(fn()=>$l->consume('google_start','bad',1200),'invalid IP fails closed');
 reject(fn()=>$l->consume('google_start','192.0.2.1',600),'clock regression fails closed');
 // Exhausted cardinality: old keys still usable; new keys blocked.
 $state=json_decode(file_get_contents($dir.'/auth.json'),true);for($i=0;count($state['counts'])<10000;$i++)$state['counts'][hash('sha256','fixture-'.$i)]=1;
 file_put_contents($dir.'/auth.json',json_encode($state));
 check($l->consume('google_start','192.0.2.1',1201)===0,'existing key at capacity');
 check($l->consume('google_start','192.0.2.2',1201)===599,'new key at capacity');
 file_put_contents($dir.'/auth.json','broken');reject(fn()=>$l->consume('google_start','192.0.2.1',1200),'corrupt store fails closed');
 reject(fn()=>(new L($dir.'/auth.json',$s))->consume('google_start','192.0.2.1',1200),'unavailable directory fails closed');
 $origin='https://quiz.example.org';$callback=$origin.'/auth/google/callback';
 check(P::configured($origin,$s,$callback,false),'production configuration valid');
 foreach(['http://quiz.example.org','https://quiz.example.org/','https://quiz.example.org:8443','https://quiz.example.org@evil.example','https://quiz.example.org/path',''] as $bad)check(!P::configured($bad,$s,$callback,false),'reject origin '.$bad);
 check(!P::configured($origin,'short',$callback,false)&&!P::configured($origin,str_repeat('x',32),$callback,false),'reject weak placeholder secret');
 check(!P::configured($origin,$s,$callback,true)&&!P::configured($origin,$s,'http://other.example/auth/google/callback',false),'reject debug and wrong callback');
 check(P::accepts($origin,true,$origin)&&!P::accepts($origin,false,$origin)&&!P::accepts($origin,true,'https://evil.example'),'HTTPS and exact host');
 $f=['state'=>'s','nonce'=>'n','verifier'=>'v','time'=>100];
 foreach([['time'=>'100'],['state'=>[]],['verifier'=>''],['nonce'=>[]]] as $bad)reject(fn()=>O::state(array_replace($f,$bad),'s',101),'reject malformed OIDC flow');
 $claims=['iss'=>'https://accounts.google.com','aud'=>'client','sub'=>'123','nonce'=>'n','iat'=>102,'exp'=>102];reject(fn()=>O::subject($claims,'client','n',101),'reject exp <= iat');
} finally {if(is_dir($dir)){foreach(glob($dir.'/*') as $f)unlink($f);rmdir($dir);}}
echo "$n security policy checks passed\n";
