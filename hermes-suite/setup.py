"""Optional Hermes Desktop integration. Default: print a plan without fetching or writing."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
from contextlib import ExitStack

REV = '2c498d9eb09aab40615ad040027cce5ca452ce26'
DIGESTS = {'abo-leiste': '4077093ec8555628b7b0f0631ffac6d823cc7fa5929798f883544e72b44a7193',
           'audio-regler': 'a0052eb92777d2706a58f3299fdd50f2c405e0666b9a25648edf86c17be33793',
           'denk-skala': 'cf6052493953b27cb3b8b54090f239adf78580d57766b11854327cf486b29182',
           'desert-matrix': 'ab1fe1d37b271ea891100ce06e352da8f704cd6574fbe9f929d6e81bf474ab3c',
           'kontext-anzeige': 'e8c81cd3e2073c37360d457226e494cdb4d3a15cb0b84ad257e0230e0538925b'}


def check(data, name):
    if hashlib.sha256(data).hexdigest() != DIGESTS[name]:
        raise ValueError(f'{name}: bytes differ from the pinned public release')
    return data


def payload(source, name):
    path = f'plugins/{name}/plugin.js'
    if source:
        data = (source / path).read_bytes()
    else:
        url = f'https://raw.githubusercontent.com/Atakan-24/hermes-ricing/{REV}/{path}'
        data = subprocess.check_output(['curl', '-q', '--proto', '=https', '--fail', '--silent', '--show-error', '--max-time', '45', url])
    return check(data, name)


def run(args):
    home = args.hermes_home.expanduser().absolute()
    root = home / 'desktop-plugins'
    receipt = home / '.desert-matrix-hermes-suite.json'
    dirs = [root / n for n in DIGESTS]
    paths = [d / 'plugin.js' for d in dirs]
    for p in [home, root, receipt, *dirs, *paths]:
        if p.is_symlink():
            raise ValueError(f'Refusing symbolic link: {p}')
    if args.action == 'plan':
        print('No changes. Install would add:', *paths, receipt, sep='\n'); return
    if args.action == 'undo':
        record = json.loads(receipt.read_text())
        if not isinstance(record, dict) or record.get('revision') != REV or any(type(record.get(k)) != bool for k in ('made_home','made_root')):
            raise ValueError('Unrecognized installation receipt')
        for p in paths:
            if not p.is_file(): raise ValueError(f'Missing: {p}')
            check(p.read_bytes(), p.parent.name)
        for p in paths:
            p.unlink()
            if not any(p.parent.iterdir()): p.parent.rmdir()
        receipt.unlink()
        for folder, made in [(root, record['made_root']), (home, record['made_home'])]:
            if made and not any(folder.iterdir()): folder.rmdir()
        print('Removed the five managed entries.'); return
    for path in [receipt, *dirs]:
        if path.exists(): raise ValueError(f'Already present; nothing overwritten: {path}')
    blobs = {n: payload(args.source, n) for n in DIGESTS}
    record = {'revision': REV, 'made_home': not home.exists(), 'made_root': not root.exists()}
    with ExitStack() as rollback:
        for folder in [home, root, *dirs]:
            if folder in dirs or not folder.exists():
                folder.mkdir(mode=0o700); rollback.callback(folder.rmdir)
        for path in [*paths, receipt]:
            data = (json.dumps(record)+'\n').encode() if path == receipt else blobs[path.parent.name]
            with path.open('xb') as f:
                rollback.callback(path.unlink); f.write(data)
        rollback.pop_all()
    print('Installed five verified Hermes Desktop plugin entries.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', nargs='?', choices=['plan','install','undo'], default='plan')
    parser.add_argument('--source', type=Path, help='local checkout for offline installation')
    parser.add_argument('--hermes-home', type=Path, default=Path(os.getenv('HERMES_HOME', Path.home()/'.hermes')))
    try: run(parser.parse_args())
    except (OSError, ValueError, subprocess.SubprocessError) as err: parser.exit(1, f'{err}\n')
