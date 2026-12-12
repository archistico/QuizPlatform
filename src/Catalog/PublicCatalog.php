<?php
declare(strict_types=1);
namespace App\Catalog;
use Doctrine\DBAL\Connection;
use App\Infrastructure\SqlQuery;
final class PublicCatalog
{
    public function __construct(private Connection $db) {}
    public function books(): array
    {
        return $this->db->fetchAllAssociative(SqlQuery::CatalogBooks->read('Catalog query unavailable'));
    }
    public function book(string $slug): ?array
    {
        $book = $this->db->fetchAssociative(SqlQuery::CatalogBook->read('Catalog query unavailable'), ['slug'=>$slug]);
        return $book === false ? null : $book;
    }
    public function topics(string $slug): array
    {
        return $this->db->fetchAllAssociative(SqlQuery::CatalogTopics->read('Catalog query unavailable'), ['slug'=>$slug]);
    }
}
