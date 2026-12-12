<?php
declare(strict_types=1);
namespace App\Content;
use App\Editorial\EditorialAccess;
use Doctrine\DBAL\Connection;
use App\Infrastructure\SqliteWrite;
use Doctrine\DBAL\ParameterType;

final class RevisionMedia
{
    public function __construct(private Connection $db,private EditorialAccess $access){}
    /** Internal offline ingestion only. No public file upload or URL fetch. */
    public function attach(int $actor,int $revision,string $slot,?int $option,int $position,string $alt,string $bytes): int
    {
        $meta=RasterMedia::inspect($bytes);$alt=trim($alt);
        if (!in_array($slot,['prompt','option','explanation'],true) || (($slot==='option')!==($option!==null)) || $position<1 || $position>20 || $alt==='' || strlen($alt)>500 || !preg_match('//u',$alt)) throw new \DomainException('Associazione immagine non valida.');
        return SqliteWrite::run($this->db,function()use($actor,$revision,$slot,$option,$position,$alt,$bytes,$meta){
            $this->access->requireEditor($actor);
            $r=$this->db->fetchAssociative("SELECT r.question_id,a.book_id FROM question_revision r JOIN question q ON q.id=r.question_id JOIN topic t ON t.id=q.topic_id JOIN macro_area a ON a.id=t.macro_area_id JOIN book b ON b.id=a.book_id WHERE r.id=? AND r.status='draft' AND b.status<>'archived' AND r.revision=(SELECT MAX(x.revision) FROM question_revision x WHERE x.question_id=r.question_id)",[$revision]);
            if (!$r || ($option!==null && !$this->db->fetchOne('SELECT id FROM answer_option WHERE id=? AND revision_id=?',[$option,$revision]))) throw new \DomainException('Bozza o alternativa non disponibile.');
            $this->db->insert('revision_media',['revision_id'=>$revision,'slot'=>$slot,'option_id'=>$option,'position'=>$position,'alt'=>$alt,'content'=>$bytes]+$meta,['content'=>ParameterType::BINARY]);
            $id=(int)$this->db->lastInsertId();
            $this->db->insert('editorial_audit',['actor_id'=>$actor,'book_id'=>$r['book_id'],'question_id'=>$r['question_id'],'revision_id'=>$revision,'action'=>'save','recorded_at'=>gmdate('c')]);
            return $id;
        });
    }
    private function sql(): string
    {
        $sql=file_get_contents(dirname(__DIR__,2).'/database/media/visible.sql');
        if ($sql===false) throw new \RuntimeException('Media SQL unavailable');
        return $sql;
    }
    /** Metadata only. Phase is chosen by controller, not the request. */
    public function forQuestion(int $user,int $session,int $assignment,bool $correction=false): array
    {
        $phase=$correction?" AND (m.slot='explanation' OR (m.slot='option' AND o.is_correct=1)) AND z.outcome IN ('correct','incorrect')":" AND m.slot IN ('prompt','option')";
        $rows=$this->db->fetchAllAssociative($this->sql().$phase.' ORDER BY m.position,m.id',['user'=>$user,'session'=>$session,'assignment'=>$assignment]);
        $out=['prompt'=>[],'options'=>[],'explanation'=>[]];
        foreach($rows as $m){unset($m['sha256']);if($m['slot']==='option')$out['options'][(int)$m['option_id']][]=$m;else $out[$m['slot']][]=$m;}
        return $out;
    }
    /** One authorization query includes bytes, preventing a check/read race. */
    public function read(int $user,int $session,int $assignment,int $id): ?array
    {
        $sql=str_replace('m.sha256','m.sha256,m.content',$this->sql());
        $m=$this->db->fetchAssociative($sql.' AND m.id=:media',['user'=>$user,'session'=>$session,'assignment'=>$assignment,'media'=>$id]);
        if (!$m) return null;
        if (is_resource($m['content'])) $m['content']=stream_get_contents($m['content']);
        if (!is_string($m['content'])) return null;
        try {$meta=RasterMedia::inspect($m['content']);} catch (\DomainException) {return null;}
        if ($meta['mime']!==$m['mime'] || $meta['width']!==(int)$m['width'] || $meta['height']!==(int)$m['height'] || !hash_equals($m['sha256'],$meta['sha256'])) return null;
        return $m;
    }
}
