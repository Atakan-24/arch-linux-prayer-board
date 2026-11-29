"""Presentation-only translations. Storage keys, Arabic and user data stay untouched."""
import json
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile


def preference_path():
    return Path(os.getenv('XDG_CONFIG_HOME') or Path.home() / '.config') / 'arch-prayer-board/language.json'


def read_language(path=None):
    try:
        value = json.loads((path or preference_path()).read_text())
    except (OSError, ValueError):
        return 'en'
    return 'de' if value == 'de' else 'en'


def save_language(language, path=None):
    if language not in ('en', 'de'):
        raise ValueError('Unsupported interface language')
    path = path or preference_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile('w', dir=path.parent, delete=False) as tmp:
        json.dump(language, tmp)
    os.replace(tmp.name, path)


LANGUAGE = read_language()


def tr(text: str, language=None) -> str:
    if (language or LANGUAGE) != 'de' or not text:
        return text
    if text in DE:
        return DE[text]
    for pattern, replacement in FORMATS:
        match = re.fullmatch(pattern, text)
        if match:
            return replacement.format(*(tr(s, 'de') for s in match.groups()))
    return text


FORMATS = [
    (r'White Day (\d/3)', 'Weißer Tag {}'), (r'in (\d+) days', 'in {} Tagen'),
    (r'Prayer time (\d+): switch numerals', 'Gebetszeit {}: Ziffern wechseln'),
    (r'Name (\d+): Arabic or transliteration', 'Name {}: Arabisch oder Umschrift'),
    (r'Number card (\d+)', 'Zahlenkarte {}'), (r'(.+) time', '{}-Zeit'),
    (r'Color: (.+)', 'Farbe: {}'), (r'All sections: (.+)', 'Alle Bereiche: {}'),
    (r'(.+) – choose a color', '{} – Farbe wählen'),
    (r'Element appearance · (.+)', 'Aussehen · {}'),
]

# One entry per English display string. Never use these values as settings keys.
def _catalog(source: str) -> dict[str, str]:
    return {key: value for key, value in (line.split('|', 1) for line in source.splitlines())}


