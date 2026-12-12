<?php
namespace DoctrineMigrations;
use Doctrine\DBAL\Schema\Schema;
use Doctrine\Migrations\AbstractMigration;
final class Version20261212000906 extends AbstractMigration {
 public function getDescription(): string {return 'R09C4G1 private revision-bound raster media';}
 public function up(Schema $schema): void {
  $sql=file_get_contents(__DIR__.'/../database/schema-r09c4g1.sql');
  if($sql===false)throw new \RuntimeException('Media SQL unavailable');
  foreach(explode('-- statement',$sql) as $s)if(trim($s)!=='')$this->addSql(trim($s));
 }
 public function down(Schema $schema): void {$this->abortIf(true,'Media and historical associations must not be discarded. Restore a backup.');}
}
