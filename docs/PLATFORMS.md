# Bar and wallpaper

Run `arch-prayer-board --bar` to show the next confirmed time. Click the bar for today's timetable, **Open board**, or **Close bar**. **Bar settings → Placement** selects an edge or Free (X/Y offsets from the selected monitor’s upper left). Monitor numbers follow desktop enumeration; reselect after rearranging outputs. Apply saves; Cancel discards. The normal board and the bar can run independently.

| Session | `--bar` | `--wall` |
| --- | --- | --- |
| Native X11 | Above ordinary windows using a dock/keep-above hint; positioning uses the selected monitor's work area. The window manager must honor the hints. | Desktop-type window, below applications. |
| Native Wayland with `gtk-layer-shell` and the layer-shell protocol (when advertised by the running compositor) | Top layer, no reserved work area; the dropdown expands the same surface. | Background layer, click-through and without keyboard focus. |
| Other Wayland compositors, missing layer-shell bindings, or XWayland | Regular compact window. The compositor controls position and stacking. | Prints a diagnostic and exits without mapping a window or changing the existing wallpaper. |

Use the native GTK Wayland backend in a Wayland session; unset a forced `GDK_BACKEND=x11` or launch with `GDK_BACKEND=wayland arch-prayer-board --bar`. No compositor rules, shell plugins, global key bindings, or changes to desktop wallpaper settings are required.

For a disposable desktop/profile, run `python tests/smoke_bar.py x11` or `python tests/smoke_bar.py layer` with a fresh configuration directory. `python tests/smoke_wall.py` checks the actual Wayland wallpaper role and input passthrough. These tests open and close their own windows; run them on a private D-Bus session.

## Optional panel modules

These one-shot commands read cached times; run `~/.local/bin/arch-prayer-board --refresh` when the cache expires. Add the module name to your existing layout yourself. Workspace switchers remain desktop/panel-owned and independent of prayer times.

Waybar (`custom/prayer`):
```json
{"custom/prayer":{"exec":"~/.local/bin/arch-prayer-board --waybar","return-type":"json","interval":30}}
```
Polybar (`prayer`):
```ini
[module/prayer]
type = custom/script
exec = ~/.local/bin/arch-prayer-board --polybar
interval = 30
```

## Deutsch

**Leisteneinstellungen → Position**: Oben, unten, linker oder rechter Rand oder **Frei** mit X/Y-Abstand von der oberen linken Monitorecke. **Monitor** wählt den Bildschirm; nach Änderungen der Bildschirmreihenfolge erneut auswählen. Unter nativem X11 sind Position und Stapelung Hinweise an den Fenstermanager. Unter nativem Wayland braucht die Verankerung GTK-Layer-Shell und Unterstützung durch den Compositor. Sonst öffnet sich ein normales Fenster: Der Desktop bestimmt Position und Bildschirm. Die App ändert keine globalen Einstellungen.

Die Beispiele oben sind freiwillig: `--waybar` liefert JSON mit nächster Gebetszeit und Tagesplan als Tooltip, `--polybar` eine Textzeile mit der nächsten Uhrzeit. Den Modulnamen selbst ins Panel eintragen. Bei abgelaufenem Cache `~/.local/bin/arch-prayer-board --refresh` starten. Arbeitsflächenumschalter gehören weiterhin zum Desktop oder Panel, nicht zur Gebetsleiste.
