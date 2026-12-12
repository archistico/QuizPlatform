<?php
declare(strict_types=1);
namespace App\Identity;
use Symfony\Component\HttpFoundation\Session\SessionInterface;
use Symfony\Component\HttpKernel\Exception\AccessDeniedHttpException;
final class CurrentAccount {
 public function __construct(private Accounts $accounts) {}
 public function requireId(SessionInterface $session): int {
  $id=$session->get('account_id');
  if (!is_int($id) || !SessionPolicy::valid($session->get('auth_at'),$session->get('last_seen'),time()) || !$this->accounts->profile($id)) { $session->invalidate(); throw new AccessDeniedHttpException(); }
  $session->set('last_seen',time()); return $id;
 }
 public function login(SessionInterface $session,int $id): void { $session->invalidate(); $session->set('account_id',$id); $session->set('auth_at',time()); $session->set('last_seen',time()); }
}
