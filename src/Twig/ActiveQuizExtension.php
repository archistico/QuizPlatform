<?php
declare(strict_types=1);
namespace App\Twig;
use App\Identity\CurrentAccount;
use App\Quiz\SessionEngine;
use Symfony\Component\HttpFoundation\RequestStack;
use Symfony\Component\HttpKernel\Exception\AccessDeniedHttpException;
use Twig\Extension\AbstractExtension;
use Twig\TwigFunction;
final class ActiveQuizExtension extends AbstractExtension
{
    public function __construct(private RequestStack $requests,private CurrentAccount $account,private SessionEngine $engine) {}
    public function getFunctions(): array { return [new TwigFunction('active_quiz',[$this,'active'])]; }
    public function active(): ?array
    {
        $r=$this->requests->getCurrentRequest();
        if (!$r || !$r->hasSession() || !$r->getSession()->has('account_id')) return null;
        try { $user=$this->account->requireId($r->getSession()); }
        catch (AccessDeniedHttpException) { return null; }
        return $this->engine->activeSummary($user);
    }
}
