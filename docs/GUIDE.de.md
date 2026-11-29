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

**Anzeigeformat:** Öffne Einstellungen → Abschnitt für Tafel und Sprache → **Anzeigeformat**. Uhr und Restzeit haben eigene Spalten. Die Schrift der Überschrift kann Menüsprache + Arabisch (Standard), nur Menüsprache, Arabisch, Umschrift, Arabisch + Umschrift oder keine Überschrift sein. Sekunden sind bei der Uhr standardmäßig aus, bei der Restzeit an. Trennzeichen HH:MM und MM:SS sind getrennt schaltbar. Sekundengröße: 25–125 %, Trennzeichenabstand: 0–15 % der Schriftgröße. Für die ursprüngliche Darstellung 100 % und 0 wählen. Die Zifferndarstellung lässt sich auf Normaltext, gemischte Ziffernfüllung oder **Vom Stil übernehmen** setzen; letztere Option gibt die Darstellung an den Elementstil zurück. Die Ziffernsprache bleibt davon unabhängig. **Übernehmen** speichert, **Abbrechen** ändert nichts. Die Lernkarten folgen weiterhin der tatsächlichen Restzeit. Im Ruhemodus werden Sekunden nicht angezeigt.

Der Menüeintrag öffnet die bedienbare Vollbildtafel. `Ctrl+,` öffnet ihre Einstellungen, **×** schließt sie. Für den separaten Hintergrund unter bspwm/X11 starte `~/.local/bin/arch-prayer-board --wall`. Er bleibt von der Vollbildtafel unabhängig. Die Polybar-Leisten und Hardware-Regler des Beispielrechners gehören nicht zum Paket.

Fehlen die Zeiten? `~/.local/bin/arch-prayer-board --refresh` prüft den Abruf im Terminal. Deine Einstellungen liegen in `~/.config/arch-prayer-board/`, heruntergeladene Zeitpläne in `~/.cache/arch-prayer-board/`. Die kompakte Zeitleiste (`--bar`) kann auch unter Wayland laufen. Frühere Versionen wurden auf Arch/X11 geprüft, die Tests für 0.5.0 verwenden eine isolierte Debian-GTK-Umgebung mit synthetischen Daten. Siehe [Plattformhinweise](PLATFORMS.md); andere Kombinationen sind nicht pauschal bestätigt.

## Anzeige und Energie

Rechtsklick auf freien Tafelhintergrund → **Anzeige und Energie**, alternativ über die Einstellungen im Abschnitt für Anzeige und Zeitplan. Ruhige Anzeige und Abdunkeln haben unabhängige Wartezeiten; **Nie** schaltet nur den jeweiligen Tafeltimer aus. Übernehmen speichert die Auswahl. Im Ruhemodus stoppen Regen und Animationsbilder, das Logo bleibt stehen, Lernkarten und Countdown-Sekunden verschwinden. Die Zeiten werden minütlich aktualisiert. Abdunkeln legt nur einen Schatten über die Tafel, ohne die Hardwarehelligkeit zu ändern.

Jedes Tafelfenster misst nur Eingaben, die es selbst empfängt. Mausbewegung, Scrollen, Tastendruck, Klick oder zurückkehrender Fokus wecken die interaktive Tafel beim nächsten Sekundentakt; der erste Klick bleibt wirksam. Das Hintergrundbild nutzt dieselben Einstellungen, aber einen eigenen Timer. Ein durchklickbares Wayland-Hintergrundbild erhält keine Eingaben anderer Fenster. Zum Ablesen die interaktive Tafel öffnen oder für das Hintergrundbild **Nie** wählen. Die kompakte Leiste bleibt unverändert.

Für echtes Abschalten öffnet die Schaltfläche unter GNOME oder Xfce lediglich die vorhandenen Energieeinstellungen. Dort je nach Angebot Netz-/Akkufrist oder Nie wählen; Änderungen gelten desktopweit, auch nach Programmende. Unter anderen Umgebungen, darunter Sway und Hyprland, die vorhandene Energieverwaltung nutzen. Die Tafel ändert weder DPMS noch Sperre oder Ruhezustand. Aufwecken und Entsperren steuern Desktop und Hardware.
