"""Build 0.5.1 from a reviewed public allowlist. Usage: python3 tools/build_release.py OUTDIR"""
import gzip
import hashlib
import io
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = 'arch-prayer-board-0.5.1'
FILES = '''README.md README.de.md install.sh install-ricing.sh arch-prayer-board
app/board_appearance.py app/board_controls.py app/board_readout.py app/board_platform.py app/city-list.json app/city-picker.py app/data.py app/prayer_bar.py app/ui_language.py app/view.py
docs/GALLERY.md docs/GUIDE.md docs/GUIDE.de.md docs/PLATFORMS.md
images/board.png images/location.png images/gallery/closed-cards.png images/gallery/dense-rain-wave.png images/gallery/desktop-two-apps.png images/gallery/editor.png
tests/smoke_bar.py tests/smoke_wall.py tests/test_appearance.py tests/test_power.py tests/test_bar.py tests/test_board_controls.py tests/test_readout.py tests/test_ui_language.py tests/test_ui_language_gtk.py tools/build_release.py'''.split()


def checksum(data):
    return hashlib.sha256(data).hexdigest()


def build(out):
    files = {name: (ROOT / name).read_bytes() for name in sorted(FILES)}
    manifest = ''.join(f'{checksum(data)}  {name}\n' for name, data in files.items()).encode()
    if manifest != (ROOT / 'MANIFEST.sha256').read_bytes():
        raise SystemExit('Stale MANIFEST.sha256: review inputs and regenerate it before building.')
    files['MANIFEST.sha256'] = manifest
    out.mkdir(parents=True, exist_ok=True)
    archive = out / (NAME + '.tar.gz')
    with archive.open('wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0, compresslevel=9) as gz:
        with tarfile.open(fileobj=gz, mode='w|', format=tarfile.USTAR_FORMAT) as tar:
            for name, data in sorted(files.items()):
                member = tarfile.TarInfo(f'{NAME}/{name}')
                member.size = len(data)
                member.mode = 0o755 if name in ('arch-prayer-board', 'install.sh', 'install-ricing.sh') else 0o644
                tar.addfile(member, io.BytesIO(data))
    (out / 'SHA256SUMS').write_text(f'{checksum(archive.read_bytes())}  {archive.name}\n')


if __name__ == '__main__':
    build(Path(sys.argv[1]))
