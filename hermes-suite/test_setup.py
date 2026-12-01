"""Pass a checkout of the pinned public sources; no live profile used."""
import os, sys, subprocess, tempfile
from pathlib import Path

source = Path(sys.argv[1]).resolve()
setup = Path(__file__).with_name('setup.py')
with tempfile.TemporaryDirectory(prefix='Hermes test ') as tmp:
    home = Path(tmp) / 'profile'
    def run(action, ok=True):
        proc = subprocess.run([sys.executable, str(setup), action, '--source', str(source), '--hermes-home', str(home)], capture_output=True, text=True)
        assert (proc.returncode == 0) == ok, (action, proc.stderr)
    run('plan'); assert not home.exists()
    home.mkdir(); unrelated = home / 'keep'; unrelated.write_text('unchanged')
    run('install'); files = sorted(home.glob('desktop-plugins/*/plugin.js')); assert len(files) == 5
    for f in files: assert f.read_bytes() == (source/'plugins'/f.parent.name/'plugin.js').read_bytes()
    run('install', False); before = files[-1].read_bytes(); files[-1].write_text('edit')
    run('undo', False); assert all(f.exists() for f in files); files[-1].write_bytes(before)
    run('undo'); assert list(home.iterdir()) == [unrelated]; assert unrelated.read_text() == 'unchanged'
    collision = home/'desktop-plugins'/'audio-regler'; collision.mkdir(parents=True); run('install', False)
    assert list(collision.parent.iterdir()) == [collision] and not list(collision.iterdir())
    print('PASS: preview, five exact payloads, repeat/collision refusal, modified-file refusal, exact undo')
