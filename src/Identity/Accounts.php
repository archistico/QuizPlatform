<?php
declare(strict_types=1);
namespace App\Identity;
use Doctrine\DBAL\Connection;
use App\Infrastructure\SqliteWrite;
final class Accounts {
 public function __construct(private Connection $db) {}
 public function lookup(string $subject): ?int { $id=$this->db->fetchOne("SELECT user_id FROM external_identity WHERE provider='google' AND subject=?",[$subject]); return $id===false?null:(int)$id; }
 public function profile(int $id): ?array { return $this->db->fetchAssociative('SELECT id,nickname FROM app_user WHERE id=?',[$id])?:null; }
 public function register(string $subject,string $nickname): int {
  $key=OidcChecks::nickname($nickname);
  return SqliteWrite::run($this->db,function()use($subject,$nickname,$key){
   $existing=$this->lookup($subject); if($existing!==null)return $existing;
   $this->db->insert('app_user',['nickname'=>$nickname,'nickname_key'=>$key,'created_at'=>gmdate('c')]);
   $id=(int)$this->db->lastInsertId();
   $this->db->insert('external_identity',['user_id'=>$id,'provider'=>'google','subject'=>$subject]); return $id;
  });
 }
 public function rename(int $id,string $nickname): void {
  $key=OidcChecks::nickname($nickname);
  SqliteWrite::run($this->db,function()use($id,$nickname,$key){if(!$this->profile($id))throw new \DomainException('Account inesistente.');$this->db->update('app_user',['nickname'=>$nickname,'nickname_key'=>$key],['id'=>$id]);});
 }
 public function delete(int $id): void {
  SqliteWrite::run($this->db,function()use($id){if((int)$this->db->fetchOne('PRAGMA foreign_keys')!==1)throw new \LogicException('Foreign keys required');if($this->db->delete('app_user',['id'=>$id])!==1)throw new \DomainException('Account inesistente.');});
 }
}
