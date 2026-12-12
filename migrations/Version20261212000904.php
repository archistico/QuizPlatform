<?php
namespace DoctrineMigrations;
use Doctrine\DBAL\Schema\Schema;
use Doctrine\Migrations\AbstractMigration;
final class Version20261212000904 extends AbstractMigration {
 public function getDescription(): string {return 'R09C3C reconcile sessions exhausted by editorial withdrawal';}
 public function up(Schema $schema): void {
  $sql=file_get_contents(__DIR__.'/../database/quiz/close-withdrawn.sql');
  if($sql===false)throw new \RuntimeException('Withdrawal SQL unavailable');
  $this->addSql($sql);
 }
 public function down(Schema $schema): void {$this->abortIf(true,'Completed sessions must not be reopened by rollback. Restore a database backup if needed.');}
}
