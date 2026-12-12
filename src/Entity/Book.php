<?php
declare(strict_types=1);
namespace App\Entity;
use Doctrine\ORM\Mapping as ORM;
#[ORM\Entity]
#[ORM\Table(name: 'book')]
class Book {
 #[ORM\Id, ORM\GeneratedValue, ORM\Column(type: 'integer')]
 private ?int $id = null;
 public function getId(): ?int {return $this->id;}
 #[ORM\Column(name: 'title', type: 'string', length: 255)]
 public string $title;
 #[ORM\Column(name: 'slug', type: 'string', length: 160)]
 public string $slug;
 #[ORM\Column(name: 'author', type: 'string', length: 255)]
 public string $author;
 #[ORM\Column(name: 'status', type: 'string', length: 20)]
 public string $status;
}
