"""Kontrollblatt für die Baustelle (Blatt 1 + Blatt 2 zum Ausfüllen von Hand).

Oben rechts steht auf jedem Blatt ein QR-Code. Wird das ausgefüllte Blatt fotografiert, erkennt IK_StiKo das Foto
beim Einlesen und setzt es als „Protokoll vor Ort“ (Blatt 1 bzw. Blatt 2) ins PDF.
Bekannte Angaben (Projekt-Nr., Bauvorhaben …) werden vorab eingedruckt.
"""
from __future__ import annotations

from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import Image as RLImage
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, KeepTogether, NextPageTemplate, PageBreak, PageTemplate,
                                Paragraph, Spacer, Table, TableStyle)

from . import pdf_export as px
from .karten import TERMIN2_CODE, TERMIN_CODE, ZETTEL2_CODE, ZETTEL_CODE
from .model import Projekt
from .pdf_export import (FILL, GOLD, GREY, LINE, MARGIN_BOTTOM, MARGIN_X, NAVY, PAGE_H, PAGE_W, STATUS_TEXT,
                         DecisionRow, SectionHeading, _esc, _kopf, _NumberedCanvas, _setup_fonts,
                         _style, _truncate, _unterschrift)
from .resources import FIRMA, KORREKTUR_MAIL, art_texte, asset

ZEILE = 6.6 * mm
QR_GROESSE = 21 * mm


def _qr(c, code, beschriftung):
    """QR-Code oben rechts (mit Ruhezone), darunter eine kleine Beschriftung."""
    w = QrCodeWidget(code, barLevel="M")
    x0, y0, x1, y1 = w.getBounds()
    d = Drawing(QR_GROESSE, QR_GROESSE, transform=[QR_GROESSE / (x1 - x0), 0, 0, QR_GROESSE / (y1 - y0), 0, 0])
    d.add(w)
    x = PAGE_W - MARGIN_X - QR_GROESSE + 2 * mm  # Ruhezone des Codes ragt etwas in den Rand
    y = PAGE_H - 6 * mm - QR_GROESSE
    renderPDF.draw(d, c, x, y)
    c.setFont(px.FONT, 6)
    c.setFillColor(GREY)
    c.drawCentredString(x + QR_GROESSE / 2, y - 1 * mm, beschriftung)


def _linien(n, width, titel_zeile=None):
    """Kasten mit n Schreiblinien (optional erste Zeile mit vorgedrucktem Text)."""
    rows = [[""] for _ in range(n)]
    if titel_zeile:
        rows[0] = [titel_zeile]
    t = Table(rows, colWidths=[width], rowHeights=[ZEILE] * n)
    t.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.8, NAVY),
        ("LINEBELOW", (0, 0), (-1, -2), 0.35, LINE),
        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


class _Ankreuzen(Flowable):
    """Rechtsbündiges Kästchen zum Ankreuzen mit Text."""

    def __init__(self, text):
        super().__init__()
        self.text = text

    def wrap(self, aw, ah):
        self.aw = aw
        return aw, 4.5 * mm

    def draw(self):
        c = self.canv
        c.setFont(px.FONT, 8.5)
        tw = c.stringWidth(self.text, px.FONT, 8.5)
        s = 3.2 * mm
        x = self.aw - tw - s - 1.5 * mm
        c.setStrokeColor(NAVY)
        c.setLineWidth(0.7)
        c.rect(x, 0.5 * mm, s, s, fill=0)
        c.setFillColor(NAVY)
        c.drawString(x + s + 1.5 * mm, 1 * mm, self.text)


def _hinweis_mail(width):
    return Paragraph(f'<b>Nachweise / Korrekturen</b> zu den Mängeln aus statischer Sicht (z. B. Fotos) bitte an '
                     f'<b><font color="#1A2B47">{KORREKTUR_MAIL}</font></b> senden.',
                     _style(8.6, color=NAVY, leading=11))


def _blatt1(projekt: Projekt, width):
    f = projekt.form
    t = art_texte(projekt.art)
    termin = not t["freigabe"]  # Baustellentermin: keine Freigabe -> mehr Platz für Notizen
    logo = RLImage(asset("logo.png"), width=60 * mm, height=18 * mm)
    logo.hAlign = "CENTER"
    story = [logo, Spacer(1, 2.5 * mm),
             Paragraph(t["titel"], _style(14, True, NAVY, 1, 17)),
             Paragraph(t["unter_blatt"], _style(8, color=GREY, align=1)),
             Spacer(1, 3 * mm)]
    story.append(_kopf(f, width, (("Datum", "datum"), ("Uhrzeit", "uhrzeit")), t["nr"]))
    story += [Spacer(1, 2.5 * mm), SectionHeading(t["bauzustand"]), _linien(3, width)]
    story += [Spacer(1, 2.5 * mm),
              SectionHeading(t["feststellungen"], "Abweichungen – Prüfung / Nachrechnung erforderlich",
                             STATUS_TEXT["pruefen"]),
              _linien(7 if termin else 4, width)]
    story += [Spacer(1, 2.5 * mm),
              SectionHeading("Mängel aus statischer Sicht", "Ausbesserung erforderlich", STATUS_TEXT["mangel"]),
              _linien(6 if termin else 5, width)]
    story += [Spacer(1, 1.2 * mm), _Ankreuzen("Fortsetzung auf Blatt 2")]
    story += [Spacer(1, 1.5 * mm), SectionHeading("Hinweise"),
              Paragraph(_esc(t["hinweis_basis"]), _style(7.6, align=TA_JUSTIFY, leading=9.8)),
              Spacer(1, 1.2 * mm), _hinweis_mail(width)]
    story.append(_unterschrift(width, f.get("ort_datum", ""), f.get("qtwp", ""), t["unterschrift"]))
    if not termin:
        story.append(KeepTogether([Spacer(1, 2.5 * mm), SectionHeading("Freigabe"), DecisionRow(""),
                                   Spacer(1, 1 * mm), _linien(1, width)]))
    return story


