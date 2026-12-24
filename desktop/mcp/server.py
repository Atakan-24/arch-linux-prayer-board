#!/usr/bin/python3
"""Desert Matrix MCP server: lets a coding agent see, theme and extend this desktop.

Speaks the Model Context Protocol over stdio (newline-delimited JSON-RPC 2.0).
Needs only the Python standard library, plus `maim` or ImageMagick for screenshots.

Limits, on purpose:
  * File access is confined to the Desert Matrix program and config folders.
  * There is no shell tool.
  * Python files must compile before they are written, and the old version is kept.
Code written through this server does run on your desktop. Review it like any other patch.
"""
import base64
import difflib
import importlib.util
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

VERSION = "2.0.0"
PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")
HOME = Path.home()
SHARE = HOME / ".local/share"
CONFIG = HOME / ".config/desert-matrix"
RUNTIME = Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}"))
PARTS = ("deck", "dock", "scene", "azan", "quran")
PROGRAM = {part: SHARE / "desert-matrix" / part for part in PARTS}
SCENE = PROGRAM["scene"] / "scene.py"
AZAN = PROGRAM["azan"] / "azan.py"
BACKUPS = HOME / ".local/state/desert-matrix/mcp-backups"
SERVICES = {"deck": "bars and dock", "scene": "background, transitions, idle screen", "azan": "prayer call"}
TEXT = {".py", ".json", ".txt", ".md", ".svg", ".sh", ".css"}
TRANSITIONS = ("arch", "rain", "code", "gate", "tiles", "glitch", "shuffle")
# name: (type, lowest, highest) or a list of allowed values
SETTINGS = {"background": None, "idle_view": None, "color": None, "transition": TRANSITIONS,
            "idle_minutes": (int, 0, 240), "transitions": (bool, 0, 1), "speed": (int, 20, 300), "fps": (int, 8, 60),
            "transition_speed": (int, 40, 250)}
DEFAULTS = {"background": "matrix", "idle_minutes": 5, "transitions": True, "speed": 100, "fps": 24,
            "idle_view": "orbit", "color": "gold", "transition": "arch", "transition_speed": 100}
EXAMPLE = '''"""Starfield: a scene add-on for Desert Matrix."""
import random

from scenes import Scene

LABEL = "Starfield"


class SCENE(Scene):
    FPS = 24  # upper limit, the user can go lower

    def reset(self):
        super().reset()
        self.stars = [[random.random() * self.w, random.random() * self.h, random.uniform(.2, 1)] for _ in range(240)]

    def step(self, dt):
        self.t += dt
        for star in self.stars:
            star[0] = (star[0] - 60 * star[2] * dt) % self.w

    def draw(self, c):  # c is a cairo.Context, self.w x self.h pixels
        self.base(c)    # near-black in the theme colour
        for x, y, near in self.stars:
            c.set_source_rgba(*self.main, near)
            c.rectangle(x, y, 2 * near + 1, 2 * near + 1)
            c.fill()
        self.text(c, "HELLO", self.w / 2, self.h / 2, 60, self.pale, 1, .5)
'''


class ToolError(Exception):
    """Shown to the agent as a failed tool call."""


# ---------- files ----------
def read_json(path, default):
    try:
        value = json.loads(path.read_text())
        return value if isinstance(value, type(default)) else default
    except (OSError, ValueError):
        return default


def write_atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_bytes(data)
    if path.exists():
        shutil.copymode(path, tmp)
    os.replace(tmp, path)


def locate(name, must_exist=False):
    """'deck/deck.py' or 'config/scenes/stars.py' -> real path inside an allowed folder."""
    head, _, rest = str(name).partition("/")
    root = CONFIG if head == "config" else PROGRAM.get(head)
    if root is None or not rest:
        raise ToolError(f"Unknown path {name!r}. Start with one of: config, {', '.join(PROGRAM)}. See list_files.")
    base = root.resolve()
    path = (base / rest).resolve()
    if base not in path.parents:
        raise ToolError("That path leaves the Desert Matrix folders.")
    if path.suffix not in TEXT:
        raise ToolError(f"Only text files can be used here ({', '.join(sorted(TEXT))}).")
    if must_exist and not path.is_file():
        raise ToolError(f"No such file: {name}")
    return path


