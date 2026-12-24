"""Prayer call for the five daily prayers.

azan.py                 run the service
azan.py on|off|toggle   switch the azan on or off
azan.py settings        city, voice, volume, prayers
azan.py test [prayer]   play it now
azan.py stop            stop a playing azan
Settings: ~/.config/desert-matrix/azan.json
"""
import json
import math
import os
import signal
import socket
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).parent
sys.path[:0] = [str(Path.home() / ".local/share/desert-matrix/deck"), str(Path.home() / ".local/share/desert-matrix/prayer")]

CONFIG = Path.home() / ".config/desert-matrix/azan.json"
RUNTIME = Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}"))
PID = RUNTIME / "dm-azan.pid"
VOICES = {"Nasser_al_Qatami_Adhan": "Nasser Al-Qatami", "Ahmed_al_Imadi_Adhan": "Ahmed Al-Imadi",
          "Majed_al_Hamathani_Adhan": "Majed Al-Hamathani", "Mokhtar_Hadj_Slimane_Adhan": "Mokhtar Hadj Slimane"}
DAWN = "Mishary_Rashid_al_Afasy_Fajr_Adhan"  # includes "prayer is better than sleep"
PRAYERS = {"Fajr": ("Fajr", "الفجر"), "Zuhr": ("Dhuhr", "الظهر"), "Asr": ("Asr", "العصر"),
           "Maghrib": ("Maghrib", "المغرب"), "Ishâ": ("Isha", "العشاء")}
DEFAULTS = {"enabled": True, "prayers": list(PRAYERS), "volume": 70, "voice": "Nasser_al_Qatami_Adhan",
            "notice": 10, "pause": True, "device": "auto"}


def load():
    cfg = dict(DEFAULTS)
    try:
        cfg.update({k: v for k, v in json.loads(CONFIG.read_text()).items() if k in DEFAULTS})
    except (OSError, ValueError, AttributeError):
        pass
    return cfg


def save(**changes):
    cfg = {**load(), **changes}
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    tmp = CONFIG.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, indent=1))
    os.replace(tmp, CONFIG)


def zone():
    """Always show times in the time zone of the chosen city, like the bar does."""
    import data
    return data.ZONE


def times(now):
    """Prayer times for today and tomorrow, same source as the bars."""
    import data
    data.sync_city()
    days, _ = data.cached(data.CACHE.stat().st_mtime_ns)
    days = data.with_edits(days)
    result = []
    for offset in (0, 1):
        day = (now.astimezone(data.ZONE).date() + timedelta(days=offset)).isoformat()
        for key in PRAYERS:
            if key in days.get(day, {}):
                result.append((key, datetime.fromisoformat(days[day][key])))
    return result


def due(plan, last, now, cfg):
    """What became due between two checks: [(kind, prayer, time)]."""
    if not cfg["enabled"] or not timedelta(0) < now - last <= timedelta(seconds=90):
        return []  # Do not play a missed azan after suspend or a clock jump.
    hits = []
    for key, at in plan:
        if key not in cfg["prayers"]:
            continue
        if last < at <= now:
            hits.append(("azan", key, at))
        if cfg["notice"] and last < at - timedelta(minutes=cfg["notice"]) <= now:
            hits.append(("notice", key, at))
    return hits


def pause_quran():
    try:
        with socket.socket(socket.AF_UNIX) as link:
            link.settimeout(1)
            link.connect(str(RUNTIME / "dm-quran.sock"))
            link.sendall(b'{"command":["set_property","pause",true]}\n')
    except OSError:
        pass


def recording():
    """Stay silent while a recording runs through ~/.asoundrc."""
    try:
        return "type file" in (Path.home() / ".asoundrc").read_text()
    except OSError:
        return False


