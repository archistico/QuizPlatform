<?php
namespace DoctrineMigrations;
use Doctrine\DBAL\Schema\Schema;
use Doctrine\Migrations\AbstractMigration;
final class Version20261212000903 extends AbstractMigration {
 public function getDescription(): string {return 'Versioned ranking policy selection R09C3A2';}
 public function up(Schema $schema): void {foreach(explode(';',file_get_contents(__DIR__.'/../database/schema-r09c3a2.sql')) as $s)if(trim($s)!=='')$this->addSql(trim($s));}
 public function down(Schema $schema): void {$this->abortIf(true,'Use app:ranking:activate local-cold-v1 instead.');}
}
