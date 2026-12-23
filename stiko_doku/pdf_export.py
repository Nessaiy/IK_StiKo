"""PDF-Ausgabe.

Kontrolle:  Formular (Seite 1), Zettel-Foto, Fotodokumentation, 360°-Aufnahmen
Freigabe:   Freigabe-Seite, Bezugsbilder aus der Kontrolle, Nachweisfotos

Dateigröße: Alle Bilder werden zunächst in normaler Qualität erzeugt. Liegt die Summe über der
eingestellten Obergrenze, werden sie stufenweise verkleinert (LEVELS), bis das PDF passt.
"""
from __future__ import annotations

import io
import os
from xml.sax.saxutils import escape

from PIL import Image
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, Image as RLImage, NextPageTemplate,
                                KeepTogether, PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle)

from . import pano as pano_mod
from .model import FREIGABE_OPTIONEN, STATUS, Projekt, load_image
from .resources import ENTSCHEIDUNG, FIRMA, FUSSZEILE, art_texte, asset

NAVY = colors.HexColor("#1A2B47")
GOLD = colors.HexColor("#C8990A")
GREY = colors.HexColor("#8A9099")
TEXT = colors.HexColor("#28334A")
FILL = colors.HexColor("#EEF2F7")
LINE = colors.HexColor("#BFC5CE")
RED = colors.HexColor("#D32F2F")
STATUS_COL = {k: colors.HexColor(v[2]) for k, v in STATUS.items()}
STATUS_TEXT = {"ok": "#2E7D32", "pruefen": "#9A7300", "mangel": "#D32F2F", "behoben": "#2E7D32"}  # lesbar auf Weiß

PAGE_W, PAGE_H = A4
MARGIN_X = 15 * mm
MARGIN_BOTTOM = 18 * mm
HEADER_H = 27 * mm  # Abstand Blattoberkante -> Inhalt (Folgeseiten)

# Verkleinerungsstufen: (Maßstab, JPEG-Qualität)
LEVELS = [(1.0, 85), (0.85, 80), (0.72, 76), (0.6, 72), (0.5, 68), (0.42, 64), (0.35, 60), (0.3, 55)]
PHOTO_PX = {2: 2000, 4: 1400, 6: 1100}
RESERVE = 400 * 1024  # Platz für Schrift, Logo, Text

FONT, BOLD = "Helvetica", "Helvetica-Bold"


def _setup_fonts():
    """Arial (Windows) bevorzugt, sonst metrisch gleiche Ersatzschrift, sonst Helvetica."""
    global FONT, BOLD
    windir = os.environ.get("WINDIR", r"C:\Windows")
    candidates = [
        (os.path.join(windir, "Fonts", "arial.ttf"), os.path.join(windir, "Fonts", "arialbd.ttf")),
        ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
    ]
    for reg, bold in candidates:
        if os.path.exists(reg) and os.path.exists(bold):
            try:
                pdfmetrics.registerFont(TTFont("StikoSans", reg))
                pdfmetrics.registerFont(TTFont("StikoSans-Bold", bold))
                pdfmetrics.registerFontFamily("StikoSans", normal="StikoSans", bold="StikoSans-Bold",
                                              italic="StikoSans", boldItalic="StikoSans-Bold")
                FONT, BOLD = "StikoSans", "StikoSans-Bold"
                return
            except Exception:
                continue


# ---------------------------------------------------------------------------
# Bilder mit einstellbarer Kompression
# ---------------------------------------------------------------------------

class Img:
    """Ein Bild für das PDF. Hält die Fassung in voller Qualität und die aktuelle Stufe."""

    def __init__(self, im: Image.Image):
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=LEVELS[0][1], optimize=True)
        self.data0, self.size0 = buf.getvalue(), im.size
        self.data, self.size = self.data0, self.size0

    def apply(self, scale: float, quality: int):
        if scale >= 1.0 and quality >= LEVELS[0][1]:
            self.data, self.size = self.data0, self.size0
            return
        im = Image.open(io.BytesIO(self.data0))
        w, h = self.size0
        im = im.resize((max(1, round(w * scale)), max(1, round(h * scale))), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=quality, optimize=True)
        self.data, self.size = buf.getvalue(), im.size


# ---------------------------------------------------------------------------
# Hilfen
# ---------------------------------------------------------------------------

def _esc(text: str) -> str:
    return escape(text or "").replace("\n", "<br/>")


def _style(size=9.5, bold=False, color=TEXT, align=0, leading=None):
    return ParagraphStyle("s", fontName=BOLD if bold else FONT, fontSize=size,
                          leading=leading or size * 1.25, textColor=color, alignment=align)


def _draw_img(c, img: Img, x, y, w, h):
    c.drawImage(ImageReader(io.BytesIO(img.data)), x, y, w, h)


def _fit(iw, ih, bw, bh):
    s = min(bw / iw, bh / ih)
    return iw * s, ih * s


def _spaced(c, x, y, text, font, size, color, space=0.8):
    c.saveState()
    t = c.beginText(x, y)
    t.setFont(font, size)
    t.setCharSpace(space)
    t.setFillColor(color)
    t.textOut(text)
    c.drawText(t)
    c.restoreState()


