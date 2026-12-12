<?php
declare(strict_types=1);
namespace App\Content;
use App\Editorial\RevisionInput;

/** Edition-specific, markup-only draft plan. Never infers a solution. */
final class TypographyRecoveryPlan
{
    public const SLUG='501-quiz-lingua-italiana';
    public const SOURCE_SHA256='655fae36192dd473acf23dc25d93b387b4bcacc5b440e369ab5b757064ecb13e';
    public static function candidates(array $source): array
    {
        if (($source['format_version']??null)!==1 || ($source['source_sha256']??null)!==self::SOURCE_SHA256 || ($source['book']['slug']??null)!==self::SLUG) throw new \DomainException('Edizione non riconosciuta.');
        $all=[];$out=[];
        foreach($source['areas'] as $area)foreach($area['topics'] as $topic)foreach($topic['questions'] as $q){
            $n=$q['number'];if(!is_int($n)||isset($all[$n]))throw new \DomainException('Numerazione non valida.');$all[$n]=true;
            $p=InlineText::verified($q['prompt'],$q['prompt_html']);$opts=[];
            foreach($q['options'] as $o)$opts[]=InlineText::verified($o['text'],$o['html']);
            if($p!==null||count(array_filter($opts,fn($x)=>$x!==null)))$out[$n]=['number'=>$n,'prompt'=>$q['prompt'],'prompt_markup'=>$p,'labels'=>array_column($q['options'],'text'),'option_markup'=>$opts,'correct'=>$q['correct_position'],'flags'=>$q['review_flags']];
        }
        if(array_keys($all)!==range(1,501)||count($out)!==116||array_sum(array_map(fn($q)=>(int)($q['prompt_markup']!==null)+count(array_filter($q['option_markup'],fn($v)=>$v!==null)),$out))!==336)throw new \DomainException('Inventario tipografico inatteso.');
        return $out;
    }
    public static function decide(array $q, array $rows): array
    {
        $result=['number'=>$q['number'],'status'=>'','base'=>null];
        if($q['flags']!==[]||!is_int($q['correct']))return array_replace($result,['status'=>'source_review','flags'=>$q['flags']]);
        if(count($rows)!==1)return array_replace($result,['status'=>count($rows)?'ambiguous':'missing']);
        $r=$rows[0];if($r['id']===null)return array_replace($result,['status'=>'missing_revision']);$result['base']=(int)$r['id'];$o=$r['options'];
        if($r['prompt']!==$q['prompt']||array_column($o,'label')!==$q['labels']||array_map(fn($x)=>(int)$x['position'],$o)!==range(1,count($q['labels'])))return array_replace($result,['status'=>'text_conflict']);
        $correct=[];foreach($o as $x)if((int)$x['is_correct']===1)$correct[]=(int)$x['position'];
        if($correct!==[$q['correct']])return array_replace($result,['status'=>'solution_conflict']);
        if($r['status']==='retired')return array_replace($result,['status'=>'retired']);
        $old=[$r['prompt_markup'],...array_column($o,'label_markup')];$new=[$q['prompt_markup'],...$q['option_markup']];
        if($old===$new)return array_replace($result,['status'=>'already_formatted']);
        if($r['status']!=='published')return array_replace($result,['status'=>'draft_conflict']);
        foreach($old as $i=>$v)if($v!==null&&$v!==$new[$i])return array_replace($result,['status'=>'markup_conflict']);
        try{RevisionInput::validate($r['prompt'],$r['explanation']??'',array_column($o,'label'),$correct[0]);InlineText::verified($r['explanation']??'',$r['explanation_markup']);}
        catch(\DomainException){return array_replace($result,['status'=>'invalid_base']);}
        // Fingerprint includes entire old revision, options and planned new fragments.
        return array_replace($result,['status'=>'ready','question_id'=>(int)$r['question_id'],'fingerprint'=>hash('sha256',json_encode([$r,$q],JSON_THROW_ON_ERROR|JSON_UNESCAPED_UNICODE))]);
    }
    public static function digest(array $plan): string {return hash('sha256',json_encode($plan,JSON_THROW_ON_ERROR|JSON_UNESCAPED_UNICODE));}
}
