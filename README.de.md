# Prayer Time Full Riceing

[Download ZIP](https://github.com/Atakan-24/arch-linux-prayer-board/releases/download/prayer-time-full-riceing-v1.0.0/prayer-time-full-riceing.zip) · [Live-Video](https://atakan-24.github.io/arch-linux-prayer-board/desktop/) · [Installation](DESKTOP.md) · [Hermes Desktop](hermes-suite/README.md)

# Arch Ricing Prayer Times · Gebetstafel für Linux

[Desktop-Ricing herunterladen und installieren](DESKTOP.md) · [Video ansehen](https://atakan-24.github.io/arch-linux-prayer-board/desktop/)

[Frühe Desktop-Ricing-Beta separat herunterladen (ZIP)](https://github.com/Atakan-24/arch-linux-prayer-board/releases/download/ricing-v0.1.0-beta.1/desert-matrix-ricing-beta.1.zip) · [Idee oder Vorbild vorschlagen](https://github.com/Atakan-24/arch-linux-prayer-board/issues/new?template=ricing-idea.md)

Das optionale Ricing steht am Anfang und wurde bisher nur begrenzt unter Arch Linux mit bspwm/X11 getestet. Die stabile Gebetstafel bleibt separat.

[Optionale bspwm-Oberfläche: Arch-Rad, Fensterwahl und Quran-Übung](https://github.com/Atakan-24/arch-linux-prayer-board/tree/main/desktop-ui) · [Bild vom Beelink](https://github.com/Atakan-24/arch-linux-prayer-board/blob/main/desktop-ui/preview.png)

Eine Gebetstafel für den Arch-Linux-Desktop: Im Hintergrund laufen die Gebetszeiten mit, vor der Tafel kannst du ganz normal arbeiten. Die Vollbildansicht öffnest du über den Anwendungsstarter; der Knopf **Prayer Time** im Beispielbild ist Teil des persönlichen Panels.

![Gebetstafel mit Countdown links, goldenem Arch-Logo aus Ziffern in der Mitte und den Gebetszeiten rechts](images/board.png)

Im Screenshot ist **Dhuhr um 11:50** der nächste Eintrag. Er steht in klarer Schrift, während die übrigen Zeiten aus kleinen Ziffern bestehen. Links zeigt **Left** die verbleibende Zeit und **Time** die Ortszeit. Unten deckt die Tafel passend zur letzten Countdown-Ziffer eine arabische Lernkarte auf.

## Live-Video

[![Live-Vorschau](images/live-walkthrough/preview.gif)](https://atakan-24.github.io/arch-linux-prayer-board/)

[▶ Video direkt ansehen (3:34)](https://atakan-24.github.io/arch-linux-prayer-board/) · [MP4 herunterladen](https://github.com/Atakan-24/arch-linux-prayer-board/releases/download/v0.5.0/Arch-Prayer-Board-Live-Walkthrough.mp4) · [Kapitel und Erklärung](docs/WALKTHROUGH.de.md) · [Alle 29 Fotos](docs/WALKTHROUGH.md)

Das Video zeigt das persönliche Arch-Setup, nicht ausschließlich den Funktionsumfang des Installationspakets.

## Quran auswendig lernen in Hermes Desktop

[Hermes Ricing](https://github.com/Atakan-24/hermes-ricing) ist ein optionales Begleitprojekt zum Auswendiglernen von Suren während der Arbeit in Hermes Desktop: mit Wiederholungsplänen, Hörverlauf und Gebetstafel-Hintergrund. Das Begleitprojekt ist noch ein Entwicklungsstand; die eigenständige Linux-Gebetstafel bleibt unabhängig.

### Hermes-Setup in Bewegung

[![Quran-Fokus und farbwechselndes Arch-Logo](docs/media/hermes-workspace/motion.gif)](https://atakan-24.github.io/hermes-ricing/#workspace-motion)

[![Quran-Lesen im Hermes-Setup](docs/media/hermes-workspace/reading.png)](https://atakan-24.github.io/hermes-ricing/#workspace-motion)

[▶ Komplettes Hermes-Setup als Video](https://atakan-24.github.io/hermes-ricing/#workspace-motion) · [Quran-Wortverfolgung](https://atakan-24.github.io/hermes-ricing/#mac-quran-follow)

Die isolierte Mac-Komponenten-Demo zeigt den farbwechselnden Arch-Hintergrund, die Abdunklung im Quran-Fokus, die Wortverfolgung anhand passender Zeitmarken und die Gebetstafel-Vorschau. Stumme Wiedergabesimulation mit Beispielwerten, ohne private Chats.

## Handbuch

[Bedienung und Anpassung](docs/GUIDE.de.md) · [Technischer Aufbau (Englisch)](docs/GUIDE.md#where-things-live)

## Beide Ricing-Komponenten installieren (empfohlen, Quellvorschau)

Die Gebetstafel und Hermes Ricing lassen sich zusammen oder einzeln installieren. Voraussetzungen: kompatibles Hermes Desktop und die unten beschriebenen Gebetstafel-Abhängigkeiten. Quran-Audio und Übersetzungsdaten müssen separat bereitgestellt werden; diese Quellvorschau enthält sie nicht.

```sh
git clone https://github.com/Atakan-24/arch-linux-prayer-board.git
git clone https://github.com/Atakan-24/hermes-ricing.git
cd arch-linux-prayer-board
sh install-ricing.sh                 # beide (Standard)
# alternativ statt dessen:
# sh install-ricing.sh --prayer-only
# sh install-ricing.sh --hermes-only
```

Bestehende Installationen werden nicht überschrieben.

## Land und Stadt wählen

1. **Arch Prayer Board** im Anwendungsmenü starten.
2. In der Tafel **Location** öffnen. Die Auswahl zeigt zuerst den gespeicherten Ort, hier **Egypt · Cairo**.
3. **Country** und **City** wählen und mit **Apply** bestätigen. Die Tafel prüft den Fazilet-Zeitplan, bevor sie den neuen Ort übernimmt.

![Standortauswahl mit Egypt und Cairo sowie der Schaltfläche Apply](images/location.png)

## Logo und Zahlenregen

- **Linksklick aufs Arch-Logo:** Öffnet in diesem Setup Hermes Desktop statt eines Terminals.
- **Rechtsklick aufs Logo:** Die Geschwindigkeit der Lichtwelle lässt sich unabhängig vom Regen ändern. Optional wandert das Logo über den Bildschirm und prallt an den Rändern ab.
- **CPU saver · logo and rain:** Begrenzt beide Animationen auf höchstens acht Bilder pro Sekunde, ohne den Countdown zu verlangsamen.
- **Gebetsnamen:** Ein Klick wechselt zwischen vokalisierter arabischer Schrift und Umschrift, etwa الشُّرُوق und Schurūq.

## Installation unter Linux

Rechtsklick auf den freien Tafelhintergrund → **Anzeige und Energie**: Ruhige Anzeige und Abdunkeln haben getrennte Timer und sind zunächst aus. [Bedienung und Aufwecken](docs/GUIDE.de.md#anzeige-und-energie).

Mit `~/.local/bin/arch-prayer-board --bar` öffnest du die kompakte Box. Box anklicken → **Leisteneinstellungen**: Farben, Textgröße, zusätzliche Ortsuhr und Countdown-Anordnung in der Live-Vorschau prüfen. Die Countdown-Zeile steht standardmäßig darunter; darüber oder ausgeblendet sind ebenfalls möglich. [Position, Monitorauswahl und Panel-Beispiele](docs/PLATFORMS.md#deutsch).

Das Paket und die Prüfsumme stehen unter [Releases](../../releases/latest). Lade `arch-prayer-board-0.5.1.tar.gz` und `SHA256SUMS` in denselben Ordner, prüfe sie mit `sha256sum -c SHA256SUMS`, entpacke das Archiv und führe dort als normaler Desktop-Nutzer `sh install.sh` aus. Starte `~/.local/bin/arch-prayer-board`. Für ein Upgrade entferne zuvor die drei Programmdateipfade aus der [Deinstallationsanleitung](README.md#uninstall); Einstellungen und Cache können bleiben.

**Neu in 0.5.1:** Neue Profile starten mit warmen Goldtönen, weißer Zifferntextur der Uhr, goldener Restzeit in Normalschrift, hellem Arch-Logo und arabisch-indischem Zahlenregen. Alle Lernkarten bleiben zunächst geschlossen und unmarkiert; unter **Lernkarten → Sekunden-Lernkarte** kann die Automatik wieder eingeschaltet werden. Über **Einstellungen (⚙) → Standarddarstellung wiederherstellen** lässt sich dieser Look nach Bestätigung zurückholen. Bestehende Profile behalten ihre Darstellung. Gespeicherte Stile und Regenvorlagen, Standort, Zeitplan, Cache, Startaktionen, Oberflächensprache, Box- und Energie-/CPU-Einstellungen bleiben erhalten. Private dynamische Überschriften und individuelle Elementüberschreibungen werden nicht übernommen; das Paket verwendet die verfügbaren statischen Überschriften mit Umschrift.

Unter **Settings → Board and language → Interface language** kannst du auf Deutsch umschalten. In **Anzeigeformat** lassen sich Überschrift, Zifferndarstellung, Sekunden, Trennzeichen und Abstand für Uhr und Restzeit unabhängig einstellen. Bei den Lernkarten kannst du an Zehnergrenzen null, zehn oder einen Wechsel anzeigen lassen. Ein Rechtsklick auf das Logo ändert seine Helligkeit, ein Rechtsklick auf den Hintergrund lädt oder speichert Regenprofile. `--bar` öffnet die kompakte Zeitleiste, `--wall` den separaten Hintergrund. Voraussetzungen und Deinstallation: [englische Anleitung](README.md#install-on-linux). [Plattformgrenzen](docs/PLATFORMS.md#deutsch): Das Paket übernimmt weder die persönliche Polybar-Konfiguration noch Fenstererkennung, Tastenkürzel zum Wiederherstellen von Fenstern, Erinnerungsdienste oder Hardwarezeitpläne.