def _truncate(text, font, size, width):
    if pdfmetrics.stringWidth(text, font, size) <= width:
        return text
    while text and pdfmetrics.stringWidth(text + " …", font, size) > width:
        text = text[:-1]
    return text.rstrip() + " …"


def _fit_paragraph(text, width, max_h, color=TEXT):
    """Text so setzen, dass er in die Höhe passt (Schrift notfalls kleiner, zuletzt kürzen)."""
    if not text.strip():
        return None, 0
    for fs in (8.5, 8, 7.5, 7, 6.5):
        p = Paragraph(_esc(text), _style(fs, color=color))
        _w, h = p.wrap(width, max_h)
        if h <= max_h:
            return p, h
    words = text.split()
    lo, hi = 0, len(words)
    st = _style(6.5, color=color)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        _w, h = Paragraph(_esc(" ".join(words[:mid]) + " …"), st).wrap(width, max_h)
        lo, hi = (mid, hi) if h <= max_h else (lo, mid - 1)
    p = Paragraph(_esc(" ".join(words[:lo]) + " …"), st)
    _w, h = p.wrap(width, max_h)
    return p, h


def _frame_and_badge(c, photo, x, y, w, h):
    """Farbiger Rahmen + Kennzeichen oben links im Bild (grün/gelb/rot), sonst dünne Linie."""
    if photo.status in STATUS:
        col = STATUS_COL[photo.status]
        c.setStrokeColor(col)
        c.setLineWidth(2.4)
        c.rect(x - 0.9 * mm, y - 0.9 * mm, w + 1.8 * mm, h + 1.8 * mm)
        txt = STATUS[photo.status][1]
        bw = pdfmetrics.stringWidth(txt, BOLD, 7.5) + 4 * mm
        bh = 5 * mm
        bx, by = x + 1.5 * mm, y + h - 1.5 * mm - bh
        c.setFillColor(col)
        c.roundRect(bx, by, bw, bh, 1 * mm, fill=1, stroke=0)
        c.setFillColor(colors.HexColor("#2B2300") if photo.status == "pruefen" else colors.white)
        c.setFont(BOLD, 7.5)
        c.drawString(bx + 2 * mm, by + 1.6 * mm, txt)
    else:
        c.setStrokeColor(LINE)
        c.setLineWidth(0.4)
        c.rect(x, y, w, h)


def _label_color(photo):
    return colors.HexColor(STATUS_TEXT[photo.status]) if photo.status in STATUS else NAVY


# ---------------------------------------------------------------------------
# Seitenrahmen
# ---------------------------------------------------------------------------

