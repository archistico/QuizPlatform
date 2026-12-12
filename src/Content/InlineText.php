<?php
declare(strict_types=1);
namespace App\Content;

/** Strict, bounded inline fragment grammar. No user-supplied attributes or URLs. */
final class InlineText
{
    private const TAGS = ['<em>'=>'em','<strong>'=>'strong','<u>'=>'u','<span class="small-caps">'=>'span','<sub>'=>'sub','<sup>'=>'sup'];
    public static function escape(string $text): string
    {
        return htmlspecialchars($text, ENT_QUOTES | ENT_SUBSTITUTE | ENT_HTML5, 'UTF-8');
    }
    private static function normal(string $text): string
    {
        return trim(preg_replace('/\s+/u', ' ', $text) ?? '');
    }
    /** @return array{plain:string,html:?string} */
    public static function parse(string $source): array
    {
        if (strlen($source)>256000 || preg_match('//u',$source)!==1 || preg_match('/[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]/',$source)) {
            throw new \DomainException('Testo tipografico non valido.');
        }
        $source=trim(str_replace(["\r\n","\r"],"\n",$source));
        $tokens=preg_split('/(<[^<>]*>)/u',$source,-1,PREG_SPLIT_DELIM_CAPTURE);
        $stack=[];$plain='';$html='';$styled=false;
        foreach ($tokens as $token) {
            if ($token==='') continue;
            if (isset(self::TAGS[$token])) {
                $stack[]=self::TAGS[$token];
                if(count($stack)>16) throw new \DomainException('Formattazione troppo annidata.');
                $html.=$token;$styled=true;
            } elseif ($token==='<br>' || $token==='<br/>') {
                $plain.="\n";$html.='<br>';$styled=true;
            } elseif (preg_match('/^<\/(em|strong|u|span|sub|sup)>$/D',$token,$m)) {
                if(array_pop($stack)!==$m[1]) throw new \DomainException('Tag tipografici non bilanciati.');
                $html.=$token;
            } else {
                if(str_contains($token,'<') || str_contains($token,'>')) throw new \DomainException('Tag non consentito. Usa &lt; e &gt; per i simboli letterali.');
                $text=html_entity_decode($token, ENT_QUOTES | ENT_HTML5, 'UTF-8');
                if(preg_match('/[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]/',$text)) throw new \DomainException('Carattere di controllo non valido.');
                $plain.=$text;$html.=self::escape($text);
            }
        }
        if($stack!==[]) throw new \DomainException('Tag tipografici non chiusi.');
        return ['plain'=>trim($plain),'html'=>$styled?$html:null];
    }
    /** Import accepts only a fragment whose visible text matches the authoritative plain text. */
    public static function verified(string $plain, ?string $markup): ?string
    {
        if($markup===null) return null;
        $parsed=self::parse($markup);
        if(self::normal($plain)!==self::normal($parsed['plain'])) throw new \DomainException('Il testo e la formattazione non coincidono.');
        return $parsed['html'];
    }
    /** Fail closed on damaged or externally inserted markup, including at the render boundary. */
    public static function render(string $plain, ?string $markup): string
    {
        try {return self::verified($plain,$markup) ?? self::escape($plain);}
        catch(\DomainException) {return self::escape($plain);}
    }
}
