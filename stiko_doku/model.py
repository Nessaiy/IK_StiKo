"""Datenmodell, Bild-Hilfsfunktionen, Access-Import und Projektdatei."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import uuid
from dataclasses import asdict, dataclass, field

from PIL import Image, ImageOps

try:  # iPhone-Fotos (HEIC)
    from pillow_heif import register_heif_opener

    register_heif_opener()
except Exception:  # pragma: no cover - optional
    pass

Image.MAX_IMAGE_PIXELS = 400_000_000  # 360°-Bilder können sehr groß sein

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".tif", ".tiff", ".webp", ".bmp"}
INSTA_RAW_EXT = {".insp", ".insv"}
IMPORT_EXT = {".txt", ".json"}
AUDIO_EXT = {".m4a", ".mp3", ".wav", ".aac", ".webm"}
HANDY_JSON = "stiko_handy.json"
PROJECT_EXT = ".stiko"

FREIGABE_OPTIONEN = ["E-Mail", "Fotodokumentation", "Videokonferenz", "Ortstermin", "Sonstiges"]

# Ampel-Kennzeichnung der Bilder: Schlüssel -> (Bezeichnung, Kurztext im PDF, Farbe)
STATUS = {
    "ok": ("In Ordnung", "IN ORDNUNG", "#2E7D32"),
    "pruefen": ("Abweichung – Prüfung / Nachrechnung erforderlich", "PRÜFEN", "#E0A800"),
    "mangel": ("Mangel aus statischer Sicht – Ausbesserung erforderlich", "MANGEL", "#D32F2F"),
    "behoben": ("vor Ort behoben (Mangel / Abweichung)", "BEHOBEN", "#2E7D32"),
}
BEFUND_STATUS = ("mangel", "pruefen", "behoben")

# Feldname -> Beschriftung (Reihenfolge = Reihenfolge im Formular)
FORM_FIELDS = {
    "projekt_nr": "Projekt-Nr.",
    "kontroll_nr": "Kontroll-Nr.",
    "bauvorhaben": "Bauvorhaben",
    "bauherrschaft": "Bauherrschaft",
    "firma": "Ausführende Firma",
    "datum": "Datum",
    "uhrzeit": "Uhrzeit",
    "bauzustand": "Kontrollierter Bauzustand / Bauteile",
    "feststellungen": "Feststellungen",
    "beanstandungen": "Mängel aus statischer Sicht",
    "ort_datum": "Ort / Datum",
    "qtwp": "qTWP / Berechtigte Person",
    "fg_datum": "Freigabe erteilt am",
    "fg_nachweis": "Nachweis durch",
    "fg_person": "qTWP / Berechtigte Person (Freigabe)",
    "fg_bemerkung": "Bemerkung zur Freigabe",
    "entscheidung": "Freigabe auf dem Deckblatt (erteilt / nicht_erteilt)",
    "entscheidung_text": "Text zur Freigabe auf dem Deckblatt",
}

# Schreibweisen, die im Access-Export vorkommen dürfen (normalisiert: klein, ohne Sonderzeichen)
IMPORT_ALIASES = {
    "projekt_nr": ["projektnr", "projekt", "projektnummer", "pnr", "auftragsnr", "auftragsnummer", "auftrag"],
    "kontroll_nr": ["kontrollnr", "kontrollnummer", "kontrolle", "stikonr"],
    "bauvorhaben": ["bauvorhaben", "bv", "objekt", "vorhaben", "projektbezeichnung", "bezeichnung"],
    "bauherrschaft": ["bauherrschaft", "bauherr", "bauherrin", "auftraggeber", "ag"],
    "firma": ["firma", "ausfuehrendefirma", "ausfuehrende", "bauunternehmen", "unternehmer", "baufirma"],
    "datum": ["datum"],
    "uhrzeit": ["uhrzeit", "zeit"],
    "bauzustand": ["bauzustand", "bauteile", "kontrollierterbauzustand"],
    "feststellungen": ["feststellungen", "feststellung"],
    "beanstandungen": ["beanstandungen", "beanstandung"],
    "ort_datum": ["ortdatum", "ort"],
    "qtwp": ["qtwp", "berechtigteperson", "bearbeiter", "pruefer", "kontrolleur"],
}


@dataclass
class Photo:
    path: str
    taken: str = ""  # ISO-Zeitstempel der Aufnahme
    rotation: int = 0  # zusätzliche Drehung im Uhrzeigersinn (0/90/180/270)
    status: str = ""  # "", "ok", "pruefen", "mangel"
    text: str = ""
    is360: bool = False
    zeitquelle: str = ""  # exif / name / name_datum / datei
    erledigung: str = ""  # Text für die Freigabe (bei gelb/rot)
    befund: str = ""  # M1, P1, B1 … (Fotos mit gleicher Nummer = ein Befund)
    karte: str = ""  # per Karte erkannter Status
    audio: list = field(default_factory=list)  # [[datei, von_s, bis_s], …] zugeordnete Sprachabschnitte
    unsicher: list = field(default_factory=list)  # unsicher erkannte Wörter (zum Nachhören)
    id: str = field(default_factory=lambda: uuid.uuid4().hex)

    @property
    def offen(self) -> bool:
        return self.status in ("pruefen", "mangel")

    @property
    def taken_dt(self) -> dt.datetime | None:
        try:
            return dt.datetime.fromisoformat(self.taken)
        except (TypeError, ValueError):
            return None

    def label_zeit(self) -> str:
        d = self.taken_dt
        if not d:
            return ""
        if self.zeitquelle == "name_datum":
            return d.strftime("%d.%m.%Y")
        return d.strftime("%d.%m.%Y, %H:%M Uhr")

    @property
    def name(self) -> str:
        return os.path.basename(self.path)


@dataclass
class Projekt:
    art: str = "stiko"  # "stiko" = stichprobenhafte Kontrolle, "termin" = allgemeiner Baustellentermin
    form: dict = field(default_factory=lambda: {k: "" for k in FORM_FIELDS})
    fg_per: list = field(default_factory=list)
    zettel: Photo | None = None
    zettel2: Photo | None = None  # zweite Seite des Kontrollblatts (Fortsetzung)
    photos: list = field(default_factory=list)
    panos: list = field(default_factory=list)
    nachweise: list = field(default_factory=list)  # Fotos für die Freigabe (WhatsApp, E-Mail …)
    sprache: list = field(default_factory=list)  # eingelesene Sprachmemos (Datei, Start, Abschnitte)
    manuell_sortiert: bool = False

    # ---------- Speichern / Öffnen ----------
    def to_json(self, base: str | None = None) -> str:
        """base = Ordner der .stiko-Datei: Bilder darin (oder in Unterordnern) werden relativ gespeichert,
        damit der Ordner (z. B. StiKo1) verschoben oder auf einem anderen Rechner geöffnet werden kann."""

        def relpfad(pfad: str) -> str:
            if base and pfad:
                try:
                    a, b = os.path.normcase(os.path.abspath(pfad)), os.path.normcase(os.path.abspath(base))
                    if os.path.commonpath([a, b]) == b:
                        return os.path.relpath(os.path.abspath(pfad), os.path.abspath(base))
                except ValueError:  # anderes Laufwerk
                    pass
            return pfad

        def rel(p: Photo) -> dict:
            d = asdict(p)
            d["path"] = relpfad(p.path)
            d["audio"] = [[relpfad(a[0])] + list(a[1:]) for a in p.audio]
            return d

        d = {
            "programm": "IK_StiKo",
            "format": 3,
            "art": self.art,
            "form": self.form,
            "fg_per": self.fg_per,
            "zettel": rel(self.zettel) if self.zettel else None,
            "zettel2": rel(self.zettel2) if self.zettel2 else None,
            "photos": [rel(p) for p in self.photos],
            "panos": [rel(p) for p in self.panos],
            "nachweise": [rel(p) for p in self.nachweise],
            "sprache": [dict(s, datei=relpfad(s.get("datei", ""))) for s in self.sprache],
            "manuell_sortiert": self.manuell_sortiert,
        }
        return json.dumps(d, ensure_ascii=False, indent=2)

    def save(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.to_json(os.path.dirname(os.path.abspath(path))))

    @classmethod
    def load(cls, path: str) -> tuple["Projekt", list[str]]:
        """Lädt eine Projektdatei. Gibt (projekt, fehlende_dateien) zurück."""
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        base = os.path.dirname(os.path.abspath(path))
        fehlend: list[str] = []

        def mk(pd):
            if not pd:
                return None
            p = Photo(**{k: v for k, v in pd.items() if k in Photo.__dataclass_fields__})
            if pd.get("beanstandung") and not p.status:  # Dateien aus Version 0.0.1
                p.status = "mangel"
            if not os.path.isabs(p.path):  # relativ zum Ordner der .stiko-Datei
                p.path = os.path.normpath(os.path.join(base, p.path))
            p.audio = [[os.path.normpath(os.path.join(base, a[0]))] + list(a[1:]) for a in p.audio if a]
            if not os.path.exists(p.path):
                # Ordner verschoben? Im Ordner der Projektdatei suchen
                alt = os.path.join(base, os.path.basename(p.path))
                if os.path.exists(alt):
                    p.path = alt
                else:
                    fehlend.append(p.path)
                    return None
            return p

        pr = cls()
        pr.form.update({k: v for k, v in (d.get("form") or {}).items() if k in FORM_FIELDS})
        pr.fg_per = [x for x in d.get("fg_per", []) if x in FREIGABE_OPTIONEN]
        pr.art = d.get("art") if d.get("art") in ("stiko", "termin") else "stiko"
        pr.zettel = mk(d.get("zettel"))
        pr.zettel2 = mk(d.get("zettel2"))
        pr.photos = [p for p in (mk(x) for x in d.get("photos", [])) if p]
        pr.panos = [p for p in (mk(x) for x in d.get("panos", [])) if p]
        pr.nachweise = [p for p in (mk(x) for x in d.get("nachweise", [])) if p]
        pr.sprache = [dict(s, datei=os.path.normpath(os.path.join(base, s.get("datei", ""))))
                      for s in d.get("sprache", [])]
        pr.manuell_sortiert = bool(d.get("manuell_sortiert", False))
        return pr, fehlend

    # ---------- Hilfen ----------
    def alle_bilder(self) -> list:
        return self.photos + self.panos + self.nachweise + self.zettel_fotos()

    def zettel_fotos(self) -> list:
        return [z for z in (self.zettel, self.zettel2) if z]

    def known_paths(self, nachweise: bool = False) -> set[str]:
        src = self.nachweise if nachweise else self.photos + self.panos + self.zettel_fotos()
        return {os.path.normcase(os.path.abspath(p.path)) for p in src}

    def bildname(self, p: "Photo") -> str:
        if p in self.photos:
            return f"Bild {self.photos.index(p) + 1}"
        if p in self.panos:
            return f"360°-Aufnahme {self.panos.index(p) + 1}"
        return p.name

    def teilnummer(self, p: "Photo") -> str:
        """Bildnummer innerhalb des Befunds, z. B. „M1.2“ (Reihenfolge wie in der Fotoliste)."""
        if not p.befund:
            return ""
        gleiche = [x for x in self.photos + self.panos if x.befund == p.befund]
        return f"{p.befund}.{gleiche.index(p) + 1}" if p in gleiche else p.befund

    def _texte(self, ps) -> str:
        """Texte mehrerer Fotos eines Befunds; bei mehreren mit Bildnummer davor (M1.1: … M1.2: …)."""
        t = [(self.teilnummer(p), p.text.strip()) for p in ps if p.text.strip()]
        if len(t) <= 1:
            return t[0][1] if t else ""
        return "\n".join(f"{nr}: {x}" for nr, x in t)

    def befunde(self, nur_offen: bool = False) -> list[dict]:
        """Markierte Fotos zu Befunden zusammengefasst (gleiche Befund-Nummer = ein Befund).

        Rückgabe je Befund: nr, status (mangel/pruefen/behoben), behoben (bool), vorher [Fotos],
        nachher [Fotos], haupt (erstes Vorher-Foto, trägt Text und Erledigung), text, bilder (Bezeichnung)."""
        gruppen: dict[str, list] = {}
        for p in self.photos + self.panos:
            if p.status in BEFUND_STATUS:
                gruppen.setdefault(p.befund or f"_{p.id}", []).append(p)
        out = []
        for key, ps in gruppen.items():
            if any(p.status == "mangel" for p in ps):
                status = "mangel"
            elif any(p.status == "pruefen" for p in ps):
                status = "pruefen"
            else:
                status = "behoben"
            vorher = [p for p in ps if p.status != "behoben"] or ps
            nachher = [p for p in ps if p.status == "behoben"] if status != "behoben" else []
            behoben = status == "behoben" or bool(nachher)
            haupt = vorher[0]
            text = self._texte(vorher)
            nach_text = self._texte(nachher)
            out.append({
                "nr": "" if key.startswith("_") else key, "status": status, "behoben": behoben,
                "vorher": vorher, "nachher": nachher, "haupt": haupt, "text": text, "nach_text": nach_text,
                "bilder": ", ".join(self.bildname(p) for p in vorher),
                "bilder_nachher": ", ".join(self.bildname(p) for p in nachher),
            })
        if nur_offen:
            out = [b for b in out if b["status"] in ("mangel", "pruefen") and not b["behoben"]]
        return out

    def offene_punkte(self) -> list[tuple[str, "Photo"]]:
        """Offene Befunde (gelb/rot, nicht behoben) als [(Bezeichnung, Hauptfoto), …]."""
        return [((b["nr"] + " – " if b["nr"] else "") + b["bilder"], b["haupt"]) for b in self.befunde(True)]

    def sort_by_time(self) -> None:
        key = lambda p: (p.taken or "", p.name.lower())
        self.photos.sort(key=key)
        self.panos.sort(key=key)
        self.nachweise.sort(key=key)
        self.manuell_sortiert = False

    def zeitraum(self) -> tuple[dt.datetime, dt.datetime] | None:
        ts = [p.taken_dt for p in self.photos + self.panos if p.taken_dt]
        return (min(ts), max(ts)) if ts else None


# ---------------------------------------------------------------------------
# Bilder
# ---------------------------------------------------------------------------

# Zeitstempel im Dateinamen (WhatsApp und Handys entfernen oft die EXIF-Daten)
_NAME_PATTERNS = [
    # WhatsApp Desktop: "WhatsApp Image 2026-12-05 at 10.41.23" / "WhatsApp Bild 2026-12-05 um 10.41.23"
    (re.compile(r"(20\d\d)-(\d\d)-(\d\d) (?:at|um) (\d\d)\.(\d\d)\.(\d\d)"), "name"),
    # iPhone-Export: "PHOTO-2026-12-05-10-41-23"
    (re.compile(r"(20\d\d)-(\d\d)-(\d\d)-(\d\d)-(\d\d)-(\d\d)"), "name"),
    # Handykamera: "IMG_20261205_104123", "20261205_104123", "PXL_20261205_104123"
    (re.compile(r"(20\d\d)(\d\d)(\d\d)[_\-](\d\d)(\d\d)(\d\d)"), "name"),
    # WhatsApp Android: "IMG-20261205-WA0003" (nur Datum)
    (re.compile(r"(20\d\d)(\d\d)(\d\d)-WA\d+", re.I), "name_datum"),
]


def _time_from_name(name: str) -> tuple[dt.datetime, str] | None:
    for rx, quelle in _NAME_PATTERNS:
        m = rx.search(name)
        if m:
            try:
                return dt.datetime(*(int(x) for x in m.groups())), quelle
            except ValueError:
                continue
    return None


def read_taken(path: str) -> tuple[dt.datetime, str]:
    """Aufnahmezeit: EXIF, sonst aus dem Dateinamen, sonst Änderungsdatum der Datei."""
    try:
        with Image.open(path) as im:
            ex = im.getexif()
            sub = ex.get_ifd(0x8769)
            val = sub.get(36867) or sub.get(36868) or ex.get(306)
            if val:
                return dt.datetime.strptime(str(val).strip()[:19], "%Y:%m:%d %H:%M:%S"), "exif"
    except Exception:
        pass
    aus_name = _time_from_name(os.path.basename(path))
    if aus_name:
        return aus_name
    return dt.datetime.fromtimestamp(os.path.getmtime(path)).replace(microsecond=0), "datei"


def detect_360(path: str) -> bool:
    """Erkennt equirektangulare 360°-Bilder (Insta360-Export u. a.).

    Sicher über die XMP-Kennung "equirectangular"; ohne Kennung nur bei
    Seitenverhältnis 2:1 UND großer Breite (Handyfotos im 18:9-Format sind
    kleiner und werden so nicht verwechselt)."""
    try:
        with open(path, "rb") as f:
            head = f.read(512 * 1024)
        if b"equirectangular" in head.lower():
            return True
        with Image.open(path) as im:
            w, h = im.size
        return w >= 5000 and abs(w / h - 2.0) < 0.02
    except Exception:
        return False


def load_image(path: str, rotation: int = 0, max_side: int | None = None) -> Image.Image:
    """Bild laden, EXIF-Drehung anwenden, optional drehen und verkleinern."""
    im = Image.open(path)
    if max_side and im.format == "JPEG":
        im.draft("RGB", (max_side, max_side))  # schnelles Vorab-Verkleinern
    im = ImageOps.exif_transpose(im)
    if im.mode != "RGB":
        bg = Image.new("RGB", im.size, (255, 255, 255))
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg.paste(im, mask=im.split()[-1])
            im = bg
        else:
            im = im.convert("RGB")
    if rotation % 360:
        im = im.rotate(-rotation, expand=True)
    if max_side and max(im.size) > max_side:
        im.thumbnail((max_side, max_side), Image.LANCZOS)
    return im


def classify_files(paths: list[str]) -> dict[str, list[str]]:
    """Sortiert abgelegte Dateien nach Art."""
    out = {"bilder": [], "insta_raw": [], "import": [], "projekt": [], "audio": [], "handy": [], "unbekannt": []}
    for p in paths:
        if os.path.isdir(p):
            for root, _dirs, files in os.walk(p):
                sub = classify_files([os.path.join(root, f) for f in sorted(files)])
                for k in ("bilder", "insta_raw", "audio", "handy"):
                    out[k] += sub[k]
            continue
        ext = os.path.splitext(p)[1].lower()
        if os.path.basename(p).lower() == HANDY_JSON:
            out["handy"].append(p)
        elif ext in IMAGE_EXT:
            out["bilder"].append(p)
        elif ext in INSTA_RAW_EXT:
            out["insta_raw"].append(p)
        elif ext in IMPORT_EXT:
            out["import"].append(p)
        elif ext == PROJECT_EXT:
            out["projekt"].append(p)
        elif ext in AUDIO_EXT:
            out["audio"].append(p)
        else:
            out["unbekannt"].append(p)
    return out


def make_photo(path: str, nachweis: bool = False) -> Photo:
    t, quelle = read_taken(path)
    return Photo(path=os.path.abspath(path), taken=t.isoformat(), zeitquelle=quelle,
                 is360=False if nachweis else detect_360(path))


# ---------------------------------------------------------------------------
# Access-Import
# ---------------------------------------------------------------------------

def _norm(key: str) -> str:
    k = key.strip().lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        k = k.replace(a, b)
    return re.sub(r"[^a-z0-9]", "", k)


_ALIAS_LOOKUP = {_norm(f): f for f in FORM_FIELDS}
for _f, _al in IMPORT_ALIASES.items():
    for _a in _al:
        _ALIAS_LOOKUP.setdefault(_a, _f)


def read_import_file(path: str) -> dict[str, str]:
    """Liest den Access-Export (.txt/.json). Akzeptiert JSON oder Zeilen 'Feld: Wert' / 'Feld=Wert'.

    Gibt nur erkannte Formularfelder zurück."""
    raw = open(path, "rb").read()
    text = None
    for enc in ("utf-8-sig", "utf-16", "cp1252"):
        try:
            text = raw.decode(enc)
            if enc == "utf-16" and not raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
                continue
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        text = raw.decode("latin-1")
    text = text.strip()

    pairs: dict[str, str] = {}
    obj = None
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        pass
    if isinstance(obj, list) and obj and isinstance(obj[0], dict):
        obj = obj[0]
    if isinstance(obj, dict):
        for k, v in obj.items():
            pairs[str(k)] = "" if v is None else str(v)
    else:
        for line in text.splitlines():
            m = re.match(r"\s*([^:=]+?)\s*[:=]\s*(.*)$", line)
            if m:
                pairs[m.group(1)] = m.group(2).strip().strip('"')

    result = {}
    for k, v in pairs.items():
        f = _ALIAS_LOOKUP.get(_norm(k))
        if f and v.strip():
            result[f] = v.replace("\r\n", "\n").strip()
    return result


# ---------------------------------------------------------------------------
# Paket aus der Handy-App (ZIP mit stiko_handy.json, Fotos und Tonaufnahmen)
# ---------------------------------------------------------------------------

def ist_handy_zip(pfad: str) -> bool:
    import zipfile
    try:
        with zipfile.ZipFile(pfad) as z:
            return HANDY_JSON in z.namelist()
    except Exception:
        return False


def entpacke_handy_zip(pfad: str) -> str:
    """Entpackt das Handy-Paket in einen Ordner neben der ZIP-Datei (gleicher Name ohne .zip)."""
    import zipfile
    ziel = os.path.splitext(os.path.abspath(pfad))[0]
    os.makedirs(ziel, exist_ok=True)
    with zipfile.ZipFile(pfad) as z:
        for info in z.infolist():
            name = os.path.basename(info.filename)  # keine Unterordner / Pfadangaben übernehmen
            if not name or info.is_dir():
                continue
            ziel_datei = os.path.join(ziel, name)
            if not os.path.exists(ziel_datei):
                with z.open(info) as quelle, open(ziel_datei, "wb") as f:
                    f.write(quelle.read())
    return ziel


def lese_handy(json_pfad: str) -> dict:
    """-> {'form': {...}, 'fotos': {pfad: eintrag}, 'audio': {pfad: startzeit}}"""
    with open(json_pfad, encoding="utf-8") as f:
        d = json.load(f)
    base = os.path.dirname(os.path.abspath(json_pfad))
    norm = lambda name: os.path.normcase(os.path.join(base, os.path.basename(name)))
    form = {k: (d.get(q) or "").strip() for k, q in (("projekt_nr", "projekt_nr"), ("kontroll_nr", "kontroll_nr"),
                                                       ("bauvorhaben", "bauvorhaben")) if (d.get(q) or "").strip()}
    fotos = {norm(e["datei"]): e for e in d.get("fotos", []) if e.get("datei")}
    audio = {}
    for e in d.get("audio", []):
        try:
            audio[norm(e["datei"])] = dt.datetime.fromisoformat(e["start"])
        except (KeyError, ValueError):
            pass
    art = d.get("art") if d.get("art") in ("stiko", "termin") else ""
    return {"form": form, "fotos": fotos, "audio": audio, "art": art}
