<?php
namespace DoctrineMigrations;
use Doctrine\DBAL\Schema\Schema;
use Doctrine\Migrations\AbstractMigration;
final class Version20261212000902 extends AbstractMigration {
 public function getDescription(): string {return 'Editorial audit R09B';}
 public function up(Schema $schema): void {foreach(explode(';',file_get_contents(__DIR__.'/../database/schema-r09b.sql')) as $s)if(trim($s)!=='')$this->addSql(trim($s));}
 public function down(Schema $schema): void {$this->abortIf(true,'Audit history must not be discarded by rollback.');}
}
