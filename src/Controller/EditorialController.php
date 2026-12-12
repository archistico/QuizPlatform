<?php
declare(strict_types=1);
namespace App\Controller;
use App\Editorial\{EditorialCatalog,RevisionInput};
use App\Identity\CurrentAccount;
use Symfony\Bundle\FrameworkBundle\Controller\AbstractController;
use Symfony\Component\HttpFoundation\{Request,Response};
use Symfony\Component\Routing\Attribute\Route;
use Symfony\Component\Security\Csrf\{CsrfToken,CsrfTokenManagerInterface};
final class EditorialController extends AbstractController {
 public function __construct(private CurrentAccount $account,private EditorialCatalog $catalog,private CsrfTokenManagerInterface $csrf){}
 private function run(Request $r,callable $action): Response {try{$res=$action($this->account->requireId($r->getSession()));}catch(\DomainException $e){$res=new Response($e->getMessage(),409,['Content-Type'=>'text/plain; charset=UTF-8']);}catch(\Symfony\Component\HttpKernel\Exception\AccessDeniedHttpException){$res=new Response('Accesso non autorizzato.',403);} $res->headers->set('Cache-Control','private, no-store');$res->headers->set('Referrer-Policy','no-referrer');return $res;}
 private function check(Request $r,string $key): void {if(!$this->csrf->isTokenValid(new CsrfToken($key,$r->request->getString('_token'))))throw new \Symfony\Component\HttpKernel\Exception\AccessDeniedHttpException();}
 #[Route('/redazione',name:'editorial_index',methods:['GET'])]
 public function index(Request $r): Response {return $this->run($r,fn($u)=>$this->render('editorial/index.html.twig',['books'=>$this->catalog->books($u)]));}
 #[Route('/redazione/libro/{id}',name:'editorial_book',requirements:['id'=>'[1-9][0-9]*'],methods:['GET','POST'])]
 public function book(Request $r,int $id): Response {return $this->run($r,function($u)use($r,$id){if($r->isMethod('POST')){$this->check($r,'publish-book-'.$id);if($r->request->getString('confirm')!=='yes')throw new \DomainException('Conferma obbligatoria.');$this->catalog->publishBook($u,$id);return $this->redirectToRoute('editorial_book',['id'=>$id],303);}return $this->render('editorial/book.html.twig',$this->catalog->questions($u,$id));});}
 #[Route('/redazione/domanda/{id}',name:'editorial_question',requirements:['id'=>'[1-9][0-9]*'],methods:['GET','POST'])]
 public function question(Request $r,int $id): Response {return $this->run($r,function($u)use($r,$id){if($r->isMethod('POST')){$this->check($r,'edit-question-'.$id);$expected=$r->request->getInt('revision');$action=$r->request->getString('action');switch($action){case 'save':$this->catalog->save($u,$id,$expected,$r->request->getString('prompt'),$r->request->getString('explanation'),$r->request->all('options'),$r->request->getInt('correct'),true);break;case 'publish':case 'retire':if($r->request->getString('confirm')!=='yes')throw new \DomainException('Conferma obbligatoria.');if($action==='publish')$this->catalog->publishRevision($u,$id,$expected);else $this->catalog->retire($u,$id,$expected);break;default:throw new \DomainException('Operazione non valida.');}return $this->redirectToRoute('editorial_question',['id'=>$id],303);}return $this->render('editorial/question.html.twig',['q'=>$this->catalog->question($u,$id),'id'=>$id,'min_options'=>RevisionInput::MIN_OPTIONS,'max_options'=>RevisionInput::MAX_OPTIONS]);});}
}
