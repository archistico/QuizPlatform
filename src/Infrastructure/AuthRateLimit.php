<?php
declare(strict_types=1);
namespace App\Infrastructure;

/** Single-host, fixed-window authentication throttle. No account IDs or raw IPs stored. */
final class AuthRateLimit
{
    public const WINDOW = 600;
    private const LIMITS = ['google_start'=>10,'google_callback'=>20,'nickname'=>20,'account_settings'=>30,'account_delete'=>5];
    private const MAX_KEYS = 10000;
    private const MAX_BYTES = 1000000;

    public function __construct(private string $directory, private string $secret) {}

    public static function applies(string $route, string $method): bool
    {
        return isset(self::LIMITS[$route]) && ($route === 'google_callback' ? $method === 'GET' : $method === 'POST');
    }

    /** 0 = allowed, positive = Retry-After seconds. Storage failures throw. */
    public function consume(string $route, string $ip, int $now): int
    {
        $limit = self::LIMITS[$route] ?? throw new \InvalidArgumentException('Unknown rate limit scope');
        $packed = @inet_pton($ip);
        if ($packed === false || $this->secret === '' || $now < 0) throw new \RuntimeException('Rate limit unavailable');
        // Normalize IPv4-mapped IPv6 addresses. IPv6 uses the /64 prefix.
        if (strlen($packed) === 16 && substr($packed,0,12) === str_repeat("\0",10)."\xff\xff") $packed = substr($packed,12);
        if (strlen($packed) === 16) $packed = substr($packed,0,8);
        $window = intdiv($now,self::WINDOW);
        $retry = self::WINDOW - $now % self::WINDOW;
        $key = hash_hmac('sha256', "auth-limit-v1\0".$window."\0".$route."\0".$packed,$this->secret);
        if (!is_dir($this->directory) && !@mkdir($this->directory,0700,true) && !is_dir($this->directory)) throw new \RuntimeException('Rate limit unavailable');
        $lock = @fopen($this->directory.'/auth.lock','c+b');
        if ($lock === false) throw new \RuntimeException('Rate limit unavailable');
        $tmp = null;
        try {
            // Avoid an indefinite worker wait; no write on failure.
            $deadline = hrtime(true)+500000000;
            while (!flock($lock,LOCK_EX|LOCK_NB)) {
                if (hrtime(true)>=$deadline) throw new \RuntimeException('Rate limit unavailable');
                usleep(10000);
            }
            $path=$this->directory.'/auth.json';
            $state=['window'=>$window,'counts'=>[]];
            if (is_file($path)) {
                $raw=@file_get_contents($path,false,null,0,self::MAX_BYTES+1);
                if ($raw===false || strlen($raw)>self::MAX_BYTES) throw new \RuntimeException('Rate limit unavailable');
                $stored=json_decode($raw,true,32,JSON_THROW_ON_ERROR);
                if (!is_array($stored) || !is_int($stored['window']??null) || !is_array($stored['counts']??null) || $stored['window']>$window || count($stored['counts'])>self::MAX_KEYS) throw new \RuntimeException('Rate limit unavailable');
                if ($stored['window']===$window) $state=$stored;
            }
            $count=$state['counts'][$key]??0;
            if (!is_int($count) || $count<0) throw new \RuntimeException('Rate limit unavailable');
            if ($count >= $limit || ($count===0 && count($state['counts'])>=self::MAX_KEYS)) return $retry;
            $state['counts'][$key]=$count+1;
            $bytes=json_encode($state,JSON_THROW_ON_ERROR);
            $tmp=@tempnam($this->directory,'auth-');
            if ($tmp===false) { $tmp=null; throw new \RuntimeException('Rate limit unavailable'); }
            @chmod($tmp,0600);
            if (@file_put_contents($tmp,$bytes)!==strlen($bytes) || !@rename($tmp,$path)) throw new \RuntimeException('Rate limit unavailable');
            $tmp=null;
            return 0;
        } finally {
            if ($tmp!==null) @unlink($tmp);
            flock($lock,LOCK_UN);
            fclose($lock);
        }
    }
}
