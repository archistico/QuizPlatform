<?php
declare(strict_types=1);
namespace App\Infrastructure;
use Symfony\Component\EventDispatcher\EventSubscriberInterface;
use Symfony\Component\HttpFoundation\Response;
use Symfony\Component\HttpKernel\Event\RequestEvent;
use Symfony\Component\HttpKernel\KernelEvents;

final class AuthThrottle implements EventSubscriberInterface
{
    public function __construct(private AuthRateLimit $limiter) {}
    // Routing has already run; controller and OAuth exchange have not.
    public static function getSubscribedEvents(): array {return [KernelEvents::REQUEST=>['check',0]];}
    public function check(RequestEvent $event): void
    {
        if (!$event->isMainRequest()) return;
        $r=$event->getRequest();
        $route=(string)$r->attributes->get('_route','');
        if (!AuthRateLimit::applies($route,$r->getMethod())) return;
        try {
            $wait=$this->limiter->consume($route,$r->getClientIp()??'',time());
        } catch (\RuntimeException|\JsonException $e) {
            $event->setResponse(self::response(503,2,'Accesso temporaneamente non disponibile. Riprova.'));
            return;
        }
        if ($wait>0) $event->setResponse(self::response(429,$wait,'Troppi tentativi. Riprova tra qualche minuto.'));
    }
    private static function response(int $status,int $wait,string $message): Response
    {
        return new Response($message,$status,['Retry-After'=>(string)$wait,'Content-Type'=>'text/plain; charset=UTF-8','Cache-Control'=>'private, no-store']);
    }
}
