<?php
namespace DoctrineMigrations;
use Doctrine\DBAL\Schema\Schema;
use Doctrine\Migrations\AbstractMigration;
final class Version20261212000907 extends AbstractMigration {
 public function getDescription(): string {return 'R09C5B one open quiz session per user in all modes';}
 public function up(Schema $schema): void {
  $sql=file_get_contents(__DIR__.'/../database/schema-r09c5b.sql');
  if($sql===false)throw new \RuntimeException('Session constraint SQL unavailable');
  // The unique index is itself the atomic preflight; no earlier read snapshot.
  foreach(explode(';',$sql) as $s)if(trim($s)!=='')$this->addSql(trim($s));
 }
 public function down(Schema $schema): void {$this->abortIf(true,'Do not weaken the session invariant. Restore a verified backup.');}
}
