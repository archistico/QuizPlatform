<?php
declare(strict_types=1);
namespace App\Infrastructure;
use Symfony\Component\EventDispatcher\EventSubscriberInterface;
use Symfony\Component\HttpFoundation\Response;
use Symfony\Component\HttpKernel\Event\RequestEvent;
use Symfony\Component\HttpKernel\KernelEvents;

final class ProductionRequestGuard implements EventSubscriberInterface
{
    public function __construct(private string $environment,private bool $debug,private string $origin,private string $secret,private string $callback) {}
    public static function getSubscribedEvents(): array {return [KernelEvents::REQUEST=>['check',64]];}
    public function check(RequestEvent $event): void
    {
        if (!$event->isMainRequest() || $this->environment!=='prod') return;
        $r=$event->getRequest();
        $status=0;
        if (!ProductionPolicy::configured($this->origin,$this->secret,$this->callback,$this->debug)) $status=503;
        elseif (!ProductionPolicy::accepts($this->origin,$r->isSecure(),$r->getSchemeAndHttpHost())) $status=400;
        if ($status) $event->setResponse(new Response('Richiesta non disponibile.',$status,['Content-Type'=>'text/plain; charset=UTF-8','Cache-Control'=>'private, no-store']));
    }
}
