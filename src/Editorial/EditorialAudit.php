<?php
declare(strict_types=1);
namespace App\Editorial;

use Doctrine\DBAL\Connection;

/** Internal audit writer. Authorization and transaction ownership stay with the caller. */
final class EditorialAudit
{
    public static function record(Connection $db, int $actor, int $book, ?int $question, ?int $revision, string $action): void
    {
        if (!$db->isTransactionActive()) {
            throw new \LogicException('Editorial audit requires the caller transaction');
        }
        $db->insert('editorial_audit', [
            'actor_id' => $actor,
            'book_id' => $book,
            'question_id' => $question,
            'revision_id' => $revision,
            'action' => $action,
            'recorded_at' => gmdate('c'),
        ]);
    }
}
