<?php
declare(strict_types=1);
namespace App\Catalog;
use Doctrine\DBAL\Connection;
final class PublicCatalog
{
    public function __construct(private Connection $db) {}
    private function query(string $name): string
    {
        $sql = file_get_contents(dirname(__DIR__,2).'/database/catalog/'.$name.'.sql');
        if ($sql === false) throw new \RuntimeException('Catalog query unavailable');
        return $sql;
    }
    public function books(): array
    {
        return $this->db->fetchAllAssociative($this->query('books'));
    }
    public function book(string $slug): ?array
    {
        $book = $this->db->fetchAssociative($this->query('book'), ['slug'=>$slug]);
        return $book === false ? null : $book;
    }
    public function topics(string $slug): array
    {
        return $this->db->fetchAllAssociative($this->query('topics'), ['slug'=>$slug]);
    }
}
