<?php
declare(strict_types=1);
require __DIR__.'/rsa-test-fixture.php';
$n=0;
function ck(bool $ok,string $label): void {global $n;if(!$ok)throw new RuntimeException($label);++$n;echo "PASS $label\n";}
$dir=sys_get_temp_dir().'/quiz-rsa-'.bin2hex(random_bytes(8));
if(!mkdir($dir,0700))throw new RuntimeException('fixture directory');
$original=getenv('OPENSSL_CONF');
try {
    $broken=$dir.'/broken.cnf';
    file_put_contents($broken,"[ req ]\ndistinguished_name = fixture_dn\nx509_extensions = missing_v3_ca\n[ fixture_dn ]\ncommonName = broken\n");
    putenv('OPENSSL_CONF='.$broken);
    [$pem,$details]=quizRsaTestFixture($dir);
    ck($details['bits']===2048&&$details['type']===OPENSSL_KEYTYPE_RSA,'RSA key generated with isolated config despite broken default');
    ck(getenv('OPENSSL_CONF')===$broken,'helper does not alter global OpenSSL configuration');
    ck(!file_exists($dir.'/rsa-fixture.cnf'),'temporary config removed');
    $data='QuizPlatform synthetic RS256 signing fixture';
    ck(openssl_sign($data,$sig,$pem,OPENSSL_ALGO_SHA256),'real SHA-256 RSA signing');
    ck(openssl_verify($data,$sig,$details['key'],OPENSSL_ALGO_SHA256)===1,'valid RSA signature');
    ck(openssl_verify($data.' changed',$sig,$details['key'],OPENSSL_ALGO_SHA256)===0,'altered payload rejected');
    $sig[0]=chr(ord($sig[0])^1);
    ck(openssl_verify($data,$sig,$details['key'],OPENSSL_ALGO_SHA256)===0,'altered signature rejected');
    [$pem2,$details2]=quizRsaTestFixture($dir);
    ck($details2['rsa']['n']!==$details['rsa']['n'],'fresh ephemeral key each run');
} finally {putenv($original===false?'OPENSSL_CONF':'OPENSSL_CONF='.$original);foreach(glob($dir.'/*') as $f)unlink($f);rmdir($dir);}
echo "$n RSA fixture checks passed\n";
