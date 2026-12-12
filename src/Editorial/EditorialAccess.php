<?php
declare(strict_types=1);
namespace App\Editorial;
use Doctrine\DBAL\Connection;
use Symfony\Component\HttpKernel\Exception\AccessDeniedHttpException;
final class EditorialAccess {
 public function __construct(private Connection $db,private string $subjects) {}
 public static function allowed(string $subject,string $configured): bool {
  return $subject!=='' && in_array($subject,array_filter(array_map('trim',explode(',',$configured)),fn($s)=>$s!==''),true);
 }
 public function requireEditor(int $user): void {
  $subject=$this->db->fetchOne("SELECT subject FROM external_identity WHERE user_id=? AND provider='google'",[$user]);
  if(!is_string($subject)||!self::allowed($subject,$this->subjects))throw new AccessDeniedHttpException();
 }
}
