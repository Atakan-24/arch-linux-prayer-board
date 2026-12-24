"""Volume, brightness and terminal. Uses whatever is installed."""
import importlib.util
import os
import re
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).parent
ALSA = [HERE / "alsa.py"]


def output(*args):
    try:
        done = subprocess.run(args, capture_output=True, text=True, timeout=3, env={**os.environ, "LC_ALL": "C"})
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout if done.returncode == 0 else None


def call(*args):
    try:
        subprocess.Popen([str(a) for a in args], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        pass


def volume():
    """(percent, setter) or None. PipeWire, PulseAudio or plain ALSA."""
    found = re.search(r"Volume: ([\d.]+)", output("wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@") or "")
    if found:
        return round(100 * float(found[1])), lambda v: call("wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{v:.0f}%")
    found = re.search(r"(\d+)%", output("pactl", "get-sink-volume", "@DEFAULT_SINK@") or "")
    if found:
        return int(found[1]), lambda v: call("pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{v:.0f}%")
    path = next((p for p in ALSA if p.exists()), None)
    if not path:
        return None
    try:
        spec = importlib.util.spec_from_file_location("alsa_mixer", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        for name, side, element, low, high, value in module.controls():
            if name == "Master" and side == "playback":
                put = module.bind("selem_set_playback_volume_all", module.I, module.P, module.L)
                return (round(100 * (value - low) / (high - low)),
                        lambda v: put(element, round(low + (high - low) * v / 100)))
    except OSError:
        pass
    return None


def brightness():
    """(percent, setter) through brightnessctl, or None."""
    if not shutil.which("brightnessctl"):
        return None
    found = re.search(r",(\d+)%,", output("brightnessctl", "-m", "-c", "backlight") or "")
    if not found:
        return None
    return int(found[1]), lambda v: call("brightnessctl", "-c", "backlight", "set", f"{max(5, v):.0f}%")


def terminal(title, *command):
    """Run a command in whichever terminal is installed."""
    wanted = os.environ.get("TERMINAL", "")
    for name in (wanted, "alacritty", "kitty", "wezterm", "foot", "st", "urxvt", "xterm"):
        if name and shutil.which(name):
            flag = {"kitty": "--title", "foot": "--title"}.get(Path(name).name, "-T")
            if Path(name).name == "wezterm":
                return call(name, "start", "--", *command)
            return call(name, flag, title, "-e", *command)
    return None
