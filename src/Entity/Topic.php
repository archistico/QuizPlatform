<?php
declare(strict_types=1);
namespace App\Entity;
use Doctrine\ORM\Mapping as ORM;
#[ORM\Entity]
#[ORM\Table(name: 'topic')]
class Topic {
 #[ORM\Id, ORM\GeneratedValue, ORM\Column(type: 'integer')]
 private ?int $id = null;
 public function getId(): ?int {return $this->id;}
 #[ORM\Column(name: 'macro_area_id', type: 'integer')]
 public int $macro_area_id;
 #[ORM\Column(name: 'title', type: 'string', length: 255)]
 public string $title;
 #[ORM\Column(name: 'position', type: 'integer')]
 public int $position;
}
