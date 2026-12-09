"""QR-Code des Kontrollblatts in Fotos erkennen und Befund-Nummern (M1, P1, B1 …) bilden."""
from __future__ import annotations

import datetime as dt

# QR-Codes oben rechts auf dem Kontrollblatt (Seite 1 / Seite 2). Markierungskarten gibt es nicht mehr –
# die Kennzeichnung (Mangel / Prüfen / Behoben) läuft über die Knöpfe der Handy-App.
ZETTEL_CODE = "IKSTIKO:ZETTEL"
ZETTEL2_CODE = "IKSTIKO:ZETTEL2"
TERMIN_CODE = "IKSTIKO:TERMIN"    # Terminblatt (allgemeiner Baustellentermin), gleiche Lage des Codes
TERMIN2_CODE = "IKSTIKO:TERMIN2"
CODE_ZU_STATUS = {ZETTEL_CODE: "zettel", ZETTEL2_CODE: "zettel2", TERMIN_CODE: "zettel", TERMIN2_CODE: "zettel2"}
PREFIX = {"mangel": "M", "pruefen": "P", "behoben": "B"}
GRUPPEN_ABSTAND = dt.timedelta(minutes=2)   # gleiche Farbe innerhalb von 2 min = derselbe Befund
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


# Lage des QR-Codes auf dem Kontrollblatt (formular.py): linke obere Ecke des Codes 178,9 mm von links und
# 8,9 mm von oben, Kantenlänge 15,24 mm (gemessen am erzeugten PDF). Daraus lässt sich abschätzen, wo das ganze
# Blatt im Foto liegt.
_QR_X, _QR_Y, _QR_SEITE = 178.89, 8.89, 15.24
_BLATT_B, _BLATT_H = 210.0, 297.0
BLATT_MIN_ANTEIL = 0.6  # so viel vom Blatt muss im Foto liegen, damit es als Foto vom Kontrollblatt zählt


def _blatt_anteil(pos, breite, hoehe) -> float:
    """Anteil des Blattes (0…1), der innerhalb des Fotos liegt – geschätzt aus Lage und Größe des QR-Codes."""
    tl, tr, bl = pos.top_left, pos.top_right, pos.bottom_left
    ux, uy = (tr.x - tl.x) / _QR_SEITE, (tr.y - tl.y) / _QR_SEITE  # Pixel je mm entlang der Blattbreite
    vx, vy = (bl.x - tl.x) / _QR_SEITE, (bl.y - tl.y) / _QR_SEITE  # Pixel je mm entlang der Blatthöhe
    nx, ny, innen = 20, 28, 0
    for i in range(nx):
        X = -_QR_X + (i + 0.5) * _BLATT_B / nx
        for j in range(ny):
            Y = -_QR_Y + (j + 0.5) * _BLATT_H / ny
            px, py = tl.x + ux * X + vx * Y, tl.y + uy * X + vy * Y
            if 0 <= px < breite and 0 <= py < hoehe:
                innen += 1
    return innen / (nx * ny)


def blatt_im_bild(im) -> tuple[str | None, float]:
    """Sucht den QR-Code des Kontrollblatts. Gibt ("zettel" | "zettel2" | None, Anteil des Blattes im Foto) zurück.
    Ein kleiner Anteil heißt: Das Blatt liegt nur irgendwo mit im Bild (z. B. am Rand eines anderen Fotos)."""
    art, mod = _decoder()
    if not art:
        return None, 0.0
    versuche = [im]
    if max(im.size) > 2600:  # erst verkleinert (schnell), dann in voller Größe
        k = im.copy()
        k.thumbnail((2600, 2600))
        versuche = [k, im]
    for bild in versuche:
        try:
            if art == "zxing":
                for r in mod.read_barcodes(bild):
                    s = CODE_ZU_STATUS.get(r.text.strip())
                    if s:
                        return s, _blatt_anteil(r.position, *bild.size)
            else:
                import numpy as np
                arr = np.asarray(bild.convert("RGB"))[:, :, ::-1]
                ok, texte, _pts, _ = mod.QRCodeDetector().detectAndDecodeMulti(arr)
                for t in (texte if ok else []):
                    s = CODE_ZU_STATUS.get((t or "").strip())
                    if s:
                        return s, 1.0  # ohne Lageangabe: wie bisher als Blatt werten
        except Exception:
            continue
    return None, 0.0


def karte_im_bild(im) -> str | None:
    """Nur der Code ("zettel" / "zettel2"), wenn das Blatt überwiegend im Foto liegt."""
    s, anteil = blatt_im_bild(im)
    return s if s and anteil >= BLATT_MIN_ANTEIL else None


def bilde_befunde(photos) -> None:
    """Vergibt Befund-Nummern an von Hand markierte Fotos (Reihenfolge der Liste = Aufnahmereihenfolge).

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