DE = _catalog('''Bar settings|Leisteneinstellungen
Readout format|Anzeigeformat
Clock|Uhr
Countdown|Restzeit
Show seconds|Sekunden anzeigen
HH:MM separator|Trennzeichen HH:MM
MM:SS separator|Trennzeichen MM:SS
Seconds size (%)|Sekundengröße (%)
Separator spacing (%)|Trennzeichenabstand (%)
Readout lettering|Zifferndarstellung
Heading script|Schrift der Überschrift
Use style|Vom Stil übernehmen
Interface + Arabic|Menüsprache + Arabisch
Arabic + transliteration|Arabisch + Umschrift
Arabic|Arabisch
Transliteration|Umschrift
No heading|Keine Überschrift
Show clock|Uhr anzeigen
Clock color|Uhrfarbe
Text size (%)|Textgröße (%)
Live preview|Live-Vorschau
Prayer box live preview|Live-Vorschau der Gebetsbox
Countdown row|Countdown-Zeile
Box background|Boxhintergrund
Below|Darunter
Above|Darüber
Hidden|Ausgeblendet
Placement|Position
Top|Oben
Bottom|Unten
Left edge|Linker Rand
Right|Rechts
Free|Frei
Automatic|Automatisch
Your desktop positions this window.|Dein Desktop positioniert dieses Fenster.
Time|Uhrzeit
Display & power|Anzeige und Energie
Quiet rendering after board inactivity|Ruhige Anzeige bei inaktiver Tafel
Dim board after inactivity|Tafel bei Inaktivität abdunkeln
Display off / Never: desktop power settings|Bildschirm aus / Nie: Energieeinstellungen des Desktops
Never|Nie
Left|Verbleibend
Country|Land
City|Stadt
Apply|Übernehmen
Interface language|Oberflächensprache
Color studio|Farbstudio
Done|Fertig
Color square|Farbquadrat
Square|Quadrat
Live color wheel|Interaktiver Farbkreis
Wheel|Farbkreis
Pick from screen|Bildschirmfarbe aufnehmen
Prayer Time|Gebetszeit
Prayer Board · Wallpaper|Gebetstafel · Hintergrundbild
Location|Standort
Choose country and city|Land und Stadt wählen
Close|Schließen
Settings|Einstellungen
Display settings|Anzeigeeinstellungen
Prayer time numerals|Ziffern der Gebetszeiten
Manual · click each time|Manuell · einzelne Uhrzeit anklicken
Next in Arabic-Indic · others Western|Nächste Zeit arabisch-indisch · übrige westlich
Next in Western · others Arabic-Indic|Nächste Zeit westlich · übrige arabisch-indisch
Prayer names and layout|Gebetsnamen und Anordnung
Both · standard order|Beide · normale Reihenfolge
Both · reverse order|Beide · umgekehrte Reihenfolge
Arabic only · larger|Nur Arabisch · vergrößert
Latin script only · larger|Nur lateinische Schrift · vergrößert
Time on the right · click name for Arabic or transliteration|Zeit rechts · Namen für Arabisch oder Umschrift anklicken
Countdown display|Countdown-Anzeige
Western numerals only · larger|Nur westliche Ziffern · vergrößert
Prayer name language|Sprache der Gebetsnamen
Arabic · click to switch|Arabisch · zum Wechseln anklicken
Transliteration for next prayer · Arabic otherwise|Nächstes Gebet in Umschrift · übrige auf Arabisch
Arabic for next prayer · transliteration otherwise|Nächstes Gebet auf Arabisch · übrige in Umschrift
Advanced prayer-name layouts|Weitere Anordnungen der Gebetsnamen
Arch artwork, brightness and keyboard…|Arch-Grafik, Helligkeit und Tastatur …
Arch artwork|Arch-Grafik
Off|Aus
Western · 0123|Westlich · 0123
Arabic-Indic · ٠١٢٣|Arabisch-indisch · ٠١٢٣
Mixed|Gemischt
Squares · □□□|Quadrate · □□□
Solid logo|Einfarbiges Logo
Center X (px)|Mittelpunkt X (px)
Center Y (px)|Mittelpunkt Y (px)
Size (px)|Größe (px)
Opacity|Deckkraft
Layer|Ebene
Behind the times|Hinter den Uhrzeiten
In front of the times|Vor den Uhrzeiten
Number of digits|Anzahl der Ziffern
Artwork color|Grafikfarbe
Drag the logo with the mouse|Logo mit der Maus verschieben
Terminal-style rows|Zeilen im Terminalstil
Coarse|Grob
Medium|Mittel
Fine|Fein
Dense|Dicht
Pulse logo opacity|Logo pulsieren lassen
Center the logo in front of the text|Logo vor dem Text zentrieren
Digit art and animation|Zifferngrafik und Animation
Logo animation|Logoanimation
Still|Unbewegt
Cycle digits|Ziffern durchwechseln
Alternate numeral systems|Ziffernsystem wechseln
Rotate clockwise|Im Uhrzeigersinn drehen
Cycle, alternate and rotate|Ziffern wechseln, Systeme wechseln und drehen
Wave · bottom left to top right|Welle · von links unten nach rechts oben
Wave · left to right|Welle · von links nach rechts
Wave · right to left|Welle · von rechts nach links
Wave · bottom to top|Welle · von unten nach oben
Speed|Geschwindigkeit
Section|Bereich
Digit fill|Ziffernfüllung
Plain text|Normalschrift
Opacity (%)|Deckkraft (%)
Digit spacing (px)|Ziffernabstand (px)
Text size (%)|Textgröße (%)
Horizontal offset|Horizontaler Versatz
Vertical offset|Vertikaler Versatz
Text color|Textfarbe
Digit rain|Ziffernregen
Rain numerals|Regenziffern
Columns|Spalten
Fall speed|Fallgeschwindigkeit
Digit size (px)|Zifferngröße (px)
Rain opacity (%)|Regendeckkraft (%)
Rain position X (%)|Regenposition X (%)
Rain position Y (%)|Regenposition Y (%)
Rain coverage (%)|Regenfläche (%)
Rain layer|Regenebene
Behind the text|Hinter dem Text
In front of the text|Vor dem Text
Rain color|Regenfarbe
Trail length (digits)|Spurlänge (Ziffern)
Center strong rain in front of the text|Dichten Regen vor dem Text zentrieren
Edge to edge · no rain margin|Randloser Ziffernregen
Animation FPS|Bilder pro Sekunde
Logo click action|Aktion beim Klick aufs Logo
When I click the logo|Beim Klick aufs Logo
Do nothing|Nichts tun
Open a terminal|Terminal öffnen
Open Hermes in a terminal|Hermes im Terminal öffnen
Open an installed app|Installierte Anwendung öffnen
Run an agent or program in a terminal|Agent oder Programm im Terminal starten
Installed app|Installierte Anwendung
Executable and arguments, e.g. hermes|Programm und Argumente, z. B. hermes
Save click action|Klickaktion speichern
Saved.|Gespeichert.
Choose an installed app first.|Zuerst eine installierte Anwendung wählen.
Executable not found on this Beelink.|Programm auf diesem Rechner nicht gefunden.
Animate artwork|Grafik animieren
Wave speed|Wellengeschwindigkeit
Slow|Langsam
Fast|Schnell
Very fast|Sehr schnell
Maximum|Maximal
CPU saver · logo and rain|CPU schonen · Logo und Regen
Colors and Desert Style|Farben und Wüstenstil
Select a color to see it on the board immediately.|Eine Farbe wählen, um sie sofort auf der Tafel zu sehen.
Background|Hintergrund
Prayer times|Gebetszeiten
Prayer names|Gebetsnamen
Next prayer time|Nächste Gebetszeit
Local time|Ortszeit
Time left|Verbleibende Zeit
Header|Kopfzeile
Hijri date|Hidschra-Datum
Headings|Überschriften
Number cards|Zahlenkarten
Dividers|Trennlinien
Sun icon|Sonnensymbol
Fill all text with:|Füllung für alle Texte:
Save as Desert Style|Als Wüstenstil speichern
Load Desert Style|Wüstenstil laden
Desert Style saved.|Wüstenstil gespeichert.
Choose or type a style name|Stilnamen wählen oder eingeben
Enter a style name.|Einen Stilnamen eingeben.
Choose a saved style.|Einen gespeicherten Stil wählen.
Save named style|Stil unter Namen speichern
Load named style|Benannten Stil laden
Divider length (0 = off)|Trennlinienlänge (0 = aus)
Divider length|Trennlinienlänge
Seconds learning card|Sekunden-Lernkarte
Highlight|Hervorheben
Reveal answer|Antwort zeigen
Highlight and reveal|Hervorheben und Antwort zeigen
Keep card digit still · show answer underneath|Ziffer nicht bewegen · Antwort darunter zeigen
Seconds card lettering|Schrift der Sekundenkarte
Use individual styles|Einzelne Stile verwenden
Digit fill on active card only|Ziffernfüllung nur auf der aktiven Karte
Active card plain · other digits in code|Aktive Karte schlicht · übrige mit Ziffernfüllung
Digit fill on all card digits|Ziffernfüllung auf allen Karten
Match clock and countdown to the next prayer|Uhr und Countdown an die Farbe des nächsten Gebets anpassen
Plain text everywhere|Überall Normalschrift
Digit fill everywhere|Überall Ziffernfüllung
Digit fill on numbers only|Ziffernfüllung nur für Zahlen
Board lettering|Tafelschrift
Board lettering · Arch logo stays separate|Tafelschrift · Arch-Logo bleibt unabhängig
Apply board lettering|Tafelschrift übernehmen
Board numerals|Ziffern der Tafel
Choose separately|Einzeln wählen
Edit today’s prayer times|Heutige Gebetszeiten bearbeiten
Local prayer times|Lokale Gebetszeiten
Cancel|Abbrechen
Use calendar times|Kalenderzeiten verwenden
Save for this date|Für diesen Tag speichern
Restore display defaults|Anzeige zurücksetzen
Reset to default appearance|Standarddarstellung wiederherstellen
Restore the board colors, artwork, lettering, layout and learning cards? Saved styles, location, prayer times, cache, launch actions and display power settings will be kept.|Farben, Grafik, Schrift, Anordnung und Lernkarten der Tafel zurücksetzen? Gespeicherte Stile, Standort, Gebetszeiten, Cache, Startaktionen und Energieeinstellungen bleiben erhalten.
Islamic calendar|Islamischer Kalender
Calendar unavailable|Kalender nicht verfügbar
Umm al-Qura estimate · local dates in Cairo may differ|Schätzung nach Umm al-Qura · örtliche Daten in Kairo können abweichen
Switch numerals: 123 ↔ ١٢٣|Ziffern wechseln: 123 ↔ ١٢٣
Countdown: switch display|Countdown: Anzeige wechseln
Both displays or Arabic-Indic only|Beide Anzeigen oder nur arabisch-indisch
Clock: switch numerals|Uhr: Ziffern wechseln
No confirmed times for today.|Für heute liegen keine bestätigten Gebetszeiten vor.
Arabic / Transliteration|Arabisch / Umschrift
Reveal pronunciation and number|Aussprache und Zahl zeigen
White Days|Weiße Tage
Western digits|Westliche Ziffern
Arabic-Indic digits|Arabisch-indische Ziffern
Mixed digits|Gemischte Ziffern
Squares|Quadrate
Western digit fill|Westliche Ziffernfüllung
Arabic-Indic digit fill|Arabisch-indische Ziffernfüllung
Mixed digit fill|Gemischte Ziffernfüllung
Appearance|Aussehen
Text or artwork color|Text- oder Grafikfarbe
Keep this name Arabic · click to switch|Diesen Namen auf Arabisch lassen · zum Wechseln anklicken
Next prayer color|Farbe des nächsten Gebets
Next prayer color · name and time|Farbe des nächsten Gebets · Name und Uhrzeit
When this prayer is next|Wenn dieses Gebet als Nächstes ansteht
Keep normal appearance|Normales Aussehen beibehalten
Follow seconds · last digit|Letzte Sekundenziffer verfolgen
Official Fazilet city link (English timetable)|Offizieller Fazilet-Stadtlink (englischer Zeitplan)
Original colors by time remaining|Ursprüngliche Farben nach Restzeit
Mint|Minze
Amber|Bernstein
Peach|Pfirsich
Current gold|Aktueller Goldton
White|Weiß
Animation style|Animationsstil
Wave and screen movement|Welle und Bewegung auf dem Bildschirm
Bounce around the screen|Über den Bildschirm wandern
Wave speed · slide right for faster|Wellengeschwindigkeit · nach rechts wird es schneller
Wave width (%)|Wellenbreite (%)
Wave contrast (%)|Wellenkontrast (%)
Travel speed (px/s)|Bewegungsgeschwindigkeit (px/s)
Moving logo size limit (%)|Maximale Größe des bewegten Logos (%)
Logo size (px)|Logogröße (px)
Arch logo|Arch-Logo
Edit background|Hintergrund bearbeiten
Background color|Hintergrundfarbe
Edit Arch logo|Arch-Logo bearbeiten
Board and language|Tafel und Sprache
Artwork and styles|Grafik und Stile
Learning cards|Lernkarten
Display and schedule|Anzeige und Zeitplan
Right-click the background for rain, or an item for its appearance.|Rechtsklick auf den Hintergrund für den Ziffernregen oder auf ein Element für dessen Aussehen.
Could not verify this timetable. Previous city kept.|Zeitplan nicht bestätigt. Die bisherige Stadt bleibt eingestellt.
Open prayer board|Gebetstafel öffnen
Islamic New Year|Islamisches Neujahr
Start of Ramadan|Beginn des Ramadan
Day of Arafah|Tag von Arafat
Ashura|Aschura
today|heute
tomorrow|morgen
Unavailable|Nicht verfügbar
Date unavailable|Datum nicht verfügbar
Use HH:MM (00:00–23:59).|Format HH:MM verwenden (00:00–23:59).
Times must stay in chronological order.|Die Uhrzeiten müssen in zeitlicher Reihenfolge bleiben.
Could not verify city, timezone and current times. Previous location kept.|Stadt, Zeitzone und aktuelle Zeiten konnten nicht bestätigt werden. Der bisherige Standort bleibt eingestellt.
Selected: |Ausgewählt:\x20
Saved: |Gespeichert:\x20
Prayer Times · |Gebetszeiten ·\x20
Cairo|Kairo
 · Cairo local time| · Ortszeit Kairo
Sunrise|Sonnenaufgang
No next prayer confirmed|Kein nächstes Gebet bestätigt
Prayer times unavailable|Gebetszeiten nicht verfügbar
Prayer time bar|Gebetszeitleiste
Move to top center|Nach oben in die Mitte verschieben
Move to upper left|Nach links oben verschieben
Open board|Gebetstafel öffnen
Close bar|Leiste schließen
No confirmed timetable|Kein bestätigter Zeitplan
Rain preset name|Name der Regenvorlage
Earlier|Früher
Current|Aktuell
Select a saved preset first.|Zuerst eine gespeicherte Vorlage wählen.
Loaded: |Geladen:\x20
Use a name other than Earlier or Current.|Einen anderen Namen als „Früher“ oder „Aktuell“ wählen.
Load|Laden
Save named preset|Vorlage unter Namen speichern
Reset to current|Auf aktuelle Vorlage zurücksetzen
Card at tens boundaries|Karte bei vollen zehn Sekunden
0 · historical|0 · bisheriges Verhalten
Alternate 10 and 0|Abwechselnd 10 und 0
Logo brightness|Logohelligkeit
Logo brightness (%)|Logohelligkeit (%)''')


