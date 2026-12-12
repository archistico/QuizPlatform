<?php
declare(strict_types=1);
namespace App\Command;
use App\Ranking\{RankingEngine,LocalRanking};
use Symfony\Component\Console\Attribute\AsCommand;
use Symfony\Component\Console\Command\Command;
use Symfony\Component\Console\Input\{InputArgument,InputInterface};
use Symfony\Component\Console\Output\OutputInterface;
#[AsCommand(name:'app:ranking:activate',description:'Rebuild all published books and atomically select a ranking policy')]
final class ActivateRankingCommand extends Command
{
    public function __construct(private RankingEngine $engine){parent::__construct();}
    protected function configure():void{$this->addArgument('version',InputArgument::REQUIRED,'local-cold-v1 or local-cold-v2');}
    protected function execute(InputInterface $input,OutputInterface $output):int
    {
        $code=$input->getArgument('version');
        if(!in_array($code,[LocalRanking::CODE,LocalRanking::ADAPTIVE_CODE],true))return Command::INVALID;
        $r=$this->engine->activate($code);
        $output->writeln(sprintf('%s -> %s; %d books, %d snapshots rebuilt.',$r['previous'],$r['active'],$r['books'],$r['snapshots']));
        return Command::SUCCESS;
    }
}
