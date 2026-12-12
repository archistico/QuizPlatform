<?php
declare(strict_types=1);
namespace App\Infrastructure;

final class ProductionPolicy
{
    public static function configured(string $origin,string $secret,string $callback,bool $debug): bool
    {
        // Canonical HTTPS origin, root deployment, ASCII DNS name (including punycode).
        if ($debug || strlen($secret)<32 || trim($secret)!==$secret || count(array_unique(str_split($secret)))<8) return false;
        if (!preg_match('~\Ahttps://[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+\z~D',$origin)) return false;
        return $callback===$origin.'/auth/google/callback';
    }
    public static function accepts(string $origin,bool $secure,string $requestOrigin): bool
    {
        return $secure && $requestOrigin===$origin;
    }
}
