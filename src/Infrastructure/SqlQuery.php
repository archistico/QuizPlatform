<?php
declare(strict_types=1);
namespace App\Infrastructure;

/** Named, packaged SQL resources. No request-derived paths, caching or SQL rewriting. */
enum SqlQuery: string
{
    case CatalogBooks = 'catalog/books';
    case CatalogBook = 'catalog/book';
    case CatalogTopics = 'catalog/topics';
    case MediaVisible = 'media/visible';
    case ProgressHistory = 'progress/history';
    case ProgressTopics = 'progress/topics';
    case QuizActive = 'quiz/active';
    case QuizCloseWithdrawn = 'quiz/close-withdrawn';
    case QuizResults = 'quiz/results';
    case QuizSelectQuestions = 'quiz/select-questions';
    case RankingBoardDetail = 'ranking/board-detail';
    case RankingBookBoard = 'ranking/book-board';
    case RankingCenter = 'ranking/center';
    case RankingEvidence = 'ranking/evidence';
    case RankingTopicBoard = 'ranking/topic-board';

    public function read(string $failure): string
    {
        $sql = file_get_contents(dirname(__DIR__, 2).'/database/'.$this->value.'.sql');
        if ($sql === false) {
            throw new \RuntimeException($failure);
        }
        return $sql;
    }
}
