<?php
declare(strict_types=1);
namespace App\Infrastructure;

use Doctrine\DBAL\Driver\Exception as DriverException;

/** Integer driver code for DBAL 3; retain SQLSTATE and the original exception separately. */
final class SqliteDriverFailure extends \RuntimeException implements DriverException
{
    private function __construct(DriverException $error, int $code)
    {
        parent::__construct($error->getMessage(), $code, $error);
        $this->sqlState=$error->getSQLState();
    }

    private ?string $sqlState;

    public static function from(DriverException $error): self
    {
        // PDO's getCode() may be a SQLSTATE such as HY000, not a SQLite code.
        $native=$error instanceof \PDOException ? ($error->errorInfo[1] ?? null) : null;
        if (is_int($native) && $native>0) $code=$native;
        elseif (is_string($native) && ctype_digit($native) && strlen($native)<=9 && (int)$native>0) $code=(int)$native;
        else $code=is_int($error->getCode()) ? $error->getCode() : 0;
        return new self($error,$code);
    }

    public function getSQLState(): ?string {return $this->sqlState;}

    public function isLockContention(): bool
    {
        // SQLite extended result codes retain the primary code in the low byte.
        return $this->getCode()>0 && in_array($this->getCode() & 0xff,[5,6],true);
    }
}
