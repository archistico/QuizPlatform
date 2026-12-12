"""Restore historical QA inputs only into a disposable project copy."""
import hashlib
from pathlib import Path, PurePosixPath
import re
import shutil
import zipfile


def restore_inputs(archive: Path, dest: Path):
    with zipfile.ZipFile(archive) as z:
        names=z.namelist()
        if len(names)!=len(set(names)) or 'SHA256SUMS' not in names:
            raise ValueError('Invalid historical archive entries')
        expected={}
        for line in z.read('SHA256SUMS').decode('utf-8').splitlines():
            digest,name=line.split('  ',1)
            p=PurePosixPath(name)
            if (not re.fullmatch(r'[0-9a-f]{64}',digest) or name in expected or
                len(p.parts)<2 or p.parts[0] not in ('data','evidence') or
                p.as_posix()!=name or any(x in ('.','..') for x in p.parts) or
                '\\' in name or ':' in name or '\x00' in name):
                raise ValueError('Invalid historical archive path or digest')
            expected[name]=digest
        if set(names)!=(set(expected)|{'SHA256SUMS'}) or not expected:
            raise ValueError('Historical archive manifest mismatch')
        if (dest/'data').exists() or (dest/'evidence').exists():
            raise ValueError('Historical inputs require a fresh destination')
        if len({x.casefold() for x in expected})!=len(expected):
            raise ValueError('Case-colliding historical archive paths')
        for name,digest in expected.items():
            contents=z.read(name)
            if hashlib.sha256(contents).hexdigest()!=digest:
                raise ValueError('Historical archive hash mismatch: '+name)
            target=dest.joinpath(*PurePosixPath(name).parts)
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(contents)
    return len(expected)


def copy_historical_workspace(source: Path, dest: Path, archive: Path):
    # No vendor, credentials, cache or logs. Historical tests use PHP CLI and SQLite Python.
    dest.mkdir()
    for folder in ('src','tools','database','config','templates','public','migrations','bin','docs'):
        shutil.copytree(source/folder,dest/folder,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    for name in ('composer.json','composer.lock'):
        shutil.copy2(source/name,dest/name)
    if any((source/'var'/name).exists() for name in ('app.db-wal','app.db-shm','app.db-journal')):
        raise ValueError('Stop server and close SQLite connections before historical QA')
    (dest/'var').mkdir()
    shutil.copy2(source/'var/app.db',dest/'var/app.db')
    return restore_inputs(archive,dest)
