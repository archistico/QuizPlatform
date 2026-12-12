"""Build a code-only, not deployable until configured and verified, production ZIP.
No database, secrets, staging, vendor, tests or cache are copied.
"""
import argparse
import hashlib
import pathlib
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
# Files required by the runtime, including the flag-only R05 register used by EditorialCatalog.
FILES = ('composer.json', 'composer.lock', 'bin/console', 'config/bundles.php',
         'config/routes.yaml', 'config/services.yaml', 'public/index.php',
         'public/assets/style.css', 'public/assets/editorial-options.js',
         'config/editorial-review-r05.json', 'docs/PRODUZIONE_R09C5C.md')
TREES = {'src': '.php', 'templates': '.twig', 'config/packages': '.yaml',
         'database': '.sql', 'migrations': '.php'}
PROD_ENV = b'''APP_ENV=prod
APP_DEBUG=0
APP_SECRET=
APP_PUBLIC_ORIGIN=
DATABASE_URL="sqlite:///%kernel.project_dir%/var/app.db"
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
GOOGLE_REDIRECT_URI=
EDITOR_GOOGLE_SUBJECTS=
'''


def selected(root):
    paths = set(FILES)
    for folder, suffix in TREES.items():
        for p in (root/folder).rglob('*'):
            if p.is_symlink():
                raise ValueError(f'Symlink not allowed: {p.relative_to(root)}')
            if p.is_file():
                rel = p.relative_to(root)
                if p.suffix != suffix or any(part.startswith('.') for part in rel.parts):
                    raise ValueError(f'Unexpected runtime file: {rel}')
                paths.add(rel.as_posix())
    # Never silently ignore a new static file in the exposed directory.
    exposed = {p.relative_to(root).as_posix() for p in (root/'public').rglob('*') if p.is_file() or p.is_symlink()}
    if exposed != {p for p in FILES if p.startswith('public/')}:
        raise ValueError('Public file set changed: review production allowlist')
    for name in sorted(paths):
        p = root/name
        if not p.is_file() or any(q.is_symlink() for q in (p, *p.parents) if q != root and root in q.parents):
            raise ValueError(f'Missing or linked runtime file: {name}')
        yield name, p.read_bytes()


def build(root, output):
    root = root.resolve()
    output = output.resolve()
    if root == output or root in output.parents:
        raise ValueError('Write production archive outside development project')
    files = dict(selected(root))
    files['.env'] = PROD_ENV
    files['SHA256SUMS'] = ''.join(f'{hashlib.sha256(data).hexdigest()}  ./{name}\n' for name,data in sorted(files.items())).encode()
    with zipfile.ZipFile(output,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,data in sorted(files.items()):
            info=zipfile.ZipInfo('QuizPlatform/'+name,date_time=(2026,12,12,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED
            info.external_attr=(0o100644 if name!='bin/console' else 0o100755)<<16
            z.writestr(info,data)
        directory=zipfile.ZipInfo('QuizPlatform/var/',date_time=(2026,12,12,0,0,0))
        directory.external_attr=(0o40700<<16)|0x10
        z.writestr(directory,b'')
    return len(files)-1


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=pathlib.Path)
    a=p.parse_args()
    print(f'Production source skeleton: {build(ROOT,a.output)} manifest entries; no DB/vendor/secrets. NOT a beta release.')
