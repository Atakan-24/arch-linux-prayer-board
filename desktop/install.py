#!/usr/bin/python3
"""Installs Desert Matrix for the current user. No root, nothing outside your home folder.

python3 install.py              install or update
python3 install.py --autostart  also start it from bspwmrc
python3 install.py --uninstall  remove it, settings stay

Files you changed inside ~/.local/share/desert-matrix are kept as *.mine on update.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOME = Path.home()
ROOT = HOME / ".local/share/desert-matrix"
BIN = HOME / ".local/bin"
APPS = HOME / ".local/share/applications"
FONTS = HOME / ".local/share/fonts/desert-matrix"
MANIFEST = ROOT / ".installed.json"
BSPWMRC = Path(os.environ.get("XDG_CONFIG_HOME", HOME / ".config")) / "bspwm/bspwmrc"
MARK = "# desert-matrix"
FOLDERS = ("deck", "dock", "scene", "azan", "quran", "prayer", "mcp", "boot")
PY = "/usr/bin/python3 -B"
STARTERS = {
    "desert-matrix-quran": ("Quran", "All 114 surahs with audio and memorizing mode", f"{PY} {ROOT}/quran/quran.py", f"{ROOT}/dock/quran.svg"),
    "desert-matrix-azan": ("Azan", "Prayer call and city", f"{PY} {ROOT}/azan/azan.py settings", "preferences-desktop-notification-bell"),
    "desert-matrix-settings": ("Desert Matrix", "Background, theme, transitions", f"{PY} {ROOT}/scene/scene.py settings", "preferences-desktop-wallpaper"),
    "desert-matrix-code": ("Code Wall", "Code everywhere, any key closes it", f"{PY} {ROOT}/scene/scene.py show code", "applications-development"),
    "desert-matrix-arch": ("Arch Terminal", "Animated Arch logo in a terminal", f"{BIN}/dm-fetch --live", "utilities-terminal"),
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_manifest():
    try:
        return json.loads(MANIFEST.read_text())
    except (OSError, ValueError):
        return {}


def packaged():
    """{target: source} for everything this package owns."""
    files = {}
    for folder in FOLDERS:
        for source in sorted((HERE / folder).rglob("*")):
            if source.is_file() and "__pycache__" not in source.parts:
                files[ROOT / folder / source.relative_to(HERE / folder)] = source
    for source in sorted((HERE / "fonts").glob("*")):
        files[FONTS / source.name] = source
    for name in ("desert-matrix", "dm-fetch"):
        files[BIN / name] = HERE / "bin" / name
    return files


def install(autostart):
    if os.geteuid() == 0:
        sys.exit("Run this as your normal user, not as root.")
    if ' ' in str(HOME):
        sys.exit("Home folders with spaces are not supported.")
    old, new, files = read_manifest(), {}, packaged()
    # Never overwrite files that belong to somebody else.
    foreign = [t for t in files if t.exists() and str(t) not in old and (BIN in t.parents or not old)]
    if foreign:
        sys.exit("These files exist and were not installed by Desert Matrix:\n  " + "\n  ".join(map(str, foreign[:10])))
    kept = []
    for target, source in files.items():
        fresh = digest(source)
        if target.exists() and digest(target) not in (old.get(str(target)), fresh):
            mine = target.with_name(target.name + ".mine")
            shutil.copy2(target, mine)
            kept.append(mine)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        new[str(target)] = fresh
    for name in old:
        path = Path(name)
        if name not in new and path.suffix != ".desktop" and path.exists() and digest(path) == old[name]:
            path.unlink()
    APPS.mkdir(parents=True, exist_ok=True)
    for name, (title, note, command, icon) in STARTERS.items():
        path = APPS / f"{name}.desktop"
        terminal = "true" if name.endswith("-arch") else "false"
        path.write_text(f"[Desktop Entry]\nType=Application\nName={title}\nComment={note}\nExec={command}\n"
                        f"Icon={icon}\nTerminal={terminal}\nCategories=Utility;\n")
        new[str(path)] = digest(path)
    for name in ("desert-matrix", "dm-fetch"):
        (BIN / name).chmod(0o755)
    MANIFEST.write_text(json.dumps(new, indent=1))
    if shutil.which("fc-cache"):
        subprocess.run(["fc-cache", "-f", str(FONTS)], stdout=subprocess.DEVNULL, check=False)
    if kept:
        print("Your edited files were saved:", *kept, sep="\n  ")
    if autostart:
        add_autostart()
    print(f"\nInstalled to {ROOT}\n")
    subprocess.run([str(BIN / "desert-matrix"), "doctor"], check=False)
    command = "desert-matrix" if str(BIN) in os.environ.get("PATH", "").split(":") else str(BIN / "desert-matrix")
    print(f"\nNext:\n  {command} city germany/berlin   (your city)\n  {command} start")


def add_autostart():
    line = f"{BIN}/desert-matrix start & {MARK}\n"
    if not BSPWMRC.exists():
        return print(f"No {BSPWMRC}. Start it yourself with: desert-matrix start")
    text = BSPWMRC.read_text()
    if MARK in text:
        return print("Autostart is already in bspwmrc.")
    saved = BSPWMRC.with_name(f"bspwmrc.before-desert-matrix-{time.strftime('%Y%m%d-%H%M%S')}")
    shutil.copy2(BSPWMRC, saved)
    BSPWMRC.write_text(text + ("" if text.endswith("\n") else "\n") + line)
    BSPWMRC.chmod(saved.stat().st_mode)
    print(f"Added to bspwmrc. The old file is {saved}")


def uninstall():
    manifest = read_manifest()
    if not manifest:
        sys.exit("Desert Matrix is not installed.")
    control = BIN / "desert-matrix"
    if control.exists():
        subprocess.run([str(control), "stop"], check=False)
    kept = []
    for name, known in manifest.items():
        path = Path(name)
        if path.exists():
            if digest(path) == known:
                path.unlink()
            else:
                kept.append(path)
    MANIFEST.unlink(missing_ok=True)
    if BSPWMRC.exists() and MARK in (text := BSPWMRC.read_text()):
        BSPWMRC.write_text("".join(row for row in text.splitlines(keepends=True) if MARK not in row))
    for cache in ROOT.rglob("__pycache__"):
        shutil.rmtree(cache, ignore_errors=True)
    for base in (ROOT, FONTS):
        for folder in sorted((p for p in base.rglob("*") if p.is_dir()), reverse=True) + [base]:
            if folder.is_dir() and not any(folder.iterdir()):
                folder.rmdir()
    if shutil.which("bspc"):
        for side in ("top_padding", "bottom_padding"):
            subprocess.run(["bspc", "config", side, "0"], check=False, stderr=subprocess.DEVNULL)
            for monitor in subprocess.run(["bspc", "query", "-M"], capture_output=True, text=True).stdout.split():
                subprocess.run(["bspc", "config", "-m", monitor, side, "0"], check=False)
    print("Removed. Settings are still in ~/.config/desert-matrix.")
    if ROOT.exists():
        print(f"Downloads and your own files are still in {ROOT}.")
    if kept:
        print("Files you changed were kept:", *kept, sep="\n  ")


if __name__ == "__main__":
    options = set(sys.argv[1:])
    if options - {"--autostart", "--uninstall"}:
        sys.exit(__doc__)
    uninstall() if "--uninstall" in options else install("--autostart" in options)
