"""Markierungskarten: Erkennung der QR-Codes in Fotos und Bildung der Befunde (M1, P1, B1 …)."""
from __future__ import annotations

import datetime as dt

KARTEN = {
    "mangel": {"code": "IKSTIKO:MANGEL", "titel": "MANGEL", "untertitel": "Ausbesserung erforderlich",
               "farbe": "#D32F2F", "schrift": "#FFFFFF"},
    "pruefen": {"code": "IKSTIKO:PRUEFEN", "titel": "PRÜFEN", "untertitel": "abweichend – nachrechnen / prüfen",
                "farbe": "#F2C200", "schrift": "#2B2300"},
    "behoben": {"code": "IKSTIKO:BEHOBEN", "titel": "BEHOBEN", "untertitel": "Mangel vor Ort behoben",
                "farbe": "#2E7D32", "schrift": "#FFFFFF"},
}
ZETTEL_CODE = "IKSTIKO:ZETTEL"  # QR-Code oben rechts auf dem Kontrollblatt
CODE_ZU_STATUS = {k["code"]: s for s, k in KARTEN.items()}
CODE_ZU_STATUS[ZETTEL_CODE] = "zettel"
PREFIX = {"mangel": "M", "pruefen": "P", "behoben": "B"}
GRUPPEN_ABSTAND = dt.timedelta(minutes=2)   # gleiche Karte innerhalb von 2 min = derselbe Befund
BEHOBEN_ABSTAND = dt.timedelta(minutes=30)  # Grün bis 30 min nach Rot = dieser Mangel wurde behoben


def _decoder():
    try:
        import zxingcpp
        return "zxing", zxingcpp
    except Exception:
        pass
    try:
        import cv2
        return "cv2", cv2
    except Exception:
        return None, None


def erkennung_verfuegbar() -> bool:
    return _decoder()[0] is not None


def karte_im_bild(im) -> str | None:
    """Sucht einen IK_StiKo-QR-Code im (PIL-)Bild. Gibt den Status, "zettel" (Kontrollblatt) oder None zurück."""
    art, mod = _decoder()
    if not art:
        return None
    versuche = [im]
    if max(im.size) > 2600:  # kleine Karte im großen Foto: erst verkleinert, dann voll
        k = im.copy()
        k.thumbnail((2600, 2600))
        versuche = [k, im]
    for bild in versuche:
        try:
            if art == "zxing":
                for r in mod.read_barcodes(bild):
                    s = CODE_ZU_STATUS.get(r.text.strip())
                    if s:
                        return s
            else:
                import numpy as np
                arr = np.asarray(bild.convert("RGB"))[:, :, ::-1]
                ok, texte, _pts, _ = mod.QRCodeDetector().detectAndDecodeMulti(arr)
                for t in (texte if ok else []):
                    s = CODE_ZU_STATUS.get((t or "").strip())
                    if s:
                        return s
        except Exception:
            continue
    return None


def bilde_befunde(photos) -> None:
    """Vergibt Befund-Nummern an markierte Fotos (Reihenfolge der Liste = Aufnahmereihenfolge).

    - gleiche Farbe, höchstens 2 min auseinander, keine andere Farbe dazwischen -> derselbe Befund
    - Grün kurz nach einem Rot -> gehört zu diesem Mangel (vor Ort behoben)
    - Grün ohne vorheriges Rot -> eigener Befund B1, B2 …
    Fotos ohne Farbe bleiben ohne Nummer."""
    zaehler = {"M": 0, "P": 0, "B": 0}
    letzte = None  # (status, nr, zeit)
    letzter_mangel = None  # (nr, zeit, schon_behoben)
    for p in photos:
        if p.status not in PREFIX:
            p.befund = ""
            continue
        t = p.taken_dt or dt.datetime.min
        if letzte and letzte[0] == p.status and abs(t - letzte[2]) <= GRUPPEN_ABSTAND:
            p.befund = letzte[1]
        elif p.status == "behoben" and letzter_mangel and abs(t - letzter_mangel[1]) <= BEHOBEN_ABSTAND \
                and (letzte and letzte[0] in ("mangel", "behoben") and letzte[1] == letzter_mangel[0]):
            p.befund = letzter_mangel[0]
        else:
            pre = PREFIX[p.status]
            zaehler[pre] += 1
            p.befund = f"{pre}{zaehler[pre]}"
        letzte = (p.status, p.befund, t)
        if p.status == "mangel":
            letzter_mangel = (p.befund, t, False)


def naechste_nummer(photos, status) -> str:
    pre = PREFIX.get(status)
    if not pre:
        return ""
    nrs = [int(p.befund[1:]) for p in photos if p.befund[:1] == pre and p.befund[1:].isdigit()]
    return f"{pre}{max(nrs, default=0) + 1}"
