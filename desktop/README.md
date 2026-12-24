# Desert Matrix 2.0

A bspwm desktop for Arch Linux where the wallpaper is the desktop's own source code. Written in Python, GTK 3 and Cairo, no Electron, no web view.

[![Desert Matrix on Arch Linux](../docs/media/desktop-2/hero.gif)](https://atakan-24.github.io/arch-linux-prayer-board/desktop/)

[Watch the tour](https://atakan-24.github.io/arch-linux-prayer-board/desktop/) · [Download](https://github.com/Atakan-24/arch-linux-prayer-board/releases/tag/desert-matrix-v2.0.0) · [MCP server](#mcp-server-for-coding-agents)

## What is in it

- **Scenes** behind your windows: digit rain, code wall, code wall with the prayer countdown hidden in it, prayer orbit. Your own scenes are one Python file.
- **Six workspace transitions**: Arch tear, rain, code, gate, tiles, glitch. Or shuffle.
- **Themes**: gold, green, blue, red, violet, or three colors of your choice. Bars, menus and scenes switch together.
- **Bars and dock** with prayer times, workspaces, live CPU, RAM, network and disk.
- **Windows**: launcher, session menu, control center, Wi-Fi with a radar, lock screen.
- **Quran app** with all 114 surahs, verse tracking, repetition and a mode that hides the text.
- **Azan** at prayer times, silent until you add recordings.
- **Boot splash** for Plymouth and `dm-fetch`, an animated Arch logo for the terminal.
- **MCP server**, so a coding agent can theme and extend the desktop.

| Code wall with hidden prayer time | Prayer orbit |
|---|---|
| ![Code wall](../docs/media/desktop-2/code-prayer.png) | ![Prayer orbit](../docs/media/desktop-2/orbit.png) |

| Terminal, Neovim, btop | Quran |
|---|---|
| ![Apps](../docs/media/desktop-2/apps.png) | ![Quran](../docs/media/desktop-2/quran.png) |

| Wi-Fi | Lock screen |
|---|---|
| ![Wi-Fi](../docs/media/desktop-2/wifi.png) | ![Lock screen](../docs/media/desktop-2/lock.png) |

| Matrix green | A scene written through MCP |
|---|---|
| ![Green theme](../docs/media/desktop-2/theme-green.png) | ![Scene add-on](../docs/media/desktop-2/scene-addon.png) |

The networks in the Wi-Fi picture are invented demo names.

## Install

You need Arch Linux (or a derivative) with a running **bspwm** session on **X11**. Wayland does not work.

```sh
sudo pacman -S --needed bspwm picom python python-gobject python-cairo gtk3 libwnck3 librsvg libnm networkmanager \
  xdotool xorg-xprop xdg-user-dirs mpv ffmpeg curl libnotify maim slop xclip i3lock libxss ttf-jetbrains-mono
git clone --depth 1 https://github.com/Atakan-24/arch-linux-prayer-board.git
cd arch-linux-prayer-board/desktop
python3 install.py
desert-matrix city germany/berlin     # your country/city
desert-matrix start
```

Everything goes into your home folder, no root needed. Stop polybar first, or both bars overlap. Transitions need a running compositor such as picom.

Optional:

```sh
python3 install.py --autostart        # start with bspwm, your bspwmrc is backed up first
desert-matrix extras quran            # Quran text and translation from alquran.cloud
desert-matrix extras azan             # azan recordings from archive.org
sudo sh boot/install.sh               # Plymouth theme, prints the remaining manual steps
desert-matrix doctor                  # what is missing?
```

For the clock on the lock screen install `i3lock-color` from the AUR. Plain `i3lock` works and shows the picture without it.

**Update:** `git pull` and run `python3 install.py` again, then `desert-matrix restart`. Files you changed are kept as `*.mine`.

**Remove:** `python3 install.py --uninstall`. Settings stay in `~/.config/desert-matrix`.

## Use

| Where | What |
|---|---|
| Bottom left button | Next background, right click for all settings |
| Workspace numbers | Click to switch, `+` and `-` add or remove one |
| Dock | Click focuses or starts, right click opens the menu |
| Sound button | Scroll changes the volume |
| Bell | Azan on or off, right click for city, voice and volume |

Commands: `desert-matrix start|stop|restart|status|logs|settings`.

## MCP server for coding agents

The server speaks the Model Context Protocol over stdio and needs nothing but Python.

```sh
claude mcp add desert-matrix -- ~/.local/bin/desert-matrix mcp
```

For other clients:

```json
{"mcpServers": {"desert-matrix": {"command": "/home/YOU/.local/bin/desert-matrix", "args": ["mcp"]}}}
```

Then ask for something like "make a theme from this wallpaper" or "write a snow scene and show it to me". There are 18 tools: settings, themes, transitions, scenes, files, restart, logs, screenshots, city and azan.

What it does to stay out of trouble:

- It reads and writes only the Desert Matrix program and config folders. There is no shell tool.
- Python has to compile before it is saved. Every overwritten file gets a backup, `restore_file` brings it back.
- A new scene runs 30 frames in a separate process first. If it crashes, it is not installed.

Code your agent writes still runs as your user, so read it like any other patch. The screenshot tool sees whatever is open on your screen.

## Your own scene

Put a file into `~/.config/desert-matrix/scenes/`, for example `stars.py`:

```python
import random
from scenes import Scene

LABEL = "Stars"


class SCENE(Scene):
    def reset(self):
        super().reset()
        self.stars = [[random.random() * self.w, random.random() * self.h] for _ in range(200)]

    def step(self, dt):
        self.t += dt
        for star in self.stars:
            star[0] = (star[0] + 40 * dt) % self.w

    def draw(self, c):          # c is a cairo.Context
        self.base(c)
        c.set_source_rgb(*self.main)
        for x, y in self.stars:
            c.rectangle(x, y, 2, 2)
            c.fill()
```

Run `desert-matrix restart scene` and pick it in the settings. A scene that crashes later is replaced by the rain.

## Good to know

- Tested on fresh Arch installs in a container at 1920x1080, 1366x768 and 1280x720, and running on one Intel N100 mini PC. Other machines may show new problems, please open an issue with `desert-matrix logs`.
- One monitor. On several monitors only the primary one gets bars and scenes.
- Prayer times come from fazilettakvimi.com and are cached. Compare them with your local mosque.
- Quran text: alquran.cloud and tanzil.net. Recitation and verse timing: mp3quran.net, streamed when you press play.
- The digits use the [Amiri](https://github.com/aliftype/amiri) font, included under the SIL Open Font License.
