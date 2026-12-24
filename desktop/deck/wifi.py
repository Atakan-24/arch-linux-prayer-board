"""Wi-Fi: a large window with radar, network list and inline password field.

DM_WIFI_DEMO=1 shows invented networks, for tests and screenshots.
"""
import math
import os
import random
import subprocess
import sys
import threading
import time
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import cockpit as ck  # noqa: E402
from cockpit import GOLD, PALE, RED, SAND, Gdk, GLib, Gtk, cairo  # noqa: E402

W, H = 1080, 720
LIST_X, LIST_Y, LIST_W, LIST_H = 470, 138, 580, 474
ROW, OPEN = 62, 128
ck.ICONS.update(key="M8 15a4 4 0 1 1 3-3l9-9M16 7l3 3", trash="M5 7h14M9 7V4h6v3M7 7l1 13h8l1-13",
                unlink="M9 15l6-6M8 8l-3 3a4 4 0 0 0 6 6M16 16l3-3a4 4 0 0 0-6-6")


class Demo:
    """Invented networks."""

    def __init__(self, changed):
        self.changed, self.on, self.active = changed, True, "Desert-5G"
        self.saved = {"Desert-5G", "Oasis"}
        self.names = [("Desert-5G", 92, True, "5 GHz"), ("Oasis", 71, True, "2.4 GHz"), ("Cafe Nile", 58, False, "2.4 GHz"),
                      ("Falcon Net", 47, True, "5 GHz"), ("Cairo Guest", 39, False, "2.4 GHz"),
                      ("Sirius", 31, True, "5 GHz"), ("Dune 7", 22, True, "2.4 GHz"), ("Caravan", 14, True, "2.4 GHz")]

    def networks(self):
        return [dict(name=n, signal=max(4, s + random.randint(-2, 2)), secure=k, band=b, active=n == self.active,
                     saved=n in self.saved) for n, s, k, b in self.names] if self.on else []

    def enabled(self):
        return self.on

    def enable(self, on):
        self.on = on
        self.changed()

    def details(self):
        return "192.168.1.24" if self.active else ""

    def traffic(self):
        return int(time.monotonic() * 9e5 + 4e5 * math.sin(time.monotonic()))

    def scan(self):
        self.changed()

    def connect(self, name, password, done):
        def finish():
            good = name in self.saved or password in ("", "desert123")
            if good:
                self.active = name
                self.saved.add(name)
            done(good)
            return False
        GLib.timeout_add(2200, finish)

    def disconnect(self):
        self.active = ""
        self.changed()

    def forget(self, name):
        self.saved.discard(name)
        if self.active == name:
            self.active = ""
        self.changed()


