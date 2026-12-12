<?php
// Real DBAL integration, isolated in-memory fixture from R06B.
require __DIR__.'/test-session-r06b.php';
foreach(explode(';',file_get_contents(dirname(__DIR__).'/database/schema-r09c3a2.sql')) as $sql)if(trim($sql)!=='')$db->executeStatement($sql);
$rank=new \App\Ranking\RankingEngine($db,new \App\Ranking\LocalRanking());
// R06B leaves an exposed open session for user 2; user 1 has none.
check($e->activeSummary(1)===null,'no active session');
check($e->activeSummary(2)['topic_title']==='Other','active topic name');
$s=$e->start(1,1,'practice');
check($e->exposedQuestion(1,$s)===null,'GET cannot expose');
$before=(int)$db->fetchOne('SELECT COUNT(*) FROM first_exposure');
$q=$e->current(1,$s);
check($q===$e->exposedQuestion(1,$s),'read only view equals exposure');
$after=(int)$db->fetchOne('SELECT COUNT(*) FROM first_exposure');
$e->exposedQuestion(1,$s);
check((int)$db->fetchOne('SELECT COUNT(*) FROM first_exposure')===$after,'GET refresh no exposure mutation');
check(rejects(fn()=>$e->exposedQuestion(2,$s)),'GET isolation');
check(rejects(fn()=>$e->switchSession(1,$s+999,3,'practice',fn()=>$e->abandon(1,$s))),'stale switch rejected');
check($e->openSession(1)===$s,'stale switch preserved');
$close=fn()=>$rank->afterQuizMutation(1,$s,fn()=>$e->abandon(1,$s));
check(rejects(fn()=>$e->switchSession(1,$s,2,'practice',$close)),'unavailable target rejected');
check($e->openSession(1)===$s && $e->exposedQuestion(1,$s)===$q,'rollback preserves previous session');
check($e->results(1,$s)['counts']['omitted']===0,'rollback preserves omission count');
$next=$e->switchSession(1,$s,3,'practice',$close);
check($next!==$s && $e->openSession(1)===$next,'switch opens target');
check($e->results(1,$s)['status']==='abandoned' && $e->results(1,$s)['counts']['omitted']===1,'old session closed once');
check($e->exposedQuestion(1,$next)===null,'new target not exposed by switch alone');
$q=$e->current(1,$next);
$e->answer(1,$next,$q['id'],(int)$q['options'][1]['id']);
check($e->exposedQuestion(1,$next)===null,'completed question not returned');
echo '15 UX checks passed in addition to R06B'.PHP_EOL;
