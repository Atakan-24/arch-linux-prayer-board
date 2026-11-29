# Field guide: the board, the artwork and your settings

[Project and installation](../README.md) · [Deutsch](GUIDE.de.md)

## Read the board

| On screen | What it tells you |
|---|---|
| **Left / al-mutabaqqī** | Time remaining until the next entry in the local timetable. |
| **Time / al-waqt** | The clock in the selected city’s time zone, not necessarily your computer’s time zone. |
| **Prayer times** | Seven daily entries, from Imsak to Ischa, including sunrise (Schurūq). The next entry is distinguished from the others. |
| **Learning cards** | Arabic-Indic numerals. Reveal a card to see the pronunciation and western numeral. |
| **Dates** | Civil and Hijri dates; the calendar also marks the White Days. |

Use the normal application window to edit the board. The wallpaper is a separate window behind your apps: closing the editor does not stop a separately launched wallpaper. Open **Settings** with the gear or `Ctrl+,` in the normal window.

## Pick a timetable or correct one time

Click **Location**, pick **Country** and **City**, then **Apply**. The picker displays the saved location before you change anything. It only switches after checking the new city’s timetable and time zone. If validation fails, keep the previous city and check your connection.

For a one-day exception, use **Settings → Display and schedule → Edit today’s prayer times**. Enter `HH:MM` in chronological order and choose **Save for this date**. **Use calendar times** removes the override. A local edit does not change the Fazilet source. In v0.1.0 this dialog says “Cairo local time” even after a city switch; the edited date follows the selected city’s zone.

## Change what you read, not just how it looks

- Click a prayer name to switch between Arabic script and transliteration. Click its time to switch numerals. A digit can be western or Arabic-Indic independently of the tiny characters that fill its outline.
- For a clear timetable and a decorative logo, choose **Plain text everywhere** under **Board lettering**, then **Apply board lettering**. To texture only numbers, choose **Digit fill on numbers only**. Neither changes the logo.
- Right-click a name, time, countdown or card to edit that item. The **next prayer** colour follows the next row; it is not a palette change for every row. Use the colour square or wheel to preview a shade. The screen eyedropper requires the optional `xcolor` executable.
- Under **Learning cards**, set **Seconds learning card** to **Off** (new-profile default), **Highlight**, **Reveal answer**, or **Highlight and reveal**. When enabled it follows the last digit of the countdown seconds. When off, all cards start closed and none is highlighted; click any card to reveal it manually. **Keep card digit still** changes the reveal motion, not the answer.

### Readout format

Open **Settings → Board and language → Readout format**. Each column (Clock and Countdown) is independent:

| Control | Effect and undo |
|---|---|
| **Heading script** | Interface + Arabic, interface only, Arabic, transliteration (new clock default), both Arabic and transliteration (new countdown default), or no heading. The public headings are static, unlike the personal dynamic hour/prayer headings. This does not change the UI language or the numeral system. |
| **Show seconds** | Toggle clock or countdown seconds. Defaults: clock off, countdown on. Learning cards still follow the actual countdown. Quiet rendering hides seconds until the board is active again. |
| **HH:MM separator**, **MM:SS separator** | Hide each colon separately without dropping its digit group; switch it back on to restore. |
| **Seconds size (%)**, **Separator spacing (%)** | Set the seconds glyph size from 25–125% and add spacing around separators from 0–15% of the font size. Restore 100% and 0 for the standard layout. |
| **Readout lettering** | Use style, plain text (new countdown default) or mixed digit fill (new clock default). An explicit choice overrides the readout's style lettering, not its color. Choose Use style to restore per-element lettering. |

Apply saves these settings to `readouts.json`; Cancel leaves them unchanged. The wallpaper reads the same preferences; named artwork styles do not replace them. Click the clock or countdown to switch the numeral display independently.

## Make the logo yours

Open **Settings → Artwork and styles → Edit Arch logo**, or right-click the logo in the normal board. Choose solid artwork or a digit texture, then set colour, opacity, size and digit count. Texture density changes the number of small characters, not the size of the silhouette. Confirm editor changes with **Apply**.

| For this effect | Change this control |
|---|---|
| A slow, bright diagonal sweep | Enable **Animate artwork**, choose **Wave · bottom left to top right**, and move **Wave speed** left. In **Wave and screen movement**, increase **Wave width** and lower **Wave contrast** so more of the logo stays visible. Turn off **Pulse logo opacity** if you do not want the entire logo to dim. |
| Logo travelling across the desktop | Enable **Bounce around the screen**. **Travel speed (px/s)** moves the whole silhouette; **Moving logo size limit (%)** leaves it space to travel. Neither sets wave speed. |
| Static logo with moving rain | Turn **Animate artwork** off. The rain has its own controls. |
| Open an application on click | In **Logo click action**, choose **Open an installed app** and select the app. The package starts on **Do nothing**. Hermes Desktop is optional, not bundled. Terminal actions use Alacritty. |

