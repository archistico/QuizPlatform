<?php
declare(strict_types=1);
namespace App\Content;
use App\Editorial\EditorialAccess;
use Doctrine\DBAL\Connection;
use App\Infrastructure\SqliteWrite;

final class TypographyRecovery
{
    public function __construct(private Connection $db,private EditorialAccess $access){}
    private function inspect(array $source): array
    {
        $candidates=TypographyRecoveryPlan::candidates($source);
        $book=$this->db->fetchAssociative('SELECT id,status FROM book WHERE slug=?',[TypographyRecoveryPlan::SLUG]);
        if(!$book||$book['status']!=='published')throw new \DomainException('Libro pubblicato non disponibile.');
        $bookId=(int)$book['id'];$rows=[];
        foreach($this->db->fetchAllAssociative('SELECT q.id AS qid,q.source_number,r.* FROM question q JOIN topic t ON t.id=q.topic_id JOIN macro_area a ON a.id=t.macro_area_id LEFT JOIN question_revision r ON r.question_id=q.id AND r.revision=(SELECT MAX(x.revision) FROM question_revision x WHERE x.question_id=q.id) WHERE a.book_id=? ORDER BY q.source_number,q.id',[$bookId]) as $r){
            if(!isset($candidates[$r['source_number']]))continue;
            if($r['id']!==null)$r['options']=$this->db->fetchAllAssociative('SELECT id,position,label,label_markup,is_correct FROM answer_option WHERE revision_id=? ORDER BY position',[$r['id']]);
            else $r['options']=[];
            $rows[(int)$r['source_number']][]=$r;
        }
        $plan=[];foreach($candidates as $n=>$q)$plan[]=TypographyRecoveryPlan::decide($q,$rows[$n]??[]);
        return [$bookId,$candidates,$rows,$plan];
    }
    public function preview(array $source): array
    {
        return $this->db->transactional(function()use($source){[$book,,,$plan]=$this->inspect($source);return $this->report($book,$plan);});
    }
    private function report(int $book,array $plan): array
    {return ['book_id'=>$book,'digest'=>TypographyRecoveryPlan::digest([$book,$plan]),'counts'=>array_count_values(array_column($plan,'status')),'questions'=>$plan];}
    public function stage(array $source,int $actor,string $digest): array
    {
        return SqliteWrite::run($this->db,function()use($source,$actor,$digest){
            $this->access->requireEditor($actor);
            [$book,$candidates,$rows,$plan]=$this->inspect($source);$report=$this->report($book,$plan);
            if(!hash_equals($report['digest'],$digest))throw new \DomainException('Il piano è cambiato. Ripetere l’anteprima.');
            $created=[];
            foreach($plan as $entry){if($entry['status']!=='ready')continue;
                $n=$entry['number'];$r=$rows[$n][0];$q=$candidates[$n];
                // Copy exact authoritative strings and solution; never normalize the historical text.
                $this->db->insert('question_revision',['question_id'=>$r['question_id'],'revision'=>(int)$r['revision']+1,'prompt'=>$r['prompt'],'explanation'=>$r['explanation'],'status'=>'draft','prompt_markup'=>$q['prompt_markup'],'explanation_markup'=>$r['explanation_markup']]);
                $id=(int)$this->db->lastInsertId();
                foreach($r['options'] as $i=>$o)$this->db->insert('answer_option',['revision_id'=>$id,'position'=>$o['position'],'label'=>$o['label'],'is_correct'=>$o['is_correct'],'label_markup'=>$q['option_markup'][$i]]);
                $this->db->insert('editorial_audit',['actor_id'=>$actor,'book_id'=>$book,'question_id'=>$r['question_id'],'revision_id'=>$id,'action'=>'save','recorded_at'=>gmdate('c')]);
                $created[]=['number'=>$n,'base'=>$entry['base'],'draft'=>$id];
            }
            return $report+['created'=>$created];
        });
    }
}