def _blatt2(projekt: Projekt, width):
    f = projekt.form
    t = art_texte(projekt.art)
    lab = _style(8.5, bold=True, color=NAVY)
    val = _style(9.5)
    L = 26 * mm
    V = (width - 3 * L) / 3
    kopf = Table([[Paragraph("Projekt-Nr.", lab), Paragraph(_esc(f.get("projekt_nr", "")), val),
                   Paragraph(t["nr"], lab), Paragraph(_esc(f.get("kontroll_nr", "")), val),
                   Paragraph("Datum", lab), Paragraph(_esc(f.get("datum", "")), val)]],
                 colWidths=[L, V, L, V, L, V])
    kopf.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 1, NAVY), ("INNERGRID", (0, 0), (-1, -1), 0.4, LINE),
        ("BACKGROUND", (0, 0), (0, 0), FILL), ("BACKGROUND", (2, 0), (2, 0), FILL),
        ("BACKGROUND", (4, 0), (4, 0), FILL),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story = [kopf]
    story += [Spacer(1, 3 * mm),
              SectionHeading(t["feststellungen"] + " (Fortsetzung)", "Abweichungen – Prüfung / Nachrechnung erforderlich",
                             STATUS_TEXT["pruefen"]),
              _linien(10, width)]
    story += [Spacer(1, 3 * mm),
              SectionHeading("Mängel aus statischer Sicht (Fortsetzung)", "Ausbesserung erforderlich",
                             STATUS_TEXT["mangel"]),
              _linien(12, width)]
    story += [Spacer(1, 3 * mm), SectionHeading("Skizze / Bemerkungen"), _skizze(width, 38 * mm)]
    story += [Spacer(1, 2 * mm), _hinweis_mail(width)]
    return story


def _skizze(width, hoehe):
    t = Table([[""]], colWidths=[width], rowHeights=[hoehe])
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.8, NAVY)]))
    return t


def _kopf_blatt2(projekt: Projekt):
    f = projekt.form
    t = art_texte(projekt.art)
    code = ZETTEL2_CODE if t["freigabe"] else TERMIN2_CODE
    logo = asset("logo.png")

    def draw(c, _doc):
        c.saveState()
        lh = 11 * mm
        c.drawImage(logo, MARGIN_X, PAGE_H - 8 * mm - lh, lh * 10 / 3, lh, mask="auto")
        x = PAGE_W - MARGIN_X - QR_GROESSE - 3 * mm
        c.setFillColor(NAVY)
        c.setFont(px.BOLD, 9.5)
        c.drawRightString(x, PAGE_H - 11 * mm, t["name"])
        c.setFont(px.FONT, 7.5)
        c.setFillColor(GREY)
        c.drawRightString(x, PAGE_H - 15 * mm, ("Protokoll" if t["freigabe"] else "Notizen") + " vor Ort – Blatt 2 (Fortsetzung)")
        if f.get("bauvorhaben"):
            c.drawRightString(x, PAGE_H - 18.5 * mm,
                              _truncate(f["bauvorhaben"].replace("\n", ", "), px.FONT, 7.5, 90 * mm))
        c.setStrokeColor(GOLD)
        c.setLineWidth(0.8)
        c.line(MARGIN_X, PAGE_H - 29 * mm, PAGE_W - MARGIN_X, PAGE_H - 29 * mm)
        c.restoreState()
        _qr(c, code, "IK_StiKo · Blatt 2")

    return draw


def export_formular(projekt: Projekt, out_path: str) -> int:
    """Kontroll- bzw. Terminblatt (2 Seiten) mit eingedruckten Angaben aus dem Formular. Rückgabe: Seitenzahl."""
    _setup_fonts()
    t = art_texte(projekt.art)
    code1 = ZETTEL_CODE if t["freigabe"] else TERMIN_CODE
    width = PAGE_W - 2 * MARGIN_X
    doc = BaseDocTemplate(out_path, pagesize=A4, leftMargin=MARGIN_X, rightMargin=MARGIN_X,
                          topMargin=10 * mm, bottomMargin=MARGIN_BOTTOM, title=f"{t['name']} – {t['blatt']}",
                          author=FIRMA, creator="IK_StiKo")
    oben2 = 32 * mm
    f1 = Frame(MARGIN_X, MARGIN_BOTTOM, width, PAGE_H - 10 * mm - MARGIN_BOTTOM, 0, 0, 0, 0, id="b1")
    f2 = Frame(MARGIN_X, MARGIN_BOTTOM, width, PAGE_H - oben2 - MARGIN_BOTTOM, 0, 0, 0, 0, id="b2")
    doc.addPageTemplates([
        PageTemplate("blatt1", [f1], onPage=lambda c, d: _qr(c, code1, "IK_StiKo · Blatt 1")),
        PageTemplate("blatt2", [f2], onPage=_kopf_blatt2(projekt)),
    ])
    story = _blatt1(projekt, width) + [NextPageTemplate("blatt2"), PageBreak()] + _blatt2(projekt, width)
    doc.build(story, canvasmaker=_NumberedCanvas)
    return doc.page
