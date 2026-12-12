<?php
declare(strict_types=1);
namespace App\Content;
/** Only trusted, offline source images. Metadata validation is not full image decoding. */
final class RasterMedia
{
    public static function inspect(string $bytes): array
    {
        if ($bytes==='' || strlen($bytes)>5242880) throw new \DomainException('Dimensione immagine non valida.');
        $info=@getimagesizefromstring($bytes);
        $mime=match($info[2]??null){IMAGETYPE_PNG=>'image/png',IMAGETYPE_JPEG=>'image/jpeg',default=>null};
        if (!$mime || ($info['mime']??null)!==$mime || $info[0]<1 || $info[1]<1 || $info[0]>4096 || $info[1]>4096 || $info[0]*$info[1]>12000000) throw new \DomainException('Formato o dimensioni immagine non consentiti.');
        // Reject obvious trailing payloads and incomplete files. Full raster decoding/re-encoding is a separate import gate.
        if ($mime==='image/png' && (!str_starts_with($bytes,"\x89PNG\r\n\x1a\n") || !str_ends_with($bytes,"\x00\x00\x00\x00IEND\xae\x42\x60\x82"))) throw new \DomainException('PNG incompleto.');
        if ($mime==='image/jpeg' && (!str_starts_with($bytes,"\xff\xd8") || !str_ends_with($bytes,"\xff\xd9"))) throw new \DomainException('JPEG incompleto.');
        return ['mime'=>$mime,'width'=>$info[0],'height'=>$info[1],'sha256'=>hash('sha256',$bytes)];
    }
}
