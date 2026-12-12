<?php
declare(strict_types=1);
namespace App\Editorial;

final class RevisionInput
{
    public const MIN_OPTIONS = 2;
    public const MAX_OPTIONS = 50;

    /** The correct index is one-based and refers to the submitted option order. */
    public static function validate(string $prompt, string $explanation, array $options, int $correct): array
    {
        $prompt = trim($prompt);
        $explanation = trim($explanation);
        if ($prompt === '' || strlen($prompt) > 32000 || strlen($explanation) > 32000) {
            throw new \DomainException('Testo della domanda o spiegazione non validi.');
        }
        $count = count($options);
        if (!array_is_list($options) || $count < self::MIN_OPTIONS || $count > self::MAX_OPTIONS) {
            throw new \DomainException(sprintf('Servono da %d a %d alternative in ordine.', self::MIN_OPTIONS, self::MAX_OPTIONS));
        }
        if ($correct < 1 || $correct > $count) {
            throw new \DomainException('Seleziona una sola alternativa corretta.');
        }
        $labels = [];
        foreach ($options as $option) {
            if (!is_string($option) || trim($option) === '' || strlen($option) > 16000) {
                throw new \DomainException('Alternativa non valida.');
            }
            $labels[] = trim($option);
        }
        if (count(array_unique($labels)) !== $count) {
            throw new \DomainException('Alternative identiche.');
        }
        return ['prompt' => $prompt, 'explanation' => $explanation === '' ? null : $explanation, 'options' => $labels, 'correct' => $correct];
    }
    /** Decode the explicit restricted source notation before validating the visible content. */
    public static function formatted(string $prompt, string $explanation, array $options, int $correct): array
    {
        if(!array_is_list($options) || count($options)>self::MAX_OPTIONS) throw new \DomainException('Alternative non valide.');
        $p=\App\Content\InlineText::parse($prompt);$e=\App\Content\InlineText::parse($explanation);$labels=[];$markup=[];
        if(!preg_match('/\S/u',$p['plain'])) throw new \DomainException('Testo della domanda vuoto.');
        foreach($options as $option) {
            if(!is_string($option)) throw new \DomainException('Alternativa non valida.');
            $o=\App\Content\InlineText::parse($option);
            if(!preg_match('/\S/u',$o['plain'])) throw new \DomainException('Alternativa vuota.');
            $labels[]=$o['plain'];$markup[]=$o['html'];
        }
        return self::validate($p['plain'],$e['plain'],$labels,$correct)+['prompt_markup'=>$p['html'],'explanation_markup'=>preg_match('/\S/u',$e['plain'])?$e['html']:null,'option_markup'=>$markup];
    }
}
