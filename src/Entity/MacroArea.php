<?php
declare(strict_types=1);
namespace App\Entity;
use Doctrine\ORM\Mapping as ORM;
#[ORM\Entity]
#[ORM\Table(name: 'macro_area')]
class MacroArea {
 #[ORM\Id, ORM\GeneratedValue, ORM\Column(type: 'integer')]
 private ?int $id = null;
 public function getId(): ?int {return $this->id;}
 #[ORM\Column(name: 'book_id', type: 'integer')]
 public int $book_id;
 #[ORM\Column(name: 'title', type: 'string', length: 255)]
 public string $title;
 #[ORM\Column(name: 'position', type: 'integer')]
 public int $position;
}
