<?php
declare(strict_types=1);
namespace App\Command;
use App\Ranking\RankingEngine;
use Symfony\Component\Console\Attribute\AsCommand;
use Symfony\Component\Console\Command\Command;
use Symfony\Component\Console\Input\InputArgument;
use Symfony\Component\Console\Input\InputInterface;
use Symfony\Component\Console\Output\OutputInterface;
#[AsCommand(name:'app:ranking:rebuild',description:'Rebuild cold-start snapshots for one published book')]
final class RebuildRankingCommand extends Command
{
    public function __construct(private RankingEngine $engine) {parent::__construct();}
    protected function configure(): void {$this->addArgument('book',InputArgument::REQUIRED,'Book ID');}
    protected function execute(InputInterface $input, OutputInterface $output): int
    {
        $id=filter_var($input->getArgument('book'),FILTER_VALIDATE_INT,['options'=>['min_range'=>1]]);
        if ($id===false) return Command::INVALID;
        $output->writeln(sprintf('Rebuilt %d snapshots.',$this->engine->rebuild($id)));
        return Command::SUCCESS;
    }
}
