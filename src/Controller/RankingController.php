<?php
declare(strict_types=1);
namespace App\Controller;
use App\Catalog\PublicCatalog;
use App\Identity\CurrentAccount;
use App\Ranking\{Leaderboard,RankingCenter,CenterFilter};
use Symfony\Bundle\FrameworkBundle\Controller\AbstractController;
use Symfony\Component\HttpFoundation\{Request,Response};
use Symfony\Component\Routing\Attribute\Route;
use Symfony\Component\HttpKernel\Exception\AccessDeniedHttpException;
final class RankingController extends AbstractController
{
    private function noCache(Response $response): Response {$response->headers->set('Cache-Control','private, no-store');return $response;}
    private function viewer(Request $r,CurrentAccount $account): ?int
    {
        if($r->hasSession() && $r->getSession()->has('account_id')) {
            try {return $account->requireId($r->getSession());}catch(AccessDeniedHttpException){}
        }
        return null;
    }
    private function detail(Request $r,array $book,?array $topic,CurrentAccount $account,Leaderboard $board,RankingCenter $center): Response
    {
        $user=$this->viewer($r,$account);$bookId=(int)$book['id'];$topicId=$topic===null?null:(int)$topic['id'];
        $page=$r->query->all()['page']??'1';if(!is_string($page))$page='1';
        $data=$board->context($center,$bookId,$topicId,$user,$page)??throw $this->createNotFoundException();
        return $this->noCache($this->render('ranking/board.html.twig',$data+['book'=>$book,'topic'=>$topic,'authenticated'=>$user!==null]));
    }
    #[Route('/classifiche',name:'rankings',methods:['GET'])]
    public function index(Request $r,CurrentAccount $account,RankingCenter $center): Response
    {
        $user=$this->viewer($r,$account);
        $input=[];
        foreach(['q','book','kind','view','sort','page'] as $key) {
            $value=$r->query->all()[$key]??null;
            if(is_string($value)) $input[$key]=$value;
        }
        $rows=$center->rows($user);
        $data=CenterFilter::apply($rows,$input,$user!==null);
        return $this->noCache($this->render('ranking/index.html.twig',$data+['authenticated'=>$user!==null,'policy_version'=>$rows[0]['policy_version']??null]));
    }
    #[Route('/classifiche/{slug}',name:'ranking_book',methods:['GET'])]
    public function book(Request $r,string $slug,PublicCatalog $catalog,Leaderboard $board,CurrentAccount $account,RankingCenter $center): Response
    {
        $book=$catalog->book($slug)??throw $this->createNotFoundException();
        return $this->detail($r,$book,null,$account,$board,$center);
    }
    #[Route('/classifiche/{slug}/argomento/{topic}',name:'ranking_topic',requirements:['topic'=>'[1-9][0-9]*'],methods:['GET'])]
    public function topic(Request $r,string $slug,int $topic,PublicCatalog $catalog,Leaderboard $board,CurrentAccount $account,RankingCenter $center): Response
    {
        $book=$catalog->book($slug)??throw $this->createNotFoundException();$topics=$catalog->topics($slug);$selected=null;
        foreach($topics as $t)if((int)$t['id']===$topic){$selected=$t;break;}
        if(!$selected)throw $this->createNotFoundException();
        return $this->detail($r,$book,$selected,$account,$board,$center);
    }
    #[Route('/percorso/{slug}',name:'ranking_journey',methods:['GET'])]
    public function journey(Request $r,string $slug,PublicCatalog $catalog,CurrentAccount $account,Leaderboard $board): Response
    {
        try{$user=$account->requireId($r->getSession());}catch(AccessDeniedHttpException){return $this->redirectToRoute('login');}
        $book=$catalog->book($slug)??throw $this->createNotFoundException();
        return $this->noCache($this->render('ranking/journey.html.twig',['book'=>$book,'journey'=>$board->journey($user,(int)$book['id'])]));
    }
}
