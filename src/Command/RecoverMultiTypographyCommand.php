<?php
declare(strict_types=1);
namespace App\Command;
use App\Content\MultiTypographyRecovery;
use Symfony\Component\Console\Attribute\AsCommand;
use Symfony\Component\Console\Command\Command;
use Symfony\Component\Console\Input\{InputArgument,InputInterface,InputOption};
use Symfony\Component\Console\Output\OutputInterface;
#[AsCommand(name:'app:catalog:recover-multi-typography',description:'Preview, stage or explicitly approve text-only typography candidates from a trusted local inventory')]
final class RecoverMultiTypographyCommand extends Command
{
    public function __construct(private MultiTypographyRecovery $recovery){parent::__construct();}
    protected function configure():void{$this->addArgument('file',InputArgument::REQUIRED,'Trusted local F2 candidates.json')->addOption('apply',null,InputOption::VALUE_REQUIRED,'Exact digest from preview')->addOption('publish',null,InputOption::VALUE_REQUIRED,'Exact publish_digest from preview (explicit approval)')->addOption('actor',null,InputOption::VALUE_REQUIRED,'Allowlisted editor user ID');}
    protected function execute(InputInterface $input,OutputInterface $output):int
    {
        $file=$input->getArgument('file');if(!is_file($file)||filesize($file)>20_000_000)throw new \RuntimeException('Invalid input file');
        $source=json_decode(file_get_contents($file),true,512,JSON_THROW_ON_ERROR);$stage=$input->getOption('apply');$publish=$input->getOption('publish');
        if($stage!==null&&$publish!==null)return Command::INVALID;
        $digest=$publish??$stage;
        if($digest===null)$result=$this->recovery->preview($source);
        else{$actor=filter_var($input->getOption('actor'),FILTER_VALIDATE_INT,['options'=>['min_range'=>1]]);if(!$actor||!preg_match('/^[a-f0-9]{64}$/D',$digest))return Command::INVALID;$result=$publish!==null?$this->recovery->publish($source,$actor,$digest):$this->recovery->stage($source,$actor,$digest);}
        $output->writeln(json_encode($result,JSON_PRETTY_PRINT|JSON_UNESCAPED_UNICODE|JSON_THROW_ON_ERROR),OutputInterface::OUTPUT_RAW);return Command::SUCCESS;
    }
}
