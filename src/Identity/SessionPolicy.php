<?php
declare(strict_types=1);
namespace App\Identity;
final class SessionPolicy {
 public const IDLE=3600, ABSOLUTE=43200, RECENT=600;
 public static function valid(mixed $auth,mixed $last,int $now): bool {return is_int($auth)&&is_int($last)&&$auth<=$last&&$last<=$now&&$now-$last<self::IDLE&&$now-$auth<self::ABSOLUTE;}
 public static function recent(mixed $auth,int $now): bool {return is_int($auth)&&$auth<=$now&&$now-$auth<self::RECENT;}
}
