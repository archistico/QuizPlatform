<?php
declare(strict_types=1);
namespace App\Controller;
use App\Catalog\PublicCatalog;
use App\Identity\CurrentAccount;
use App\Progress\PersonalProgress;
use Symfony\Bundle\FrameworkBundle\Controller\AbstractController;
use Symfony\Component\HttpFoundation\{Request,Response};
use Symfony\Component\Routing\Attribute\Route;
use Symfony\Component\HttpKernel\Exception\AccessDeniedHttpException;
final class ProgressController extends AbstractController
{
    private function privateResponse(Response $r): Response {$r->headers->set('Cache-Control','private, no-store');return $r;}
    #[Route('/progressi/{slug}',name:'progress_book',methods:['GET'])]
    public function book(Request $r,string $slug,CurrentAccount $account,PublicCatalog $catalog,PersonalProgress $progress): Response
    {
        try{$user=$account->requireId($r->getSession());}catch(AccessDeniedHttpException){return $this->privateResponse($this->redirectToRoute('login'));}
        $book=$catalog->book($slug)??throw $this->createNotFoundException();
        return $this->privateResponse($this->render('progress/book.html.twig',['book'=>$book,'progress'=>$progress->book($user,(int)$book['id'])]));
    }
    #[Route('/storico',name:'progress_history',methods:['GET'])]
    public function history(Request $r,CurrentAccount $account,PersonalProgress $progress): Response
    {
        try{$user=$account->requireId($r->getSession());}catch(AccessDeniedHttpException){return $this->privateResponse($this->redirectToRoute('login'));}
        $before=$r->query->getInt('before',PHP_INT_MAX);
        if($before<1)throw $this->createNotFoundException();
        return $this->privateResponse($this->render('progress/history.html.twig',['history'=>$progress->history($user,$before)]));
    }
}
