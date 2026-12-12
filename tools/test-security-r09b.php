<?php
declare(strict_types=1);
require __DIR__.'/../src/Identity/SessionPolicy.php';
use App\Identity\SessionPolicy as P;
$cases=[P::valid(100,100,100),P::valid(100,100,3699),!P::valid(100,100,3700),P::valid(100,43298,43299),!P::valid(100,43299,43300),!P::valid(null,100,100),!P::valid('100',100,100),!P::valid(101,100,101),!P::valid(100,101,100),P::recent(100,699),!P::recent(100,700),!P::recent(101,100),!P::recent(null,100)];
foreach($cases as $i=>$ok)if(!$ok)throw new RuntimeException('Failed case '.($i+1));echo count($cases)." session policy checks passed\n";
