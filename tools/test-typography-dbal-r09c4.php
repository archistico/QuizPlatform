<?php
declare(strict_types=1);
require dirname(__DIR__).'/vendor/autoload.php';
use App\Import\DraftCatalogImporter;
use App\Editorial\{EditorialCatalog,EditorialAccess};
use App\Ranking\{RankingEngine,LocalRanking};
use App\Quiz\SessionEngine;
$db=\Doctrine\DBAL\DriverManager::getConnection(['driver'=>'pdo_sqlite','memory'=>true]);
$db->executeStatement('PRAGMA foreign_keys=ON');
foreach(['schema-r04.sql','schema-r09b.sql','schema-r09c3a2.sql','schema-r09c4.sql'] as $f)foreach(explode(';',file_get_contents(dirname(__DIR__).'/database/'.$f)) as $sql)if(trim($sql)!=='')$db->executeStatement($sql);
foreach(explode('-- statement',file_get_contents(dirname(__DIR__).'/database/schema-r09c4g1.sql')) as $sql)if(trim($sql)!=='')$db->executeStatement($sql);
$n=0;function check(bool $ok,string $label):void{global $n;if(!$ok)throw new RuntimeException($label);echo "PASS $label\n";++$n;}
$importer=new DraftCatalogImporter($db);
$data=['format_version'=>1,'book'=>['title'=>'Typography','slug'=>'typography','author'=>'Synthetic'],'areas'=>[['title'=>'Area','topics'=>[['title'=>'Topic','questions'=>[['number'=>1,'prompt'=>'Choose x','prompt_html'=>'Choose <em>x</em>','correct_position'=>1,'options'=>[['text'=>'A','html'=>'<u>A</u>'],['text'=>'B < C']]]]]]]]];
$bad=$data;$bad['book']['slug']='invalid';$bad['areas'][0]['topics'][0]['questions'][0]['options'][1]['html']='<img src=x onerror=alert(1)>';
try{$importer->import($bad);throw new RuntimeException('Invalid markup accepted');}catch(DomainException){check((int)$db->fetchOne('SELECT COUNT(*) FROM book')===0,'unsafe import fully rolled back');}
check($importer->import($data)===1,'import one draft');
check($db->fetchOne('SELECT prompt_markup FROM question_revision')==='Choose <em>x</em>','source prompt markup persisted');
check($db->fetchOne('SELECT label_markup FROM answer_option WHERE position=1')==='<u>A</u>','source alternative markup persisted');
check($db->fetchOne('SELECT label FROM answer_option WHERE position=2')==='B < C','legacy literal plain preserved');
check($db->fetchOne('SELECT status FROM question_revision')==='draft','import remains draft');
$db->executeStatement("INSERT INTO app_user VALUES(1,'Editor','editor','2026')");
$db->executeStatement("INSERT INTO external_identity VALUES(1,1,'google','editor-sub')");
$editor=new EditorialCatalog($db,new RankingEngine($db,new LocalRanking()),new EditorialAccess($db,'editor-sub'));
$q=$editor->question(1,1);$rid=(int)$q['id'];
check($q['prompt_markup']==='Choose <em>x</em>' && $q['options'][0]['label_markup']==='<u>A</u>','editor source read');
$next=$editor->save(1,1,$rid,'Choose <strong>x</strong>','<em>Because</em>',['<u>A</u>','B &lt; C'],1,true);
check($next!==$rid && $db->fetchOne('SELECT prompt_markup FROM question_revision WHERE id=?',[$rid])==='Choose <em>x</em>','previous revision immutable');
check($db->fetchOne('SELECT explanation_markup FROM question_revision WHERE id=?',[$next])==='<em>Because</em>','explanation markup persisted');
$editor->publishRevision(1,1,$next);$editor->publishBook(1,1);
$engine=new SessionEngine($db);$sid=$engine->start(1,1,'competitive');$q=$engine->current(1,$sid);
check($q['prompt']==='Choose x' && $q['prompt_markup']==='Choose <strong>x</strong>','quiz assigned revision typography');
check($q['options'][0]['label_markup']==='<u>A</u>' && !array_key_exists('is_correct',$q['options'][0]),'option markup without answer flag');
$f=$engine->answer(1,$sid,$q['id'],(int)$q['options'][0]['id']);
check($f['correctOptions'][0]['label_markup']==='<u>A</u>' && $f['explanation_markup']==='<em>Because</em>','feedback typography');
check($db->fetchAllAssociative('PRAGMA foreign_key_check')===[],'consistent foreign keys');
echo "$n/$n integration checks passed\n";