# German CLDR territory labels; source slugs remain the stable picker IDs.
_COUNTRIES = _catalog('''albania|Albanien
algeria|Algerien
antarctica|Antarktis
antigua-barbuda|Antigua und Barbuda
argentina|Argentinien
armenia|Armenien
australia|Australien
austria|Österreich
azerbaijan|Aserbaidschan
bangladesh|Bangladesch
belgium|Belgien
bolivia|Bolivien
bosnia-herzegovina|Bosnien und Herzegowina
botswana|Botsuana
brazil|Brasilien
brunei|Brunei Darussalam
bulgaria|Bulgarien
cambodia|Kambodscha
cameroon|Kamerun
canada|Kanada
cape-verde|Cabo Verde
cayman-islands|Kaimaninseln
central-african-republic|Zentralafrikanische Republik
chad|Tschad
colombia|Kolumbien
comoros|Komoren
congo-brazzaville|Kongo-Brazzaville
congo-kinshasa|Kongo-Kinshasa
cote-divoire|Côte d’Ivoire
croatia|Kroatien
cuba|Kuba
czechia|Tschechien
denmark|Dänemark
djibouti|Dschibuti
dominican-republic|Dominikanische Republik
egypt|Ägypten
equatorial-guinea|Äquatorialguinea
estonia|Estland
ethiopia|Äthiopien
fiji|Fidschi
finland|Finnland
france|Frankreich
french-guiana|Französisch-Guayana
gabon|Gabun
georgia|Georgien
germany|Deutschland
greece|Griechenland
greenland|Grönland
guinea-bissau|Guinea-Bissau
hong-kong|Hongkong
hungary|Ungarn
iceland|Island
india|Indien
indonesia|Indonesien
iraq|Irak
ireland|Irland
italy|Italien
jamaica|Jamaika
jordan|Jordanien
kazakhstan|Kasachstan
kenya|Kenia
kyrgyzstan|Kirgisistan
latvia|Lettland
lebanon|Libanon
libya|Libyen
lithuania|Litauen
luxembourg|Luxemburg
macao|Macau
madagascar|Madagaskar
maldives|Malediven
mauritania|Mauretanien
mexico|Mexiko
micronesia|Mikronesien
moldova|Republik Moldau
mongolia|Mongolei
morocco|Marokko
mozambique|Mosambik
myanmar-burma|Myanmar
netherlands|Niederlande
netherlands-antilles|Niederländische Antillen
new-caledonia|Neukaledonien
new-zealand|Neuseeland
north-korea|Nordkorea
north-macedonia|Nordmazedonien
northern-cyprus|Nordzypern
norway|Norwegen
palestine|Palästina
papua-new-guinea|Papua-Neuguinea
philippines|Philippinen
pitcairn-islands|Pitcairninseln
poland|Polen
qatar|Katar
reunion|Réunion
romania|Rumänien
russia|Russland
rwanda|Ruanda
saudi-arabia|Saudi-Arabien
serbia|Serbien
seychelles|Seychellen
singapore|Singapur
slovakia|Slowakei
slovenia|Slowenien
south-africa|Südafrika
south-korea|Südkorea
south-sudan|Südsudan
southern-cyprus|Südzypern
spain|Spanien
svalbard|Spitzbergen
sweden|Schweden
switzerland|Schweiz
syria|Syrien
tajikistan|Tadschikistan
tanzania|Tansania
timor-leste|Timor-Leste
trinidad-tobago|Trinidad und Tobago
tunisia|Tunesien
turkiye|Türkei
turks-caicos-islands|Turks- und Caicosinseln
united-arab-emirates|Vereinigte Arabische Emirate
united-kingdom|Vereinigtes Königreich
united-states|Vereinigte Staaten
uzbekistan|Usbekistan
vatican-city|Vatikanstadt
yemen|Jemen
zambia|Sambia
zimbabwe|Simbabwe''')


