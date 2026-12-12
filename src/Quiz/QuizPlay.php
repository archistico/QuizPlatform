<?php
declare(strict_types=1);
namespace App\Quiz;

use App\Ranking\RankingEngine;

/** Gameplay use cases. The authenticated user ID is supplied by the caller. */
final class QuizPlay
{
    public function __construct(private SessionEngine $sessions, private RankingEngine $ranking) {}

    public function start(int $user, int $topic, string $mode): int
    {
        return $mode === 'review'
            ? $this->sessions->startReview($user, $topic)
            : $this->sessions->start($user, $topic, $mode);
    }

    public function answer(int $user, int $session, int $question, int $option): void
    {
        $this->ranking->afterQuizMutation($user, $session,
            fn() => $this->sessions->answer($user, $session, $question, $option));
    }

    public function abandon(int $user, int $session): void
    {
        $this->ranking->afterQuizMutation($user, $session,
            fn() => $this->sessions->abandon($user, $session));
    }

    public function switchSession(int $user, int $expected, int $topic, string $mode): int
    {
        // SessionEngine owns the outer transaction. Closing the old session and
        // updating its ranking must roll back if starting the replacement fails.
        return $this->sessions->switchSession($user, $expected, $topic, $mode,
            fn() => $this->abandon($user, $expected));
    }
}
