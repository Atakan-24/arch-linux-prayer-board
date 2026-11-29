# Bar and wallpaper

Run `arch-prayer-board --bar` to show the next confirmed time. Click the bar for today's timetable, **Open board**, or **Close bar**. **Bar settings → Placement** selects an edge or Free (X/Y offsets from the selected monitor’s upper left). Monitor numbers follow desktop enumeration; reselect after rearranging outputs. Apply saves; Cancel discards. The normal board and the bar can run independently.

**Bar settings** also shows a live sample of the box’s colors, countdown layout, optional clock and text scale (65–150%). It previews the appearance, not the entire desktop or monitor geometry. The actual bar changes only after Apply. Hide the countdown or turn off the clock to reduce the box; **Close bar** hides it entirely until you run `--bar` again. The private desktop's automatic per-window visibility rules and window-restoration shortcuts are not portable and are not supplied.

| Session | `--bar` | `--wall` |
| --- | --- | --- |
| Native X11 | Above ordinary windows using a dock/keep-above hint; positioning uses the selected monitor's work area. The window manager must honor the hints. | Desktop-type window, below applications. |
| Native Wayland with `gtk-layer-shell` and the layer-shell protocol (when advertised by the running compositor) | Top layer, no reserved work area; the dropdown expands the same surface. | Background layer, click-through and without keyboard focus. |
| Other Wayland compositors, missing layer-shell bindings, or XWayland | Regular compact window. The compositor controls position and stacking. | Prints a diagnostic and exits without mapping a window or changing the existing wallpaper. |

Use the native GTK Wayland backend in a Wayland session; unset a forced `GDK_BACKEND=x11` or launch with `GDK_BACKEND=wayland arch-prayer-board --bar`. No compositor rules, shell plugins, global key bindings, or changes to desktop wallpaper settings are required.

The normal board can be used independently of these desktop roles. Arch is rolling-release; the package relies on the installed GTK/Python stack, rather than on a particular panel or window manager. With layer-shell unavailable, a normal bar window is the supported fallback; on a desktop that owns its wallpaper surface, use the interactive board instead. KDE, GNOME, Hyprland, multi-monitor and scaling combinations are not universally validated.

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

Die Live-Vorschau zeigt Farben, Textgröße, Restzeit-Anordnung und die optionale Ortsuhr, nicht die ganze Bildschirmgeometrie. Erst Übernehmen ändert die echte Box. Restzeit und Uhr können getrennt ausgeblendet werden. **Leiste schließen** beendet sie, `--bar` öffnet sie erneut. Automatische Sichtbarkeitsregeln anhand aktiver Fenster und private Tastenkürzel sind nicht enthalten. Die normale Tafel benötigt kein bestimmtes Panel; nicht jede Arch-Desktopumgebung und Ausgabeanordnung ist getestet.

Die Beispiele oben sind freiwillig: `--waybar` liefert JSON mit nächster Gebetszeit und Tagesplan als Tooltip, `--polybar` eine Textzeile mit der nächsten Uhrzeit. Den Modulnamen selbst ins Panel eintragen. Bei abgelaufenem Cache `~/.local/bin/arch-prayer-board --refresh` starten. Arbeitsflächenumschalter gehören weiterhin zum Desktop oder Panel, nicht zur Gebetsleiste.
