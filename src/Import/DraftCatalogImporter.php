<?php
declare(strict_types=1);
namespace App\Import;
use Doctrine\DBAL\Connection;
use App\Infrastructure\SqliteWrite;
use App\Content\InlineText;
final class DraftCatalogImporter
{
    public function __construct(private Connection $db) {}
    public function import(array $data): int
    {
        if (($data['format_version'] ?? null)!==1) throw new \InvalidArgumentException('Unsupported format');
        $book=$data['book'];
        return SqliteWrite::run($this->db,function () use ($data,$book): int {
            if ($this->db->fetchOne('SELECT id FROM book WHERE slug = ?',[$book['slug']])!==false) throw new \RuntimeException('Book already exists; revisions require explicit editorial workflow');
            $this->db->insert('book',['title'=>$book['title'],'slug'=>$book['slug'],'author'=>$book['author'],'status'=>'draft']);
            $bookId=(int)$this->db->lastInsertId(); $count=0; $seen=[];
            foreach ($data['areas'] as $ai=>$area) {
                $this->db->insert('macro_area',['book_id'=>$bookId,'title'=>$area['title'],'position'=>$ai+1]);$areaId=(int)$this->db->lastInsertId();
                foreach ($area['topics'] as $ti=>$topic) {
                    $this->db->insert('topic',['macro_area_id'=>$areaId,'title'=>$topic['title'],'position'=>$ti+1]);$topicId=(int)$this->db->lastInsertId();
                    foreach ($topic['questions'] as $q) {
                        $n=$q['number']; if (!is_int($n)||$n<1||isset($seen[$n])||count($q['options'])<2||trim($q['prompt'])==='') throw new \InvalidArgumentException('Invalid question');
                        $seen[$n]=true; $correct=$q['correct_position'];
                        if ($correct!==null && (!is_int($correct)||$correct<1||$correct>count($q['options']))) throw new \InvalidArgumentException('Invalid solution position');
                        $this->db->insert('question',['topic_id'=>$topicId,'source_number'=>$n]);$qid=(int)$this->db->lastInsertId();
                        // Preserve only validated typography; visible plain text remains authoritative.
                        $this->db->insert('question_revision',['question_id'=>$qid,'revision'=>1,'prompt'=>$q['prompt'],'prompt_markup'=>InlineText::verified($q['prompt'],$q['prompt_html']??null),'explanation'=>null,'status'=>'draft']);$rid=(int)$this->db->lastInsertId();
                        foreach ($q['options'] as $oi=>$o) {
                            if (trim($o['text'])==='') throw new \InvalidArgumentException('Empty option');
                            $this->db->insert('answer_option',['revision_id'=>$rid,'position'=>$oi+1,'label'=>$o['text'],'label_markup'=>InlineText::verified($o['text'],$o['html']??null),'is_correct'=>(int)($correct===$oi+1)]);
                        }
                        ++$count;
                    }
                }
            }
            if ($count===0) throw new \InvalidArgumentException('Empty book');
            return $count;
        });
    }
}
