<?php
declare(strict_types=1);
require dirname(__DIR__).'/src/Content/RasterMedia.php';
require dirname(__DIR__).'/src/Editorial/RevisionInput.php';
use App\Content\RasterMedia;
use App\Editorial\RevisionInput;
try {
    $input=json_decode(stream_get_contents(STDIN),true,512,JSON_THROW_ON_ERROR);
    foreach($input['assets'] as $a){
        $bytes=file_get_contents($a['path']);
        if($bytes===false || RasterMedia::inspect($bytes)!==$a['meta']) throw new DomainException('Raster non valido');
    }
    foreach($input['questions'] as $q) RevisionInput::validate($q['prompt'],$q['explanation'],$q['options'],$q['correct']);
    echo count($input['assets']).' raster e '.count($input['questions'])." adattamenti validati\n";
} catch(Throwable $e){fwrite(STDERR,$e->getMessage()."\n");exit(1);}
