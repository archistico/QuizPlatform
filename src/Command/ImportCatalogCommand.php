<?php
declare(strict_types=1);
namespace App\Command;
use App\Import\DraftCatalogImporter;
use Symfony\Component\Console\Attribute\AsCommand;
use Symfony\Component\Console\Command\Command;
use Symfony\Component\Console\Input\InputArgument;
use Symfony\Component\Console\Input\InputInterface;
use Symfony\Component\Console\Output\OutputInterface;
#[AsCommand(name:'app:catalog:import-draft', description:'Import normalized local catalog as draft only')]
final class ImportCatalogCommand extends Command
{
    public function __construct(private DraftCatalogImporter $importer) {parent::__construct();}
    protected function configure(): void {$this->addArgument('file',InputArgument::REQUIRED,'Trusted local normalized catalog JSON');}
    protected function execute(InputInterface $input, OutputInterface $output): int
    {
        $path=$input->getArgument('file');
        if (!is_file($path)||filesize($path)>20_000_000) throw new \RuntimeException('Invalid input file');
        $data=json_decode(file_get_contents($path),true,512,JSON_THROW_ON_ERROR);
        $count=$this->importer->import($data);$output->writeln(sprintf('Imported %d questions as drafts. No publication performed.',$count));return Command::SUCCESS;
    }
}
