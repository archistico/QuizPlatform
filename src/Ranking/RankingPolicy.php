<?php
declare(strict_types=1);
namespace App\Ranking;
use Doctrine\DBAL\Connection;
/** The selected policy is committed together with the rebuilt snapshots. */
final class RankingPolicy
{
    public static function active(Connection $db): string
    {
        $code=$db->fetchOne('SELECT code FROM ranking_policy WHERE id=1');
        if(!is_string($code)) throw new \LogicException('Ranking policy not initialized; run migrations');
        LocalRanking::parameters($code);
        return $code;
    }
    public static function bindings(string $code): array
    {
        return ['version'=>$code,'parameters'=>json_encode(LocalRanking::parameters($code),JSON_THROW_ON_ERROR)];
    }
}
