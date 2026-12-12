<?php
declare(strict_types=1);
// Requires actual Composer dependencies; no network, no development database.
require __DIR__.'/../vendor/autoload.php';
require __DIR__.'/rsa-test-fixture.php';
use App\Infrastructure\{AuthRateLimit,AuthThrottle,ProductionRequestGuard};
use App\Identity\{GoogleOidc,IdentityVerificationException};
use Symfony\Component\HttpFoundation\{Request,Response};
use Symfony\Component\HttpKernel\{HttpKernelInterface,KernelEvents};
use Symfony\Component\HttpKernel\Event\RequestEvent;
use Symfony\Component\HttpClient\{MockHttpClient,Response\MockResponse};
$n=0;
function check(bool $ok,string $label): void {global $n;if(!$ok)throw new RuntimeException($label);++$n;echo "PASS $label\n";}
$kernel=new class implements HttpKernelInterface {public function handle(Request $request,int $type=self::MAIN_REQUEST,bool $catch=true): Response {return new Response();}};
$secret='synthetic-key-0123456789-abcdefgh';$origin='https://quiz.example.org';$callback=$origin.'/auth/google/callback';
function event($kernel,string $url,string $method='GET',string $route='',int $type=HttpKernelInterface::MAIN_REQUEST): RequestEvent {
    $r=Request::create($url,$method,[],[],[],['REMOTE_ADDR'=>'192.0.2.1']);$r->attributes->set('_route',$route);return new RequestEvent($kernel,$r,$type);
}
$guard=new ProductionRequestGuard('prod',false,$origin,$secret,$callback);
foreach([[$origin,0],['http://quiz.example.org',400],['https://evil.example.org',400]] as [$url,$status]) {
    $e=event($kernel,$url);$guard->check($e);check(($e->getResponse()?->getStatusCode()??0)===$status,'origin guard '.$url);
}
$e=event($kernel,'http://quiz.example.org');$e->getRequest()->headers->set('X-Forwarded-Proto','https');$guard->check($e);check($e->getResponse()?->getStatusCode()===400,'untrusted forwarded proto ignored');
$e=event($kernel,$origin);(new ProductionRequestGuard('prod',false,'',$secret,$callback))->check($e);check($e->getResponse()?->getStatusCode()===503,'unconfigured production');
$e=event($kernel,'http://localhost');(new ProductionRequestGuard('test',true,'','',''))->check($e);check(!$e->hasResponse(),'test HTTP allowed');
$dir=sys_get_temp_dir().'/quiz-throttle-'.bin2hex(random_bytes(8));
try {
    $limiter=new AuthRateLimit($dir,$secret);$throttle=new AuthThrottle($limiter);
    // Use current window; avoid a flaky boundary by waiting only when crossing it during this local test.
    $start=time();if($start%600>=598) {sleep(600-$start%600);}
    for($i=0;$i<10;$i++) {$e=event($kernel,$origin,'POST','google_start');$throttle->check($e);check(!$e->hasResponse(),'allowed auth attempt '.($i+1));}
    $e=event($kernel,$origin,'POST','google_start');$throttle->check($e);check($e->getResponse()?->getStatusCode()===429&&((int)$e->getResponse()->headers->get('Retry-After'))>0,'HTTP 429 and Retry-After');
    $e=event($kernel,$origin,'POST','quiz_answer');$throttle->check($e);check(!$e->hasResponse(),'gameplay unaffected');
    $e=event($kernel,$origin,'POST','google_start',HttpKernelInterface::SUB_REQUEST);$throttle->check($e);check(!$e->hasResponse(),'subrequest ignored');
    file_put_contents($dir.'/auth.json','invalid');$e=event($kernel,$origin,'POST','google_start');$throttle->check($e);check($e->getResponse()?->getStatusCode()===503,'storage failure HTTP 503');
    // Exercise the real JWT boundary via mocked HTTP, with no external network.
    $f=['state'=>'s','nonce'=>'n','verifier'=>'v','time'=>time()];
    $http=new MockHttpClient([new MockResponse(json_encode(['id_token'=>str_repeat('x',16385)]))]);
    $oidc=new GoogleOidc($http,'synthetic','synthetic',$callback);
    try{$oidc->exchange('code',$f);throw new RuntimeException('oversized token accepted');}catch(IdentityVerificationException){check(true,'oversized ID token refused');}
    check($http->getRequestsCount()===1,'no JWKS call after invalid token');
    $http=new MockHttpClient([new MockResponse('{"id_token":"x"}'),new MockResponse('{"keys":"bad"}')]);$oidc=new GoogleOidc($http,'synthetic','synthetic',$callback);
    try{$oidc->exchange('code',$f);throw new RuntimeException('invalid JWKS accepted');}catch(IdentityVerificationException){check(true,'malformed JWKS refused');}
    $http=new MockHttpClient([]);$oidc=new GoogleOidc($http,'synthetic','synthetic',$callback);
    try{$oidc->exchange(str_repeat('x',4097),$f);throw new RuntimeException('oversized code accepted');}catch(IdentityVerificationException){check(true,'oversized authorization code refused');}
    check($http->getRequestsCount()===0,'no external exchange after invalid code');
    // Real RS256 signature verification against a local, generated RSA JWK.
    [$pem,$details]=quizRsaTestFixture($dir);
    $b64=static fn(string $v):string=>rtrim(strtr(base64_encode($v),'+/','-_'),'=');
    $jwk=['keys'=>[['kty'=>'RSA','kid'=>'fixture','alg'=>'RS256','use'=>'sig','n'=>$b64($details['rsa']['n']),'e'=>$b64($details['rsa']['e'])]]];
    $claims=['iss'=>'https://accounts.google.com','aud'=>'synthetic','sub'=>'fixture-sub','nonce'=>'n','iat'=>time(),'exp'=>time()+300];
    $exchange=static function(string $jwt)use($jwk,$callback,$f): string {
        $mock=new MockHttpClient([new MockResponse(json_encode(['id_token'=>$jwt])),new MockResponse(json_encode($jwk))]);
        return (new GoogleOidc($mock,'synthetic','synthetic',$callback))->exchange('code',$f);
    };
    $jwt=\Firebase\JWT\JWT::encode($claims,$pem,'RS256','fixture');
    check($exchange($jwt)==='fixture-sub','valid RS256 token accepted');
    $wrongNonce=\Firebase\JWT\JWT::encode(array_replace($claims,['nonce'=>'different']),$pem,'RS256','fixture');
    try{$exchange($wrongNonce);throw new RuntimeException('wrong nonce accepted');}catch(IdentityVerificationException){check(true,'signed wrong nonce refused');}
    $parts=explode('.',$jwt);$parts[2]=($parts[2][0]==='A'?'B':'A').substr($parts[2],1);
    try{$exchange(implode('.',$parts));throw new RuntimeException('tampered signature accepted');}catch(IdentityVerificationException){check(true,'tampered RS256 signature refused');}
    $wrongAlg=\Firebase\JWT\JWT::encode($claims,str_repeat('x',32),'HS256','fixture');
    try{$exchange($wrongAlg);throw new RuntimeException('wrong JWT algorithm accepted');}catch(IdentityVerificationException){check(true,'HS256 token refused against RSA keys');}

} finally {if(is_dir($dir)){foreach(glob($dir.'/*') as $f)unlink($f);rmdir($dir);}}
check(AuthThrottle::getSubscribedEvents()[KernelEvents::REQUEST][1]===0 && ProductionRequestGuard::getSubscribedEvents()[KernelEvents::REQUEST][1]===64,'listener priority contract');
echo "$n Symfony request and mock OIDC checks passed\n";
