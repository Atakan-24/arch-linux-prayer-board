# Optional bspwm desktop controls

This is separate from the standalone prayer board and the Hermes chat plugins. Nothing here runs automatically. The existing wallpaper, display sleep schedule and lock screen stay in place.

![Three windows from the Arch bspwm acceptance run, with test window titles](preview.png)

From a source checkout, on an Arch X11/bspwm desktop with Python, GTK 3/PyGObject, pycairo, libwnck3 and the X11 tools installed:

```sh
python -B desktop-ui/foreground.py wheel  # one-shot application wheel
python -B desktop-ui/foreground.py        # workspace bar and grouped task dock; Ctrl+C to stop
python -B desktop-ui/practice.py          # local Quran practice
```

- Wheel: Tab moves the gold selection, Enter opens it; 1–6 launch the numbered role directly. Escape closes the wheel. More apps searches installed desktop entries. A role without a matching app stays disabled.
- Dock: clicking a single window brings it forward. Multiple windows from the same application open a chooser with titles and workspace numbers. Use ↑/↓ and Enter; Escape cancels.
- Practice: choose a recording, range, rounds and repeat gap in Setup, then press Play. Pause, hide/show text and stop are beside the full verse. Completed rounds do not mark a surah as learned. Learning state belongs to the current user.
- Practice needs `mpv`, a Quran-capable Arabic font (tested with Amiri), and your own matching local audio, verse text and recording-specific timings. By default it reads `~/.config/Hermes/plugin-files/data/audio-regler`; `DM_AUDIO_DIR` overrides that folder. Expected inputs: `quran-words.json` and a supported reciter directory (`alafasy-sync`, `fatih`, `suren`) containing `timing.json` and chapter MP3s. No recordings or personal progress files are included. The wheel/dock do not need them.

On a compatible existing Fazilet setup with `~/.config/fazilet-kairo/logo-launch.json`, `python -B desktop-ui/activate_v6.py preview` lists the optional per-user menu entries and logo binding. Use `apply` only after reviewing the preview; `undo` restores the previous binding if the owned files are unchanged. The legacy script name keeps existing installation paths compatible. For an existing activation, preview refuses to overwrite it. None of this is needed to try the three commands above.

Acceptance: tests/session.py uses a disposable Xvfb/bspwm session; tests/audio_ui.py requires read-only local recordings mounted at `/recordings` and decodes to a null audio sink. They require `DESERT_MATRIX_ISOLATED=1`, a private session bus, X11 test tools (including xterm, xdotool, xprop and ImageMagick), and a writable `/artifacts` folder. The screenshots shown here were taken separately on the actual Beelink X11 desktop with temporary test windows.
