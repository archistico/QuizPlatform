<?php
// Run after composer install. Verifies actual route registration and methods.
require dirname(__DIR__).'/vendor/autoload.php';
(new Symfony\Component\Dotenv\Dotenv())->bootEnv(dirname(__DIR__).'/.env');
$kernel=new App\Kernel('test',true);$kernel->boot();
$router=$kernel->getContainer()->get('router');
$expected=['quiz_resume'=>'GET','quiz_start'=>'POST','quiz_show'=>'GET','quiz_question'=>'POST','quiz_answer'=>'POST','quiz_correction'=>'GET','quiz_results'=>'GET','quiz_abandon'=>'POST','quiz_view'=>'GET','quiz_switch'=>'POST','quiz_end_confirm'=>'GET','quiz_media'=>'GET'];
foreach($expected as $name=>$method){$route=$router->getRouteCollection()->get($name);if(!$route||$route->getMethods()!==[$method])throw new RuntimeException($name);echo "PASS $name\n";}
$kernel->shutdown();
