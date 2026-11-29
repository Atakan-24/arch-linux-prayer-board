#!/bin/sh
set -eu
[ "$(uname -s)" = Linux ] || { echo 'Linux required' >&2; exit 1; }
[ "$(id -u)" != 0 ] || { echo 'Run as your desktop user, not root.' >&2; exit 1; }
cd "$(dirname "$0")"
sha256sum -c MANIFEST.sha256
/usr/bin/python3 -c 'import gi,cairo;gi.require_version("Gtk","3.0");from gi.repository import Gtk,PangoCairo;from zoneinfo import ZoneInfo;ZoneInfo("Africa/Cairo")'
for dep in curl node; do test -x "/usr/bin/$dep" || { echo "Missing: $dep"; exit 1; }; done
dest="$HOME/.local/share/arch-prayer-board"; bin="$HOME/.local/bin/arch-prayer-board"; entry="$HOME/.local/share/applications/arch-prayer-board.desktop"
for item in "$dest" "$bin" "$entry"; do if [ -e "$item" ] || [ -L "$item" ]; then echo "Already exists: $item (nothing replaced)"; exit 1; fi; done
mkdir -p "$HOME/.local/bin" "$HOME/.local/share/applications"; mkdir "$dest"; cp app/view.py app/data.py app/city-picker.py app/ui_language.py app/board_platform.py app/prayer_bar.py app/board_appearance.py app/board_controls.py app/board_readout.py app/city-list.json "$dest/"; cp arch-prayer-board "$bin"; chmod 755 "$bin"
/usr/bin/python3 - "$bin" "$entry" <<'PY'
import sys,pathlib
path=sys.argv[1].replace('\\','\\\\').replace('"','\\"').replace('$','\\$').replace('`','\\`').replace('%','%%')
pathlib.Path(sys.argv[2]).write_text('[Desktop Entry]\nType=Application\nName=Arch Prayer Board\nExec="'+path+'"\nTerminal=false\nCategories=Utility;\n')
PY
printf '%s\n' 'Installed. Open Arch Prayer Board from the application menu.'
