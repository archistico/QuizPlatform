<?php
declare(strict_types=1);
namespace App\Controller;
use App\Catalog\PublicCatalog;
use Symfony\Bundle\FrameworkBundle\Controller\AbstractController;
use Symfony\Component\HttpFoundation\Response;
use Symfony\Component\Routing\Attribute\Route;
final class HomeController extends AbstractController
{
    #[Route('/', name: 'home', methods: ['GET'])]
    public function home(PublicCatalog $catalog): Response
    {
        return $this->render('home.html.twig', ['books'=>$catalog->books()]);
    }
    #[Route('/libri', name: 'books', methods: ['GET'])]
    public function books(PublicCatalog $catalog): Response
    {
        return $this->render('catalog/books.html.twig', ['books'=>$catalog->books()]);
    }
    #[Route('/libri/{slug}', name: 'book', methods: ['GET'])]
    public function book(string $slug, PublicCatalog $catalog): Response
    {
        $book=$catalog->book($slug) ?? throw $this->createNotFoundException();
        $areas=[];
        foreach ($catalog->topics($slug) as $topic) {
            $id=$topic['area_id'];
            $areas[$id] ??= ['id'=>$id,'title'=>$topic['area_title'],'topics'=>[],'count'=>0];
            $areas[$id]['topics'][]=$topic;
            $areas[$id]['count']+=(int)$topic['question_count'];
        }
        $response=$this->render('catalog/book.html.twig', ['book'=>$book,'areas'=>$areas]);
        $response->headers->set('Cache-Control','private, no-store');
        return $response;
    }
}
