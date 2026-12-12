<?php
declare(strict_types=1);
namespace App\Infrastructure;
use Doctrine\DBAL\Exception\RetryableException;
use Symfony\Component\EventDispatcher\EventSubscriberInterface;
use Symfony\Component\HttpFoundation\Response;
use Symfony\Component\HttpKernel\Event\ExceptionEvent;
use Symfony\Component\HttpKernel\KernelEvents;

final class DatabaseBusyResponse implements EventSubscriberInterface
{
    public static function getSubscribedEvents(): array {return [KernelEvents::EXCEPTION=>['handle',10]];}
    public function handle(ExceptionEvent $event): void
    {
        if (!$event->isMainRequest() || !$event->getThrowable() instanceof RetryableException) return;
        // Never repeat a POST automatically or disclose SQL/identifiers.
        $event->setResponse(new Response('Database temporaneamente occupato. Verifica lo stato della tua operazione e riprova.',503,[
            'Content-Type'=>'text/plain; charset=UTF-8','Cache-Control'=>'private, no-store','Retry-After'=>'2',
        ]));
    }
}
