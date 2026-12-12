<?php
namespace DoctrineMigrations;
use Doctrine\DBAL\Schema\Schema;
use Doctrine\Migrations\AbstractMigration;
final class Version20261211000100 extends AbstractMigration {
 public function getDescription(): string {return 'R04 initial SQLite schema';}
 public function up(Schema $schema): void {
  $this->abortIf($this->connection->getDatabasePlatform()->getName() !== 'sqlite','SQLite required');
  $sql=file_get_contents(__DIR__.'/../database/schema-r04.sql');
  if ($sql===false) throw new \RuntimeException('Missing schema');
  foreach(explode(';',$sql) as $statement) if(trim($statement)!=='') $this->addSql(trim($statement));
 }
 public function down(Schema $schema): void {
  foreach (['ranking_snapshot','ranking_version','first_exposure','quiz_response','session_question','quiz_session','external_identity','app_user','answer_option','question_revision','question','topic','macro_area','book'] as $table) $this->addSql('DROP TABLE '.$table);
 }
}
