"""Fresh runtime copy for local QA. Never copy credentials, DB, or Symfony caches."""
from pathlib import Path
import shutil


def copy_runtime(source: Path, dest: Path, *, include_tools=False):
    dest.mkdir()
    folders = ('src','templates','public','config','database','migrations','bin','vendor')
    if include_tools:
        folders += ('tools',)
    for folder in folders:
        shutil.copytree(source/folder, dest/folder, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    for name in ('composer.json','composer.lock'):
        shutil.copy2(source/name, dest/name)
    (dest/'.env').write_text('APP_ENV=test\n', encoding='utf-8')
    (dest/'var').mkdir()