class _NumberedCanvas(rl_canvas.Canvas):
    """Fußzeile mit 'Seite x von y'."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._pages = []

    def showPage(self):
        self._pages.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        n = len(self._pages)
        for st in self._pages:
            self.__dict__.update(st)
            self._footer(n)
            super().showPage()
        super().save()

    def _footer(self, total):
        self.saveState()
        self.setStrokeColor(GOLD)
        self.setLineWidth(0.8)
        self.line(MARGIN_X, 13 * mm, PAGE_W - MARGIN_X, 13 * mm)
        self.setFont(FONT, 6.5)
        self.setFillColor(GREY)
        self.drawCentredString(PAGE_W / 2, 9 * mm, FUSSZEILE)
        self.drawRightString(PAGE_W - MARGIN_X, 5 * mm, f"Seite {self._pageNumber} von {total}")
        self.restoreState()


def _header(projekt: Projekt, titel: str, datum_key: str):
    f = projekt.form
    logo = asset("logo.png")

    def draw(c, _doc):
        c.saveState()
        lh = 11 * mm
        c.drawImage(logo, MARGIN_X, PAGE_H - 8 * mm - lh, lh * 10 / 3, lh, mask="auto")
        x = PAGE_W - MARGIN_X
        c.setFillColor(NAVY)
        c.setFont(BOLD, 9.5)
        c.drawRightString(x, PAGE_H - 11 * mm, titel)
        teile = []
        if f.get("projekt_nr"):
            teile.append(f"Projekt-Nr. {f['projekt_nr']}")
        if f.get("kontroll_nr"):
            teile.append(f"{art_texte(projekt.art)['nr']} {f['kontroll_nr']}")
        if f.get(datum_key):
            teile.append(f[datum_key])
        c.setFont(FONT, 7.5)
        c.setFillColor(GREY)
        c.drawRightString(x, PAGE_H - 15 * mm, "  ·  ".join(teile))
        if f.get("bauvorhaben"):
            bv = _truncate(f["bauvorhaben"].replace("\n", ", "), FONT, 7.5, 110 * mm)
            c.drawRightString(x, PAGE_H - 18.5 * mm, bv)
        c.setStrokeColor(GOLD)
        c.setLineWidth(0.8)
        c.line(MARGIN_X, PAGE_H - 22 * mm, PAGE_W - MARGIN_X, PAGE_H - 22 * mm)
        c.restoreState()

    return draw


# ---------------------------------------------------------------------------
# Flowables
# ---------------------------------------------------------------------------

class SectionHeading(Flowable):
    def __init__(self, text, right_text="", right_color=GREY):
        super().__init__()
        self.text, self.right_text, self.right_color = text, right_text, right_color
        self.keepWithNext = 1

    def wrap(self, aw, ah):
        self.aw = aw
        return aw, 8 * mm

    def draw(self):
        c = self.canv
        c.setFillColor(GOLD)
        c.rect(0, 1.6 * mm, 1.3 * mm, 4.4 * mm, fill=1, stroke=0)
        _spaced(c, 3.5 * mm, 2.4 * mm, self.text.upper(), BOLD, 9.5, NAVY)
        if self.right_text:
            c.setFont(FONT, 8)
            c.setFillColor(self.right_color)
            c.drawRightString(self.aw, 2.4 * mm, self.right_text)


class CheckRow(Flowable):
    def __init__(self, options, checked):
        super().__init__()
        self.options, self.checked = options, set(checked)

    def wrap(self, aw, ah):
        self.aw = aw
        return aw, 5 * mm

    def draw(self):
        c = self.canv
        s, pad = 3.2 * mm, 1.5 * mm
        fs, gap = 9, 5.5 * mm

        def total(fs, gap):
            return sum(s + pad + pdfmetrics.stringWidth(o, FONT, fs) for o in self.options) + gap * (len(self.options) - 1)
        while total(fs, gap) > self.aw and gap > 2.5 * mm:
            gap -= 0.5 * mm
        while total(fs, gap) > self.aw and fs > 7:
            fs -= 0.5
        x = 0
        for o in self.options:
            c.setStrokeColor(NAVY)
            c.setLineWidth(0.7)
            c.rect(x, 0.6 * mm, s, s, fill=0)
            if o in self.checked:
                c.setLineWidth(1.2)
                c.line(x + 0.6 * mm, 2.2 * mm, x + 1.4 * mm, 1.2 * mm)
                c.line(x + 1.4 * mm, 1.2 * mm, x + 2.8 * mm, 3.4 * mm)
            c.setFillColor(TEXT)
            c.setFont(FONT, fs)
            c.drawString(x + s + pad, 1.1 * mm, o)
            x += s + pad + pdfmetrics.stringWidth(o, FONT, fs) + gap


class DecisionRow(Flowable):
    """☐ Freigabe erteilt   ☐ Freigabe nicht erteilt – die gewählte Möglichkeit angekreuzt und farbig."""

    FARBE = {"erteilt": STATUS_COL["ok"], "nicht_erteilt": STATUS_COL["mangel"]}

    def __init__(self, gewaehlt):
        super().__init__()
        self.gewaehlt = gewaehlt

    def wrap(self, aw, ah):
        return aw, 7 * mm

    def draw(self):
        c = self.canv
        s = 4.2 * mm
        x = 0
        for key, text in ENTSCHEIDUNG.items():
            an = key == self.gewaehlt
            col = self.FARBE[key] if an else NAVY
            c.setStrokeColor(col)
            c.setLineWidth(1.2 if an else 0.8)
            c.rect(x, 1 * mm, s, s, fill=0)
            if an:
                c.setLineWidth(1.6)
                c.line(x + 0.8 * mm, 3.0 * mm, x + 1.8 * mm, 1.8 * mm)
                c.line(x + 1.8 * mm, 1.8 * mm, x + 3.6 * mm, 4.6 * mm)
            c.setFillColor(col if an else TEXT)
            font = BOLD if an else FONT
            c.setFont(font, 10.5)
            c.drawString(x + s + 2.2 * mm, 1.7 * mm, text)
            x += s + 2.2 * mm + pdfmetrics.stringWidth(text, font, 10.5) + 14 * mm


LEGENDE = {"mangel": "Mangel aus statischer Sicht – Ausbesserung erforderlich",
           "pruefen": "Abweichung – Prüfung / Nachrechnung erforderlich",
           "behoben": "vor Ort behoben", "ok": "in Ordnung"}


class Legend(Flowable):
    """Erklärung der Farbkennzeichnung (Schrift wird bei Bedarf kleiner, damit es in eine Zeile passt)."""

    def __init__(self, keys=("mangel", "pruefen", "behoben")):
        super().__init__()
        self.keys = keys

    def wrap(self, aw, ah):
        self.aw = aw
        return aw, 5 * mm

    def draw(self):
        c = self.canv
        t = "Kennzeichnung der Fotos:"
        keys = self.keys

        def breite(fs, gap):
            return (pdfmetrics.stringWidth(t, BOLD, fs) + 3 * mm
                    + sum(4.2 * mm + pdfmetrics.stringWidth(LEGENDE.get(k, STATUS[k][0]), FONT, fs) for k in keys)
                    + max(len(keys) - 1, 0) * gap)
        fs, gap = 8.2, 5 * mm
        while breite(fs, gap) > self.aw and gap > 2.5 * mm:
            gap -= 0.5 * mm
        while breite(fs, gap) > self.aw and fs > 6.5:
            fs -= 0.2
        c.setFont(BOLD, fs)
        c.setFillColor(NAVY)
        c.drawString(0, 1.3 * mm, t)
        x = pdfmetrics.stringWidth(t, BOLD, fs) + 3 * mm
        for key in keys:
            c.setFillColor(STATUS_COL[key])
            c.rect(x, 1 * mm, 3 * mm, 3 * mm, fill=1, stroke=0)
            c.setFillColor(TEXT)
            c.setFont(FONT, fs)
            c.drawString(x + 4.2 * mm, 1.3 * mm, LEGENDE.get(key, STATUS[key][0]))
            x += 4.2 * mm + pdfmetrics.stringWidth(LEGENDE.get(key, STATUS[key][0]), FONT, fs) + gap


class FullImagePage(Flowable):
    """Ein Bild seitengroß (Foto des Stiko-Zettels)."""

    def __init__(self, title, img: Img, right_text=""):
        super().__init__()
        self.title, self.img, self.right_text = title, img, right_text

    def wrap(self, aw, ah):
        self.aw, self.ah = aw, ah - 1
        return self.aw, self.ah

    def draw(self):
        c = self.canv
        hd = SectionHeading(self.title, self.right_text)
        hd.wrap(self.aw, 0)
        hd.drawOn(c, 0, self.ah - 8 * mm)
        bw, bh = self.aw, self.ah - 11 * mm
        w, h = _fit(*self.img.size, bw, bh)
        x, y = (bw - w) / 2, self.ah - 11 * mm - h
        _draw_img(c, self.img, x, y, w, h)
        c.setStrokeColor(LINE)
        c.setLineWidth(0.4)
        c.rect(x, y, w, h)


class PhotoPage(Flowable):
    """Raster mit 2, 4 oder 6 Fotos inkl. Beschriftung.

    items: [(photo, beschriftung, Img), …]"""

    LAYOUT = {2: (1, 2), 4: (2, 2), 6: (2, 3)}

    def __init__(self, items, per_page, heading, right_text):
        super().__init__()
        self.items, self.per_page, self.heading, self.right_text = items, per_page, heading, right_text

    def wrap(self, aw, ah):
        self.aw, self.ah = aw, ah - 1
        return self.aw, self.ah

    def draw(self):
        c = self.canv
        hd = SectionHeading(self.heading, self.right_text)
        hd.wrap(self.aw, 0)
        hd.drawOn(c, 0, self.ah - 8 * mm)

        cols, rows = self.LAYOUT[self.per_page]
        gap_x, gap_y = 7 * mm, 5 * mm
        top = self.ah - 11 * mm
        cw = (self.aw - gap_x * (cols - 1)) / cols
        ch = (top - gap_y * (rows - 1)) / rows
        cap_h = 20 * mm if self.per_page < 6 else 16 * mm
        groessen = [_fit(*img.size, cw, ch - cap_h) for _p, _l, img in self.items]
        for i, (photo, label, img) in enumerate(self.items):
            col, row = i % cols, i // cols
            x0 = col * (cw + gap_x)
            y_top = top - row * (ch + gap_y)
            w, h = groessen[i]
            # Fotos linksbündig, Beschriftung immer über die ganze Spalte und je Reihe auf gleicher Höhe, ob hochkant oder quer
            x, y = x0, y_top - max(g[1] for g in groessen[row * cols:(row + 1) * cols])
            _draw_img(c, img, x, y, w, h)
            _frame_and_badge(c, photo, x, y, w, h)
            ty = y - 5 * mm
            c.setFont(BOLD, 9)
            c.setFillColor(_label_color(photo))
            c.drawString(x0, ty, label)
            c.setFont(FONT, 8)
            c.setFillColor(GREY)
            c.drawString(x0 + pdfmetrics.stringWidth(label, BOLD, 9) + 2.5 * mm, ty, photo.label_zeit())
            p, ph = _fit_paragraph(photo.text, cw, cap_h - 7 * mm)
            if p:
                p.drawOn(c, x0, ty - 1.6 * mm - ph)


class PanoPage(Flowable):
    """360°-Aufnahme: Panorama + sechs Blickrichtungen auf einer Seite."""

    def __init__(self, photo, nr, pano: Img, faces: list):
        super().__init__()
        self.photo, self.nr, self.pano, self.faces = photo, nr, pano, faces

    def wrap(self, aw, ah):
        self.aw, self.ah = aw, ah - 1
        return self.aw, self.ah

    def draw(self):
        c = self.canv
        ph = self.photo
        rt = ph.label_zeit()
        if ph.status in STATUS:
            rt = STATUS[ph.status][0] + "  ·  " + rt
        hd = SectionHeading(f"360°-Aufnahme {self.nr}", rt,
                            colors.HexColor(STATUS_TEXT[ph.status]) if ph.status in STATUS else GREY)
        hd.wrap(self.aw, 0)
        hd.drawOn(c, 0, self.ah - 8 * mm)

        gap = 4 * mm
        lab = 5 * mm
        remark_h = 14 * mm if ph.text.strip() else 0
        top = self.ah - 11 * mm
        pano_w = self.aw
        s = (self.aw - 2 * gap) / 3
        need = pano_w / 2 + lab + gap + 2 * (s + lab) + gap + remark_h
        if need > top:
            pano_w = max(self.aw * 0.6, (top - (lab + gap + 2 * (s + lab) + gap + remark_h)) * 2)
            need = pano_w / 2 + lab + gap + 2 * (s + lab) + gap + remark_h
            if need > top:
                s = (top - pano_w / 2 - lab - 2 * gap - 2 * lab - remark_h) / 2
        pano_h = pano_w / 2
        px = (self.aw - pano_w) / 2
        py = top - pano_h
        _draw_img(c, self.pano, px, py, pano_w, pano_h)
        _frame_and_badge(c, ph, px, py, pano_w, pano_h)
        c.setFont(FONT, 7.5)
        c.setFillColor(GREY)
        c.drawCentredString(self.aw / 2, py - 3.8 * mm,
                            "Panorama 360° – Bildmitte entspricht der Blickrichtung „Vorn“")

        grid_w = 3 * s + 2 * gap
        gx0 = (self.aw - grid_w) / 2
        y_row_top = py - lab - gap
        for i, (name, img) in enumerate(self.faces):
            col, row = i % 3, i // 3
            x = gx0 + col * (s + gap)
            y = y_row_top - row * (s + lab) - s
            _draw_img(c, img, x, y, s, s)
            c.setStrokeColor(LINE)
            c.setLineWidth(0.4)
            c.rect(x, y, s, s)
            c.setFont(BOLD, 8)
            c.setFillColor(NAVY)
            c.drawCentredString(x + s / 2, y - 3.8 * mm, name)

        if remark_h:
            y_bottom = y_row_top - 2 * (s + lab) - gap
            p, h = _fit_paragraph(ph.text, self.aw, remark_h)
            if p:
                p.drawOn(c, 0, y_bottom - h)


# ---------------------------------------------------------------------------
# Bausteine für Seite 1
# ---------------------------------------------------------------------------

def _boxed(lines_flowables, width, min_rows=3):
    rows = [[f] for f in lines_flowables]
    while len(rows) < min_rows:
        rows.append([Paragraph("&nbsp;", _style())])
    t = Table(rows, colWidths=[width])
    t.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.8, NAVY),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 1.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
        ("TOPPADDING", (0, 0), (-1, 0), 4),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 4),
    ]))
    return t


def _text_rows(text):
    if not (text or "").strip():
        return []
    return [Paragraph(_esc(line) if line.strip() else "&nbsp;", _style(9.5))
            for line in text.strip("\n").split("\n")]


def _befund_rows(befunde, stati, ueberschrift):
    """Automatische Liste der markierten Befunde (z. B. „M1 (Bild 3, 4): … – vor Ort behoben (Bild 5)“)."""
    sel = [b for b in befunde if b["status"] in stati]
    if not sel:
        return []
    farbe = STATUS_TEXT[stati[0]]
    gruen = STATUS_TEXT["behoben"]
    rows = [Paragraph(f'<font color="{farbe}"><b>{escape(ueberschrift)}</b></font>', _style(8.5))] if ueberschrift else []
    for b in sel:
        fb = STATUS_TEXT[b["status"]]
        bez = f'{b["nr"]} ({b["bilder"]})' if b["nr"] else b["bilder"]
        txt = b["text"].replace("\n", " ") or "siehe Fotodokumentation"
        zeile = f'<font color="{fb}"><b>{escape(bez)}</b></font> – {_esc(txt)}'
        if b["status"] != "behoben" and b["behoben"]:
            zeile += f'<br/><font color="{gruen}"><b>→ vor Ort behoben ({escape(b["bilder_nachher"])})</b></font>'
            if b["nach_text"]:
                zeile += " – " + _esc(b["nach_text"].replace("\n", " "))
        elif b["status"] == "behoben":
            zeile = f'<font color="{gruen}"><b>{escape(bez)} – vor Ort behoben</b></font> – {_esc(txt)}'
        rows.append(Paragraph(zeile, _style(9)))
    return rows


def _logo_titel(titel, untertitel):
    logo = RLImage(asset("logo.png"), width=80 * mm, height=24 * mm)
    logo.hAlign = "CENTER"
    return [logo, Spacer(1, 4 * mm),
            Paragraph(titel, _style(15, True, NAVY, TA_CENTER, 18)),
            Paragraph(untertitel, _style(8, color=GREY, align=TA_CENTER)),
            Spacer(1, 4 * mm)]


def _kopf(f, width, letzte_zeile, nr_label="Kontroll-Nr."):
    st_lab = _style(8.5, bold=True, color=NAVY)
    st_val = _style(9.5)
    L = 32 * mm
    V = width / 2 - L
    P = lambda k: Paragraph(_esc(f.get(k, "")), st_val)
    Lb = lambda s: Paragraph(s, st_lab)
    (l1, k1), (l2, k2) = letzte_zeile
    data = [
        [Lb("Projekt-Nr."), P("projekt_nr"), Lb(nr_label), P("kontroll_nr")],
        [Lb("Bauvorhaben"), P("bauvorhaben"), "", ""],
        [Lb("Bauherrschaft"), P("bauherrschaft"), "", ""],
        [Lb("Ausführende Firma"), P("firma"), "", ""],
        [Lb(l1), P(k1), Lb(l2), P(k2)],
    ]
    t = Table(data, colWidths=[L, V, L, V])
    t.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 1, NAVY),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, LINE),
        ("BACKGROUND", (0, 0), (0, -1), FILL),
        ("BACKGROUND", (2, 0), (2, 0), FILL),
        ("BACKGROUND", (2, 4), (2, 4), FILL),
        ("SPAN", (1, 1), (3, 1)), ("SPAN", (1, 2), (3, 2)), ("SPAN", (1, 3), (3, 3)),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def _unterschrift(width, links, rechts, rechts_label="qTWP / Berechtigte Person"):
    st_val = _style(9.5)
    half = (width - 12 * mm) / 2
    sig = Table([
        [Paragraph(_esc(links), st_val), "", Paragraph(_esc(rechts), st_val)],
        [Paragraph("Ort / Datum", _style(7.5, color=GREY)), "", Paragraph(rechts_label, _style(7.5, color=GREY))],
    ], colWidths=[half, 12 * mm, half])
    sig.setStyle(TableStyle([
        ("LINEABOVE", (0, 1), (0, 1), 0.8, NAVY), ("LINEABOVE", (2, 1), (2, 1), 0.8, NAVY),
        ("VALIGN", (0, 0), (-1, 0), "BOTTOM"),
        ("TOPPADDING", (0, 0), (-1, 0), 7 * mm), ("BOTTOMPADDING", (0, 0), (-1, 0), 1),
        ("TOPPADDING", (0, 1), (-1, 1), 1.5), ("LEFTPADDING", (0, 0), (-1, -1), 2),
    ]))
    return sig


def _seite1(projekt: Projekt, width, anlagen: str):
    f = projekt.form
    t = art_texte(projekt.art)
    story = _logo_titel(t["titel"], t["unter"])
    story.append(_kopf(f, width, (("Datum", "datum"), ("Uhrzeit", "uhrzeit")), t["nr"]))
    befunde = projekt.befunde()

    story += [Spacer(1, 3 * mm), SectionHeading(t["bauzustand"]),
              _boxed(_text_rows(f.get("bauzustand")), width)]

    rows = _text_rows(f.get("feststellungen"))
    gelb = _befund_rows(befunde, ("pruefen",), "Abweichungen – Prüfung / Nachrechnung erforderlich:")
    if rows and gelb:
        rows.append(Spacer(1, 1.5 * mm))
    story += [Spacer(1, 3 * mm), SectionHeading(t["feststellungen"]), _boxed(rows + gelb, width)]

    rows = _text_rows(f.get("beanstandungen"))
    rot = _befund_rows(befunde, ("mangel", "behoben"), None)
    if rows and rot:
        rows.append(Spacer(1, 1.5 * mm))
    story += [Spacer(1, 3 * mm), SectionHeading("Mängel aus statischer Sicht"), _boxed(rows + rot, width)]

    story += [Spacer(1, 3 * mm), SectionHeading("Hinweise"),
              Paragraph(_esc(t["hinweis"]), _style(8.2, color=TEXT, align=TA_JUSTIFY, leading=10.8))]
    if anlagen:
        story += [Spacer(1, 1.5 * mm), Paragraph(f"<b>Anlagen:</b> {escape(anlagen)}", _style(8.2, color=NAVY))]
    genutzt = [k for k in ("mangel", "pruefen", "behoben", "ok")
               if any(p.status == k for p in projekt.photos + projekt.panos)]
    if genutzt:
        story += [Spacer(1, 1 * mm), Legend(genutzt)]

    story.append(_unterschrift(width, f.get("ort_datum", ""), f.get("qtwp", ""), t["unterschrift"]))
    if not t["freigabe"]:  # Baustellentermin: nur Notizen, keine Freigabe
        return story

    # Freigabe: erteilt (+ Freitext) oder nicht erteilt (+ Standardtext); nachträgliche Freigabe = eigenes PDF
    entscheidung = f.get("entscheidung", "")
    block = [Spacer(1, 3 * mm), SectionHeading("Freigabe"), DecisionRow(entscheidung)]
    text = (f.get("entscheidung_text") or "").strip()
    if text:
        farbe = {"erteilt": STATUS_TEXT["ok"], "nicht_erteilt": STATUS_TEXT["mangel"]}.get(entscheidung, "#28334A")
        block += [Spacer(1, 1 * mm), Paragraph(f'<font color="{farbe}">{_esc(text)}</font>',
                                               _style(9.5, leading=12.5))]
    story.append(KeepTogether(block))
    return story


def _seite1_freigabe(projekt: Projekt, width, anlagen: str):
    f = projekt.form
    story = _logo_titel("FREIGABE", "zur stichprobenhaften Kontrolle gemäß § 68 Abs. 3 BauO NRW")
    story.append(_kopf(f, width, (("Kontrolle vom", "datum"), ("Freigabe am", "fg_datum"))))

    # Punkte aus der Kontrolle
    story += [Spacer(1, 3 * mm), SectionHeading("Punkte aus der Kontrolle")]
    head = _style(8.5, bold=True, color=NAVY)
    data = [[Paragraph("Bezug", head), Paragraph("Befund", head), Paragraph("Erledigung / Nachweis", head)]]
    if (f.get("beanstandungen") or "").strip():
        data.append([Paragraph("Protokoll", _style(9, True)),
                     Paragraph("<b>Mängel aus statischer Sicht:</b><br/>" + _esc(f["beanstandungen"].strip()), _style(9)), ""])
    for b in projekt.befunde(nur_offen=True):
        farbe = STATUS_TEXT[b["status"]]
        befund = f'<font color="{farbe}"><b>{escape(STATUS[b["status"]][0])}</b></font>'
        if b["text"]:
            befund += "<br/>" + _esc(b["text"])
        bez = (f'<b>{escape(b["nr"])}</b><br/>' if b["nr"] else "") + escape(b["bilder"])
        data.append([Paragraph(f'<font color="{farbe}">{bez}</font>', _style(9)),
                     Paragraph(befund, _style(9)), Paragraph(_esc(b["haupt"].erledigung.strip()), _style(9))])
    if len(data) == 1:
        data.append(["", Paragraph("Keine Mängel oder Abweichungen dokumentiert.", _style(9, color=GREY)), ""])
    t = Table(data, colWidths=[30 * mm, (width - 30 * mm) / 2, (width - 30 * mm) / 2], repeatRows=1)
    t.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.8, NAVY), ("INNERGRID", (0, 0), (-1, -1), 0.4, LINE),
        ("BACKGROUND", (0, 0), (-1, 0), FILL), ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(t)

    # Freigabe
    story += [Spacer(1, 3 * mm), SectionHeading("Freigabe")]
    LL = 45 * mm
    rows = [
        [Paragraph("Nachweis durch:", _style(9)), Paragraph(_esc(f.get("fg_nachweis", "")), _style(9.5))],
        [Paragraph("Freigabe erteilt per:", _style(9)), CheckRow(FREIGABE_OPTIONEN, projekt.fg_per)],
    ]
    if (f.get("fg_bemerkung") or "").strip():
        rows.append([Paragraph("Bemerkung:", _style(9)), Paragraph(_esc(f["fg_bemerkung"].strip()), _style(9.5))])
    fg = Table(rows, colWidths=[LL, width - LL])
    fg.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"), ("LINEBELOW", (1, 0), (1, 0), 0.5, GREY),
        ("TOPPADDING", (0, 0), (-1, -1), 3 * mm), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.2),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
    ]))
    story.append(fg)
    if anlagen:
        story += [Spacer(1, 3 * mm), Paragraph(f"<b>Anlagen:</b> {escape(anlagen)}", _style(8.2, color=NAVY))]
    genutzt = [k for k in ("mangel", "pruefen", "behoben", "ok") if any(p.status == k for p in projekt.nachweise)]
    if genutzt:
        story += [Spacer(1, 1 * mm), Legend(genutzt)]

    ort = f.get("ort_datum", "").split(",")[0].strip()
    links = f"{ort}, {f['fg_datum']}" if ort and f.get("fg_datum") else f.get("ort_datum", "")
    story.append(_unterschrift(width, links, f.get("fg_person") or f.get("qtwp", "")))
    return story


# ---------------------------------------------------------------------------
# Erzeugen mit Größenbegrenzung
# ---------------------------------------------------------------------------

def _photo_pages(items, per_page, heading, gesamt_label):
    """items: [(photo, beschriftung, Img)] -> PageBreak + PhotoPage je Seite."""
    out = []
    n = len(items)
    for start in range(0, n, per_page):
        chunk = items[start:start + per_page]
        a, b = start + 1, start + len(chunk)
        rt = f"{gesamt_label} {a}–{b} von {n}" if b > a else f"{gesamt_label} {a} von {n}"
        out += [PageBreak(), PhotoPage(chunk, per_page, heading, rt)]
    return out


def _build(out_path, projekt, titel, datum_key, story_fn, imgs, max_mb, progress):
    limit = int(max_mb * 1024 * 1024) if max_mb else 0
    level = 0

    def set_level(lv):
        if progress:
            progress(-1, -1, f"Bilder werden verkleinert (Stufe {lv} von {len(LEVELS) - 1}) …")
        for im in imgs:
            im.apply(*LEVELS[lv])

    if limit:
        while sum(len(i.data) for i in imgs) > limit - RESERVE and level < len(LEVELS) - 1:
            level += 1
            set_level(level)

    width = PAGE_W - 2 * MARGIN_X
    while True:
        if progress:
            progress(-1, -1, "PDF wird geschrieben …")
        doc = BaseDocTemplate(out_path, pagesize=A4, leftMargin=MARGIN_X, rightMargin=MARGIN_X,
                              topMargin=12 * mm, bottomMargin=MARGIN_BOTTOM, title=titel,
                              author=FIRMA, creator="IK_StiKo")
        f_first = Frame(MARGIN_X, MARGIN_BOTTOM, width, PAGE_H - 12 * mm - MARGIN_BOTTOM, 0, 0, 0, 0, id="f1")
        f_later = Frame(MARGIN_X, MARGIN_BOTTOM, width, PAGE_H - HEADER_H - MARGIN_BOTTOM, 0, 0, 0, 0, id="f2")
        doc.addPageTemplates([
            PageTemplate("first", [f_first]),
            PageTemplate("later", [f_later], onPage=_header(projekt, titel.split("  ")[0], datum_key)),
        ])
        doc.build(story_fn(width), canvasmaker=_NumberedCanvas)
        size = os.path.getsize(out_path)
        if not limit or size <= limit or level >= len(LEVELS) - 1:
            break
        level += 1
        set_level(level)
    return {"pages": doc.page, "bytes": size, "level": level, "limit_ok": not limit or size <= limit}


def _tick_factory(total, progress):
    state = {"i": 0}

    def tick(text):
        state["i"] += 1
        if progress:
            progress(state["i"], total, text)
    return tick


def export_pdf(projekt: Projekt, out_path: str, per_page: int = 4, max_mb: float | None = 20,
               progress=None) -> dict:
    """PDF der Kontrolle. progress(schritt, gesamt, text); schritt = -1 nur Text.

    Rückgabe: {"pages", "bytes", "level", "limit_ok"}"""
    _setup_fonts()
    per_page = per_page if per_page in PhotoPage.LAYOUT else 4
    tick = _tick_factory(len(projekt.photos) + len(projekt.panos) + len(projekt.zettel_fotos()), progress)
    imgs: list[Img] = []

    zettel = None
    if projekt.zettel:
        tick("Zettel-Foto")
        zettel = Img(load_image(projekt.zettel.path, projekt.zettel.rotation, 2400))
        imgs.append(zettel)
    zettel2 = None
    if projekt.zettel2:
        tick("Zettel-Foto Seite 2")
        zettel2 = Img(load_image(projekt.zettel2.path, projekt.zettel2.rotation, 2400))
        imgs.append(zettel2)

    n = len(projekt.photos)
    fotos = []
    for i, ph in enumerate(projekt.photos, 1):
        tick(f"Foto {i} von {n}")
        im = Img(load_image(ph.path, ph.rotation, PHOTO_PX[per_page]))
        imgs.append(im)
        fotos.append((ph, f"Bild {i}" + (f" · {projekt.teilnummer(ph)}" if ph.befund else ""), im))

    panos = []
    for i, ph in enumerate(projekt.panos, 1):
        tick(f"360°-Aufnahme {i} von {len(projekt.panos)}")
        im = load_image(ph.path, 0, 4096)
        faces = [(name, Img(face)) for name, face in pano_mod.faces(im, 720)]
        pv = im.copy()
        pv.thumbnail((3000, 1500))
        pimg = Img(pv)
        imgs += [pimg] + [f for _n, f in faces]
        panos.append((ph, i, pimg, faces))

    anlagen = []
    if projekt.zettel_fotos():
        anlagen.append("Protokoll vor Ort (Foto" + (", 2 Seiten)" if len(projekt.zettel_fotos()) == 2 else ")"))
    if projekt.photos:
        anlagen.append(f"Fotodokumentation ({n} Bild{'er' if n != 1 else ''})")
    if projekt.panos:
        anlagen.append(f"360°-Aufnahmen ({len(projekt.panos)})")

    def story(width):
        s = _seite1(projekt, width, ", ".join(anlagen))
        s.append(NextPageTemplate("later"))
        if zettel:
            s += [PageBreak(), FullImagePage("Protokoll vor Ort (Foto)" + (" – Seite 1" if zettel2 else ""),
                                             zettel, projekt.zettel.label_zeit())]
        if zettel2:
            s += [PageBreak(), FullImagePage("Protokoll vor Ort (Foto) – Seite 2", zettel2, projekt.zettel2.label_zeit())]
        s += _photo_pages(fotos, per_page, "Fotodokumentation", "Bild")
        for ph, i, pimg, faces in panos:
            s += [PageBreak(), PanoPage(ph, i, pimg, faces)]
        return s

    f = projekt.form
    titel = art_texte(projekt.art)["name"] + "  " + " ".join(x for x in (f.get("projekt_nr"), f.get("kontroll_nr")) if x)
    return _build(out_path, projekt, titel.strip(), "datum", story, imgs, max_mb, progress)


def export_freigabe_pdf(projekt: Projekt, out_path: str, per_page: int = 4, max_mb: float | None = 20,
                        vergleich: bool = True, progress=None) -> dict:
    """PDF der Freigabe: Freigabe-Seite, ggf. Bezugsbilder (gelb/rot) aus der Kontrolle, Nachweisfotos."""
    _setup_fonts()
    per_page = per_page if per_page in PhotoPage.LAYOUT else 4
    punkte = [(projekt.bildname(p) + (f" · {b['nr']}" if b["nr"] else ""), p)
              for b in projekt.befunde(nur_offen=True) for p in b["vorher"]] if vergleich else []
    tick = _tick_factory(len(punkte) + len(projekt.nachweise), progress)
    imgs: list[Img] = []

    bezug = []
    for lbl, ph in punkte:
        tick(f"Bezugsbild {lbl}")
        im = Img(load_image(ph.path, 0 if ph.is360 else ph.rotation, PHOTO_PX[per_page]))
        imgs.append(im)
        bezug.append((ph, lbl, im))

    nach = []
    n = len(projekt.nachweise)
    for i, ph in enumerate(projekt.nachweise, 1):
        tick(f"Nachweisfoto {i} von {n}")
        im = Img(load_image(ph.path, ph.rotation, PHOTO_PX[per_page]))
        imgs.append(im)
        nach.append((ph, f"Nachweis {i}", im))

    anlagen = []
    if bezug:
        anlagen.append(f"Bezugsbilder aus der Kontrolle ({len(bezug)})")
    if nach:
        anlagen.append(f"Nachweisfotos ({n})")

    def story(width):
        s = _seite1_freigabe(projekt, width, ", ".join(anlagen))
        s.append(NextPageTemplate("later"))
        s += _photo_pages(bezug, per_page, "Bezugsbilder aus der Kontrolle", "Bild")
        s += _photo_pages(nach, per_page, "Nachweisfotos", "Nachweis")
        return s

    f = projekt.form
    titel = "Freigabe zur Kontrolle  " + " ".join(x for x in (f.get("projekt_nr"), f.get("kontroll_nr")) if x)
    return _build(out_path, projekt, titel.strip(), "fg_datum", story, imgs, max_mb, progress)
