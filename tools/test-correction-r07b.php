<?php
require __DIR__.'/test-session-r06c.php';
// Existing fixture: $s abandoned, $q answered incorrectly, $q2 omitted.
check($e->correction(1,$s,$q['id'])['outcome']==='incorrect','persistent correction');
check(rejects(fn()=>$e->correction(2,$s,$q['id'])),'correction ownership');
check(rejects(fn()=>$e->correction(1,$s,$q2['id'])),'omission no correction');
check($e->openSession(1)===null,'no open session after completion');
