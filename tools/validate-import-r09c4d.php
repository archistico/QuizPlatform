<?php
declare(strict_types=1);
require __DIR__.'/../src/Content/InlineText.php';
use App\Content\InlineText;
$count=0;$styled=0;
foreach(array_slice($argv,1) as $path){
    $data=json_decode(file_get_contents($path),true,512,JSON_THROW_ON_ERROR);
    foreach($data['areas'] as $area)foreach($area['topics'] as $topic)foreach($topic['questions'] as $q){
        foreach([[$q['prompt'],$q['prompt_html']??null],[$q['explanation']??null,$q['explanation_html']??null],...array_map(fn($o)=>[$o['text'],$o['html']??null],$q['options'])] as [$plain,$markup]){
            if($plain===null){if($markup!==null)throw new DomainException('Markup without text');continue;}
            if(!is_string($plain)||trim($plain)===''||($markup!==null&&!is_string($markup)))throw new DomainException('Invalid field');
            InlineText::verified($plain,$markup);++$count;$styled+=(int)($markup!==null);
        }
    }
}
echo "Validated fields: $count; formatted: $styled\n";