class Manager:
    """Real Wi-Fi through NetworkManager."""

    def __init__(self, changed):
        import gi
        gi.require_version("NM", "1.0")
        from gi.repository import NM
        self.NM, self.changed = NM, changed
        self.client = NM.Client.new(None)
        self.device = next((d for d in self.client.get_devices() if isinstance(d, NM.DeviceWifi)), None)
        self.client.connect("notify::wireless-enabled", lambda *_: changed())
        if self.device:
            for name in ("access-point-added", "access-point-removed", "state-changed"):
                self.device.connect(name, lambda *_: changed())

    def name(self, ap):
        ssid = ap.get_ssid()
        return self.NM.utils_ssid_to_utf8(ssid.get_data()) if ssid else ""

    def networks(self):
        if not self.device or not self.enabled():
            return []
        current, best = self.device.get_active_access_point(), {}
        for ap in self.device.get_access_points():
            name = self.name(ap)
            if not name:
                continue
            active = bool(current and current.get_path() == ap.get_path())
            entry = dict(name=name, signal=ap.get_strength(), active=active, saved=self.profile(ap) is not None,
                         secure=bool(ap.get_flags() & 1 or ap.get_rsn_flags() or ap.get_wpa_flags()),
                         band="2.4 GHz" if ap.get_frequency() < 3000 else "5 GHz" if ap.get_frequency() < 5925 else "6 GHz")
            old = best.get(name)
            if not old or (active, entry["signal"]) > (old["active"], old["signal"]):
                best[name] = entry
        return list(best.values())

    def profile(self, ap):
        return next((c for c in self.client.get_connections()
                     if c.get_setting_wireless() and ap.connection_valid(c) and self.device.connection_valid(c)), None)

    def profile_named(self, name):
        for ap in self.device.get_access_points() if self.device else []:
            if self.name(ap) == name and self.profile(ap):
                return self.profile(ap)
        return None

    def enabled(self):
        return self.client.wireless_get_enabled()

    def enable(self, on):
        ck.run("nmcli", "radio", "wifi", "on" if on else "off")

    def details(self):
        config = self.device and self.device.get_ip4_config()
        addresses = config.get_addresses() if config else []
        return addresses[0].get_address() if addresses else ""

    def traffic(self):
        for line in Path("/proc/net/dev").read_text().splitlines()[2:]:
            name, rest = line.split(":")
            if self.device and name.strip() == self.device.get_iface():
                values = rest.split()
                return int(values[0]) + int(values[8])
        return 0

    def scan(self):
        if self.device and self.enabled():
            self.device.request_scan_async(None, None, None)

    def connect(self, name, password, done):
        known = self.profile_named(name)
        command = ["nmcli", "--wait", "25"]
        if known and not password:
            command += ["connection", "up", "uuid", known.get_uuid(), "ifname", self.device.get_iface()]
        else:
            command += ["--ask", "device", "wifi", "connect", name, "ifname", self.device.get_iface()]

        def work():
            # The password goes through stdin, never the command line, where any process could read it.
            try:
                good = subprocess.run(command, input=password + "\n", text=True, stdout=subprocess.DEVNULL,
                                      stderr=subprocess.DEVNULL, timeout=35).returncode == 0
            except (OSError, subprocess.TimeoutExpired):
                good = False
            GLib.idle_add(lambda: (done(good), False)[1])
        threading.Thread(target=work, daemon=True).start()

    def disconnect(self):
        if self.device:
            self.device.disconnect_async(None, None)

    def forget(self, name):
        known = self.profile_named(name)
        if known:
            known.delete_async(None, None)


class Row:
    def __init__(self, info, born):
        self.info, self.born = info, born
        self.hover, self.y, self.height, self.bars = 0.0, None, float(ROW), 0.0


