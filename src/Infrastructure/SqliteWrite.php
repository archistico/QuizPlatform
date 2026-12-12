<?php
declare(strict_types=1);
namespace App\Infrastructure;

use Doctrine\DBAL\Connection;
use Doctrine\DBAL\Driver\Exception as DriverException;
use Doctrine\DBAL\Exception\RetryableException;
use Doctrine\DBAL\Exception\DriverException as DbalDriverException;
use Doctrine\DBAL\Exception\LockWaitTimeoutException;

/** Acquire the single SQLite writer before mutable reads. Never replay a mutation. */
final class SqliteWrite
{
    private const LOCK = 'UPDATE app_user SET id=id WHERE 0';

    public static function run(Connection $db, callable $operation): mixed
    {
        // Nested operations participate in the owner's transaction, never retry it.
        if ($db->isTransactionActive()) {
            return $db->transactional(function () use ($db, $operation) {
                $db->executeStatement(self::LOCK);
                return $operation();
            });
        }
        for ($attempt=1;;$attempt++) {
            try {
                $db->beginTransaction();
                // No matching rows: obtains the writer without changing any record.
                $db->executeStatement(self::LOCK);
            } catch (\Throwable $e) {
                self::rollback($db);
                $failure=self::converted($db,$e);
                if (!$failure instanceof RetryableException || $attempt>=2) throw $failure;
                usleep(50_000);
                continue;
            }
            // After acquiring the lock, do not replay this callback on ANY failure.
            try {
                $result=$operation();
            } catch (\Throwable $e) {
                self::rollback($db);
                throw self::converted($db,$e);
            }
            try {
                $db->commit();
                return $result;
            } catch (\Throwable $e) {
                // Cleanup must run before exception conversion: DBAL 3 can throw
                // during conversion of a PDO SQLSTATE string (e.g. HY000).
                self::rollbackFailedCommit($db);
                throw self::converted($db,$e);
            }
        }
    }

    private static function converted(Connection $db, \Throwable $e): \Throwable
    {
        // Already converted DBAL exceptions retain their subtype and query context.
        if ($e instanceof DbalDriverException || !$e instanceof DriverException) return $e;
        $normalized=SqliteDriverFailure::from($e);
        if ($normalized->isLockContention()) return new LockWaitTimeoutException($normalized,null);
        return $db->convertException($normalized);
    }

    private static function rollbackFailedCommit(Connection $db): void
    {
        try {
            if ($db->isTransactionActive()) self::rollback($db);
            // DBAL 3 decrements its nesting counter even when native COMMIT fails.
            if ($db->isConnected()) {
                $native=$db->getNativeConnection();
                if ($native instanceof \PDO && $native->inTransaction() && !$native->rollBack()) {
                    throw new \RuntimeException('SQLite native rollback failed');
                }
            }
        } finally { $db->close(); }
    }

    private static function rollback(Connection $db): void
    {
        try {
            if ($db->isTransactionActive()) $db->rollBack();
        } catch (\Throwable $e) {
            // A failed rollback is not an eligible retry: discard the connection.
            $db->close();
            throw $e;
        }
    }
}
