# Bedienung und Anpassung

[Installation](../README.de.md) · [Vollständiges englisches Handbuch](GUIDE.md)

## Die Tafel lesen

**Left** zählt bis zum nächsten Eintrag, **Time** zeigt die Uhrzeit am gewählten Ort. Rechts stehen sieben Tageszeiten einschließlich Schurūq (Sonnenaufgang). Klicke auf einen Namen, um zwischen arabischer Schrift und Umschrift zu wechseln. Ein Klick auf die Zeit wechselt die Ziffern. Unten zeigen die Lernkarten beim Aufdecken Aussprache und westliche Zahl.

## Was möchtest du ändern?

| Ziel | So geht’s |
|---|---|
| Land und Stadt | **Location → Country → City → Apply**. Die bisherige Auswahl bleibt bestehen, wenn die neuen Zeiten nicht geprüft werden können. |
| Nur heute eine Zeit korrigieren | **Settings → Display and schedule → Edit today’s prayer times**. Mit **Save for this date** speichern, mit **Use calendar times** zurücksetzen. In v0.1.0 steht im Dialog auch nach einem Ortswechsel „Cairo local time“; das Datum richtet sich nach der gewählten Zeitzone. |
| Andere Schrift oder Farbe | Rechtsklick auf das gewünschte Element. Die Füllung aus kleinen Ziffern ist unabhängig davon, ob die große Zahl arabisch-indisch oder westlich ist. Die Farbe für das nächste Gebet wandert mit der aktiven Zeile. |
| Ruhige, helle Welle | **Artwork and styles → Edit Arch logo**: **Animate artwork** einschalten, eine Welle wählen, **Wave speed** nach links ziehen. Breite erhöhen und Kontrast senken. **Pulse logo opacity** ausschalten, wenn das ganze Logo nicht dunkler werden soll. |
| Logo bewegt sich über den Bildschirm | **Bounce around the screen** einschalten. **Travel speed** bewegt das Logo; **Wave speed** bewegt das Licht darin. |
| Mehr Regen mit wenig Rechenaufwand | Rechtsklick auf den Hintergrund der geöffneten Tafel. Als Ausgangspunkt 16 Spalten und Spurlänge 14 wählen. **CPU saver · logo and rain** begrenzt beide Animationen auf 8 FPS, nicht den Countdown. |
| Lernkarten automatisch öffnen | **Learning cards → Seconds learning card → Reveal answer**. Die letzte Sekundenstelle bestimmt die Karte. Alternativ nur markieren oder beides kombinieren. |
| Eine App mit dem Logo öffnen | **Logo click action → Open an installed app** wählen. Standard im Paket ist **Do nothing**. Hermes Desktop wird nicht mitinstalliert. |
| Aussehen sichern | **Colors and Desert Style → Save named style**. Mit **Load named style** zurückholen. Gesichert werden Farben, Logo, Effekte und Anzeige – nicht Standort, App-Verknüpfung oder Desktopstil. |

## Vollbild oder Hintergrund?

Der Menüeintrag öffnet die bedienbare Vollbildtafel. `Ctrl+,` öffnet ihre Einstellungen, **×** schließt sie. Für den separaten Hintergrund unter bspwm/X11 starte `~/.local/bin/arch-prayer-board --wall`. Er bleibt von der Vollbildtafel unabhängig. Die Polybar-Leisten und Hardware-Regler des Beispielrechners gehören nicht zum Paket.

Fehlen die Zeiten? `~/.local/bin/arch-prayer-board --refresh` prüft den Abruf im Terminal. Deine Einstellungen liegen in `~/.config/arch-prayer-board/`, heruntergeladene Zeitpläne in `~/.cache/arch-prayer-board/`. Die kompakte Zeitleiste (`--bar`) läuft auch unter Wayland. Leiste und Hintergrund wurden mit headless Sway geprüft; siehe [Plattformhinweise](PLATFORMS.md). Andere Distributionen sind nicht bestätigt.
