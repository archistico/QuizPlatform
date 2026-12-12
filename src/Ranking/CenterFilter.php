<?php
declare(strict_types=1);
namespace App\Ranking;

/** Pure presentation filtering; counts describe boards, not unique players across boards. */
final class CenterFilter
{
    public const PAGE_SIZE=24;
    private static function shortQuery(string $q): string
    {
        return preg_match('/^.{0,160}/us',$q,$m)===1?$m[0]:'';
    }
    public static function apply(array $rows,array $input,bool $authenticated): array
    {
        $filters=[
            'q'=>trim(self::shortQuery((string)($input['q']??''))),
            'book'=>(string)($input['book']??''),
            'kind'=>in_array($input['kind']??'', ['book','topic'],true)?$input['kind']:'',
            'view'=>in_array($input['view']??'', ['all','mine','populated','hot','empty','pending'],true)?$input['view']:'all',
            'sort'=>in_array($input['sort']??'', ['hot','people','name','position'],true)?$input['sort']:'hot',
        ];
        if(!$authenticated && in_array($filters['view'],['mine','pending'],true)) $filters['view']='all';
        if(!$authenticated && $filters['sort']==='position') $filters['sort']='hot';
        $books=[];$summary=['all'=>count($rows),'mine'=>0,'populated'=>0,'hot'=>0,'empty'=>0,'pending'=>0,'today'=>0];
        foreach($rows as $r){
            $books[$r['slug']]=$r['book_title'];
            $summary['mine']+=(int)($r['my_position']!==null);
            $summary['populated']+=(int)($r['participants']>0);
            $summary['hot']+=(int)($r['active7']>0);
            $summary['today']+=(int)($r['active24']>0);
            $summary['empty']+=(int)($r['participants']==0);
            $summary['pending']+=(int)($r['my_position']===null && $r['my_attempted']>0 && $r['qualifiable']);
        }
        natcasesort($books);
        if($filters['book']!==''&&!isset($books[$filters['book']])) $filters['book']='';
        $found=array_values(array_filter($rows,static function(array $r)use($filters):bool{
            if($filters['book']!==''&&$r['slug']!==$filters['book'])return false;
            if($filters['kind']!==''&&$r['kind']!==$filters['kind'])return false;
            if($filters['q']!==''&&preg_match('~'.preg_quote($filters['q'],'~').'~iu',$r['title'].' '.$r['book_title'].' '.$r['area_title'].' '.$r['author'])!==1)return false;
            return match($filters['view']){
                'mine'=>$r['my_position']!==null,'populated'=>$r['participants']>0,'hot'=>$r['active7']>0,
                'empty'=>$r['participants']==0,'pending'=>$r['my_position']===null&&$r['my_attempted']>0&&$r['qualifiable'],default=>true,
            };
        }));
        usort($found,static function(array $a,array $b)use($filters):int{
            $cmp=match($filters['sort']){
                'people'=>((int)$b['participants']<=>(int)$a['participants'])?:((int)$b['active7']<=>(int)$a['active7']),
                'name'=>0,
                'position'=>((int)($a['my_position']??PHP_INT_MAX)<=>(int)($b['my_position']??PHP_INT_MAX)),
                default=>((int)$b['active7']<=>(int)$a['active7'])?:((int)$b['active24']<=>(int)$a['active24'])?:((int)$b['participants']<=>(int)$a['participants']),
            };
            return $cmp?:strnatcasecmp($a['title'],$b['title'])?:((int)$a['book_id']<=>(int)$b['book_id'])?:((int)$a['topic_id']<=>(int)$b['topic_id']);
        });
        $total=count($found);$pages=max(1,(int)ceil($total/self::PAGE_SIZE));
        $page=min($pages,max(1,(int)($input['page']??1)));
        return ['filters'=>$filters,'books'=>$books,'summary'=>$summary,'rows'=>array_slice($found,($page-1)*self::PAGE_SIZE,self::PAGE_SIZE),'page'=>$page,'pages'=>$pages,'total'=>$total];
    }
}
