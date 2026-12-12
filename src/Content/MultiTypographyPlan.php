<?php
declare(strict_types=1);
namespace App\Content;
use App\Editorial\RevisionInput;

/** A local, source-derived candidate is only a proposal; exact current content is rechecked. */
final class MultiTypographyPlan
{
    public static function digest(array $value): string
    {
        // Same UTF-8 compact JSON array encoding as the Python inventory.
        return hash('sha256',json_encode($value,JSON_THROW_ON_ERROR|JSON_UNESCAPED_UNICODE|JSON_UNESCAPED_SLASHES|JSON_UNESCAPED_LINE_TERMINATORS));
    }
    public static function candidates(array $source): array
    {
        if(($source['format_version']??null)!==1 || !is_array($source['sources']??null) || count($source['sources'])!==8 || !is_array($source['candidates']??null) || !array_is_list($source['candidates']) || count($source['candidates'])>20000)throw new \DomainException('Inventario tipografico non valido.');
        foreach($source['sources'] as $name=>$hash)if(!is_string($name)||!is_string($hash)||!preg_match('/^[a-f0-9]{64}$/D',$hash))throw new \DomainException('Impronta fonte non valida.');
        $seen=[];
        foreach($source['candidates'] as $q){
            if(!is_array($q)||!is_string($q['book']??null)||!preg_match('/^[a-z0-9-]{1,160}$/D',$q['book'])||!is_int($q['number']??null)||$q['number']<1||!is_int($q['source_key']??null)||$q['source_key']<1||!is_string($q['source']??null)||!is_array($q['review']??null)||!array_is_list($q['review'])||!is_array($q['fields']??null)||!array_is_list($q['fields'])||!count($q['fields'])||count($q['fields'])>52||!array_key_exists('revision',$q)||($q['revision']!==null&&(!is_int($q['revision'])||$q['revision']<1)))throw new \DomainException('Candidata non valida.');
            foreach(['content_sha256','markup_before_sha256'] as $k)if(!is_string($q[$k]??null)||!preg_match('/^[a-f0-9]{64}$/D',$q[$k]))throw new \DomainException('Impronta candidata non valida.');
            $id=$q['book'].'/'.$q['number'];if(isset($seen[$id]))throw new \DomainException('Candidata duplicata.');$seen[$id]=true;$positions=[];
            foreach($q['fields'] as $f){if(!is_array($f)||!is_int($f['position']??null)||$f['position']< -1||$f['position']>50||isset($positions[$f['position']])||!is_string($f['markup']??null)||($f['kind']??null)!=='inline_emphasis')throw new \DomainException('Campo candidato non valido.');$positions[$f['position']]=true;}
        }
        return $source['candidates'];
    }
    public static function decide(array $q,array $rows): array
    {
        $result=['book'=>$q['book'],'number'=>$q['number'],'source'=>$q['source'],'base'=>null,'status'=>''];
        $status=fn(string $s)=>array_replace($result,['status'=>$s]);
        if(count($rows)!==1)return $status(count($rows)?'ambiguous':'missing');
        $r=$rows[0];$result['base']=(int)$r['id'];$status=fn(string $s)=>array_replace($result,['status'=>$s]);
        if(!empty($r['has_media']))return $status('media_review');
        if($r['book_status']!=='published'||$r['status']==='retired')return $status('not_published');
        $opts=$r['options'];$labels=array_column($opts,'label');$pos=array_map(fn($o)=>(int)$o['position'],$opts);$keys=[];
        foreach($opts as $o)if((int)$o['is_correct']===1)$keys[]=(int)$o['position'];
        if($pos!==range(1,count($labels))||$keys!==[$q['source_key']])return $status('solution_or_order_conflict');
        $texts=[$r['prompt'],...$labels];$old=[$r['prompt_markup'],...array_column($opts,'label_markup')];$ex=$r['explanation_markup'];
        if(!hash_equals($q['content_sha256'],self::digest([$texts,$r['explanation'],$keys])))return $status('content_conflict');
        $next=$old;$nextEx=$ex;
        try{
            RevisionInput::validate($r['prompt'],$r['explanation']??'',$labels,$keys[0]);
            foreach($old as $i=>$v)InlineText::verified($texts[$i],$v);
            InlineText::verified($r['explanation']??'',$ex);
            foreach($q['fields'] as $f){$i=$f['position'];if($i>=count($texts))return $status('field_conflict');$plain=$i===-1?($r['explanation']??''):$texts[$i];$m=InlineText::verified($plain,$f['markup']);if($m===null||$m!==$f['markup'])return $status('invalid_markup');$previous=$i===-1?$ex:$old[$i];if($previous!==null&&$previous!==$m)return $status('markup_conflict');if($i===-1)$nextEx=$m;else $next[$i]=$m;}
        }catch(\DomainException){return $status('invalid_markup');}
        if($old===$next&&$ex===$nextEx)return $status('already_formatted');
        if($r['status']!=='published')return $status('draft_conflict');
        if($q['revision']!==null&&(int)$r['id']!==$q['revision'])return $status('revision_conflict');
        if(!hash_equals($q['markup_before_sha256'],self::digest([$old,$ex])))return $status('markup_conflict');
        // Never allow an option-formatting candidate to bypass review by deleting the review flag.
        if($q['review']!==[]||array_filter($q['fields'],fn($f)=>$f['position']>0))return $status('editorial_review');
        return array_replace($result,['status'=>'ready','question_id'=>(int)$r['question_id'],'fingerprint'=>self::digest([$r,$q]),'next'=>$next,'next_explanation'=>$nextEx]);
    }
}