class Window(Gtk.Window):
    def __init__(self):
        super().__init__(title="WIFI")
        ck.style(b"window {background:transparent} entry {font-size:15px;min-height:26px}")
        ck.rgba_window(self)
        self.set_decorated(False)
        self.set_resizable(False)
        self.set_type_hint(Gdk.WindowTypeHint.DIALOG)
        self.set_default_size(W, H)
        self.set_position(Gtk.WindowPosition.CENTER)
        layer = Gtk.Overlay()
        self.add(layer)
        self.area = Gtk.DrawingArea()
        self.area.set_size_request(W, H)
        self.area.add_events(Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.BUTTON_PRESS_MASK
                             | Gdk.EventMask.LEAVE_NOTIFY_MASK | Gdk.EventMask.SCROLL_MASK)
        layer.add(self.area)
        self.fixed = Gtk.Fixed()
        layer.add_overlay(self.fixed)
        layer.set_overlay_pass_through(self.fixed, True)
        self.entry = Gtk.Entry(visibility=False, placeholder_text="Password", input_purpose=Gtk.InputPurpose.PASSWORD)
        self.entry.set_size_request(300, -1)
        self.entry.set_no_show_all(True)
        self.entry.connect("activate", lambda *_: self.join())
        self.fixed.put(self.entry, 0, 0)
        self.rows, self.open, self.pick, self.scroll = [], None, -1, 0.0
        self.pointer, self.zones, self.busy, self.armed = (-1, -1), [], None, 0.0
        self.message, self.bad, self.scanning = "", False, 0.0
        self.start = self.stamp = time.monotonic()
        self.dots, self.flow, self.last = {}, [0.0] * 44, (0, time.monotonic())
        try:
            self.net = (Demo if os.environ.get("DM_WIFI_DEMO") else Manager)(self.refresh)
        except (ImportError, ValueError, GLib.Error) as error:
            self.net, self.message, self.bad = Demo(self.refresh), f"NetworkManager does not answer: {error}", True
            self.net.on, self.net.active = False, ""
        self.area.connect("draw", self.on_draw)
        self.area.connect("motion-notify-event", self.on_move)
        self.area.connect("leave-notify-event", lambda *_: setattr(self, "pointer", (-1, -1)))
        self.area.connect("button-press-event", self.on_click)
        self.area.connect("scroll-event", self.on_scroll)
        self.connect("key-press-event", self.on_key)
        self.connect("destroy", Gtk.main_quit)
        self.refresh()
        self.search()
        GLib.timeout_add(1000, self.second)
        GLib.timeout_add_seconds(15, lambda: (self.net.scan(), True)[1])
        self.show_all()
        self.area.add_tick_callback(self.tick)

    # ---------- data ----------
    def refresh(self, *_):
        now, have = time.monotonic(), {r.info["name"]: r for r in self.rows}
        found = sorted(self.net.networks(), key=lambda n: (not n["active"], not n["saved"], -n["signal"], n["name"]))
        rows, new = [], 0
        for info in found:
            row = have.get(info["name"])
            if row:
                row.info = info
            else:
                row = Row(info, now + .05 * new)
                new += 1
            rows.append(row)
        self.rows = rows
        if self.open not in {r.info["name"] for r in rows}:
            self.expand(None)

    def second(self):
        total, now = self.net.traffic(), time.monotonic()
        if self.last[0]:
            self.flow = self.flow[1:] + [max(0, total - self.last[0]) / max(.1, now - self.last[1])]
        self.last = (total, now)
        self.refresh()
        return True

    def search(self):
        self.scanning = time.monotonic()
        self.net.scan()

    def current(self):
        return next((r.info for r in self.rows if r.info["active"]), None)

    # ---------- actions ----------
    def expand(self, name, password=False):
        self.open, self.armed = name, 0.0
        self.entry.set_text("")
        self.entry.set_visibility(False)
        self.asking = bool(name) and password
        self.entry.set_visible(self.asking)
        if self.asking:
            self.entry.grab_focus()

    def press(self, info):
        if self.busy:
            return
        self.bad, self.message = False, ""
        if self.open == info["name"]:
            self.expand(None)
        elif info["active"]:
            self.expand(info["name"])
        elif info["saved"] or not info["secure"]:
            self.expand(None)
            self.join(info["name"])
        else:
            self.expand(info["name"], True)

    def join(self, name=None):
        name, password = name or self.open, self.entry.get_text()
        if self.busy or not name or (self.asking and len(password) < 8):
            if self.asking and not self.busy:
                self.bad, self.message = True, "A Wi-Fi password has at least 8 characters."
            return
        self.busy, self.bad, self.message = name, False, f"Connecting to {name} …"

        def done(good):
            self.busy, self.bad = None, not good
            if good:
                self.message = f"Connected to {name}."
                self.expand(None)
            else:
                self.message = "That did not work. Check the password and try again."
                self.expand(name, True)
            self.refresh()
        self.net.connect(name, password, done)

    def forget(self, name):
        if time.monotonic() - self.armed > 4:
            self.armed = time.monotonic()
            return
        self.net.forget(name)
        self.expand(None)
        self.message = f"{name} forgotten."

    # ---------- mouse and keys ----------
    def hit(self, x, y):
        for zone in reversed(self.zones):
            zx, zy, zw, zh = zone[:4]
            if zx <= x < zx + zw and zy <= y < zy + zh:
                return zone
        return None

    def on_move(self, _, event):
        self.pointer = (event.x, event.y)
        zone = self.hit(*self.pointer)
        self.pick = zone[5] if zone and len(zone) > 5 else -1
        hand = "pointer" if zone else "default"
        self.area.get_window().set_cursor(Gdk.Cursor.new_from_name(self.get_display(), hand))

    def on_click(self, _, event):
        if event.type != Gdk.EventType.BUTTON_PRESS:
            return True
        zone = self.hit(event.x, event.y)
        if zone:
            zone[4]()
        elif event.y < 110:
            self.begin_move_drag(event.button, int(event.x_root), int(event.y_root), event.time)
        return True

    def on_scroll(self, _, event):
        step = {Gdk.ScrollDirection.UP: -1, Gdk.ScrollDirection.DOWN: 1}.get(event.direction, 0)
        self.scroll = max(0, min(self.scroll + step * 70, max(0, self.length() - LIST_H)))

    def on_key(self, _, event):
        name = Gdk.keyval_name(event.keyval)
        if name == "Escape":
            self.expand(None) if self.open else self.destroy()
        elif name in ("Up", "Down") and self.rows:
            self.pick = max(0, min(len(self.rows) - 1, self.pick + (1 if name == "Down" else -1)))
        elif name in ("Return", "KP_Enter") and not self.entry.has_focus() and 0 <= self.pick < len(self.rows):
            self.press(self.rows[self.pick].info)
        else:
            return False
        return True

    def length(self):
        return sum(OPEN if r.info["name"] == self.open else ROW for r in self.rows)

    def tick(self, *_):
        now = time.monotonic()
        dt, self.stamp = min(.05, now - self.stamp), now
        y = 0.0
        for i, row in enumerate(self.rows):
            goal = OPEN if row.info["name"] == self.open else ROW
            row.height += (goal - row.height) * min(1, dt * 14)
            row.y = y if row.y is None else row.y + (y - row.y) * min(1, dt * 11)
            row.hover += ((1.0 if i == self.pick else 0.0) - row.hover) * min(1, dt * 13)
            row.bars += (row.info["signal"] / 100 - row.bars) * min(1, dt * 4)
            y += goal
        self.area.queue_draw()
        return True

    # ---------- drawing ----------
    def button(self, c, x, y, w, h, name, action, icon=None, strong=False, color=None):
        over = self.pointer[0] >= x and self.pointer[0] < x + w and y <= self.pointer[1] < y + h
        if strong:
            ck.cut(c, x, y, w, h, 9)
            c.set_source_rgb(*(PALE if over else GOLD))
            c.fill()
        else:
            ck.panel(c, x, y, w, h, 9, .9 if over else .12, edge=color)
        ink = (.11, .07, .03) if strong else color or (PALE if over else GOLD)
        left = x + w / 2
        if icon:
            c.set_source_surface(ck.icon(icon, 18, ink), round(x + (12 if name else (w - 18) / 2)), round(y + (h - 18) / 2))
            c.paint()
            left += 11
        ck.text(c, name, left, y + h / 2, 11.5, ink, 1, .5, spacing=1.2)
        self.zones.append((x, y, w, h, action))

    def on_draw(self, _, c):
        now = time.monotonic()
        age = now - self.start
        self.zones = []
        ck.clear(c)
        grow = ck.ease(age / .35)
        c.save()
        c.translate(W / 2, H / 2)
        c.scale(.94 + .06 * grow, .94 + .06 * grow)
        c.translate(-W / 2, -H / 2)
        c.push_group()
        ck.panel(c, 1, 1, W - 2, H - 2, 28, .15, (.04, .028, .017, .97))
        self.radar(c, now, age)
        self.status(c, now)
        c.set_source_rgba(*GOLD, .16)
        c.rectangle(440, 40, 1, H - 80)
        c.fill()
        self.head(c, age)
        self.list(c, now)
        self.foot(c, now)
        c.pop_group_to_source()
        c.paint_with_alpha(ck.clamp(age / .22))
        c.restore()
        return True

    def head(self, c, age):
        ck.text(c, ck.scramble("WIFI", age / .6), LIST_X, 58, 30, PALE, spacing=8, weight="ExtraBold")
        on = self.net.enabled()
        ck.text(c, f"{len(self.rows)} NETWORKS NEARBY" if on else "TURNED OFF", LIST_X + 2, 98, 11.5, SAND, spacing=2)
        x, y = 916, 42
        ck.panel(c, x, y, 66, 32, 9, .9 if on else .05)
        c.set_source_rgb(*(PALE if on else SAND))
        c.rectangle(x + (38 if on else 6), y + 6, 22, 20)
        c.fill()
        self.zones.append((x, y, 66, 32, lambda: (self.expand(None), self.net.enable(not on))))
        self.button(c, 1000, 42, 44, 32, "", self.destroy, "close")

    def radar(self, c, now, age):
        cx, cy, r = 226, 232, 160
        c.save()
        c.translate(cx, cy)
        for i in range(1, 5):
            c.set_source_rgba(*GOLD, .10 + .05 * i)
            c.set_line_width(1)
            c.arc(0, 0, r * i / 4 * ck.ease(age / .8), 0, 7)
            c.stroke()
        for turn in range(8):
            c.move_to(0, 0)
            c.line_to(math.cos(turn * math.pi / 4) * r, math.sin(turn * math.pi / 4) * r)
        c.set_source_rgba(*GOLD, .07)
        c.stroke()
        fast = now - self.scanning < 4 or self.busy
        self.angle = getattr(self, "angle", 0) + (.10 if fast else .028)
        if self.net.enabled():
            for i in range(26):
                a = self.angle - i * .035
                c.move_to(0, 0)
                c.arc(0, 0, r, a - .036, a)
                c.close_path()
                c.set_source_rgba(*GOLD, .26 * (1 - i / 26))
                c.fill()
        for row in self.rows:
            info = row.info
            seed = zlib.crc32(info["name"].encode())
            a = seed % 6283 / 1000
            d = r * (1.02 - row.bars * .82)
            lit = 1 - ((self.angle - a) % (2 * math.pi)) / (2 * math.pi)
            chosen = info["active"] or row.hover > .5 or self.busy == info["name"]
            x, y = math.cos(a) * d, math.sin(a) * d
            if chosen:
                wave = now * 1.1 % 1
                c.set_source_rgba(*PALE, .7 * (1 - wave))
                c.arc(x, y, 5 + 20 * wave, 0, 7)
                c.stroke()
            c.set_source_rgba(*(PALE if chosen else GOLD), 1 if chosen else .3 + .7 * lit ** 3)
            c.rectangle(x - 3.5, y - 3.5, 7, 7)
            c.fill()
            if chosen:
                ck.text(c, info["name"], x + (12 if x < 40 else -12), y, 11, PALE, 1, 0 if x < 40 else 1)
        c.restore()
        c.set_source_surface(ck.icon("wifi", 30, PALE), cx - 15, cy - 15)
        c.paint()

    def status(self, c, now):
        info, y = self.current(), 432
        ck.text(c, "CONNECTED TO" if info else "STATUS", 46, y, 10.5, SAND, spacing=2)
        ck.text(c, info["name"] if info else "Not connected", 46, y + 27, 23, PALE, width=360, weight="ExtraBold")
        if info:
            for i, (name, value) in enumerate((("SIGNAL", f"{info['signal']} %"), ("BAND", info["band"]),
                                               ("IP ADDRESS", self.net.details() or "…"))):
                x = 46 + (0, 88, 190)[i]
                ck.text(c, name, x, y + 64, 9.5, SAND, spacing=1.2)
                ck.text(c, value, x, y + 83, 14, GOLD)
        rate = self.flow[-1]
        ck.panel(c, 46, 542, 360, 74, 12, .05)
        ck.text(c, "RIGHT NOW", 60, 558, 9.5, SAND, spacing=1.2)
        ck.text(c, f"{rate / 1048576:.1f} MB/s" if rate > 1e6 else f"{rate / 1024:.0f} KB/s", 392, 558, 12, PALE, 1, 1)
        top = max(2e5, *self.flow)
        c.move_to(58, 608)
        for i, value in enumerate(self.flow):
            c.line_to(58 + i * 336 / 43, 608 - 36 * value / top)
        c.set_source_rgba(*GOLD, .9)
        c.set_line_width(1.6)
        c.stroke_preserve()
        c.line_to(394, 608)
        c.close_path()
        c.set_source_rgba(*GOLD, .12)
        c.fill()
        self.button(c, 46, 636, 172, 40, "DISCONNECT", self.net.disconnect if info else lambda: None, "unlink")
        self.button(c, 234, 636, 172, 40, "MORE", lambda: ck.run("nm-connection-editor"), "settings")

    def list(self, c, now):
        c.save()
        c.rectangle(LIST_X - 8, LIST_Y, LIST_W + 16, LIST_H)
        c.clip()
        if not self.rows:
            ck.text(c, "Scanning" + "." * int(now * 2 % 4) if self.net.enabled() else "Wi-Fi is off.",
                    LIST_X + LIST_W / 2, LIST_Y + 200, 17, SAND, 1, .5)
        self.scroll = max(0, min(self.scroll, max(0, self.length() - LIST_H)))
        for i, row in enumerate(self.rows):
            p = ck.ease((now - row.born) / .45)
            if p <= 0 or row.y is None:
                continue
            info = row.info
            x, y, h = LIST_X + (1 - p) * 70, LIST_Y + row.y - self.scroll, row.height - 7
            if y > LIST_Y + LIST_H or y + h < LIST_Y:
                continue
            joining = self.busy == info["name"]
            ck.panel(c, x, y, LIST_W, h, 12, .85 if info["active"] else max(row.hover * .6, .4 if joining else 0),
                     (.055, .039, .024, .9 * p))
            if joining:
                sweep = now * .8 % 1 * (LIST_W + 160) - 160
                c.save()
                ck.cut(c, x, y, LIST_W, h, 12)
                c.clip()
                light = cairo.LinearGradient(x + sweep, 0, x + sweep + 160, 0)
                light.add_color_stop_rgba(0, *GOLD, 0)
                light.add_color_stop_rgba(1, *PALE, .45)
                c.set_source(light)
                c.rectangle(x + sweep, y, 160, h)
                c.fill()
                c.restore()
            mid = y + (ROW - 7) / 2
            for k in range(5):
                tall = 6 + k * 4
                c.set_source_rgba(*(PALE if info["active"] else GOLD), 1 if row.bars * 5 > k + .25 else .18)
                c.rectangle(x + 18 + k * 7, mid + 11 - tall, 4, tall)
                c.fill()
            ck.text(c, ck.scramble(info["name"], (now - row.born) / .5), x + 68, mid - 8, 16.5,
                    PALE if info["active"] or row.hover > .4 else GOLD, p, width=330)
            note = "Connected" if info["active"] else "Connecting …" if joining else "Saved" if info["saved"] \
                else "Password needed" if info["secure"] else "Open, no password"
            ck.text(c, f"{note}  ·  {info['band']}", x + 68, mid + 13, 11, SAND, p, weight="Medium")
            c.set_source_surface(ck.icon("check" if info["active"] else "lock" if info["secure"] else "wifi", 20,
                                         PALE if info["active"] else SAND), round(x + LIST_W - 40), round(mid - 10))
            c.paint_with_alpha(p)
            top = max(y, LIST_Y)
            self.zones.append((x, top, LIST_W, min(y + ROW - 7, LIST_Y + LIST_H) - top,
                               lambda info=info: self.press(info), i))
            if info["name"] == self.open and row.height > OPEN - 8:
                self.actions(c, x, y + 62, info)
        c.restore()
        if self.length() > LIST_H:
            part = LIST_H / self.length()
            c.set_source_rgba(*GOLD, .5)
            c.rectangle(LIST_X + LIST_W + 10, LIST_Y + self.scroll * part, 3, LIST_H * part)
            c.fill()

    def actions(self, c, x, y, info):
        if self.asking:
            place = (round(x + 66), round(y))
            if getattr(self, "placed", None) != place:
                self.placed = place
                self.fixed.move(self.entry, *place)
            self.button(c, x + 374, y, 42, 42, "", lambda: self.entry.set_visibility(not self.entry.get_visibility()), "eye")
            self.button(c, x + 424, y, 138, 42, "CONNECT", self.join, strong=True)
        elif info["active"]:
            armed = time.monotonic() - self.armed < 4
            self.button(c, x + 66, y, 200, 42, "SURE?" if armed else "FORGET", lambda: self.forget(info["name"]),
                        "trash", color=RED if armed else None)
            self.button(c, x + 276, y, 200, 42, "DISCONNECT", lambda: (self.net.disconnect(), self.expand(None)), "unlink")

    def foot(self, c, now):
        self.button(c, LIST_X, 636, 190, 40, "SCAN AGAIN", self.search, "restart", strong=True)
        note = self.message or ("Scanning …" if now - self.scanning < 3 else "Click a network to connect.")
        ck.text(c, note, LIST_X + 210, 656, 12.5, RED if self.bad else GOLD, width=370, weight="Medium")


if __name__ == "__main__":
    guard = ck.toggle("wlan")
    window = Window()
    ck.on_term(window.destroy)
    Gtk.main()
