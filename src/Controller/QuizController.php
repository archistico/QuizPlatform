<?php
declare(strict_types=1);
namespace App\Controller;
use App\Identity\CurrentAccount;
use App\Quiz\{SessionEngine,ActiveSessionConflict};
use Symfony\Bundle\FrameworkBundle\Controller\AbstractController;
use Symfony\Component\HttpFoundation\{Request,Response};
use Symfony\Component\Routing\Attribute\Route;
use Symfony\Component\Security\Csrf\{CsrfToken,CsrfTokenManagerInterface};

final class QuizController extends AbstractController
{
    public function __construct(private SessionEngine $engine,private CurrentAccount $account,private CsrfTokenManagerInterface $csrf,private \App\Ranking\RankingEngine $ranking,private \App\Content\RevisionMedia $media) {}
    private function run(Request $request, callable $action): Response
    {
        try {
            $user=$this->account->requireId($request->getSession());
            $response=$action($user);
        } catch (\Symfony\Component\HttpKernel\Exception\AccessDeniedHttpException $e) {
            $response=$this->redirectToRoute('login',[],303);
        } catch (\DomainException|\InvalidArgumentException $e) {
            $response=$this->render('quiz/error.html.twig',[],new Response('',409));
        }
        $response->headers->set('Cache-Control','private, no-store');
        $response->headers->set('Referrer-Policy','no-referrer');
        return $response;
    }
    private function verify(Request $r,string $key): bool { return $this->csrf->isTokenValid(new CsrfToken($key,$r->request->getString('_token'))); }
    private function denied(): Response { return new Response('Richiesta non valida. Ricarica la pagina.',403); }
    #[Route('/quiz',name:'quiz_resume',methods:['GET'])]
    public function resume(Request $r): Response { return $this->run($r,function(int $u){$id=$this->engine->openSession($u);return $id===null?$this->redirectToRoute('books'):$this->redirectToRoute('quiz_show',['id'=>$id]);}); }
    #[Route('/quiz/avvia/{topic}',name:'quiz_start',requirements:['topic'=>'[1-9][0-9]*'],methods:['POST'])]
    public function start(Request $r,int $topic): Response { return $this->run($r,function(int $u)use($r,$topic){
        if(!$this->verify($r,'start-'.$topic))return $this->denied();
        $mode=$r->request->getString('mode');
        try { $id=$mode==='review'?$this->engine->startReview($u,$topic):$this->engine->start($u,$topic,$mode); }
        catch (ActiveSessionConflict) { return $this->conflict($u,$topic,$mode); }
        return $this->expose($u,$id);
    }); }
    #[Route('/quiz/{id}',name:'quiz_show',requirements:['id'=>'[1-9][0-9]*'],methods:['GET'])]
    public function show(Request $r,int $id): Response { return $this->run($r,function(int $u)use($id){
        $result=$this->engine->results($u,$id);
        if($result['status']!=='open')return $this->redirectToRoute('quiz_results',['id'=>$id]);
        if ($this->engine->exposedQuestion($u,$id)!==null) return $this->redirectToRoute('quiz_view',['id'=>$id]);
        return $this->render('quiz/ready.html.twig',['id'=>$id,'result'=>$result,'active'=>$this->engine->activeSummary($u)]);
    }); }
    #[Route('/quiz/{id}/domanda',name:'quiz_question',requirements:['id'=>'[1-9][0-9]*'],methods:['POST'])]
    public function question(Request $r,int $id): Response { return $this->run($r,function(int $u)use($r,$id){
        if(!$this->verify($r,'question-'.$id))return $this->denied();
        return $this->expose($u,$id);
    }); }
    private function expose(int $user,int $id): Response
    {
        // POST records exposure; redirect to a refresh-safe, read-only view.
        $result=$this->engine->results($user,$id);
        if ($result['status']!=='open') return $this->redirectToRoute('quiz_results',['id'=>$id],303);
        try { $this->engine->current($user,$id); }
        catch (\DomainException $e) {
            if ($this->engine->results($user,$id)['status']!=='open') return $this->redirectToRoute('quiz_results',['id'=>$id],303);
            throw $e;
        }
        return $this->redirectToRoute('quiz_view',['id'=>$id],303);
    }
    #[Route('/quiz/{id}/gioca',name:'quiz_view',requirements:['id'=>'[1-9][0-9]*'],methods:['GET'])]
    public function view(Request $r,int $id): Response { return $this->run($r,function(int $u)use($id){
        $q=$this->engine->exposedQuestion($u,$id);
        if ($q===null) return $this->redirectToRoute('quiz_show',['id'=>$id]);
        return $this->render('quiz/question.html.twig',['id'=>$id,'q'=>$q,'media'=>$this->media->forQuestion($u,$id,$q['id']),'active'=>$this->engine->activeSummary($u)]);
    }); }
    private function conflict(int $user,int $topic,string $mode): Response
    {
        $active=$this->engine->activeSummary($user); $target=$this->engine->topicSummary($topic);
        if (!$active || !$target || !in_array($mode,['competitive','practice','review'],true)) throw new \DomainException('Quiz unavailable');
        return $this->render('quiz/conflict.html.twig',['active'=>$active,'target'=>$target,'mode'=>$mode],new Response('',409));
    }
    #[Route('/quiz/{id}/cambia/{topic}',name:'quiz_switch',requirements:['id'=>'[1-9][0-9]*','topic'=>'[1-9][0-9]*'],methods:['POST'])]
    public function switchQuiz(Request $r,int $id,int $topic): Response { return $this->run($r,function(int $u)use($r,$id,$topic){
        if (!$this->verify($r,'switch-'.$id.'-'.$topic)) return $this->denied();
        $mode=$r->request->getString('mode');
        if (!in_array($mode,['competitive','practice','review'],true)) return $this->denied();
        try { $next=$this->engine->switchSession($u,$id,$topic,$mode,fn()=>$this->ranking->afterQuizMutation($u,$id,fn()=>$this->engine->abandon($u,$id))); }
        catch (ActiveSessionConflict) { return $this->conflict($u,$topic,$mode); }
        catch (\DomainException|\InvalidArgumentException) {
            $active=$this->engine->activeSummary($u); $target=$this->engine->topicSummary($topic);
            if (!$active || !$target) throw new \DomainException('Quiz unavailable');
            return $this->render('quiz/conflict.html.twig',['active'=>$active,'target'=>$target,'mode'=>$mode,'unavailable'=>true],new Response('',409));
        }
        return $this->expose($u,$next);
    }); }
    #[Route('/quiz/{id}/termina',name:'quiz_end_confirm',requirements:['id'=>'[1-9][0-9]*'],methods:['GET'])]
    public function endConfirm(Request $r,int $id): Response { return $this->run($r,function(int $u)use($id){
        $active=$this->engine->activeSummary($u);
        if (!$active || (int)$active['id']!==$id) return $this->redirectToRoute('quiz_show',['id'=>$id]);
        return $this->render('quiz/end.html.twig',['active'=>$active]);
    }); }
    #[Route('/quiz/{id}/risposta',name:'quiz_answer',requirements:['id'=>'[1-9][0-9]*'],methods:['POST'])]
    public function answer(Request $r,int $id): Response { return $this->run($r,function(int $u)use($r,$id){
        if(!$this->verify($r,'answer-'.$id))return $this->denied();
        $q=$r->request->getInt('question');$o=$r->request->getInt('option');
        if($q<1||$o<1)return new Response('Seleziona una risposta.',400);
        $this->ranking->afterQuizMutation($u,$id,fn()=>$this->engine->answer($u,$id,$q,$o));
        return $this->redirectToRoute('quiz_correction',['id'=>$id,'question'=>$q],303);
    }); }
    #[Route('/quiz/{id}/correzione/{question}',name:'quiz_correction',requirements:['id'=>'[1-9][0-9]*','question'=>'[1-9][0-9]*'],methods:['GET'])]
    public function correction(Request $r,int $id,int $question): Response { return $this->run($r,fn(int $u)=>$this->render('quiz/correction.html.twig',['id'=>$id,'feedback'=>$this->engine->correction($u,$id,$question),'media'=>$this->media->forQuestion($u,$id,$question,true)])); }
    #[Route('/quiz/{id}/risultati',name:'quiz_results',requirements:['id'=>'[1-9][0-9]*'],methods:['GET'])]
    public function results(Request $r,int $id): Response { return $this->run($r,fn(int $u)=>$this->render('quiz/results.html.twig',['id'=>$id,'result'=>$this->engine->results($u,$id)])); }
    #[Route('/quiz/{id}/abbandona',name:'quiz_abandon',requirements:['id'=>'[1-9][0-9]*'],methods:['POST'])]
    public function abandon(Request $r,int $id): Response { return $this->run($r,function(int $u)use($r,$id){
        if(!$this->verify($r,'abandon-'.$id))return $this->denied();
        try { $this->ranking->afterQuizMutation($u,$id,fn()=>$this->engine->abandon($u,$id)); }
        catch (\DomainException $e) { if ($this->engine->results($u,$id)['status']!=='completed') throw $e; }
        return $this->redirectToRoute('quiz_results',['id'=>$id],303);
    }); }
}
