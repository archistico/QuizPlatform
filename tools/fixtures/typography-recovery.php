<?php
/** Artificial complete edition-shaped fixture; not actual EPUB text. */
function recoverySource(): array {
    $qs=[];for($n=1;$n<=501;$n++){$styled=$n<=116;$qs[]=['number'=>$n,'prompt'=>'Question '.$n,'prompt_html'=>$styled?'<em>Question '.$n.'</em>':'Question '.$n,'options'=>[['text'=>'A','html'=>$styled?'<u>A</u>':'A'],['text'=>'B','html'=>$n<=104?'<strong>B</strong>':'B']],'correct_position'=>1,'review_flags'=>$n===3?['prompt_difference']:[]];}
    return ['format_version'=>1,'source_sha256'=>\App\Content\TypographyRecoveryPlan::SOURCE_SHA256,'book'=>['slug'=>\App\Content\TypographyRecoveryPlan::SLUG],'areas'=>[['topics'=>[['questions'=>$qs]]]]];
}
function recoveryRow(int $n=1): array {return ['id'=>$n,'question_id'=>$n,'revision'=>1,'prompt'=>'Question '.$n,'explanation'=>'Historical explanation','status'=>'published','prompt_markup'=>null,'explanation_markup'=>null,'options'=>[['id'=>1,'position'=>1,'label'=>'A','is_correct'=>1,'label_markup'=>null],['id'=>2,'position'=>2,'label'=>'B','is_correct'=>0,'label_markup'=>null]]];}