def country_label(slug: str, language=None) -> str:
    original = slug.replace('-', ' ').title()
    return _COUNTRIES.get(slug, original) if (language or LANGUAGE) == 'de' else original


def prayer_name(name, language=None):
    if (language or LANGUAGE) == 'de':
        return {'Sunrise': 'Sonnenaufgang', 'Isha': 'Ischa'}.get(name, name)
    return {'Sonnenaufgang': 'Sunrise', 'Ischa': 'Isha'}.get(name, name)


def german_date(day):
    weekday = ('Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa', 'So')[day.weekday()]
    month = ('Jan', 'Feb', 'Mär', 'Apr', 'Mai', 'Jun', 'Jul', 'Aug', 'Sep', 'Okt', 'Nov', 'Dez')[day.month-1]
    return f'{weekday}, {day.day}. {month} {day.year}'


def add_setting(Gtk, panel):
    label = tr('Interface language')
    panel.pack_start(Gtk.Label(label=label), False, False, 0)
    selector = Gtk.ComboBoxText()
    selector.get_accessible().set_name(label)
    selector.append('en', 'English')
    selector.append('de', 'Deutsch')
    selector.set_active_id(LANGUAGE)
    selector.connect('changed', lambda widget: save_language(widget.get_active_id()))
    panel.pack_start(selector, False, False, 0)


def watch_preference(GLib):
    """Reload the same process/mode so native GTK dialogs adopt the locale too."""
    import sys
    os.environ['LANGUAGE'] = LANGUAGE
    def refresh():
        if read_language() != LANGUAGE:
            os.execv(sys.executable, [sys.executable, *sys.argv])
        return True
    return GLib.timeout_add_seconds(1, refresh)
