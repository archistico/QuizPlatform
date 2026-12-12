<?php
declare(strict_types=1);
namespace App\Identity;
final class OidcChecks {
 public static function random(): string { return bin2hex(random_bytes(32)); }
 public static function challenge(string $v): string { return rtrim(strtr(base64_encode(hash('sha256',$v,true)),'+/','-_'),'='); }
 public static function state(array $flow, string $state, int $now): void {
  if (!is_string($flow['state']??null) || $flow['state']==='' || !is_int($flow['time']??null) || !is_string($flow['nonce']??null) || $flow['nonce']==='' || !is_string($flow['verifier']??null) || $flow['verifier']===''  || $now-$flow['time']>600 || $now<$flow['time'] || !hash_equals($flow['state'],$state)) throw new \DomainException('Invalid authorization state');
 }
 public static function subject(array $c,string $client,string $nonce,int $now): string {
  if (!in_array($c['iss']??null,['https://accounts.google.com','accounts.google.com'],true))
   throw new IdentityVerificationException('Emittente del token inatteso (iss).');
  if (($c['aud']??null)!==$client || (isset($c['azp']) && $c['azp']!==$client))
   throw new IdentityVerificationException('Il token indica un client Google diverso (aud/azp).');
  if (!is_int($c['exp']??null) || $c['exp']<=$now || !is_int($c['iat']??null) || $c['iat']>$now+60 || $c['exp']<=$c['iat'])
   throw new IdentityVerificationException('Intervallo di validità del token errato (iat/exp).');
  if (!is_string($c['nonce']??null) || !hash_equals($nonce,$c['nonce']))
   throw new IdentityVerificationException('Il token non corrisponde alla richiesta di accesso (nonce).');
  if (!is_string($c['sub']??null) || !preg_match('/\A[\x21-\x7e]{1,255}\z/D',$c['sub']))
   throw new IdentityVerificationException('Identificativo Google non valido (sub).');
  return $c['sub'];
 }
 public static function nickname(string $name): string {
  if (!preg_match('/\A[A-Za-z0-9][A-Za-z0-9_-]{2,23}\z/D',$name)) throw new \DomainException('Usa 3–24 caratteri: lettere, numeri, trattino o underscore.');
  $key=strtolower($name);
  if (in_array($key,['admin','administrator','moderator','support','parole','system'],true)) throw new \DomainException('Nickname riservato.');
  return $key;
 }
}
