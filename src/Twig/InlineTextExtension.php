<?php
declare(strict_types=1);
namespace App\Twig;
use App\Content\InlineText;
use Twig\Extension\AbstractExtension;
use Twig\TwigFunction;
final class InlineTextExtension extends AbstractExtension
{
    public function getFunctions(): array
    {
        // Only this rendering boundary may mark the revalidated fragment as safe HTML.
        return [new TwigFunction('inline_text', [InlineText::class,'render'], ['is_safe'=>['html']]),
                new TwigFunction('inline_source', [InlineText::class,'render'])];
    }
}
