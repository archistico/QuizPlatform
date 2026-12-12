<?php
declare(strict_types=1);
namespace App\Controller;
use App\Content\RevisionMedia;
use App\Identity\CurrentAccount;
use Symfony\Component\HttpFoundation\{Request,Response};
use Symfony\Component\HttpKernel\Exception\AccessDeniedHttpException;
use Symfony\Component\Routing\Attribute\Route;
final class QuizMediaController
{
    public function __construct(private CurrentAccount $account,private RevisionMedia $media){}
    #[Route('/quiz/{id}/media/{question}/{media}',name:'quiz_media',requirements:['id'=>'[1-9][0-9]*','question'=>'[1-9][0-9]*','media'=>'[1-9][0-9]*'],methods:['GET'])]
    public function image(Request $r,int $id,int $question,int $media): Response
    {
        $headers=['Cache-Control'=>'private, no-store','X-Content-Type-Options'=>'nosniff','Referrer-Policy'=>'no-referrer','Cross-Origin-Resource-Policy'=>'same-origin'];
        try {$user=$this->account->requireId($r->getSession());$m=$this->media->read($user,$id,$question,$media);} catch(AccessDeniedHttpException) {$m=null;}
        if (!$m) return new Response('Risorsa non disponibile.',404,$headers+['Content-Type'=>'text/plain; charset=UTF-8']);
        return new Response($m['content'],200,$headers+['Content-Type'=>$m['mime'],'Content-Length'=>(string)strlen($m['content']),'Content-Disposition'=>'inline']);
    }
}
