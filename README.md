# Prayer Time Full Riceing

[![Prayer Time Full Riceing – vollständige Live-Aufnahme vom Beelink](docs/media/full-riceing-live.gif)](https://atakan-24.github.io/arch-linux-prayer-board/desktop/beelink-live.mp4)

[Download ZIP](https://github.com/Atakan-24/arch-linux-prayer-board/releases/download/prayer-time-full-riceing-v1.0.0/prayer-time-full-riceing.zip) · [Live-Video](https://atakan-24.github.io/arch-linux-prayer-board/desktop/) · [Installation](DESKTOP.md) · [Hermes Desktop](hermes-suite/README.md)

# Arch Ricing Prayer Times · Arch Linux Prayer Board

[Desktop suite: download and installation](DESKTOP.md) · [Watch the desktop tour](https://atakan-24.github.io/arch-linux-prayer-board/desktop/)

[Download the early desktop ricing beta (ZIP)](https://github.com/Atakan-24/arch-linux-prayer-board/releases/download/ricing-v0.1.0-beta.1/desert-matrix-ricing-beta.1.zip) · [Suggest an idea or share a reference](https://github.com/Atakan-24/arch-linux-prayer-board/issues/new?template=ricing-idea.md)

This optional experiment has only limited testing on Arch Linux with bspwm/X11. It does not replace the stable prayer board.

[Optional bspwm desktop UI: app wheel, window chooser and Quran practice](https://github.com/Atakan-24/arch-linux-prayer-board/tree/main/desktop-ui) · [Screenshot](https://github.com/Atakan-24/arch-linux-prayer-board/blob/main/desktop-ui/preview.png)

[Deutsch](README.de.md) · [Download for Linux](../../releases/latest)

A customizable Islamic prayer times wallpaper and widget for Arch Linux desktop ricing (bspwm/X11 and supported Wayland sessions). Open the full-screen board to change location, read the countdown or practise Arabic numerals. The timetable comes from the Fazilet Calendar; Cairo is the initial city.

![Full-screen prayer board: time remaining on the left, an Arch logo drawn with digits in the centre and seven daily times on the right](images/board.png)

## Watch the live walkthrough

[![Highlights from the live prayer board walkthrough](images/live-walkthrough/preview.gif)](https://atakan-24.github.io/arch-linux-prayer-board/)

[▶ Watch online · full video and chapters](https://atakan-24.github.io/arch-linux-prayer-board/) · [MP4 download](https://github.com/Atakan-24/arch-linux-prayer-board/releases/download/v0.5.0/Arch-Prayer-Board-Live-Walkthrough.mp4) · [14 chapters and 29 screenshots](docs/WALKTHROUGH.md) · [Deutsch](docs/WALKTHROUGH.de.md)

This is the author’s actual customised Arch desktop; the walkthrough page distinguishes the personal integrations from the public v0.5.0 package.

## Quran memorization in Hermes Desktop

[Hermes Ricing](https://github.com/Atakan-24/hermes-ricing) is an optional companion project for learning surahs while working in Hermes Desktop, with repetition plans, listening history, and this prayer-board-inspired background. The companion is currently a development preview; the standalone Linux prayer board remains independent.

### Hermes workspace in motion

[![Quran focus, moving verses and rainbow Arch logo](docs/media/hermes-workspace/motion.gif)](https://atakan-24.github.io/hermes-ricing/#workspace-motion)

[![Quran reading in the Hermes workspace](docs/media/hermes-workspace/reading.png)](https://atakan-24.github.io/hermes-ricing/#workspace-motion)

[▶ Watch the complete Hermes setup video](https://atakan-24.github.io/hermes-ricing/#workspace-motion) · [Quran word-follow video](https://atakan-24.github.io/hermes-ricing/#mac-quran-follow) · [Hermes Ricing source](https://github.com/Atakan-24/hermes-ricing)

The isolated Mac component demo shows the animated Arch-style background, Quran focus dimming, automatic word tracking using recording-specific timing, and the prayer timetable preview. Example account values only; silent playback simulation, no private conversations.

## Explore the project

[Illustrated overview](#using-the-board) · [Feature and settings guide](docs/GUIDE.md) · [Compatibility and troubleshooting](docs/GUIDE.md#compatibility-and-troubleshooting) · [Source and settings map](docs/GUIDE.md#where-things-live)

## Combined Ricing setup (recommended source preview)

Install both the standalone Prayer Board and Hermes Ricing together, or choose either one. The combined preview requires an independently installed compatible Hermes Desktop and the existing Prayer Board dependencies. Quran recordings and translations must be supplied separately; the public source preview does not bundle them.

```sh
git clone https://github.com/Atakan-24/arch-linux-prayer-board.git
git clone https://github.com/Atakan-24/hermes-ricing.git
cd arch-linux-prayer-board
sh install-ricing.sh                 # both (default)
# or, instead:
# sh install-ricing.sh --prayer-only
# sh install-ricing.sh --hermes-only
```

Existing installs are never silently replaced. The standalone release instructions below remain available.

## Install on Linux

Download `arch-prayer-board-0.5.1.tar.gz` and `SHA256SUMS` from the release into the same directory. This is a per-user **source package**, not a standalone binary. It needs system Python 3.10+, GTK 3, PyGObject with Cairo integration, Pycairo, curl, Node.js with ICU and timezone data. An Arabic font such as Amiri is recommended. On Arch, the core packages are `python`, `gtk3`, `python-gobject`, `python-cairo`, `curl`, `nodejs` and `tzdata`. Use your distribution’s equivalents on other systems. The ordinary board does not require bspwm or Polybar. See [platform support](docs/PLATFORMS.md) for the extra conditions that apply to wallpaper and dock modes.

```sh
sha256sum -c SHA256SUMS
tar -xzf arch-prayer-board-0.5.1.tar.gz
cd arch-prayer-board-0.5.1
sh install.sh
```

Run the installer as your desktop user, without sudo. Open **Arch Prayer Board** in your applications menu or run `~/.local/bin/arch-prayer-board`. The first launch needs internet access to fetch verified times. Later launches can use the cached timetable while it covers the current date. If the board shows no times, run `~/.local/bin/arch-prayer-board --refresh` to retry.

## New in 0.5.1

- Fresh profiles start with warm gold, a white mixed-digit clock, a plain gold countdown, a bright mixed-digit Arch logo and Arabic-Indic rain. All learning cards are initially closed and unhighlighted; enable automatic tracking under **Settings → Learning cards → Seconds learning card**.
- **Settings (⚙) → Reset to default appearance** restores that portable look after confirmation. It keeps saved styles and rain presets, location, cached and edited times, launch actions, interface language, compact bar settings and power/CPU policy. Existing board profiles keep their previous appearance until you choose to reset.
- The private walkthrough uses additional dynamic headings and per-element overrides that are not imported; the public defaults use the available static transliteration headings instead.

## Also available

- **Settings → Board and language → Readout format**: choose the clock and countdown heading scripts, lettering, seconds, separator visibility, spacing and seconds size independently.
- Run `~/.local/bin/arch-prayer-board --bar`, click the box, then **Bar settings**. Preview colors, text size, the optional city clock and countdown layout before applying. Put the countdown below (default), above, or hide it. See [bar and panel setup](docs/PLATFORMS.md).
- To upgrade, remove only the three installed program paths in [Uninstall](#uninstall) first; keep your configuration and cache. The installer refuses to replace existing files.

## Display and power

Right-click empty board space → **Display & power** for independent quiet-rendering and dim timers. Both default to **Never**. Physical display timeout stays with your desktop. See [timers and wake behaviour](docs/GUIDE.md#display--power).

Choose **Settings → Board and language → Interface language** for English or German. **Learning cards → Card at tens boundaries** selects zero, ten or alternating cards; the final zero remains zero. Right-click the logo to adjust its brightness independently, or right-click the background to load, name or reset a rain preset. The compact `--bar` and passive `--wall` can run alongside the interactive board.

## Using the board

- **Location** shows the current country and city. Select both and click **Apply**. The board checks the new timetable before switching.
- **Left** counts down to the next entry; **Time** shows local time for the selected city. Click a prayer name to switch between Arabic and transliteration.
- Right-click the logo to edit its appearance and movement. The wave moves through the logo; bounce moves the entire logo. **CPU saver** caps animation at eight frames per second and leaves the clock alone.
- Run `~/.local/bin/arch-prayer-board --bar` for the compact prayer dropdown, or `--wall` for a separate passive background. See [bar placement, Wayland support and fallbacks](docs/PLATFORMS.md).

<img src="images/location.png" alt="Location chooser with Egypt and Cairo selected" width="560">

The screenshots show a customised desktop and may depict earlier versions. The public application contains the portable readout and compact bar controls; the personal mini-widget’s active-window detection, wallpaper-reveal/restore shortcut, Polybar theme, reminder services, hardware schedules and Hermes launcher assignment are not installed. The package does not change your shell, compositor, power settings or login startup.

## Uninstall

Remove `~/.local/bin/arch-prayer-board`, `~/.local/share/applications/arch-prayer-board.desktop` and the application directory `~/.local/share/arch-prayer-board`. Preferences in `~/.config/arch-prayer-board` and cached times in `~/.cache/arch-prayer-board` can be retained for a reinstall.
