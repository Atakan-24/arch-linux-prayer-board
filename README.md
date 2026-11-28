# Arch Linux Prayer Board

[Deutsch](README.de.md) · [Download for Linux](../../releases/latest)

A prayer timetable that sits behind your windows on an Arch Linux desktop. Open the full-screen board to change location, read the countdown or practise Arabic numerals. The timetable comes from the Fazilet Calendar; Cairo is the initial city.

![Full-screen prayer board: time remaining on the left, an Arch logo drawn with digits in the centre and seven daily times on the right](images/board.png)

## Explore the project

[Illustrated overview](#using-the-board) · [Feature and settings guide](docs/GUIDE.md) · [Compatibility and troubleshooting](docs/GUIDE.md#compatibility-and-troubleshooting) · [Source and settings map](docs/GUIDE.md#where-things-live)

## Install on Linux

Download `arch-prayer-board-0.1.0.tar.gz` and `SHA256SUMS` from the release into the same directory. This is a per-user **source package**, not a standalone binary. It needs system Python 3.10+, GTK 3, PyGObject with Cairo integration, Pycairo, curl, Node.js with ICU and timezone data. An Arabic font such as Amiri is recommended. On Arch, the core packages are `python`, `gtk3`, `python-gobject`, `python-cairo`, `curl`, `nodejs` and `tzdata`. Use your distribution’s equivalents on other systems.

```sh
sha256sum -c SHA256SUMS
tar -xzf arch-prayer-board-0.1.0.tar.gz
cd arch-prayer-board-0.1.0
sh install.sh
```

Run the installer as your desktop user, without sudo. Open **Arch Prayer Board** in your applications menu or run `~/.local/bin/arch-prayer-board`. The first launch needs internet access to fetch verified times. Later launches can use the cached timetable while it covers the current date. If the board shows no times, run `~/.local/bin/arch-prayer-board --refresh` to retry.

## Using the board

- **Location** shows the current country and city. Select both and click **Apply**. The board checks the new timetable before switching.
- **Left** counts down to the next entry; **Time** shows local time for the selected city. Click a prayer name to switch between Arabic and transliteration.
- Right-click the logo to edit its appearance and movement. The wave moves through the logo; bounce moves the entire logo. **CPU saver** caps animation at eight frames per second and leaves the clock alone.
- For the passive wallpaper on **bspwm/X11**, run `~/.local/bin/arch-prayer-board --wall`. Close it by stopping the command. The normal board opens separately. Wallpaper layering is not verified on other window managers or Wayland.

<img src="images/location.png" alt="Location chooser with Egypt and Cairo selected" width="560">

The screenshots show a customised desktop. Its Polybar buttons, Hermes launcher assignment and monitor controls are not installed. The package does not change your shell, compositor, power settings or login startup.

## Uninstall

Remove `~/.local/bin/arch-prayer-board`, `~/.local/share/applications/arch-prayer-board.desktop` and the application directory `~/.local/share/arch-prayer-board`. Preferences in `~/.config/arch-prayer-board` and cached times in `~/.cache/arch-prayer-board` can be retained for a reinstall.
