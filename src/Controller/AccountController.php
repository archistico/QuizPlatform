<?php
declare(strict_types=1);
namespace App\Controller;
use App\Identity\{Accounts,CurrentAccount,SessionPolicy};
use Doctrine\DBAL\Exception\UniqueConstraintViolationException;
use Symfony\Bundle\FrameworkBundle\Controller\AbstractController;
use Symfony\Component\HttpFoundation\{Request,Response};
use Symfony\Component\Routing\Attribute\Route;
use Symfony\Component\Security\Csrf\{CsrfToken,CsrfTokenManagerInterface};
final class AccountController extends AbstractController {
 #[Route('/profilo/impostazioni',name:'account_settings',methods:['GET','POST'])]
 public function settings(Request $r,CurrentAccount $current,Accounts $accounts,CsrfTokenManagerInterface $csrf): Response {
  $s=$r->getSession();$id=$current->requireId($s);$error=null;
  if($r->isMethod('POST')) {
   if(!$csrf->isTokenValid(new CsrfToken('account-rename',$r->request->getString('_token'))))throw new \Symfony\Component\HttpKernel\Exception\AccessDeniedHttpException();
   try{$accounts->rename($id,$r->request->getString('nickname'));return $this->redirectToRoute('account_settings',[],303);}catch(UniqueConstraintViolationException){$error='Nickname non disponibile.';}catch(\DomainException $e){$error=$e->getMessage();}
  }
  return $this->render('identity/settings.html.twig',['profile'=>$accounts->profile($id),'error'=>$error,'recent'=>SessionPolicy::recent($s->get('auth_at'),time())]);
 }
 #[Route('/profilo/cancella',name:'account_delete',methods:['POST'])]
 public function delete(Request $r,CurrentAccount $current,Accounts $accounts,CsrfTokenManagerInterface $csrf): Response {
  $s=$r->getSession();$id=$current->requireId($s);
  if(!$csrf->isTokenValid(new CsrfToken('account-delete',$r->request->getString('_token')))||!SessionPolicy::recent($s->get('auth_at'),time())||$r->request->getString('confirm')!=='yes')throw new \Symfony\Component\HttpKernel\Exception\AccessDeniedHttpException();
  $accounts->delete($id);$s->invalidate();return $this->redirectToRoute('home',[],303);
 }
}
