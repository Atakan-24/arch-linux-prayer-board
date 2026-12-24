"""Quran: all 114 surahs with translation, verse tracking, repetition and memorizing mode.

Text: Uthmani script (alquran.cloud / tanzil.net) and a translation of your choice.
Audio and verse timing: mp3quran.net. Surahs you played stay on disk.
"""
import json
import math
import os
import re
import socket
import subprocess
import sys
import threading
import time
import unicodedata
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(Path.home() / ".local/share/desert-matrix/deck"))
import cockpit as ck  # noqa: E402
from cockpit import GOLD, PALE, SAND, Gdk, GLib, Gtk, cairo  # noqa: E402

STATE = ck.HOME / ".local/state/desert-matrix/quran.json"
OLD = STATE.with_name("practice.json")
STORE = HERE / "volume"
LOCAL = HERE / "extra"  # optional: suren/NNN.mp3 and quran-words.json
SOCKET = ck.RUNTIME / "dm-quran.sock"
DEVICE = os.environ.get("DM_AUDIO", "auto")
READERS = [(123, "Mishary Alafasy", "mishary-alafasy/r1"), (112, "Al-Minshawi", "muhammad-minshawi/r1"),
           (118, "Al-Husary", "mahmoud-husary/r1"), (51, "Abdul Basit", "abdulbasit-abdulsamad/r1"),
           (54, "As-Sudais", "abdulrahman-sudais/r1"), (102, "Maher Al-Muaiqly", "maher-muaiqly/r1"),
           (92, "Yasser Ad-Dosari", "yasser-dosari/r1"), (30, "Saad Al-Ghamdi", "saad-ghamdi/r1"),
           (86, "Nasser Al-Qatami", "nasser-qatami/r1"), (81, "Fares Abbad", "fares-abbad/r1")]
REPEAT = ["OFF", "VERSE", "RANGE"]


def plain(value):
    folded = unicodedata.normalize("NFKD", value.casefold())
    folded = re.sub(r"[^\w]", "", "".join(ch for ch in folded if not unicodedata.combining(ch)))
    # "Yasin" should find "Yaseen", and "Rahman" should find "Ar-Rahmaan".
    return re.sub(r"([^\W\d])\1+", r"\1", folded.replace("ee", "i").replace("oo", "u"))


def read(path, default):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return default


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False))
    os.replace(tmp, path)


def fetch(url, timeout=20):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 desert-matrix"})
    return urllib.request.urlopen(request, timeout=timeout)


def starts(entries, count):
    """Start and end of every verse in seconds, or None if the timing does not fit."""
    spans = {int(e["ayah"]): (e["start_time"] / 1000, e["end_time"] / 1000) for e in entries if int(e["ayah"]) > 0}
    if sorted(spans) != list(range(1, count + 1)):
        return None
    result = [spans[i] for i in range(1, count + 1)]
    if any(a >= b for a, b in result) or any(x[0] >= y[0] for x, y in zip(result, result[1:])):
        return None
    return [(a, result[i + 1][0] if i + 1 < count else b) for i, (a, b) in enumerate(result)]