class Sound:
    """Plays the azan. Bare ALSA often accepts one program only, so it retries."""

    def __init__(self, path, volume, device, pause):
        output = ["--ao=null"] if device == "null" else [f"--audio-device={device}"]
        self.command = ["mpv", "--no-config", "--no-video", "--no-terminal", f"--volume={volume}", *output, "--", str(path)]
        self.process, self.tries, self.next, self.begun, self.quiet = None, 0, 0.0, 0.0, recording() or not Path(path).exists()
        if pause and not self.quiet:
            try:
                subprocess.Popen(["playerctl", "-a", "pause"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError:
                pass  # playerctl is optional.

    def poll(self):
        """True while the azan plays or is still being tried."""
        now = time.monotonic()
        if self.quiet or self.tries > 8:
            return False
        if self.process and self.process.poll() is None:
            return True
        if self.process and self.process.returncode == 0:
            return False
        if now >= self.next:
            self.tries += 1
            self.next, self.begun = now + 2, now
            self.process = subprocess.Popen(self.command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                            stderr=subprocess.DEVNULL)
        return True

    def stop(self):
        self.tries = 99
        if self.process and self.process.poll() is None:
            self.process.terminate()


def stop():
    try:
        pid = int(PID.read_text())
        if b"azan.py" in Path(f"/proc/{pid}/cmdline").read_bytes():
            os.kill(pid, signal.SIGTERM)
    except (OSError, ValueError):
        pass


def play(key, at):
    """Show the card at the top of the screen and play the azan."""
    import cockpit as ck
    from cockpit import GOLD, PALE, SAND, Gdk, GLib, Gtk, cairo
    stop()
    cfg = load()
    PID.write_text(str(os.getpid()))
    pause_quran()
    voice = DAWN if key == "Fajr" else cfg["voice"] if cfg["voice"] in VOICES else DEFAULTS["voice"]
    sound = HERE / "voices" / f"{voice}.mp3"
    own = HERE / "voices" / ("fajr.mp3" if key == "Fajr" else "azan.mp3")
    if own.exists():
        sound = own  # Your own recording wins.
    device = os.environ.get("DM_AUDIO", cfg["device"])
    player = Sound(sound, cfg["volume"], device, cfg["pause"])
    length = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                   str(sound)], capture_output=True, text=True).stdout.strip() or 180) if sound.exists() else 20.0
    german, arabic = PRAYERS[key]
    geo, width, height = ck.monitor(), 720, 300
    win = Gtk.Window(type=Gtk.WindowType.POPUP, title="Azan")
    ck.rgba_window(win)
    win.set_accept_focus(False)
    win.set_default_size(width, height)
    win.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.POINTER_MOTION_MASK)
    state = {"start": time.monotonic(), "end": 0.0, "hover": False, "sound": True}
    button = (width - 170, height - 66, 138, 40)

    def inside(e):
        x, y, w, h = button
        return x <= e.x <= x + w and y <= e.y <= y + h

    def leave(*_):
        if not state["end"]:
            state["end"] = time.monotonic()
            player.stop()

    def draw(_, c):
        now = time.monotonic()
        age = now - state["start"]
        ck.clear(c)
        ck.panel(c, 1, 1, width - 2, height - 2, 28, .3 + .1 * math.sin(age * 1.4), (.04, .028, .016, .97))
        c.save()
        c.translate(146, 142)
        for ring, (size, speed) in enumerate(((84, .10), (66, -.16), (48, .22))):
            c.save()
            c.rotate(age * speed)
            c.set_source_rgba(*GOLD, .75 - ring * .2)
            c.set_line_width(1.6)
            for turn in (0, math.pi / 4):
                c.save()
                c.rotate(turn)
                c.rectangle(-size * .72, -size * .72, size * 1.44, size * 1.44)
                c.stroke()
                c.restore()
            c.restore()
        glow = cairo.RadialGradient(0, 0, 0, 0, 0, 100)
        glow.add_color_stop_rgba(0, *GOLD, .22 + .10 * math.sin(age * 1.4))
        glow.add_color_stop_rgba(1, *GOLD, 0)
        c.set_source(glow)
        c.arc(0, 0, 100, 0, 7)
        c.fill()
        c.restore()
        ck.text(c, "۞", 146, 138, 46, PALE, 1, .5, font=ck.ARAB)
        ck.text(c, arabic, width - 34, 56, 58, GOLD, 1, 1, font=ck.ARAB)
        ck.text(c, ck.scramble(german.upper(), age / .8), 280, 60, 30, PALE, spacing=5, weight="ExtraBold")
        ck.text(c, f"{at.astimezone(zone()):%H:%M}  ·  TIME TO PRAY", 280, 116, 13, SAND, spacing=1.5)
        ck.text(c, "حَيَّ عَلَى ٱلصَّلَاةِ  ·  حَيَّ عَلَى ٱلْفَلَاحِ", 280, 172, 27, GOLD, ck.clamp(age - .6), font=ck.ARAB, weight="")
        name = "Mishary Alafasy" if key == "Fajr" else VOICES.get(voice, voice)
        ck.text(c, name if state["sound"] else "No sound available" if not player.begun or player.tries > 8 else name, 280, height - 46, 12, SAND)
        ck.panel(c, *button, 9, 1.0 if state["hover"] else .25)
        ck.text(c, "STOP", button[0] + button[2] / 2, button[1] + 20, 12, PALE, 1, .5, spacing=2)
        c.set_source_rgba(*GOLD, .2)
        c.rectangle(30, height - 16, width - 60, 2)
        c.fill()
        c.set_source_rgb(*GOLD)
        c.rectangle(30, height - 16, (width - 60) * ck.clamp((now - (player.begun or now)) / length), 2)
        c.fill()
        return True

    def tick(*_):
        now = time.monotonic()
        age = now - state["start"]
        # Without sound the card still stays for 20 seconds.
        state["sound"] = not state["end"] and player.poll()
        if not state["sound"] and age > 20 and not state["end"]:
            leave()
        gone = (now - state["end"]) / .35 if state["end"] else 0
        slide = ck.back(age / .6) * (1 - ck.ease(gone))
        win.move(geo.x + (geo.width - width) // 2, round(geo.y - height + (height + 74) * slide))
        if gone >= 1:
            Gtk.main_quit()
            return False
        win.queue_draw()
        return True

    win.connect("draw", draw)
    win.connect("motion-notify-event", lambda _, e: state.update(hover=inside(e)))
    win.connect("button-press-event", lambda _, e: leave() if inside(e) else None)
    win.move(geo.x + (geo.width - width) // 2, geo.y - height)
    win.show_all()
    win.get_window().raise_()
    GLib.timeout_add(33, tick)
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, lambda: (leave(), False)[1])
    try:
        Gtk.main()
    finally:
        player.stop()
        if PID.exists() and PID.read_text() == str(os.getpid()):
            PID.unlink()


def refresh():
    """Fetch the timetable in the background when tomorrow is missing. At most once an hour."""
    import data
    while True:
        try:
            data.sync_city()
            morgen = (datetime.now(data.ZONE).date() + timedelta(days=1)).isoformat()
            if not data.CACHE.exists() or morgen not in json.loads(data.CACHE.read_text()).get("days", {}):
                data.refresh()
        except Exception as error:
            print("Fetching times:", error, file=sys.stderr, flush=True)
        time.sleep(3600)


def serve():
    import threading
    threading.Thread(target=refresh, daemon=True).start()
    (RUNTIME / "desert-matrix-azan.lock").write_text(str(os.getpid()))
    last, trouble, child = datetime.now(timezone.utc), "", None
    while True:
        time.sleep(1)
        if child and child.poll() is not None:
            child = None
        now = datetime.now(timezone.utc)
        try:
            hits = due(times(now), last, now, load())
            trouble = ""
        except Exception as error:  # Missing data must not end the service.
            hits = []
            if str(error) != trouble:
                trouble = str(error)
                print("No prayer times:", trouble, file=sys.stderr, flush=True)
        last = now
        for kind, key, at in hits:
            print(kind, key, at.isoformat(), flush=True)
            if kind == "azan":
                child = subprocess.Popen([sys.executable, "-B", __file__, "_karte", key, at.isoformat()])
            else:
                subprocess.run(["notify-send", "-a", "Desert Matrix", "-t", "8000", f"{PRAYERS[key][0]} in "
                                f"{load()['notice']} minutes", f"Starts at {at.astimezone(zone()):%H:%M}"], check=False)


def city_picker(box):
    """City for the prayer times: type, then pick from the list."""
    import threading
    import data
    from cockpit import GLib, Gtk
    data.sync_city()
    places = json.loads((Path(data.__file__).parent / "city-list.json").read_text())
    names = Gtk.ListStore(str, str)
    for country, cities in places.items():
        for city in cities:
            names.append([f"{city.replace('-', ' ').title()}, {country.replace('-', ' ').title()}", f"{country}/{city}"])
    entry = Gtk.Entry(text=data.CITY)
    finder = Gtk.EntryCompletion(model=names, text_column=0, minimum_key_length=2)
    finder.set_match_func(lambda f, key, row: key in f.get_model()[row][0].casefold())
    entry.set_completion(finder)
    note = Gtk.Label(label="Type a city and pick it from the list.", xalign=0)
    note.get_style_context().add_class("leise")

    def chosen(_, model, row):
        name, place = model[row][0], model[row][1]
        entry.set_text(name)
        note.set_text("Loading times …")

        def work():
            try:
                data.choose_city(f"https://fazilettakvimi.com/en/prayer-times/{place}/")
                text = f"Times for {data.CITY} loaded."
            except Exception as error:
                text = f"That did not work: {error}"
            GLib.idle_add(note.set_text, text)
        threading.Thread(target=work, daemon=True).start()
        return True
    finder.connect("match-selected", chosen)
    box.add(entry)
    box.add(note)


def settings():
    import cockpit as ck
    from cockpit import Gdk, Gtk
    ck.style()
    cfg = load()
    win = Gtk.Window(title="Azan")
    win.set_type_hint(Gdk.WindowTypeHint.DIALOG)
    win.set_position(Gtk.WindowPosition.CENTER)
    win.connect("destroy", Gtk.main_quit)
    win.connect("key-press-event", lambda _, e: win.destroy() if e.keyval == Gdk.KEY_Escape else None)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=11, margin=28)
    ck.fitted(win, box)

    def label(value, cls):
        item = Gtk.Label(label=value, xalign=0)
        item.get_style_context().add_class(cls)
        box.add(item)

    def switch(name, on, action):
        row = Gtk.Box(spacing=40)
        row.pack_start(Gtk.Label(label=name, xalign=0), True, True, 0)
        item = Gtk.Switch(active=on)
        item.connect("notify::active", lambda w, _: action(w.get_active()))
        row.pack_end(item, False, False, 0)
        box.add(row)

    label("AZAN", "titel")
    switch("Azan at prayer times", cfg["enabled"], lambda on: save(enabled=on))
    label("CITY", "abschnitt")
    city_picker(box)
    label("PRAYERS", "abschnitt")
    try:
        plan = {k: f"{t.astimezone(zone()):%H:%M}" for k, t in reversed(times(datetime.now(timezone.utc)))}
    except Exception:
        plan = {}

    def choose(key, on):
        chosen = set(load()["prayers"])
        chosen.add(key) if on else chosen.discard(key)
        save(prayers=[k for k in PRAYERS if k in chosen])
    for key, (german, arabic) in PRAYERS.items():
        switch(f"{german}   {plan.get(key, '')}   {arabic}", key in cfg["prayers"], lambda on, key=key: choose(key, on))
    label("VOICE (FAJR HAS ITS OWN AZAN)", "abschnitt")
    voice = Gtk.ComboBoxText()
    for key, name in VOICES.items():
        voice.append(key, name)
    voice.set_active_id(cfg["voice"])
    voice.connect("changed", lambda w: save(voice=w.get_active_id()))
    box.add(voice)
    label("VOLUME", "abschnitt")
    volume = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 5, 100, 5)
    volume.set_value(cfg["volume"])
    volume.connect("value-changed", lambda w: save(volume=int(w.get_value())))
    box.add(volume)
    row = Gtk.Box(spacing=10)
    notice = Gtk.SpinButton.new_with_range(0, 60, 5)
    notice.set_value(cfg["notice"])
    notice.connect("value-changed", lambda w: save(notice=w.get_value_as_int()))
    row.add(Gtk.Label(label="Remind me before (minutes)"))
    row.pack_end(notice, False, False, 0)
    box.add(row)
    switch("Pause other media during the azan", cfg["pause"], lambda on: save(pause=on))
    buttons = Gtk.Box(spacing=8, margin_top=8)
    for name, args, cls in (("TEST", ["test"], "haupt"), ("TEST FAJR", ["test", "Fajr"], ""), ("STOP", ["stop"], "")):
        item = Gtk.Button(label=name)
        if cls:
            item.get_style_context().add_class(cls)
        item.connect("clicked", lambda _, a=args: ck.python(__file__, *a))
        buttons.pack_start(item, True, True, 0)
    box.add(buttons)
    win.show_all()
    Gtk.main()


def main():
    args = sys.argv[1:]
    if not args:
        return serve()
    if args[0] in ("on", "off", "toggle"):
        on = not load()["enabled"] if args[0] == "toggle" else args[0] == "on"
        save(enabled=on)
        return None if on else stop()
    if args[0] == "stop":
        return stop()
    if args[0] == "settings":
        return settings()
    if args[0] == "test":
        key = args[1] if len(args) > 1 and args[1] in PRAYERS else "Maghrib"
        return play(key, datetime.now(timezone.utc))
    if args[0] == "_karte" and len(args) == 3 and args[1] in PRAYERS:
        return play(args[1], datetime.fromisoformat(args[2]))
    sys.exit(__doc__)


if __name__ == "__main__":
    main()
