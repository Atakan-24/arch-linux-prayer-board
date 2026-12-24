"""Downloads the Quran text once from alquran.cloud. Usage: fetch.py [en.sahih|de.bubenheim|tr.diyanet|...]"""
import json
import os
import sys
import threading
import unicodedata
import urllib.request
from pathlib import Path

TARGET = Path(__file__).with_name("data") / "quran.json"
URL = "https://api.alquran.cloud/v1/quran/"


def letters(text):
    """Letters only, without vowel marks and spelling variants of alif and ya."""
    text = "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) == "Lo")
    return text.replace("\u0671", "\u0627").replace("\u0649", "\u064a").replace("\u06cc", "\u064a")


def load(edition):
    request = urllib.request.Request(URL + edition, headers={"User-Agent": "desert-matrix"})
    with urllib.request.urlopen(request, timeout=60) as reply:
        return json.load(reply)["data"]["surahs"]


def fetch(translation="en.sahih"):
    arabic, other = load("quran-uthmani"), load(translation)
    basmala, result = letters(arabic[0]["ayahs"][0]["text"]), []
    for sura, meaning in zip(arabic, other):
        verses = []
        for verse, line in zip(sura["ayahs"], meaning["ayahs"]):
            text = verse["text"].replace("\ufeff", "").strip()
            words = text.split(" ")
            # The source puts the basmala before verse one. Here it is part of the header.
            if verse["numberInSurah"] == 1 and sura["number"] != 1 and letters(" ".join(words[:4])) == basmala:
                text = " ".join(words[4:])
            verses.append([text, line["text"].strip()])
        result.append({"nr": sura["number"], "ar": sura["name"], "name": sura["englishName"],
                       "ort": "Mecca" if sura["revelationType"] == "Meccan" else "Medina", "verse": verses})
    if len(result) != 114 or sum(len(s["verse"]) for s in result) != 6236 or not all(v[0] for s in result for v in s["verse"]):
        raise ValueError("The downloaded text is incomplete.")
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    tmp = TARGET.with_suffix(".tmp")
    tmp.write_text(json.dumps(result, ensure_ascii=False))
    os.replace(tmp, TARGET)


def dialog():
    """Small window on first start. True if the text is there afterwards."""
    sys.path.insert(0, str(Path.home() / ".local/share/desert-matrix/deck"))
    import cockpit as ck
    from cockpit import GLib, Gtk
    ck.style()
    window = Gtk.Dialog(title="Quran")
    window.add_buttons("Cancel", Gtk.ResponseType.CANCEL, "DOWNLOAD", Gtk.ResponseType.OK)
    box = window.get_content_area()
    box.set_border_width(24)
    box.set_spacing(14)
    note = Gtk.Label(label="The Quran text is downloaded once from alquran.cloud (about 5 MB).")
    choice, bar = Gtk.ComboBoxText(), Gtk.ProgressBar()
    for key, name in (("en.sahih", "English, Saheeh International"), ("de.bubenheim", "Deutsch, Bubenheim & Elyas"),
                      ("tr.diyanet", "Türkçe, Diyanet"), ("fr.hamidullah", "Français, Hamidullah"),
                      ("es.cortes", "Español, Cortes"), ("ur.jalandhry", "اردو, Jalandhry")):
        choice.append(key, name)
    choice.set_active(0)
    for item in (note, choice, bar):
        box.add(item)
    window.show_all()

    def work(edition):
        try:
            fetch(edition)
            GLib.idle_add(window.response, Gtk.ResponseType.ACCEPT)
        except Exception as error:
            GLib.idle_add(note.set_text, f"Download failed: {error}")
            GLib.idle_add(window.set_response_sensitive, Gtk.ResponseType.OK, True)
    while window.run() == Gtk.ResponseType.OK:
        window.set_response_sensitive(Gtk.ResponseType.OK, False)
        note.set_text("Loading …")
        threading.Thread(target=work, args=(choice.get_active_id(),), daemon=True).start()
        GLib.timeout_add(120, lambda: (bar.pulse(), True)[1])
    window.destroy()
    return TARGET.exists()


if __name__ == "__main__":
    fetch(*sys.argv[1:2])
    print("Saved:", TARGET)
