<?php
namespace DoctrineMigrations;
use Doctrine\DBAL\Schema\Schema;
use Doctrine\Migrations\AbstractMigration;
final class Version20261212000905 extends AbstractMigration {
 public function getDescription(): string {return 'R09C4 optional restricted inline typography';}
 public function up(Schema $schema): void {
  $sql=file_get_contents(__DIR__.'/../database/schema-r09c4.sql');
  if($sql===false)throw new \RuntimeException('Typography SQL unavailable');
  foreach(explode(';',$sql) as $s)if(trim($s)!=='')$this->addSql(trim($s));
 }
 public function down(Schema $schema): void {$this->abortIf(true,'Typography metadata must not be discarded. Restore a database backup if needed.');}
}
