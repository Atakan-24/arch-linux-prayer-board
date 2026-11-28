# Arch Linux · Prayer Board

Eine Gebetstafel für den Arch-Linux-Desktop: Im Hintergrund laufen die Gebetszeiten mit, vor der Tafel kannst du ganz normal arbeiten. Über **Prayer Time** in der oberen Leiste öffnest du die bedienbare Vollbildansicht.

![Gebetstafel mit Countdown links, goldenem Arch-Logo aus Ziffern in der Mitte und den Gebetszeiten rechts](images/board.png)

Im Screenshot ist **Dhuhr um 11:50** der nächste Eintrag. Er steht in klarer Schrift, während die übrigen Zeiten aus kleinen Ziffern bestehen. Links zeigt **Left** die verbleibende Zeit und **Time** die Ortszeit. Unten deckt die Tafel passend zur letzten Countdown-Ziffer eine arabische Lernkarte auf.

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

## Zum Setup

Aufgenommen auf einem Beelink mit **Arch Linux, bspwm, X11 und Polybar** bei 1920 × 1080. Die Tafel verwendet Python, GTK 3 und Cairo; die Gebetszeiten stammen vom Fazilet-Kalender. Dieses Repository dokumentiert das laufende Setup mit echten Screenshots. Es enthält keinen Installer und setzt keine Unterstützung für Wayland voraus.
