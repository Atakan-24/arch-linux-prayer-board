# Prayer Time Full Riceing

[Video ansehen](https://atakan-24.github.io/arch-linux-prayer-board/desktop/) · [ZIP herunterladen](https://github.com/Atakan-24/arch-linux-prayer-board/releases/download/prayer-time-full-riceing-v1.0.0/prayer-time-full-riceing.zip)

## Installieren (Arch Linux, bspwm/X11)

ZIP entpacken, Terminal im Ordner `prayer-time-full-riceing` öffnen. Programme aus den Arch-Paketquellen: `python python-gobject python-cairo gtk3 libwnck3 bspwm polybar ttf-dejavu curl nodejs`. Für Terminal, WLAN, Bluetooth, Ton, Foto, Sperre und Dateien zusätzlich: `kitty rofi networkmanager libnm nm-connection-editor blueman alsa-lib maim slop xclip xdg-user-dirs libnotify i3lock thunar`. Für die arabische Schrift empfiehlt sich `noto-fonts`. Python aus dem System verwenden, nicht aus einer venv.

    /usr/bin/python3 setup-desktop.py preview
    /usr/bin/python3 setup-desktop.py apply

Im Anwendungsmenü **Desert Matrix** öffnen. Unter **Standort** die eigene Stadt wählen, mit **Zeiten laden** die Quelle aktualisieren. **Desert Matrix · Hintergrund** startet die Tafel als Hintergrund. **Leisten starten** öffnet die obere und untere Leiste in einer bspwm-Sitzung ohne bestehende Polybar. Die eigene Desktop-Konfiguration und die Arbeitsflächen bleiben erhalten. Bei vorhandener Polybar kannst du stattdessen Rad und Werkzeuge über das Anwendungsmenü nutzen. Im App-Rad öffnet das Plus die Suche; **Rad anpassen** ändert die sechs Plätze. Esc oder ein Klick außerhalb schließt es, ebenso der Timer nach 30 Sekunden. Die Panels werden nicht automatisch bei der Anmeldung gestartet.

### Extras und Grenzen

- Der Mixer benutzt ALSA; welche Regler erscheinen, hängt vom Gerät ab. WLAN benötigt NetworkManager, Bluetooth benötigt BlueZ und einen Adapter. Die Geräteeinrichtung bleibt beim Betriebssystem.
- Das Terminal ist ein eigener Starter: Es ersetzt nicht ungefragt deine Shell oder deinen Standardterminal. Das Thunar-Farbschema liegt in `desktop-ui/tools/Thunar.css`; bei Bedarf in dein GTK-3-Stylesheet importieren. Der Installer verändert dieses nicht.
- Sperren nutzt i3lock mit `desktop-ui/art/login.png`. Dieses neutrale Motiv kann auch als Hintergrund des eigenen Anmeldemanagers gewählt werden. Der Installer verändert weder LightDM noch Autologin, Konten oder systemweite Energie-Richtlinien. Bestätigte Bereitschaft, Neustart und Ausschalten unterliegen den Rechten der lokalen Sitzung.
- Audioaufnahmen und Lernstände sind nicht enthalten. [Hermes Ricing](https://github.com/Atakan-24/hermes-ricing) ist ein eigenständiges optionales Paket.
- Auf Arch/bspwm mit separatem Testbenutzerverzeichnis geprüft: Vorschau, Installation, Rücknahme, Neuinstallation, beide Leisten, Rad und Suche, Audiomixer, Terminal und Bereichsauswahl. Das Hauptvideo zeigt den echten Beelink; die persönliche Oberfläche und das portable Paket sind nicht identisch.

Optional für vorhandenes Hermes Desktop: `python3 hermes-suite/setup.py plan` und `python3 hermes-suite/setup.py install`. Die zusätzlichen privaten Logo-Regler sind nicht enthalten.

### Entfernen

Im entpackten Ordner derselben Version:

    /usr/bin/python3 setup-desktop.py undo

Deine Einstellungen bleiben erhalten. Veränderte installierte Dateien werden nicht ungeprüft gelöscht.
