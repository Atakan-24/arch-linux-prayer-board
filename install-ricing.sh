#!/bin/sh
# Combined source-development preview. Preserve the standalone install.sh.
set -eu
[ "$(uname -s)" = Linux ] || { echo 'Linux required' >&2; exit 1; }
[ "$(id -u)" != 0 ] || { echo 'Run as your desktop user, not root.' >&2; exit 1; }
cd "$(dirname "$0")"
mode=both
case "${1-}" in
  --both) shift ;;
  --prayer-only) mode=prayer; shift ;;
  --hermes-only) mode=hermes; shift ;;
  --help|-h) printf '%s\n' 'Usage: sh install-ricing.sh [--both|--prayer-only|--hermes-only] [path-to-hermes-ricing]' 'Default: both code packages. Hermes Desktop and Quran data are separate prerequisites.'; exit 0 ;;
esac
[ "$#" -le 1 ] || { echo 'Too many arguments; use --help' >&2; exit 2; }
hermes_src=${1:-../hermes-ricing}
hermes_home=${HERMES_HOME:-"$HOME/.hermes"}
if [ "$mode" != prayer ]; then
  [ -f "$hermes_src/install.py" ] && [ -d "$hermes_src/plugins" ] || { echo 'Download/clone Hermes Ricing beside this checkout, or pass its local path.' >&2; exit 1; }
  command -v python3 >/dev/null
fi
if [ "$mode" != hermes ]; then
  sha256sum -c MANIFEST.sha256
  /usr/bin/python3 -c 'import gi,cairo;gi.require_version("Gtk","3.0");from gi.repository import Gtk,PangoCairo;from zoneinfo import ZoneInfo;ZoneInfo("Africa/Cairo")'
  for dep in curl node; do test -x "/usr/bin/$dep" || { echo "Missing: $dep" >&2; exit 1; }; done
  for item in "$HOME/.local/share/arch-prayer-board" "$HOME/.local/bin/arch-prayer-board" "$HOME/.local/share/applications/arch-prayer-board.desktop"; do
    if [ -e "$item" ] || [ -L "$item" ]; then echo "Already exists: $item (nothing replaced). Use --hermes-only if the board is already installed." >&2; exit 1; fi
  done
fi
if [ "$mode" = prayer ]; then
  exec sh install.sh
fi
if [ "$mode" = hermes ]; then
  exec python3 "$hermes_src/install.py" install --hermes-home "$hermes_home"
fi
# A fresh combined install can safely roll back its newly managed Hermes component if board installation fails.
[ ! -e "$hermes_home/hermes-ricing-installed.json" ] || { echo 'Hermes Ricing already installed. Run --prayer-only to add the board.' >&2; exit 1; }
python3 "$hermes_src/install.py" install --hermes-home "$hermes_home"
if ! sh install.sh; then
  python3 "$hermes_src/install.py" uninstall --hermes-home "$hermes_home" || echo 'Hermes rollback needs manual inspection; existing user data was not removed.' >&2
  exit 1
fi
printf '%s\n' 'Both code packages installed. Open the prayer board and Hermes Desktop. Quran recordings / text data must be provisioned separately from sources you are authorized to use.'
