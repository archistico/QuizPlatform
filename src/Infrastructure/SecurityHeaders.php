<?php
declare(strict_types=1);
namespace App\Infrastructure;
use Symfony\Component\EventDispatcher\EventSubscriberInterface;
use Symfony\Component\HttpKernel\Event\ResponseEvent;
use Symfony\Component\HttpKernel\KernelEvents;
final class SecurityHeaders implements EventSubscriberInterface {
 public function __construct(private string $environment) {}
 public static function getSubscribedEvents(): array {return [KernelEvents::RESPONSE=>['apply',-100]];}
 public function apply(ResponseEvent $event): void {
  if(!$event->isMainRequest())return;
  $r=$event->getResponse();$h=$r->headers;
  $h->set('Cache-Control','private, no-store');
  $h->set('X-Content-Type-Options','nosniff');$h->set('X-Frame-Options','DENY');$h->set('Referrer-Policy','no-referrer');
  $h->set('Permissions-Policy','camera=(), microphone=(), geolocation=()');
  if($this->environment==='prod') {
   $h->set('Content-Security-Policy',"default-src 'none'; style-src 'self'; img-src 'self'; font-src 'self'; script-src 'self'; connect-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'");
   if($event->getRequest()->isSecure())$h->set('Strict-Transport-Security','max-age=31536000');
  }
 }
}
