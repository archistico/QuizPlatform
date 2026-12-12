<?php
declare(strict_types=1);
namespace App\Identity;
use Symfony\Contracts\HttpClient\HttpClientInterface;
use Firebase\JWT\JWT;
use Firebase\JWT\JWK;
final class GoogleOidc {
 public function __construct(private HttpClientInterface $http,private string $clientId,private string $clientSecret,private string $redirectUri) {}
 public function enabled(): bool { return $this->clientId!=='' && $this->clientSecret!=='' && $this->redirectUri!==''; }
 public function begin(array $f): string {
  if (!$this->enabled()) throw new \LogicException('Google non configurato');
  return 'https://accounts.google.com/o/oauth2/v2/auth?'.http_build_query(['client_id'=>$this->clientId,'redirect_uri'=>$this->redirectUri,'response_type'=>'code','scope'=>'openid','state'=>$f['state'],'nonce'=>$f['nonce'],'code_challenge'=>OidcChecks::challenge($f['verifier']),'code_challenge_method'=>'S256'], '', '&', PHP_QUERY_RFC3986);
 }
 public function exchange(string $code,array $f): string {
  if (!$this->enabled() || $code==='' || strlen($code)>4096) throw new IdentityVerificationException('Codice di autorizzazione assente o client non configurato.');
  $opts=['timeout'=>10,'max_duration'=>15,'max_redirects'=>0];
  $token=$this->http->request('POST','https://oauth2.googleapis.com/token',$opts+['body'=>['code'=>$code,'client_id'=>$this->clientId,'client_secret'=>$this->clientSecret,'redirect_uri'=>$this->redirectUri,'grant_type'=>'authorization_code','code_verifier'=>$f['verifier']]])->toArray();
  if (!is_string($token['id_token']??null) || $token['id_token']==='' || strlen($token['id_token'])>16384)
   throw new IdentityVerificationException('Google non ha restituito il token di identità (id_token).');
  $keys=$this->http->request('GET','https://www.googleapis.com/oauth2/v3/certs',$opts)->toArray();
  if (!is_array($keys['keys']??null)) throw new IdentityVerificationException('Chiavi pubbliche di Google illeggibili (JWKS).');
  $keys['keys']=array_values(array_filter($keys['keys'],static fn($k)=>is_array($k) && ($k['kty']??null)==='RSA' && ($k['alg']??'RS256')==='RS256' && ($k['use']??'sig')==='sig'));
  try {
   $publicKeys=JWK::parseKeySet($keys,'RS256');
  } catch (\Exception) {
   throw new IdentityVerificationException('Chiavi pubbliche di Google illeggibili (JWKS).');
  }
  $previousLeeway=JWT::$leeway;
  try {
   JWT::$leeway=60;
   $claims=(array)JWT::decode($token['id_token'],$publicKeys);
  } catch (\Firebase\JWT\BeforeValidException) {
   throw new IdentityVerificationException('Token non ancora valido. Controlla data e ora del server.');
  } catch (\Firebase\JWT\ExpiredException) {
   throw new IdentityVerificationException('Token Google scaduto.');
  } catch (\Firebase\JWT\SignatureInvalidException) {
   throw new IdentityVerificationException('Firma del token Google non valida.');
  } catch (\Exception) {
   throw new IdentityVerificationException('Token Google illeggibile o chiave di firma incompatibile (JWT).');
  } finally {
   JWT::$leeway=$previousLeeway;
  }
  return OidcChecks::subject($claims,$this->clientId,$f['nonce'],time());
 }
}
