<?php
declare(strict_types=1);
namespace App\Infrastructure;
use Doctrine\DBAL\Driver;
use Doctrine\DBAL\Driver\Connection;
use Doctrine\DBAL\Driver\Middleware;
use Doctrine\DBAL\Driver\Middleware\AbstractDriverMiddleware;
use Doctrine\DBAL\Platforms\SqlitePlatform;
final class SqliteMiddleware implements Middleware {
 public function wrap(Driver $driver): Driver {
  // DBAL 3 may remove the driver key from the parameters passed to connect().
  // The actual driver platform remains available even through another middleware.
  $sqlite=$driver->getDatabasePlatform() instanceof SqlitePlatform;
  return new class($driver,$sqlite) extends AbstractDriverMiddleware {
   public function __construct(Driver $driver,private bool $sqlite){parent::__construct($driver);}
   public function connect(array $params): Connection {
    $connection=parent::connect($params);
    if ($this->sqlite) {
     $connection->exec('PRAGMA foreign_keys=ON');
     $connection->exec('PRAGMA busy_timeout=5000');
     if ((int)$connection->query('PRAGMA foreign_keys')->fetchOne()!==1 || (int)$connection->query('PRAGMA busy_timeout')->fetchOne()!==5000) {
      throw new \RuntimeException('SQLite connection invariants not satisfied');
     }
    }
    return $connection;
   }
  };
 }
}
