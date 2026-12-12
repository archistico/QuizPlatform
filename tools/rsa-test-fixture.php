<?php
declare(strict_types=1);

/** Test-only RSA key; do not rely on the workstation's openssl.cnf. */
function quizRsaTestFixture(string $directory): array
{
    $config=$directory.'/rsa-fixture.cnf';
    $contents="[ req ]\ndistinguished_name = fixture_dn\n[ fixture_dn ]\ncommonName = QuizPlatform test fixture\n";
    if (file_put_contents($config,$contents)!==strlen($contents)) throw new RuntimeException('Cannot write RSA fixture configuration');
    try {
        $options=['config'=>$config,'private_key_type'=>OPENSSL_KEYTYPE_RSA,'private_key_bits'=>2048];
        $key=openssl_pkey_new($options);
        if ($key===false || !openssl_pkey_export($key,$pem,null,$options)) throw new RuntimeException('RSA fixture unavailable with isolated configuration');
        $details=openssl_pkey_get_details($key);
        if (!$details || !isset($details['rsa']['n'],$details['rsa']['e']) || $details['bits']!==2048) throw new RuntimeException('RSA fixture details unavailable');
        return [$pem,$details];
    } finally { if (!unlink($config)) throw new RuntimeException('Cannot remove RSA fixture configuration'); }
}