## Make the rain denser without chasing frame rate

Right-click the background of the normal board to edit the digit rain. Choose its numeral style, colour, columns, speed, trail length, opacity and layer. **Edge to edge · no rain margin** extends it to the borders. Place the rain behind the timetable when legibility matters.

Start with **16 columns and a trail length of 14**. Turn on **Settings → Artwork and styles → CPU saver · logo and rain**. This caps both animations at **8 FPS** without slowing the clock or countdown. For more coverage, increase columns first; for less drawing work, shorten the trails. Actual CPU usage depends on hardware, resolution and settings.

## Save a look and recover it

Go to **Settings → Artwork and styles → Colors and Desert Style**. Type a new name and choose **Save named style** before experimenting. To return, select it and choose **Load named style**. A style captures the palette, logo, effects and display choices. It does **not** back up the city, launcher action or Linux desktop theme.

**Settings (⚙) → Reset to default appearance** restores the built-in v0.5.1 visual style after confirmation, including the warm next-prayer color (`#e8c194`), white digit-textured clock, gold countdown, artwork, rain, layout and closed learning cards. Cancel leaves settings alone. Named styles, saved rain presets, location, local timetable overrides, downloaded times, launcher action, language, compact bar and power/CPU policies remain unchanged. Upgrading does not automatically reset a previously used board. The demonstration includes private integrations and dynamic headings not in the public version. Artwork coordinates are in the existing pixel-based editor (reference display 1920×1080); adjust the logo size or position for a different screen if needed.

## Compatibility and troubleshooting

| Symptom | First check |
|---|---|
| No prayer times after install | Run `~/.local/bin/arch-prayer-board --refresh` in a terminal. The first download needs internet; an old cache is not used as if it were today’s timetable. |
| The board covers other apps | The application menu opens the **interactive full-screen board**. Close it with **×**. Launch `~/.local/bin/arch-prayer-board --wall` separately for wallpaper mode on bspwm/X11. |
| Lowering FPS makes the animation less smooth | Expected: fewer frames are drawn. To change how fast the wave crosses the logo, use **Wave speed**, not FPS. |
| No Polybar buttons or Hermes after install | Those are integrations on the photographed desktop, not dependencies or things the installer sets up. |

**Compatibility evidence:** earlier versions were exercised on Arch Linux/X11 with live timetable refresh. The 0.5.1 appearance tests use synthetic data in an isolated Debian 12 GTK/X11 environment; fresh and reset rendering are compared at 1920×1080. See [platform support](PLATFORMS.md) for window behavior and fallbacks; other compositor and distribution combinations are not guaranteed. The user installer does not configure screen brightness, locking, reminders or login startup.

## Where things live

| Path | Purpose |
|---|---|
| `app/data.py` | Fetches and validates timetables, resolves time zones, handles local date overrides and calculates the next entry. |
| `app/view.py` | GTK board and wallpaper, Cairo drawing, numeral cards, appearance editors and presets. |
| `app/board_readout.py` | Validated readout settings and shaped digit runs. |
| `app/board_appearance.py` | Portable default appearance, legacy fallback and scoped reset. |
| `app/city-picker.py`, `app/city-list.json` | Country/city selection and the catalogue of Fazilet locations. |
| `install.sh`, `arch-prayer-board` | Per-user installation and launcher. `--location` opens only the city picker; `--refresh` fetches fresh times. |
| `~/.config/arch-prayer-board/` | Your settings. Back up this directory for a fuller settings backup than a named style. |
| `~/.cache/arch-prayer-board/` | Downloaded timetables, separate from your preferences. |

## Display & power

Right-click empty space on the interactive board → **Display & power**, or use **Settings → Display and schedule → Display & power**. Choose a separate delay for each timer and Apply; **Never** disables that board timer only. Quiet rendering stops animation frames and rain, freezes the logo, hides the learning cards, and displays hours and minutes instead of countdown seconds. Timetable data refreshes once per minute while quiet. Dim draws a dark shade over the board only; it does not reduce hardware backlight intensity.

Inactivity is time since input **received by that board window**, not since the last input anywhere on the desktop. Pointer movement, scrolling, a key, a click or focus returning restores the interactive board on its next one-second check; the first input still performs its normal action. Wallpaper uses the same settings but its own timer. A pass-through Wayland wallpaper does not see input to other apps; use the interactive board or select Never to restore normal wallpaper rendering. The compact bar is unchanged.

For **physical display off / Never**, the button opens the installed GNOME or Xfce power settings only in that desktop. Choose the relevant AC or battery timeout there if offered; changes apply desktop-wide and can outlast the board. Elsewhere (including Sway/Hyprland), use the desktop or compositor’s existing idle configuration. The board never sets DPMS, disables locking or suspend, or installs an idle daemon. Physical wake and unlocking are controlled by the desktop/hardware, not by the board.
