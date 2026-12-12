<?php
declare(strict_types=1);
namespace App\Content;
use App\Editorial\EditorialAccess;
use Doctrine\DBAL\Connection;
use App\Infrastructure\SqliteWrite;

final class MultiTypographyRecovery
{
    public function __construct(private Connection $db,private EditorialAccess $access){}
    private function inspect(array $source): array
    {
        $candidates=MultiTypographyPlan::candidates($source);$wanted=[];foreach($candidates as $q)$wanted[$q['book']][$q['number']]=true;
        $rows=[];
        foreach(array_keys($wanted) as $slug){
            foreach($this->db->fetchAllAssociative('SELECT b.id AS book_id,b.status AS book_status,q.source_number,r.*, EXISTS(SELECT 1 FROM revision_media m WHERE m.revision_id=r.id) AS has_media FROM book b JOIN macro_area a ON a.book_id=b.id JOIN topic t ON t.macro_area_id=a.id JOIN question q ON q.topic_id=t.id JOIN question_revision r ON r.question_id=q.id AND r.revision=(SELECT MAX(x.revision) FROM question_revision x WHERE x.question_id=q.id) WHERE b.slug=? ORDER BY q.source_number,q.id',[$slug]) as $r){
                if(!isset($wanted[$slug][$r['source_number']]))continue;
                $r['options']=$this->db->fetchAllAssociative('SELECT id,position,label,label_markup,is_correct FROM answer_option WHERE revision_id=? ORDER BY position',[$r['id']]);$rows[$slug][$r['source_number']][]=$r;
            }
        }
        $plan=[];foreach($candidates as $q)$plan[]=MultiTypographyPlan::decide($q,$rows[$q['book']][$q['number']]??[]);
        $report=['digest'=>MultiTypographyPlan::digest([$source,$plan]),'publish_digest'=>MultiTypographyPlan::digest(['publish',$source,$plan]),'counts'=>array_count_values(array_column($plan,'status')),'questions'=>array_map(fn($p)=>array_diff_key($p,['next'=>true,'next_explanation'=>true]),$plan)];
        return [$report,$plan,$rows];
    }
    public function preview(array $source): array{return $this->db->transactional(fn()=> $this->inspect($source)[0]);}
    public function stage(array $source,int $actor,string $digest): array
    {
        return $this->apply($source,$actor,$digest,false);
    }
    /** Explicit approval of the previewed text-only plan, not of unrelated existing drafts. */
    public function publish(array $source,int $actor,string $digest): array
    {
        return $this->apply($source,$actor,$digest,true);
    }
    private function apply(array $source,int $actor,string $digest,bool $publish): array
    {
        return SqliteWrite::run($this->db,function()use($source,$actor,$digest,$publish){
            $this->access->requireEditor($actor);
            [$report,$plan,$rows]=$this->inspect($source);
            if(!hash_equals($report[$publish?'publish_digest':'digest'],$digest))throw new \DomainException('Il piano è cambiato. Ripetere l’anteprima.');
            $created=[];$published=[];
            foreach($plan as $entry){if($entry['status']!=='ready')continue;
                $r=$rows[$entry['book']][$entry['number']][0];
                $this->db->insert('question_revision',['question_id'=>$r['question_id'],'revision'=>(int)$r['revision']+1,'prompt'=>$r['prompt'],'explanation'=>$r['explanation'],'status'=>'draft','prompt_markup'=>$entry['next'][0],'explanation_markup'=>$entry['next_explanation']]);$id=(int)$this->db->lastInsertId();
                foreach($r['options'] as $i=>$o)$this->db->insert('answer_option',['revision_id'=>$id,'position'=>$o['position'],'label'=>$o['label'],'is_correct'=>$o['is_correct'],'label_markup'=>$entry['next'][$i+1]]);
                $this->db->insert('editorial_audit',['actor_id'=>$actor,'book_id'=>$r['book_id'],'question_id'=>$r['question_id'],'revision_id'=>$id,'action'=>'save','recorded_at'=>gmdate('c')]);
                if($publish){
                    // The planner has proved exact text/solution identity and excludes all media
                    // and option changes. Eligibility and historical evidence cannot change.
                    // No snapshot rebuild: preserve even the original IDs and timestamps.
                    $changed=$this->db->update('question_revision',['status'=>'published'],['id'=>$id,'status'=>'draft']);
                    if($changed!==1)throw new \LogicException('Draft publication failed.');
                    $this->db->insert('editorial_audit',['actor_id'=>$actor,'book_id'=>$r['book_id'],'question_id'=>$r['question_id'],'revision_id'=>$id,'action'=>'publish_revision','recorded_at'=>gmdate('c')]);
                    $published[]=$id;
                }
                $created[]=['book'=>$entry['book'],'number'=>$entry['number'],'base'=>$entry['base'],'draft'=>$id];
            }
            return $report+['created'=>$created,'published'=>$published];
        });
    }
}
