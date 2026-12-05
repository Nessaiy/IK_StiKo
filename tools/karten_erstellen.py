"""Erzeugt assets/Karten_IK_StiKo.pdf: Markierungskarten (DIN A6) zum Ausdrucken und Laminieren."""
import os
import sys

from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from stiko_doku.karten import KARTEN  # noqa: E402

W, H = 105 * mm, 148 * mm  # DIN A6


def qr(c, text, x, y, size):
    w = QrCodeWidget(text, barLevel="H", barBorder=0)
    b = w.getBounds()
    bw, bh = b[2] - b[0], b[3] - b[1]
    d = Drawing(size, size, transform=[size / bw, 0, 0, size / bh, 0, 0])
    d.add(w)
    renderPDF.draw(d, c, x, y)


def karte(c, x0, y0, k):
    farbe = colors.HexColor(k["farbe"])
    schrift = colors.HexColor(k["schrift"])
    c.setFillColor(farbe)
    c.rect(x0, y0, W, H, fill=1, stroke=0)
    # Loch für Ring / Clip
    c.setFillColor(colors.white)
    c.setStrokeColor(schrift)
    c.setLineWidth(0.6)
    c.circle(x0 + 9 * mm, y0 + H - 9 * mm, 3 * mm, fill=1, stroke=1)
    # Titel
    c.setFillColor(schrift)
    c.setFont("Helvetica-Bold", 30)
    c.drawCentredString(x0 + W / 2, y0 + H - 27 * mm, k["titel"])
    c.setFont("Helvetica", 12)
    c.drawCentredString(x0 + W / 2, y0 + H - 35 * mm, k["untertitel"])
    # weißes Feld mit QR-Code (mit Ruhezone)
    feld = 74 * mm
    fx, fy = x0 + (W - feld) / 2, y0 + 22 * mm
    c.setFillColor(colors.white)
    c.roundRect(fx, fy, feld, feld, 3 * mm, fill=1, stroke=0)
    rand = 7 * mm
    qr(c, k["code"], fx + rand, fy + rand, feld - 2 * rand)
    # Fuß
    c.setFillColor(schrift)
    c.setFont("Helvetica-Bold", 9)
    c.drawCentredString(x0 + W / 2, y0 + 13 * mm, "IK_StiKo  ·  Karte ins Foto halten bzw. ans Bauteil klemmen")
    c.setFont("Helvetica", 8)
    c.drawCentredString(x0 + W / 2, y0 + 8 * mm, "Ingenieurbüro Kuhlmann GbR")


def anleitung(c, x0, y0):
    c.setStrokeColor(colors.HexColor("#1A2B47"))
    c.setFillColor(colors.HexColor("#1A2B47"))
    c.setFont("Helvetica-Bold", 16)
    c.drawString(x0 + 8 * mm, y0 + H - 18 * mm, "So geht's")
    zeilen = [
        ("Karte mit im Foto", "= dieses Foto bekommt die Farbe."),
        ("Foto ohne Karte", "= reine Dokumentation."),
        ("Mehrere Fotos, gleiche Karte,", "direkt hintereinander = 1 Befund."),
        ("Rot, danach Grün", "= Mangel vor Ort behoben"),
        ("", "(vorher / nachher)."),
        ("Sprachmemo zu Beginn starten,", "beim Prüfen einfach reden:"),
        ("", "„Achse 3, Sparren an Pfette,"),
        ("", " sechs statt zehn Nägel …“"),
        ("Freigabe erteilt / nicht erteilt", "auf dem Zettel ankreuzen."),
    ]
    y = y0 + H - 30 * mm
    for a, b in zeilen:
        if a:
            c.setFont("Helvetica-Bold", 9.5)
            c.drawString(x0 + 8 * mm, y, a)
            y -= 4.6 * mm
        c.setFont("Helvetica", 9.5)
        c.drawString(x0 + 8 * mm, y, b)
        y -= 6.4 * mm
    c.setFont("Helvetica", 8)
    c.setFillColor(colors.HexColor("#8A9099"))
    c.drawString(x0 + 8 * mm, y0 + 8 * mm, "Tipp: laminieren, Clip oder Magnet durchs Loch.")


def main(ziel):
    c = canvas.Canvas(ziel, pagesize=A4)
    c.setTitle("IK_StiKo Markierungskarten")
    pos = [(0, H), (W, H), (0, 0), (W, 0)]
    for (x, y), k in zip(pos, list(KARTEN.values())):
        karte(c, x, y, k)
    anleitung(c, *pos[3])
    # Schnittlinien
    c.setStrokeColor(colors.HexColor("#999999"))
    c.setLineWidth(0.3)
    c.setDash(2, 2)
    c.line(W, 0, W, A4[1])
    c.line(0, H, A4[0], H)
    c.showPage()
    c.save()


if __name__ == "__main__":
    ziel = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "Karten_IK_StiKo.pdf")
    main(os.path.abspath(ziel))
    print("Erstellt:", os.path.abspath(ziel))
