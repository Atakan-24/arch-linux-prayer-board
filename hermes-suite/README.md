# Optional Hermes Desktop rice

[Deutsch](#deutsch) · For an existing compatible Hermes **Desktop** installation. This does not install Hermes, change the standalone prayer board, or touch your shell. Python 3 and curl are required for an online install. Run as your normal user; close Desktop before changing its plugins and reopen it afterward.

From the repository root:

```sh
python3 hermes-suite/setup.py plan       # list exact destinations; no download or writes
python3 hermes-suite/setup.py install    # explicitly opt in to all five
python3 hermes-suite/setup.py undo       # verify ownership and remove them
```

`--hermes-home PATH` selects a profile; otherwise the installer uses `HERMES_HOME` or `~/.hermes`. The parent of a new home must exist. For offline installation, pass `--source PATH` pointing to your own checkout of the pinned public repo. The setup does not start Desktop, enable provider connections, or edit config. It refuses existing plugin directories, including an existing upstream installation. Undo refuses changed or missing entry points rather than deleting your edits. It retains additional user files and does not erase settings written by Desktop while the plugins run.

### What the five entries add

| Entry | Appearance in Desktop |
|---|---|
| `audio-regler` | Compact audio controls and Quran learning/reading strip |
| `abo-leiste` | Paired provider meters, blue Claude accent, prayer-preview button |
| `denk-skala` | Compact reasoning-effort slider |
| `kontext-anzeige` | Segmented context bar with breakdown |
| `desert-matrix` | Dark chat/sidebar artwork, textured Arch logo, prayer-board view, layout and dimming controls |

This integration fetches only the five `plugins/<id>/plugin.js` files from **Atakan-24/hermes-ricing**, revision `2c498d9eb09aab40615ad040027cce5ca452ce26`. Every entry is SHA-256 verified before target writes. The pinned tree contains no distribution license for the plugin payloads, so this folder distributes the installer, **not copies of those files**. Do not bundle the resulting installation in public archives without permission. No private modules, media, provider records, personalization or session files are inputs. Once loaded, the plugins themselves use the upstream Desktop SDK; subscription and context displays depend on the user's local data. No quota values or prayer times are supplied by the installer. Audio and synchronized text require separately sourced compatible content.

### What was compared

Read-only inspection of the Beelink's five installed entry points confirmed the same plugin IDs, composer placement and order (audio −90; subscriptions 80; effort 85; context 87; reading tools 89). Both versions use `#60a5fa` for the provider accent and the same context colors. The Desert Matrix source defaults agree on black base, chat/reply/sidebar opacity (0.28/0.97/0.25), status below, and the rain and Arch-logo geometry settings. These are **code defaults, not a captured user preset**. All five source files differ byte-for-byte. The newer Beelink code has separate Hermes-logo fill, digit size, opacity and color-cycle controls; those are not in the public pin. No private code was substituted. Exact live appearance, personal data-enabled panels, and pixel parity are not verified.

To repeat the installer checks on a disposable profile, run `python3 hermes-suite/test_setup.py /path/to/pinned/hermes-ricing`. The test covers collision and modification refusal as well as install/undo.

### Deutsch

Die Erweiterung ist freiwillig und benötigt eine vorhandene Hermes-Desktop-Installation. `plan` zeigt nur die Zielpfade. `install` lädt fünf geprüfte öffentliche Plugin-Dateien. `undo` entfernt nur die unveränderten Einträge; eigene Zusatzdateien und Desktop-Einstellungen bleiben erhalten. Hermes Desktop vorher schließen und danach neu öffnen. Private Module, Kontodaten, Rezitationen und persönliche Einstellungen sind nicht enthalten. Die zusätzlichen Hermes-Logo-Regler des Beelink sind im öffentlichen Stand nicht verfügbar.
