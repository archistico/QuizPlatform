<?php
declare(strict_types=1);
namespace App\Controller;
use App\Identity\{Accounts,CurrentAccount,GoogleOidc,OidcChecks};
use Doctrine\DBAL\Exception\UniqueConstraintViolationException;
use Symfony\Bundle\FrameworkBundle\Controller\AbstractController;
use Symfony\Component\HttpFoundation\{Request,Response,RedirectResponse};
use Symfony\Component\Routing\Attribute\Route;
use Symfony\Component\Security\Csrf\{CsrfToken,CsrfTokenManagerInterface};
final class IdentityController extends AbstractController {
 private function privateResponse(Response $r): Response { $r->headers->set('Cache-Control','no-store, private'); $r->headers->set('Referrer-Policy','no-referrer'); return $r; }
 private function csrf(Request $r,CsrfTokenManagerInterface $csrf,string $action): void { if (!$csrf->isTokenValid(new CsrfToken($action,$r->request->getString('_token')))) throw new \Symfony\Component\HttpKernel\Exception\AccessDeniedHttpException(); }
 #[Route('/accesso',name:'login',methods:['GET'])]
 public function login(GoogleOidc $google,CsrfTokenManagerInterface $csrf): Response { return $this->privateResponse($this->render('identity/login.html.twig',['enabled'=>$google->enabled(),'token'=>$csrf->getToken('google_start')->getValue()])); }
 #[Route('/auth/google',name:'google_start',methods:['POST'])]
 public function start(Request $r,GoogleOidc $google,CsrfTokenManagerInterface $csrf): Response {
  $this->csrf($r,$csrf,'google_start'); if(!$google->enabled())return new Response('Accesso non configurato',503);
  $s=$r->getSession(); $s->invalidate(); $f=['state'=>OidcChecks::random(),'nonce'=>OidcChecks::random(),'verifier'=>OidcChecks::random(),'time'=>time()]; $s->set('oidc_flow',$f);
  return $this->privateResponse(new RedirectResponse($google->begin($f),303));
 }
 #[Route('/auth/google/callback',name:'google_callback',methods:['GET'])]
 public function callback(Request $r,GoogleOidc $google,Accounts $accounts,CurrentAccount $current): Response {
  if (!$r->isMethod('GET')) return $this->privateResponse(new Response('Metodo non consentito.',405,['Allow'=>'GET']));
  $s=$r->getSession(); $f=$s->get('oidc_flow');
  $failure='La sessione di accesso è scaduta o è cambiata. Avvia un nuovo accesso dallo stesso browser.';
  try {
   OidcChecks::state(is_array($f)?$f:[],$r->query->getString('state'),time());
   // Consume only after the state matches, but always before the remote exchange.
   $s->remove('oidc_flow');
   if ($r->query->has('error')) {
    $failure=$r->query->getString('error')==='access_denied' ? 'Accesso Google annullato o negato.' : 'Google ha interrotto la richiesta di accesso.';
    throw new \DomainException();
   }
   $failure='Impossibile verificare la risposta di Google.';
   $sub=$google->exchange($r->query->getString('code'),$f);
   $failure='Impossibile leggere il profilo nel database locale.';
   $id=$accounts->lookup($sub);
  } catch (\Exception $e) {
   if ($e instanceof \App\Identity\IdentityVerificationException) {
    $failure=$e->getMessage();
   } elseif ($e instanceof \Symfony\Contracts\HttpClient\Exception\HttpExceptionInterface) {
    $response=$e->getResponse();
    if ($response->getInfo('url')==='https://oauth2.googleapis.com/token') {
     try { $error=json_decode($response->getContent(false),true)['error']??null; } catch (\Exception) { $error=null; }
     $failure=match ($error) {
      'invalid_client'=>'Google ha rifiutato le credenziali del client web.',
      'invalid_grant'=>'Google ha rifiutato il codice di accesso. Avvia un nuovo accesso.',
      default=>'Google ha rifiutato lo scambio del codice di accesso.',
     };
    } else {
     $failure='Impossibile scaricare le chiavi di verifica di Google.';
    }
   } elseif ($e instanceof \Symfony\Contracts\HttpClient\Exception\TransportExceptionInterface) {
    $failure='Il server locale non riesce a collegarsi a Google.';
   }
   return $this->privateResponse($this->render('identity/failure.html.twig',['message'=>$failure],new Response(status:400)));
  }
  if($id!==null){$current->login($s,$id);return $this->privateResponse($this->redirectToRoute('profile'));}
  $s->invalidate();$s->set('pending_google',['sub'=>$sub,'time'=>time()]);return $this->privateResponse($this->redirectToRoute('nickname'));
 }
 #[Route('/nickname',name:'nickname',methods:['GET','POST'])]
 public function nickname(Request $r,Accounts $accounts,CurrentAccount $current,CsrfTokenManagerInterface $csrf): Response {
  $s=$r->getSession();$p=$s->get('pending_google');if(!is_array($p)||!is_string($p['sub']??null)||$p['sub']===''||!is_int($p['time']??null)||$p['time']>time()||time()-$p['time']>600){$s->remove('pending_google');return $this->redirectToRoute('login');}
  $error=null;if($r->isMethod('POST')){ $this->csrf($r,$csrf,'nickname');try{$id=$accounts->register($p['sub'],$r->request->getString('nickname'));$current->login($s,$id);return $this->privateResponse($this->redirectToRoute('profile',[],303));}catch(\DomainException $e){$error=$e->getMessage();}catch(UniqueConstraintViolationException){$error='Nickname non disponibile. Riprova.';} }
  return $this->privateResponse($this->render('identity/nickname.html.twig',['error'=>$error,'token'=>$csrf->getToken('nickname')->getValue()]));
 }
 #[Route('/profilo',name:'profile',methods:['GET'])]
 public function profile(Request $r,Accounts $accounts,CurrentAccount $current,CsrfTokenManagerInterface $csrf,\App\Catalog\PublicCatalog $catalog): Response { if(!$r->getSession()->has('account_id'))return $this->redirectToRoute('login');return $this->privateResponse($this->render('identity/profile.html.twig',['profile'=>$accounts->profile($current->requireId($r->getSession())),'token'=>$csrf->getToken('logout')->getValue(),'books'=>$catalog->books()])); }
 #[Route('/esci',name:'logout',methods:['POST'])]
 public function logout(Request $r,CsrfTokenManagerInterface $csrf): Response { $this->csrf($r,$csrf,'logout');$r->getSession()->invalidate();return $this->privateResponse($this->redirectToRoute('home',[],303)); }
}
