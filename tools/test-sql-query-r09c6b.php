<?php
declare(strict_types=1);
use App\Infrastructure\SqlQuery;

$root=dirname(__DIR__);
require $root.'/src/Infrastructure/SqlQuery.php';
$n=0;
function check(bool $ok,string $label): void {
    global $n;
    if (!$ok) throw new RuntimeException($label);
    ++$n; echo "PASS $label\n";
}
$expected=[];
foreach (glob($root.'/database/*/*.sql') as $path) {
    $expected[]=basename(dirname($path)).'/'.basename($path,'.sql');
}
$actual=array_map(fn(SqlQuery $q)=>$q->value,SqlQuery::cases());
sort($expected);sort($actual);
check($expected===$actual,'all runtime SQL files explicitly enumerated');
foreach (SqlQuery::cases() as $query) {
    check($query->read('missing')===file_get_contents($root.'/database/'.$query->value.'.sql'),'exact bytes '.$query->value);
}
check(SqlQuery::tryFrom('../schema-r04')===null,'relative traversal not an enum case');
check(SqlQuery::tryFrom('schema-r04')===null,'schema migration not a runtime enum case');
check(SqlQuery::tryFrom('ranking/unknown')===null,'unknown query rejected');
// Isolated child with a copy of the exact implementation; never rename live resources.
$tmp=sys_get_temp_dir().DIRECTORY_SEPARATOR.'quiz-sql-'.bin2hex(random_bytes(12));
mkdir($tmp.'/src/Infrastructure',0700,true);
mkdir($tmp.'/database/catalog',0700,true);
copy($root.'/src/Infrastructure/SqlQuery.php',$tmp.'/src/Infrastructure/SqlQuery.php');
$child=<<<'CODE'
require $argv[1].'/src/Infrastructure/SqlQuery.php';
$q=App\Infrastructure\SqlQuery::CatalogBooks;
$p=$argv[1].'/database/catalog/books.sql';
file_put_contents($p,"SELECT 1;\n");
if($q->read('missing')!=="SELECT 1;\n")exit(1);
file_put_contents($p,"SELECT 2;\n");
if($q->read('missing')!=="SELECT 2;\n")exit(2);
unlink($p);
try { @$q->read('expected error'); exit(3); }
catch(RuntimeException $e){if($e->getMessage()!=='expected error')exit(4);}
CODE;
try {
    $process=proc_open([PHP_BINARY,'-r',$child,'--',$tmp],[0=>['pipe','r'],1=>['pipe','w'],2=>['pipe','w']],$pipes);
    if(!is_resource($process))throw new RuntimeException('Child unavailable');
    fclose($pipes[0]);$out=stream_get_contents($pipes[1]);$err=stream_get_contents($pipes[2]);fclose($pipes[1]);fclose($pipes[2]);
    check(proc_close($process)===0,'isolated reread and missing-resource exception: '.$out.$err);
} finally {
    if(is_file($tmp.'/database/catalog/books.sql'))unlink($tmp.'/database/catalog/books.sql');
    unlink($tmp.'/src/Infrastructure/SqlQuery.php');
    rmdir($tmp.'/database/catalog');rmdir($tmp.'/database');rmdir($tmp.'/src/Infrastructure');rmdir($tmp.'/src');rmdir($tmp);
}
echo "$n SQL resource checks passed\n";