def check(path, text):
    if path.suffix == ".py":
        try:
            compile(text, path.name, "exec")
        except (SyntaxError, ValueError) as error:
            raise ToolError(f"Not written, this Python does not compile: {error}") from None
    elif path.suffix == ".json":
        try:
            json.loads(text)
        except ValueError as error:
            raise ToolError(f"Not written, invalid JSON: {error}") from None


def backup(name, path):
    if not path.exists():
        return None
    stamp = f"{time.strftime('%Y%m%d-%H%M%S')}-{time.time_ns() % 10 ** 6:06}"
    target = BACKUPS / stamp / name
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, target)
    return stamp


def store(name, text):
    path = locate(name)
    check(path, text)
    old = path.read_text() if path.exists() else ""
    if old == text:
        return "No change."
    stamp = backup(name, path)
    write_atomic(path, text.encode())
    diff = list(difflib.unified_diff(old.splitlines(), text.splitlines(), "before", "after", lineterm="", n=1))
    note = f"Wrote {name}." + (f" Backup id: {stamp}." if stamp else " New file.")
    return note + "\n" + "\n".join(diff[:80]) + ("\n... diff shortened" if len(diff) > 80 else "")


# ---------- desktop ----------
def run(*args, timeout=10):
    try:
        done = subprocess.run([str(a) for a in args], capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        raise ToolError(f"{args[0]} is not installed.") from None
    except subprocess.TimeoutExpired:
        raise ToolError(f"{args[0]} took too long.") from None
    return done.returncode, (done.stdout + done.stderr).strip()


def python(script, *args):
    code, text = run("/usr/bin/python3", "-B", script, *args)
    if code:
        raise ToolError(text[-600:] or f"{script.name} failed with code {code}.")
    return text


def themes():
    spec = importlib.util.spec_from_file_location("dm_themes", PROGRAM["deck"] / "themes.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.themes()


def scenes():
    names = ["matrix", "code", "salah", "orbit", *sorted(p.stem for p in (CONFIG / "scenes").glob("*.py"))]
    return names


def alive(service):
    """Every service holds a lock file with its process id."""
    try:
        pid = int((RUNTIME / f"desert-matrix-{service}.lock").read_text())
        line = Path(f"/proc/{pid}/cmdline").read_bytes()
        return pid if f"desert-matrix-{service}".encode() in line or f"{service}.py".encode() in line else None
    except (OSError, ValueError):
        return None


def unit(service):
    code, _ = run("systemctl", "--user", "cat", f"desert-matrix-{service}.service") if shutil.which("systemctl") else (1, "")
    return code == 0


# ---------- tools ----------
def get_status():
    settings = {**DEFAULTS, **{k: v for k, v in read_json(CONFIG / "scene.json", {}).items() if k in DEFAULTS}}
    state = {"version": VERSION, "settings": settings, "available": {
        "background": scenes(), "color": {n: label for n, (label, _) in themes().items()}, "transition": list(TRANSITIONS)},
        "services": {name: {"what": what, "running": bool(alive(name) or service_active(name))}
                     for name, what in SERVICES.items()},
        "dock": read_json(CONFIG / "dock.json", {}), "azan": read_json(CONFIG / "azan.json", {})}
    if shutil.which("bspc"):
        code, text = run("bspc", "query", "-D", "-d", "focused", "--names")
        state["workspace"] = text if code == 0 else None
    return json.dumps(state, indent=1, ensure_ascii=False)


def service_active(name):
    return bool(shutil.which("systemctl")) and run("systemctl", "--user", "is-active", f"desert-matrix-{name}")[1] == "active"


def set_options(**wanted):
    if not wanted:
        raise ToolError("Give at least one setting, for example background or color.")
    allowed = {"background": scenes(), "idle_view": scenes(), "color": list(themes())}
    for key, value in wanted.items():
        if key not in SETTINGS:
            raise ToolError(f"Unknown setting {key!r}. Known: {', '.join(SETTINGS)}.")
        rule = SETTINGS[key] or allowed[key]
        if isinstance(rule, tuple) and isinstance(rule[0], type):
            kind, low, high = rule
            if type(value) is not kind or not low <= value <= high:
                raise ToolError(f"{key} must be {kind.__name__}" + ("" if kind is bool else f" from {low} to {high}") + ".")
        elif value not in rule:
            raise ToolError(f"{key} must be one of: {', '.join(rule)}.")
    current = {**DEFAULTS, **read_json(CONFIG / "scene.json", {}), **wanted}
    write_atomic(CONFIG / "scene.json", json.dumps(current, indent=1).encode())
    return "Applied live: " + ", ".join(f"{k}={v}" for k, v in wanted.items())


def create_theme(name, main, bright, dim, label="", activate=True):
    if not re.fullmatch(r"[a-z][a-z0-9_-]{1,23}", name):
        raise ToolError("name: 2 to 24 characters, lowercase letters, digits, - or _.")
    for value in (main, bright, dim):
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            raise ToolError(f"{value!r} is not a #rrggbb colour.")
    path = CONFIG / "palettes.json"
    own = read_json(path, {})
    if name in themes() and name not in own:
        raise ToolError(f"{name} is a built-in theme. Pick another name.")
    own[name] = {"label": label or name.title(), "colors": [main, bright, dim]}
    backup("config/palettes.json", path)
    write_atomic(path, json.dumps(own, indent=1, ensure_ascii=False).encode())
    return f"Theme {name} saved." + (" " + set_options(color=name) if activate else "")


def play_transition(style):
    if style not in TRANSITIONS:
        raise ToolError(f"style must be one of: {', '.join(TRANSITIONS)}.")
    python(SCENE, "transition", style)
    return f"Playing {style}."


def show_scene(name):
    if name not in scenes():
        raise ToolError(f"name must be one of: {', '.join(scenes())}.")
    python(SCENE, "show", name)
    return f"{name} is full screen now. Any key or mouse movement closes it."


def save_scene(name, code):
    if not re.fullmatch(r"[a-z][a-z0-9_]{1,23}", name) or name in ("matrix", "code", "salah", "orbit"):
        raise ToolError("name: 2 to 24 characters, lowercase letters, digits or _, and not a built-in scene.")
    if not re.search(r"^class SCENE\b|^SCENE\s*=", code, re.M):
        raise ToolError("The file must define a class called SCENE. Call scene_guide for a working example.")
    path = CONFIG / f"scenes/{name}.py"
    before = path.read_text() if path.exists() else None
    text = store(f"config/scenes/{name}.py", code)
    # Try it in a separate process first, so a crash never reaches the desktop.
    probe = ("import sys;sys.path.insert(0,sys.argv[1]);import scenes as s;from gi.repository import Gdk;"
             "b=s.addons();n=sys.argv[2];sys.exit(b[n+'.py']) if n+'.py' in b else None;"
             "w=Gdk.get_default_root_window();x=s.SCENES[n](w,1280,720,'gold');x.reset();"
             "c=s.cairo.Context(s.cairo.ImageSurface(s.cairo.FORMAT_RGB24,1280,720));"
             "[(x.step(.04),x.draw(c)) for _ in range(30)]")
    code_, problem = run("/usr/bin/python3", "-B", "-W", "ignore", "-c", probe, SCENE.parent, name, timeout=40)
    if code_:
        path.unlink() if before is None else write_atomic(path, before.encode())
        raise ToolError(f"Not installed, the test run failed:\n{problem[-1200:]}")
    restart("scene")
    return text + f"\n\nTest run of 30 frames passed. Use set_options(background={name!r}) or show_scene({name!r})."


def scene_guide():
    return ("A scene is one Python file with LABEL and a class SCENE(Scene).\n"
            "reset() starts over, step(dt) moves things, draw(c) paints one frame with cairo.\n"
            "Useful members: self.w, self.h, self.s (scale, 1.0 at 1920x1080), self.t (seconds), self.main, self.pale,\n"
            "self.sand (theme colours), self.text(c, value, x, y, size, color, alpha, anchor), self.box(c, x, y, w, h, glow),\n"
            "self.base(c), self.beam(c). From szenen you can also import Rain and Logo (the glitching Arch logo):\n"
            "Logo(self.window, self.s, self.palette) with step(dt), draw(c, cx, cy) and title(c, cx, y).\n"
            "Prepare expensive things in __init__, draw() runs up to FPS times a second.\n\n" + EXAMPLE)


def list_files():
    rows = []
    for name, root in {"config": CONFIG, **PROGRAM}.items():
        for path in sorted(root.rglob("*")) if root.exists() else ():
            inside = path.relative_to(root)
            if path.is_file() and path.suffix in TEXT and not any(
                    p.startswith((".", "__", "sicherung")) for p in inside.parts) and path.stat().st_size < 400_000:
                rows.append(f"{name}/{inside}  ({len(path.read_text(errors='replace').splitlines())} lines)")
    return "\n".join(rows)


def read_file(path, start=1, count=400):
    lines = locate(path, True).read_text().splitlines()
    part = lines[max(0, start - 1):max(0, start - 1) + max(1, min(count, 2000))]
    return f"{path}, lines {start} to {start + len(part) - 1} of {len(lines)}\n" + "\n".join(
        f"{i}\t{line}" for i, line in enumerate(part, start))


def write_file(path, content):
    return store(path, content) + "\nCall restart to load program files."


def edit_file(path, old, new, replace_all=False):
    text = locate(path, True).read_text()
    hits = text.count(old) if old else 0
    if hits == 0:
        raise ToolError("old was not found. It must match the file exactly.")
    if hits > 1 and not replace_all:
        raise ToolError(f"old appears {hits} times. Add more context or set replace_all.")
    return store(path, text.replace(old, new)) + "\nCall restart to load program files."


def restore_file(path, backup_id=""):
    target = locate(path)
    found = sorted(p.name for p in BACKUPS.glob("*") if (p / path).is_file()) if BACKUPS.exists() else []
    if not found:
        raise ToolError(f"No backup of {path}.")
    if backup_id and backup_id not in found:
        raise ToolError(f"No such backup. Available: {', '.join(found[-10:])}")
    chosen = backup_id or found[-1]
    data = (BACKUPS / chosen / path).read_bytes()
    backup(path, target)
    write_atomic(target, data)
    return f"{path} is back to {chosen}. Call restart to load it."


def restart(service="all"):
    names = list(SERVICES) if service == "all" else [service]
    result = []
    for name in names:
        if name not in SERVICES:
            raise ToolError(f"service must be all or one of: {', '.join(SERVICES)}.")
        if unit(name):
            code, text = run("systemctl", "--user", "restart", f"desert-matrix-{name}.service")
            if code:
                raise ToolError(text)
        else:
            control = shutil.which("desert-matrix") or HOME / ".local/bin/desert-matrix"
            if not Path(control).exists():
                raise ToolError("The desert-matrix command is missing. Is Desert Matrix installed?")
            code, text = run(control, "restart", name)
            if code:
                raise ToolError(text)
        result.append(name)
    time.sleep(2.5)
    down = [n for n in result if not (service_active(n) if unit(n) else alive(n))]
    if down:
        raise ToolError(f"Not running after restart: {', '.join(down)}.\n{logs(down[0])}\nrestore_file brings the old version back.")
    return "Restarted: " + ", ".join(result)


def logs(service="scene", lines=60):
    if service not in SERVICES:
        raise ToolError(f"service must be one of: {', '.join(SERVICES)}.")
    count = max(1, min(int(lines), 400))
    if unit(service):
        text = run("journalctl", "--user", "-u", f"desert-matrix-{service}", "-n", count, "--no-pager", "-o", "cat")[1]
    else:
        path = HOME / f".local/state/desert-matrix/{service}.log"
        text = "\n".join(path.read_text(errors="replace").splitlines()[-count:]) if path.exists() else ""
    return "\n".join(r for r in text.splitlines() if "Deprecat" not in r) or "Log is empty."


def screenshot(width=1280):
    """The whole screen as a JPEG for the agent."""
    width = max(320, min(int(width), 2560))
    if subprocess.run(["pgrep", "-x", "i3lock"], stdout=subprocess.DEVNULL).returncode == 0:
        raise ToolError("The screen is locked.")
    if shutil.which("maim"):
        raw = subprocess.run(["maim", "-u"], capture_output=True, timeout=15).stdout
    elif shutil.which("import"):
        raw = subprocess.run(["import", "-window", "root", "png:-"], capture_output=True, timeout=15).stdout
    else:
        raise ToolError("Install maim or ImageMagick for screenshots.")
    if not raw:
        raise ToolError("Screenshot failed. Is DISPLAY set for this server?")
    import gi
    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf
    loader = GdkPixbuf.PixbufLoader()
    loader.write(raw)
    loader.close()
    image = loader.get_pixbuf()
    if image.get_width() > width:
        image = image.scale_simple(width, round(image.get_height() * width / image.get_width()),
                                   GdkPixbuf.InterpType.BILINEAR)
    ok, data = image.save_to_bufferv("jpeg", ["quality"], ["85"])
    return {"type": "image", "data": base64.b64encode(data).decode(), "mimeType": "image/jpeg"}


def set_azan(enabled=None, volume=None, notice=None):
    changes = {}
    if enabled is not None:
        changes["enabled"] = bool(enabled)
    for key, value, high in (("volume", volume, 100), ("notice", notice, 60)):
        if value is not None:
            if type(value) is not int or not 0 <= value <= high:
                raise ToolError(f"{key} must be a whole number from 0 to {high}.")
            changes[key] = value
    if not changes:
        raise ToolError("Give enabled, volume or notice.")
    write_atomic(CONFIG / "azan.json", json.dumps({**read_json(CONFIG / "azan.json", {}), **changes}, indent=1).encode())
    return "Saved: " + ", ".join(f"{k}={v}" for k, v in changes.items())


def set_city(place):
    if not re.fullmatch(r"[a-z0-9-]+/[a-z0-9-]+", place):
        raise ToolError("place looks like germany/berlin. Search with find_city.")
    return python(SHARE / "desert-matrix/prayer/data.py", "location", f"https://fazilettakvimi.com/en/prayer-times/{place}/")


def find_city(query):
    places = read_json(SHARE / "desert-matrix/prayer/city-list.json", {})
    hits = [f"{country}/{city}" for country, cities in places.items() for city in cities
            if query.lower().replace(" ", "-") in f"{country}/{city}"]
    return "\n".join(hits[:60]) or "No match."


def text_schema(note):
    return {"type": "string", "description": note}


def number_schema(low, high, note=""):
    return {"type": "integer", "minimum": low, "maximum": high, "description": note}


FLAG = {"type": "boolean"}
READ, CHANGE = {"readOnlyHint": True}, {"readOnlyHint": False, "destructiveHint": False}
TOOLS = {
    "get_status": (get_status, "Current settings, every allowed value, running services. Call this first.", {}, [], READ),
    "set_options": (set_options, "Change the desktop live: background, colour theme, transition style, idle screen, speed.", {
        "background": text_schema("Scene behind the windows, see get_status"), "color": text_schema("Theme for bars, menus and scenes"),
        "transition": {"type": "string", "enum": list(TRANSITIONS)}, "transition_speed": number_schema(40, 250, "percent"),
        "transitions": {**FLAG, "description": "Animate workspace switches"}, "idle_view": text_schema("Scene shown when idle"),
        "idle_minutes": number_schema(0, 240, "0 turns the idle screen off"), "speed": number_schema(20, 300, "Scene speed in percent"),
        "fps": number_schema(8, 60)}, [], CHANGE),
    "create_theme": (create_theme, "Create a colour theme from three colours and switch the whole desktop to it.", {
        "name": text_schema("lowercase id"), "main": text_schema("#rrggbb, text and accents"), "bright": text_schema("#rrggbb, highlights"),
        "dim": text_schema("#rrggbb, secondary text"), "label": text_schema("Shown in the menus"), "activate": FLAG},
        ["name", "main", "bright", "dim"], CHANGE),
    "play_transition": (play_transition, "Play one workspace transition to look at it.", {
        "style": {"type": "string", "enum": list(TRANSITIONS)}}, ["style"], CHANGE),
    "show_scene": (show_scene, "Show a scene full screen until the user touches mouse or keyboard.", {
        "name": text_schema("Scene name")}, ["name"], CHANGE),
    "scene_guide": (scene_guide, "How to write your own animated scene, with a working example.", {}, [], READ),
    "save_scene": (save_scene, "Add or update an animated scene. It is test-run in a separate process before it is loaded.", {
        "name": text_schema("lowercase id"), "code": text_schema("Python source, see scene_guide")}, ["name", "code"], CHANGE),
    "list_files": (list_files, "All editable files of the desktop.", {}, [], READ),
    "read_file": (read_file, "Read a file with line numbers.", {"path": text_schema("For example deck/deck.py"),
                  "start": number_schema(1, 100000), "count": number_schema(1, 2000)}, ["path"], READ),
    "edit_file": (edit_file, "Replace exact text in a file. Checks syntax and keeps a backup.", {
        "path": text_schema("For example deck/cockpit.py"), "old": text_schema("Exact text"), "new": text_schema("Replacement"),
        "replace_all": FLAG}, ["path", "old", "new"], {"readOnlyHint": False, "destructiveHint": True}),
    "write_file": (write_file, "Write a whole file. Checks syntax and keeps a backup.", {
        "path": text_schema("For example config/dock.json"), "content": text_schema("Full content")}, ["path", "content"],
        {"readOnlyHint": False, "destructiveHint": True}),
    "restore_file": (restore_file, "Bring back an earlier version of a file.", {
        "path": text_schema("Same path as before"), "backup_id": text_schema("Leave out for the latest")}, ["path"], CHANGE),
    "restart": (restart, "Reload parts of the desktop after editing program files.", {
        "service": {"type": "string", "enum": ["all", *SERVICES]}}, [], CHANGE),
    "logs": (logs, "Recent log lines of one part.", {"service": {"type": "string", "enum": list(SERVICES)},
             "lines": number_schema(1, 400)}, [], READ),
    "screenshot": (screenshot, "See the screen. The picture contains whatever is open, so only use it when the user is fine with that.",
                   {"width": number_schema(320, 2560)}, [], READ),
    "find_city": (find_city, "Search the cities that have a prayer timetable.", {"query": text_schema("Part of the name")},
                  ["query"], READ),
    "set_city": (set_city, "Choose the city for prayer times. Needs internet.", {
        "place": text_schema("For example germany/berlin")}, ["place"], CHANGE),
    "set_azan": (set_azan, "Prayer call on or off, volume, reminder minutes before.", {
        "enabled": FLAG, "volume": number_schema(0, 100), "notice": number_schema(0, 60)}, [], CHANGE),
}


# ---------- protocol ----------
def call_tool(params):
    name, args = params.get("name"), params.get("arguments") or {}
    if name not in TOOLS:
        raise LookupError(f"Unknown tool: {name}")
    function, _, known, required, _ = TOOLS[name]
    try:
        if not isinstance(args, dict):
            raise ToolError("arguments must be an object.")
        extra, missing = set(args) - set(known), set(required) - set(args)
        if extra or missing:
            raise ToolError("; ".join(filter(None, [extra and f"unknown arguments: {', '.join(sorted(extra))}",
                                                    missing and f"missing arguments: {', '.join(sorted(missing))}"])))
        kinds = {"string": str, "integer": int, "boolean": bool}
        for key, value in args.items():
            if type(value) is not kinds[known[key]["type"]]:
                raise ToolError(f"{key} must be of type {known[key]['type']}.")
        result = function(**args)
    except ToolError as error:
        return {"content": [{"type": "text", "text": str(error)}], "isError": True}
    except Exception as error:  # The server must survive a broken tool call.
        return {"content": [{"type": "text", "text": f"{type(error).__name__}: {error}"}], "isError": True}
    return {"content": [result if isinstance(result, dict) else {"type": "text", "text": result}], "isError": False}


def answer(method, params):
    if method == "initialize":
        asked = params.get("protocolVersion")
        return {"protocolVersion": asked if asked in PROTOCOLS else PROTOCOLS[0], "capabilities": {"tools": {}},
                "serverInfo": {"name": "desert-matrix", "version": VERSION},
                "instructions": "Controls the Desert Matrix desktop (bspwm). Start with get_status. Settings apply live. "
                                "After editing program files call restart, then logs or screenshot to check the result."}
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": [{"name": name, "description": note, "annotations": hints, "inputSchema": {
            "type": "object", "properties": known, "required": required, "additionalProperties": False}}
            for name, (_, note, known, required, hints) in TOOLS.items()]}
    if method == "tools/call":
        return call_tool(params)
    raise NotImplementedError(method)


def reply(message):
    sys.stdout.write(json.dumps(message, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    os.environ.setdefault("DISPLAY", ":0")
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            message = json.loads(line)
        except ValueError:
            reply({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}})
            continue
        if not isinstance(message, dict) or "method" not in message:
            if isinstance(message, dict) and ("result" in message or "error" in message):
                continue
            reply({"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid request"}})
            continue
        if "id" not in message:
            continue  # notification
        try:
            body = {"result": answer(message["method"], message.get("params") or {})}
        except NotImplementedError:
            body = {"error": {"code": -32601, "message": f"Method not found: {message['method']}"}}
        except LookupError as error:
            body = {"error": {"code": -32602, "message": str(error.args[0])}}
        reply({"jsonrpc": "2.0", "id": message["id"], **body})


if __name__ == "__main__":
    main()