class Player:
    """A background mpv controlled through its socket."""

    def __init__(self):
        self.props, self.process, self.link, self.loaded = {}, None, None, 0

    def ensure(self):
        if self.process and self.process.poll() is None:
            return
        SOCKET.unlink(missing_ok=True)
        output = ["--ao=null"] if DEVICE == "null" else [f"--audio-device={DEVICE}"]
        self.process = subprocess.Popen(
            ["mpv", "--no-config", "--idle=yes", "--no-video", "--no-terminal", "--hr-seek=yes",
             "--audio-client-name=Quran", f"--input-ipc-server={SOCKET}", *output],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.link = socket.socket(socket.AF_UNIX)
        for _ in range(100):
            try:
                self.link.connect(str(SOCKET))
                break
            except OSError:
                time.sleep(.03)
        else:
            raise OSError("The player does not start.")
        self.props = {}
        for i, name in enumerate(("time-pos", "pause", "duration", "idle-active", "current-ao", "paused-for-cache")):
            self.send("observe_property", i + 1, name)
        threading.Thread(target=self.listen, args=(self.link,), daemon=True).start()

    def listen(self, link):
        rest = b""
        while True:
            try:
                data = link.recv(65536)
            except OSError:
                return
            if not data:
                return
            *lines, rest = (rest + data).split(b"\n")
            for line in lines:
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if event.get("event") == "property-change":
                    self.props[event["name"]] = event.get("data")
                elif event.get("event") == "playback-restart":
                    self.loaded += 1

    def send(self, *command):
        try:
            self.link.sendall(json.dumps({"command": list(command)}).encode() + b"\n")
        except (OSError, AttributeError):
            pass

    def quit(self):
        if self.process and self.process.poll() is None:
            self.send("quit")
            try:
                self.process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                self.process.kill()


CSS = b"""
.liste,.liste list,.leser,.leser list,.leser viewport {background:transparent}
.liste row {padding:9px 14px;border-left:3px solid transparent;background:transparent} .liste row:hover {background:#1d140a}
.liste row:selected {background:#2a1e10;border-left-color:#f1cf98} .nr {color:#b88a4d;font-size:12px} .sure {font-weight:700;font-size:13px} .ort {color:#8a6a40;font-size:10px}
.arliste {font-family:Amiri;font-size:20px;color:#f1cf98} .haken {color:#f1cf98}
.leser row {padding:15px 24px;background:transparent;border-left:3px solid transparent;transition:300ms} .leser row:hover {background:#171008}
.leser row.now {background:linear-gradient(to right,#33240f,#17100a);border-left-color:#f1cf98}
.leser row.now .vers {color:#ffe9c4} .leser row.now .translation {color:#f1cf98} .leser row.aussen {opacity:.32}
.vers {font-family:Amiri;color:#f3dfbd} .translation {color:#a8895f;font-size:13px} .versnr {color:#b88a4d;font-weight:800;font-size:12px}
.wort {font-family:Amiri;font-size:23px;color:#f1cf98} .wortde {font-size:11px;color:#b88a4d}
.verdeckt .vers {opacity:0} .verdeckt row:hover .vers {opacity:1}
.play {padding:13px 30px} .zeit {color:#b88a4d;font-size:12px}
"""


class Quran(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="local.desertmatrix.Quran")
        self.player = Player()

    def do_activate(self):
        if self.get_active_window():
            self.get_active_window().present()
            return
        if not (HERE / "data/quran.json").exists():
            import fetch
            if not fetch.dialog():
                return
        self.suras = json.loads((HERE / "data/quran.json").read_text())
        self.words = read(LOCAL / "quran-words.json", {})
        self.state = {"sure": 1, "leser": 123, "groesse": 34, "translation": True, "gelernt": [], "vers": 1,
                      **read(STATE, {})}
        if not STATE.exists():
            self.state["gelernt"] = [int(k) for k, v in read(OLD, {}).get("learned", {}).items() if v]
        self.spans, self.current, self.rounds, self.auto = None, 0, 0, True
        self.playing, self.job, self.glide, self.shown = False, 0, 0, None
        ck.style(CSS)
        self.window()
        self.open(self.state["sure"], self.state["vers"])
        GLib.timeout_add(80, self.tick)

    # ---------- layout ----------
    def button(self, name=None, icon=None, action=None, cls=None, tip=None, kind=Gtk.Button):
        item = kind()
        if icon:
            item.add(Gtk.Image.new_from_surface(ck.icon(icon, 20, (.11, .07, .03) if cls and "haupt" in cls else GOLD)))
        else:
            item.add(Gtk.Label(label=name))
        for part in (cls or "").split():
            item.get_style_context().add_class(part)
        if tip:
            item.set_tooltip_text(tip)
            item.get_accessible().set_name(tip)
        if action:
            item.connect("toggled" if kind is Gtk.ToggleButton else "clicked", action)
        return item

    def window(self):
        self.win = Gtk.ApplicationWindow(application=self, title="Quran")
        self.win.set_type_hint(Gdk.WindowTypeHint.DIALOG)
        geo = ck.monitor()
        self.win.set_default_size(min(1240, geo.width - 80), min(820, geo.height - 130))
        self.win.set_position(Gtk.WindowPosition.CENTER)
        self.win.connect("destroy", self.finish)
        self.win.connect("key-press-event", self.on_key)
        main = Gtk.Box()
        self.win.add(main)
        # Left: surahs
        side = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        side.set_size_request(292, -1)
        self.search = Gtk.Entry(placeholder_text="Search surah …", margin=14, margin_bottom=2)
        self.search.connect("changed", lambda *_: self.list.invalidate_filter())
        self.search.connect("activate", self.on_first)
        side.add(self.search)
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.list = Gtk.ListBox()
        self.list.get_style_context().add_class("liste")
        scroll.get_style_context().add_class("liste")
        self.checks = {}
        for s in self.suras:
            self.list.add(self.entry(s))
        self.list.set_filter_func(self.match)
        self.list.connect("row-activated", lambda _, row: self.choose(row.nr))
        scroll.add(self.list)
        side.pack_start(scroll, True, True, 0)
        main.add(side)
        main.add(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL))
        # Right: header, verses, controls
        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        main.pack_start(right, True, True, 0)
        self.head = Gtk.DrawingArea()
        self.head.set_size_request(-1, 118)
        self.head.connect("draw", self.on_head)
        layer = Gtk.Overlay()
        layer.add(self.head)
        tools = Gtk.Box(spacing=6, halign=Gtk.Align.END, valign=Gtk.Align.START, margin=12)
        self.learned = self.button("MEMORIZED", action=self.on_learned, kind=Gtk.ToggleButton, tip="Mark surah as memorized")
        german = self.button("TRANSLATION", action=self.on_german, kind=Gtk.ToggleButton, tip="Show translation")
        german.set_active(self.state["translation"])
        hide = self.button(icon="eye", action=self.on_hide, kind=Gtk.ToggleButton,
                           tip="Hide the text for memorizing. Hover a verse to peek.")
        for item in (self.button("A−", action=lambda *_: self.size(-3), tip="Smaller text"),
                     self.button("A+", action=lambda *_: self.size(3), tip="Larger text"), german, hide, self.learned,
                     self.button(icon="close", action=lambda *_: self.win.close(), tip="Close")):
            tools.add(item)
        layer.add_overlay(tools)
        right.add(layer)
        self.scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.scroll.get_style_context().add_class("leser")
        self.scroll.connect("scroll-event", self.on_user_scroll)
        self.verses = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        self.verses.connect("row-activated", lambda _, row: self.play(row.nr))
        self.scroll.add(self.verses)
        right.pack_start(self.scroll, True, True, 0)
        self.wordbox = Gtk.Box(spacing=20, halign=Gtk.Align.CENTER, margin=8)
        self.wordbox.set_direction(Gtk.TextDirection.RTL)
        self.wordroll = Gtk.ScrolledWindow(vscrollbar_policy=Gtk.PolicyType.NEVER)
        self.wordroll.add(self.wordbox)
        self.wordroll.set_no_show_all(True)
        right.add(self.wordroll)
        right.add(self.controls())
        self.size_css = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), self.size_css, 910)
        self.size(0)
        for item in (self.first, self.last, self.times):
            item.set_width_chars(3)
        self.win.show_all()
        self.main.grab_focus()

    def entry(self, s):
        row = Gtk.ListBoxRow()
        row.nr, row.find = s["nr"], plain(s["name"]) + "|" + plain(s["ar"]) + "|" + str(s["nr"])
        box = Gtk.Box(spacing=11)
        texts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        for box_, value, cls, end in ((box, f"{s['nr']:03}", "nr", False), (texts, s["name"], "sure", False),
                                      (texts, f"{s['ort'].upper()} · {len(s['verse'])} VERSES", "ort", False)):
            item = Gtk.Label(label=value, xalign=0)
            item.get_style_context().add_class(cls)
            box_.add(item)
        box.pack_start(texts, True, True, 0)
        arabic = Gtk.Label(label=s["ar"].replace("سُورَةُ ", ""))
        arabic.get_style_context().add_class("arliste")
        box.pack_end(arabic, False, False, 0)
        check = Gtk.Label(label="✓" if s["nr"] in self.state["gelernt"] else " ")
        check.get_style_context().add_class("haken")
        self.checks[s["nr"]] = check
        box.pack_end(check, False, False, 0)
        row.add(box)
        return row

    def controls(self):
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin=16, margin_top=8)
        line = Gtk.Box(spacing=12)
        self.now, self.total = Gtk.Label(label="0:00"), Gtk.Label(label="0:00")
        self.bar = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 1, .001)
        self.bar.set_draw_value(False)
        self.bar.connect("change-value", self.on_seek)
        for item in (self.now, self.total):
            item.get_style_context().add_class("zeit")
        line.add(self.now)
        line.pack_start(self.bar, True, True, 0)
        line.add(self.total)
        outer.add(line)
        row = Gtk.Box(spacing=8)
        self.reader = Gtk.ComboBoxText()
        for number, name, _ in READERS:
            self.reader.append(str(number), name)
        self.reader.set_active_id(str(self.state["leser"]))
        self.reader.connect("changed", self.on_reader)
        row.add(self.reader)
        self.speed = Gtk.ComboBoxText()
        for value in ("0.7", "0.85", "1.0", "1.15", "1.3"):
            self.speed.append(value, value + "×")
        self.speed.set_active_id("1.0")
        self.speed.connect("changed", lambda w: self.player.send("set_property", "speed", float(w.get_active_id())))
        middle = Gtk.Box(spacing=8)
        middle.add(self.button(icon="prev", action=lambda *_: self.step(-1), tip="Previous verse"))
        self.main = self.button(icon="play", action=lambda *_: self.toggle(), cls="haupt play", tip="Play or pause")
        middle.add(self.main)
        middle.add(self.button(icon="next", action=lambda *_: self.step(1), tip="Next verse"))
        line.pack_start(middle, False, False, 0)
        line.reorder_child(middle, 0)
        line.add(self.speed)
        self.last, self.first = (Gtk.SpinButton.new_with_range(1, 1, 1) for _ in range(2))
        self.times = Gtk.SpinButton.new_with_range(1, 99, 1)
        self.times.set_value(3)
        self.times.set_tooltip_text("How many times")
        for item in (self.first, self.last):
            item.connect("value-changed", self.on_range)
        self.mode = Gtk.ComboBoxText()
        for value in REPEAT:
            self.mode.append(value, {"OFF": "No repeat", "VERSE": "Repeat verse",
                                     "RANGE": "Repeat range"}[value])
        self.mode.set_active(0)
        self.mode.connect("changed", lambda *_: (setattr(self, "rounds", 0), self.times.set_sensitive(
            self.mode.get_active() > 0)))
        self.times.set_sensitive(False)
        for item in (self.times, self.mode, self.last, Gtk.Label(label="–"), self.first, Gtk.Label(label="VERSE")):
            row.pack_end(item, False, False, 0)
        outer.add(row)
        self.info = Gtk.Label(xalign=.5)
        self.info.get_style_context().add_class("leise")
        outer.add(self.info)
        return outer

    # ---------- surah ----------
    def match(self, row):
        return plain(self.search.get_text()) in row.find

    def on_first(self, *_):
        row = next((r for r in self.list.get_children() if self.match(r)), None)
        if row:
            self.choose(row.nr)

    def choose(self, nr):
        if nr != self.sura["nr"]:
            self.stop()
            self.open(nr, 1)

    def open(self, nr, verse=1):
        self.sura = self.suras[nr - 1]
        count = len(self.sura["verse"])
        self.spans, self.current, self.rounds = None, 0, 0
        for child in self.verses.get_children():
            child.destroy()
        for i, (arabic, german) in enumerate(self.sura["verse"], 1):
            row = Gtk.ListBoxRow()
            row.nr = i
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7)
            text = Gtk.Label(label=f"{arabic} ﴿{str(i).translate(ck.DIGITS)}﴾", xalign=1, wrap=True, justify=Gtk.Justification.RIGHT)
            text.get_style_context().add_class("vers")
            text.set_direction(Gtk.TextDirection.RTL)
            text.set_xalign(0)
            foot = Gtk.Box(spacing=14)
            number = Gtk.Label(label=f"{nr}:{i}", yalign=0)
            number.get_style_context().add_class("versnr")
            meaning = Gtk.Label(label=german, xalign=0, wrap=True)
            meaning.get_style_context().add_class("translation")
            meaning.set_no_show_all(True)
            meaning.set_visible(self.state["translation"])
            row.meaning = meaning
            foot.add(number)
            foot.pack_start(meaning, True, True, 0)
            box.add(text)
            box.add(foot)
            row.add(box)
            self.verses.add(row)
        self.verses.show_all()
        self.shown = None
        for item in (self.first, self.last):
            item.handler_block_by_func(self.on_range)
            item.set_range(1, count)
        self.first.set_value(1)
        self.last.set_value(count)
        for item in (self.first, self.last):
            item.handler_unblock_by_func(self.on_range)
        self.on_range()
        self.learned.handler_block_by_func(self.on_learned)
        self.learned.set_active(nr in self.state["gelernt"])
        self.learned.handler_unblock_by_func(self.on_learned)
        for row in self.list.get_children():
            if row.nr == nr:
                self.list.select_row(row)
                GLib.timeout_add(60, self.reveal, row)
        self.state["sure"] = nr
        self.info.set_text("Click a verse to start there. Space pauses.")
        self.head.queue_draw()
        self.scroll.get_vadjustment().set_value(0)
        self.mark(min(verse, count), move=verse > 1)
        self.save()

    def reveal(self, row):
        found = row.translate_coordinates(self.list, 0, 0)
        if found:
            view = self.list.get_parent().get_vadjustment() if hasattr(self.list.get_parent(), "get_vadjustment") else None
            if view:
                view.set_value(max(0, found[1] - view.get_page_size() / 3))
        return False

    def save(self):
        write(STATE, self.state)

    def on_learned(self, item):
        nr, done = self.sura["nr"], set(self.state["gelernt"])
        done.add(nr) if item.get_active() else done.discard(nr)
        self.state["gelernt"] = sorted(done)
        self.checks[nr].set_text("✓" if item.get_active() else " ")
        self.head.queue_draw()
        self.save()

    def on_german(self, item):
        self.state["translation"] = item.get_active()
        if hasattr(self, "verses"):
            for row in self.verses.get_children():
                row.meaning.set_visible(item.get_active())

    def on_hide(self, item):
        style = self.verses.get_style_context()
        style.add_class("verdeckt") if item.get_active() else style.remove_class("verdeckt")

    def size(self, step):
        self.state["groesse"] = max(20, min(64, self.state["groesse"] + step))
        self.size_css.load_from_data(f".vers {{font-size:{self.state['groesse']}px}}".encode())

    def on_range(self, changed=None):
        lo, hi = self.first.get_value_as_int(), self.last.get_value_as_int()
        if lo > hi:
            (self.last if changed is self.first else self.first).set_value(lo if changed is self.first else hi)
            return
        self.rounds = 0
        for row in self.verses.get_children():
            style = row.get_style_context()
            style.remove_class("aussen") if lo <= row.nr <= hi else style.add_class("aussen")

    # ---------- audio ----------
    def on_reader(self, item):
        self.state["leser"] = int(item.get_active_id())
        was, verse = self.playing, self.current
        self.stop()
        self.spans = None
        self.save()
        if was:
            self.play(verse)

    def source(self):
        """Files and addresses for the current surah."""
        nr, reader = self.sura["nr"], self.state["leser"]
        folder = next(f for i, _, f in READERS if i == reader)
        audio = STORE / str(reader) / f"{nr:03}.mp3"
        if not audio.exists() and reader == 123 and (LOCAL / "suren" / f"{nr:03}.mp3").exists():
            audio = LOCAL / "suren" / f"{nr:03}.mp3"
        return (audio, f"https://cdn.mp3quran.net/audio/{folder}/{nr:03}.mp3",
                STORE / str(reader) / f"{nr:03}.json",
                f"https://www.mp3quran.net/api/v3/ayat_timing?surah={nr}&read={reader}")

    def play(self, verse=None):
        verse = max(self.first.get_value_as_int(), min(self.last.get_value_as_int(), verse or self.current or 1))
        if self.spans is not None and self.player.props.get("idle-active") is False:
            self.jump(verse)
            self.player.send("set_property", "pause", False)
            return
        self.job += 1
        job, count, source = self.job, len(self.sura["verse"]), self.source()
        self.info.set_text("Loading …")
        self.set_playing(True)
        self.mark(verse)

        def work():
            audio, url, times, timeurl = source
            try:
                if not times.exists():
                    with fetch(timeurl) as reply:
                        entries = json.load(reply)
                    write(times, entries)
                spans = starts(json.loads(times.read_text()), count)
                error = None if audio.exists() else self.probe(url)
            except (OSError, ValueError, KeyError) as problem:
                spans, error = None, problem
            GLib.idle_add(ready, spans, error)
            if not error and not audio.exists():
                self.keep(url, audio, job)

        def ready(spans, error):
            if job != self.job:
                return False
            if error:
                self.set_playing(False)
                self.info.set_text("No connection. Surahs you already played work offline.")
                return False
            try:
                self.player.ensure()
            except OSError as problem:
                self.set_playing(False)
                self.info.set_text(str(problem))
                return False
            self.spans = spans or []
            begin = self.spans[verse - 1][0] if self.spans else 0
            if verse == 1:
                begin = 0
            self.goal = (begin, time.monotonic())
            self.player.send("set_property", "speed", float(self.speed.get_active_id()))
            self.player.send("set_property", "pause", False)
            self.player.send("loadfile", str(source[0]) if source[0].exists() else source[1], "replace", -1,
                             {"start": f"{begin:.3f}"})
            self.info.set_text("" if self.spans else "No verse timing for this reciter here.")
            return False
        threading.Thread(target=work, daemon=True).start()

    @staticmethod
    def probe(url):
        with fetch(url, 12) as reply:
            return None if reply.status == 200 else ValueError(reply.status)

    def keep(self, url, target, job):
        """Save while listening."""
        part = target.with_suffix(f".{job}.part")
        try:
            part.parent.mkdir(parents=True, exist_ok=True)
            with fetch(url) as reply, part.open("wb") as out:
                size = int(reply.headers.get("Content-Length") or 0)
                while job == self.job and (block := reply.read(262144)):
                    out.write(block)
            if size and part.stat().st_size == size:
                os.replace(part, target)
        except OSError:
            pass
        finally:
            part.unlink(missing_ok=True)

    def jump(self, verse):
        if self.spans:
            begin = self.spans[verse - 1][0]
            self.goal = (begin, time.monotonic())
            self.player.send("seek", begin, "absolute+exact")
        self.auto = True
        self.mark(verse)

    def toggle(self):
        if self.player.props.get("idle-active") is False and self.spans is not None:
            self.player.send("set_property", "pause", not self.player.props.get("pause"))
        elif not self.playing:
            self.play(self.current)

    def step(self, step):
        verse = max(self.first.get_value_as_int(), min(self.last.get_value_as_int(), self.current + step))
        self.rounds = 0
        if self.playing or self.player.props.get("idle-active") is False:
            self.jump(verse)
        else:
            self.mark(verse)

    def stop(self):
        self.job += 1
        self.player.send("stop")
        self.player.props["idle-active"] = True
        self.set_playing(False)

    def set_playing(self, state):
        if state != self.playing:
            self.playing = state
            image = self.main.get_child()
            image.set_from_surface(ck.icon("pause" if state else "play", 20, (.11, .07, .03)))

    def on_seek(self, _, __, value):
        length = self.player.props.get("duration")
        if length:
            self.goal = (value * length, time.monotonic())
            self.player.send("seek", value * length, "absolute")
        return False

    def tick(self):
        props = self.player.props
        if not props or props.get("idle-active") is not False:
            if self.playing and props.get("idle-active") and self.spans is not None \
                    and time.monotonic() - self.goal[1] > 2:
                self.set_playing(False)
            return True
        self.set_playing(not props.get("pause"))
        position, length = props.get("time-pos"), props.get("duration")
        if position is None:
            return True
        if length:
            self.bar.set_value(position / length)
            self.now.set_text(f"{int(position) // 60}:{int(position) % 60:02}")
            self.total.set_text(f"{int(length) // 60}:{int(length) % 60:02}")
        # After a jump, wait until the player is really there.
        if abs(position - self.goal[0]) > 1.5 and time.monotonic() - self.goal[1] < 1.2:
            return True
        if self.spans:
            self.follow(position)
        return True

    def follow(self, position):
        lo, hi = self.first.get_value_as_int(), self.last.get_value_as_int()
        mode, wanted = self.mode.get_active_id(), self.times.get_value_as_int()
        verse = max([i for i, (a, _) in enumerate(self.spans, 1) if a <= position + .02], default=1)
        ended = position >= self.spans[-1][1] - .05
        if mode == "VERSE" and (verse > self.current or (ended and self.current == len(self.spans))) and self.playing:
            self.rounds += 1
            if self.rounds < wanted:
                self.jump(self.current)
                self.info.set_text(f"Verse {self.current}: round {self.rounds + 1} of {wanted}")
                return
            self.rounds = 0
        if (verse > hi or (ended and hi == len(self.spans))) and self.playing:
            if mode == "RANGE" and self.rounds + 1 < wanted:
                self.rounds += 1
                self.info.set_text(f"Range {lo}–{hi}: round {self.rounds + 1} of {wanted}")
                self.jump(lo)
                return
            self.player.send("set_property", "pause", True)
            self.rounds = 0
            self.jump(lo)
            self.info.set_text("Done. مَا شَاءَ ٱللَّٰه")
            return
        if verse != self.current and lo <= verse <= hi:
            self.mark(verse)

    # ---------- display ----------
    def mark(self, verse, move=True):
        self.current = verse
        self.state["vers"] = verse
        rows = self.verses.get_children()
        if self.shown and self.shown in rows:
            self.shown.get_style_context().remove_class("now")
        self.shown = rows[verse - 1]
        self.shown.get_style_context().add_class("now")
        self.show_words(verse)
        self.head.queue_draw()
        if move and self.auto:
            GLib.timeout_add(40, self.center, self.shown)

    def center(self, row):
        if row is not self.shown:
            return False
        view, box = self.scroll.get_vadjustment(), row.get_allocation()
        goal = box.y + box.height / 2 - view.get_page_size() / 2
        goal = max(0, min(view.get_upper() - view.get_page_size(), goal))
        begin, since = view.get_value(), time.monotonic()
        self.glide += 1
        mine = self.glide

        def move():
            if mine != self.glide:
                return False
            p = (time.monotonic() - since) / .55
            view.set_value(begin + (goal - begin) * ck.ease(p))
            return p < 1
        GLib.timeout_add(16, move)
        return False

    def on_user_scroll(self, *_):
        """Do not fight the user's own scrolling."""
        self.glide += 1
        self.auto = False
        self.wait = getattr(self, "wait", 0) + 1
        mine = self.wait
        GLib.timeout_add_seconds(6, lambda: (setattr(self, "auto", self.auto or mine == self.wait), False)[1])
        return False

    def show_words(self, verse):
        for child in self.wordbox.get_children():
            child.destroy()
        entry = self.words.get(str(self.sura["nr"]), [])
        words = entry[verse - 1]["words"] if len(entry) >= verse else []
        for word in words:
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            for value, cls in ((word["ar"], "wort"), (word["de"], "wortde")):
                item = Gtk.Label(label=value)
                item.get_style_context().add_class(cls)
                box.add(item)
            box.show_all()
            self.wordbox.add(box)
        self.wordbox.show()
        self.wordroll.set_visible(bool(words))

    def on_head(self, area, c):
        w, h = area.get_allocated_width(), area.get_allocated_height()
        shade = cairo.LinearGradient(0, 0, 0, h)
        shade.add_color_stop_rgb(0, .11, .076, .04)
        shade.add_color_stop_rgb(1, .055, .039, .024)
        c.set_source(shade)
        c.paint()
        for n in range(7):  # Eight-point star pattern
            x, size = 40 + n * 92, 30
            c.save()
            c.translate(x, h / 2)
            c.set_source_rgba(*GOLD, .10 * (1 - n / 7))
            c.set_line_width(1.2)
            for turn in (0, math.pi / 4):
                c.save()
                c.rotate(turn)
                c.rectangle(-size, -size, 2 * size, 2 * size)
                c.stroke()
                c.restore()
            c.restore()
        s = self.sura
        ck.text(c, s["name"].upper(), 28, 38, 22, PALE, spacing=3, weight="ExtraBold")
        ck.text(c, f"SURAH {s['nr']}  ·  {s['ort'].upper()}  ·  VERSE {self.current} OF {len(s['verse'])}",
                28, 68, 12, SAND, spacing=1.5)
        done = len(self.state["gelernt"])
        ck.text(c, f"{done} OF 114 MEMORIZED", 28, 92, 10, SAND, .8, spacing=1.5)
        if s["nr"] not in (1, 9):
            ck.text(c, self.suras[0]["verse"][0][0], w - 26, 90, 25, GOLD, 1, 1, font=ck.ARAB, weight="")
        c.set_source_rgba(*GOLD, .25)
        c.rectangle(0, h - 1, w, 1)
        c.fill()
        c.set_source_rgb(*GOLD)
        c.rectangle(0, h - 2, w * self.current / len(s["verse"]), 2)
        c.fill()

    # ---------- keys and exit ----------
    def on_key(self, _, event):
        name = Gdk.keyval_name(event.keyval)
        if self.search.has_focus() and name != "Escape":
            return False
        if name == "Escape":
            if self.search.get_text():
                self.search.set_text("")
            else:
                self.win.close()
        elif name == "space":
            self.toggle()
        elif name in ("slash", "f"):
            self.search.grab_focus()
        elif name in ("Up", "Left"):
            self.step(-1)
        elif name in ("Down", "Right"):
            self.step(1)
        else:
            return False
        return True

    def finish(self, *_):
        self.job += 1
        self.save()
        self.player.quit()


if __name__ == "__main__":
    GLib.set_prgname("quran.py")
    app = Quran()
    ck.on_term(app.quit)
    sys.exit(app.run([sys.argv[0]]))
