# Bar and wallpaper

Run `arch-prayer-board --bar` to show the next confirmed time. Click the bar for today's timetable, **Open board**, or **Close bar**. **Move to upper left** and **Move to top center** switch anchors; the choice survives restart. The normal board and the bar can run independently.

| Session | `--bar` | `--wall` |
| --- | --- | --- |
| Native X11 | Above ordinary windows using a dock/keep-above hint; positioning uses the primary monitor's work area. The window manager must honor the hints. | Desktop-type window, below applications. |
| Native Wayland with `gtk-layer-shell` and the layer-shell protocol (including Hyprland) | Top layer, no reserved work area; the dropdown expands the same surface. | Background layer, click-through and without keyboard focus. |
| Other Wayland compositors, missing layer-shell bindings, or XWayland | Regular compact window. The compositor controls position and stacking. | Prints a diagnostic and exits without mapping a window or changing the existing wallpaper. |

Use the native GTK Wayland backend in a Wayland session; unset a forced `GDK_BACKEND=x11` or launch with `GDK_BACKEND=wayland arch-prayer-board --bar`. No compositor rules, shell plugins, global key bindings, or changes to desktop wallpaper settings are required.

For a disposable desktop/profile, run `python tests/smoke_bar.py x11` or `python tests/smoke_bar.py layer` with a fresh configuration directory. `python tests/smoke_wall.py` checks the actual Wayland wallpaper role and input passthrough. These tests open and close their own windows; run them on a private D-Bus session.
