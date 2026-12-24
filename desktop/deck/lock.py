"""Locks the session with i3lock. Usage: lock.py [--for-switch]"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
# Integers only: in locales with a decimal comma i3lock rejects "0.5" and quits.
LOOK = ["--force-clock", "--indicator", "--time-str=%H:%M", "--date-str=%d.%m.%Y", "--time-font=JetBrains Mono",
        "--date-font=JetBrains Mono", "--verif-font=JetBrains Mono", "--wrong-font=JetBrains Mono",
        "--time-size=150", "--date-size=26", "--time-pos=x+w*500/1000:y+h*475/1000", "--date-pos=x+w*500/1000:y+h*535/1000",
        "--time-color=fff2d6ff", "--date-color=f1cf98ff", "--ind-pos=x+w*602/1000:y+h*669/1000", "--radius=18",
        "--ring-width=4", "--inside-color=0e0a06ff", "--ring-color=6d5434ff", "--line-uses-inside",
        "--keyhl-color=fff2d6ff", "--bshl-color=ff5c4dff", "--separator-color=00000000",
        "--insidever-color=0e0a06ff", "--ringver-color=f1cf98ff", "--insidewrong-color=0e0a06ff",
        "--ringwrong-color=ff5c4dff", "--verif-text=", "--wrong-text=", "--noinput-text=", "--lock-text=",
        "--lockfailed-text="]


def main():
    wait = [] if "--for-switch" in sys.argv else ["-n"]
    plain = ["i3lock", *wait, "-c", "18130f"]
    with tempfile.TemporaryDirectory(dir=os.environ.get("XDG_RUNTIME_DIR")) as folder:
        picture = Path(folder) / "sperre.png"
        try:
            size = subprocess.run(["xdotool", "getdisplaygeometry"], capture_output=True, text=True,
                                  timeout=2).stdout.split()
            subprocess.run([sys.executable, "-B", str(HERE / "lock_image.py"), str(picture), "x".join(size)],
                           timeout=5, check=True, stderr=subprocess.DEVNULL)
            done = subprocess.run([*plain, "-i", str(picture), *LOOK], stderr=subprocess.PIPE, text=True)
            if done.returncode == 0:
                return 0
            print("Styled lock failed, falling back:", done.stderr.strip(), file=sys.stderr)
            # Plain i3lock has no clock but can show the picture.
            if subprocess.run([*plain, "-i", str(picture)], stderr=subprocess.DEVNULL).returncode == 0:
                return 0
        except (OSError, subprocess.SubprocessError):
            pass
        try:
            return subprocess.run(plain).returncode
        except FileNotFoundError:
            subprocess.run(["notify-send", "-u", "critical", "Desert Matrix", "i3lock is not installed, the screen is NOT locked."])
            return 1


if __name__ == "__main__":
    sys.exit(main())
