# Arch Linux · Prayer Board

Eine Gebetstafel für den Arch-Linux-Desktop: Im Hintergrund laufen die Gebetszeiten mit, vor der Tafel kannst du ganz normal arbeiten. Über **Prayer Time** in der oberen Leiste öffnest du die bedienbare Vollbildansicht.

![Gebetstafel mit Countdown links, goldenem Arch-Logo aus Ziffern in der Mitte und den Gebetszeiten rechts](images/board.png)

Im Screenshot ist **Dhuhr um 11:50** der nächste Eintrag. Er steht in klarer Schrift, während die übrigen Zeiten aus kleinen Ziffern bestehen. Links zeigt **Left** die verbleibende Zeit und **Time** die Ortszeit. Unten deckt die Tafel passend zur letzten Countdown-Ziffer eine arabische Lernkarte auf.

## Handbuch

[Bedienung und Anpassung](docs/GUIDE.de.md) · [Technischer Aufbau (Englisch)](docs/GUIDE.md#where-things-live)

## Land und Stadt wählen

1. Oben links in der Leiste **Prayer Time** anklicken.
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

Mit `~/.local/bin/arch-prayer-board --bar` öffnest du die kompakte Box. Box anklicken → **Leisteneinstellungen**: Farben für Gebetszeit, Countdown und Hintergrund getrennt ändern. Die Countdown-Zeile steht standardmäßig darunter; darüber oder ausgeblendet sind ebenfalls möglich. [Position, Monitorauswahl und Panel-Beispiele](docs/PLATFORMS.md#deutsch).

Das Paket und die Prüfsumme stehen unter [Releases](../../releases/latest). Lade `arch-prayer-board-0.4.0.tar.gz` und `SHA256SUMS` in denselben Ordner, prüfe sie mit `sha256sum -c SHA256SUMS`, entpacke das Archiv und führe dort als normaler Desktop-Nutzer `sh install.sh` aus. Starte `~/.local/bin/arch-prayer-board`. Für ein Upgrade entferne zuvor die drei Programmdateipfade aus der Deinstallationsanleitung; Einstellungen und Cache können bleiben.

Unter **Settings → Board and language → Interface language** kannst du auf Deutsch umschalten. Bei den Lernkarten kannst du an Zehnergrenzen null, zehn oder einen Wechsel anzeigen lassen. Ein Rechtsklick auf das Logo ändert seine Helligkeit, ein Rechtsklick auf den Hintergrund lädt oder speichert Regenprofile. `--bar` öffnet die kompakte Zeitleiste, `--wall` den separaten Hintergrund. Voraussetzungen und Deinstallation: [englische Anleitung](README.md#install-on-linux). Getestet auf Arch Linux mit X11; die Polybar-Leisten und die persönlichen Hardware-Regler gehören nicht zum Paket.
