"""Erzeugt vorlagen/Hinweis_Stichprobenhafte_Kontrollen.pdf – Hinweisblatt für die Bauherrschaft (Anlage zum Angebot)
mit ausfüllbarem Rückmeldeteil (Bauherrschaft, Bauleitung, Vertretung, Bestätigung, Unterschrift).

Gleicher Stil wie Kontrollblatt und Bericht von IK_StiKo. Formularfelder haben sprechende Namen
(bh_name, bl_name, bl_telefon, …), damit ausgefüllte Rückläufer später automatisch ausgelesen werden können.
Aufruf: python tools/hinweiszettel_erstellen.py [Zieldatei]
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from reportlab.lib import colors  # noqa: E402
from reportlab.lib.enums import TA_JUSTIFY  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.units import mm  # noqa: E402
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, Image, KeepTogether,  # noqa: E402
                                PageTemplate, Paragraph, Spacer, Table, TableStyle)

from stiko_doku import pdf_export as px  # noqa: E402
from stiko_doku.pdf_export import (FILL, GREY, LINE, MARGIN_BOTTOM, MARGIN_X, NAVY, PAGE_H, PAGE_W,  # noqa: E402
                                   SectionHeading, _NumberedCanvas, _style)
from stiko_doku.resources import FIRMA, KORREKTUR_MAIL, asset  # noqa: E402

TELEFON = "0211 / 71 32 20"
ROT = colors.HexColor("#B3261E")
ROT_HELL = colors.HexColor("#FBEDEC")
FELD_FUELLUNG = colors.HexColor("#F3F6FB")


def P(text, **kw):
    return Paragraph(text, _style(**kw))


def absatz(text):
    return Paragraph(text, _style(9.3, align=TA_JUSTIFY, leading=12.6))


def punkte(eintraege, width):
    """Aufzählung mit goldenen Punkten."""
    rows = [[P("•", size=11, bold=True, color=px.GOLD, leading=12.6), absatz(t)] for t in eintraege]
    t = Table(rows, colWidths=[5 * mm, width - 5 * mm])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                           ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 1.2),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 1.2)]))
    return t


def kasten(inhalt, width, rand=NAVY, grund=FILL):
    t = Table([[inhalt]], colWidths=[width])
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 1, rand), ("BACKGROUND", (0, 0), (-1, -1), grund),
                           ("LINEBEFORE", (0, 0), (0, -1), 3, rand),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return t


# ---------------------------------------------------------------------------
# Ausfüllbare Felder
# ---------------------------------------------------------------------------
class Feld(Flowable):
    """Beschriftung links, ausfüllbares Textfeld rechts (mit gezeichnetem Rahmen – auch gedruckt sichtbar)."""

    def __init__(self, beschriftung, name, breite_label=34 * mm, hoehe=7.5 * mm, tooltip=""):
        super().__init__()
        self.beschriftung, self.name, self.bl, self.h = beschriftung, name, breite_label, hoehe
        self.tooltip = tooltip or beschriftung

    def wrap(self, aw, ah):
        self.aw = aw
        return aw, self.h + 1.6 * mm

    def draw(self):
        c = self.canv
        c.setFont(px.BOLD, 8.5)
        c.setFillColor(NAVY)
        c.drawString(0, self.h / 2 - 1 * mm, self.beschriftung)
        x, w = self.bl, self.aw - self.bl
        c.setFillColor(FELD_FUELLUNG)
        c.setStrokeColor(LINE)
        c.setLineWidth(0.6)
        c.rect(x, 0, w, self.h, fill=1, stroke=1)
        ax, ay = c.absolutePosition(x, 0)
        c.acroForm.textfield(name=self.name, tooltip=self.tooltip, x=ax, y=ay, width=w, height=self.h,
                             borderWidth=0, fillColor=None, textColor=colors.black, fontName="Helvetica",
                             fontSize=10, forceBorder=False)


class Feldpaar(Flowable):
    """Zwei beschriftete Felder in einer Zeile (z. B. Telefon | E-Mail)."""

    def __init__(self, links, rechts, breite_label=34 * mm, breite_label2=16 * mm, anteil=0.42, hoehe=7.5 * mm):
        super().__init__()
        self.links, self.rechts = links, rechts  # (Beschriftung, Name)
        self.bl, self.bl2, self.anteil, self.h = breite_label, breite_label2, anteil, hoehe

    def wrap(self, aw, ah):
        self.aw = aw
        return aw, self.h + 1.6 * mm

    def _feld(self, x, w, name, tip):
        c = self.canv
        c.setFillColor(FELD_FUELLUNG)
        c.setStrokeColor(LINE)
        c.setLineWidth(0.6)
        c.rect(x, 0, w, self.h, fill=1, stroke=1)
        ax, ay = c.absolutePosition(x, 0)
        c.acroForm.textfield(name=name, tooltip=tip, x=ax, y=ay, width=w, height=self.h, borderWidth=0,
                             fillColor=None, textColor=colors.black, fontName="Helvetica", fontSize=10,
                             forceBorder=False)

    def draw(self):
        c = self.canv
        rest = self.aw - self.bl
        w1 = rest * self.anteil
        x2 = self.bl + w1 + 4 * mm
        c.setFont(px.BOLD, 8.5)
        c.setFillColor(NAVY)
        c.drawString(0, self.h / 2 - 1 * mm, self.links[0])
        c.drawString(x2, self.h / 2 - 1 * mm, self.rechts[0])
        self._feld(self.bl, w1, self.links[1], self.links[0])
        self._feld(x2 + self.bl2, self.aw - x2 - self.bl2, self.rechts[1], self.rechts[0])


class Unterschriften(Flowable):
    """Zwei Unterschriftsblöcke nebeneinander: je Ort/Datum (ausfüllbar) und Unterschriftsbox."""

    def __init__(self, bloecke):
        super().__init__()
        self.bloecke = bloecke  # [(Feldname Ort/Datum, Beschriftung Unterschrift), ...]

    def wrap(self, aw, ah):
        self.aw = aw
        return aw, 33 * mm

    def draw(self):
        c = self.canv
        luecke = 8 * mm
        bw = (self.aw - luecke) / len(self.bloecke)
        for i, (feld, wer) in enumerate(self.bloecke):
            x = i * (bw + luecke)
            # Ort, Datum (oben)
            c.setFillColor(FELD_FUELLUNG)
            c.setStrokeColor(LINE)
            c.setLineWidth(0.6)
            c.rect(x, 23 * mm, bw, 7.5 * mm, fill=1, stroke=1)
            ax, ay = c.absolutePosition(x, 23 * mm)
            c.acroForm.textfield(name=feld, tooltip="Ort, Datum", x=ax, y=ay, width=bw, height=7.5 * mm,
                                 borderWidth=0, fillColor=None, textColor=colors.black, fontName="Helvetica",
                                 fontSize=10, forceBorder=False)
            c.setFont(px.FONT, 7.5)
            c.setFillColor(GREY)
            c.drawString(x, 19.8 * mm, "Ort, Datum")
            # Unterschrift (unten) – sichtbare Box, unterschreiben von Hand oder mit der Signierfunktion
            c.setFillColor(colors.white)
            c.setStrokeColor(NAVY)
            c.setLineWidth(0.8)
            c.rect(x, 4 * mm, bw, 14 * mm, fill=1, stroke=1)
            c.setFillColor(GREY)
            c.drawString(x, 0.8 * mm, wer)


class Ankreuzfeld(Flowable):
    """Kästchen (gezeichnet + ausfüllbar) mit mehrzeiligem Text daneben."""

    def __init__(self, name, text, width):
        super().__init__()
        self.name = name
        self.para = Paragraph(text, _style(9.3, leading=12.6))
        self.width_ = width

    def wrap(self, aw, ah):
        self.aw = aw
        _w, self.ph = self.para.wrap(aw - 9 * mm, ah)
        return aw, max(self.ph, 5 * mm)

    def draw(self):
        c = self.canv
        s = 4.2 * mm
        y = self.ph - s - 0.3 * mm
        c.setFillColor(colors.white)
        c.setStrokeColor(NAVY)
        c.setLineWidth(1)
        c.rect(0, y, s, s, fill=1, stroke=1)  # Rahmen fest im Seiteninhalt (in jedem Viewer und gedruckt sichtbar)
        ax, ay = c.absolutePosition(0, y)
        c.acroForm.checkbox(name=self.name, tooltip="Bitte ankreuzen", x=ax, y=ay, size=s, buttonStyle="cross",
                            borderWidth=0, borderColor=None, fillColor=None, textColor=NAVY, forceBorder=False)
        self.para.drawOn(c, 9 * mm, 0)


# ---------------------------------------------------------------------------
# Inhalt
# ---------------------------------------------------------------------------
def seite1(width):
    logo = Image(asset("logo.png"), width=62 * mm, height=18.6 * mm)
    logo.hAlign = "CENTER"
    s = [logo, Spacer(1, 3 * mm),
         P("STICHPROBENHAFTE KONTROLLEN – WICHTIGE HINWEISE", size=14, bold=True, color=NAVY, align=1, leading=17),
         P("Information für die Bauherrschaft zur Kontrolle der Standsicherheit während der Bauausführung",
           size=8.5, color=GREY, align=1),
         Spacer(1, 5 * mm),
         absatz("Sehr geehrte Bauherrin, sehr geehrter Bauherr,"),
         Spacer(1, 1.5 * mm),
         absatz("nach der Landesbauordnung Nordrhein-Westfalen (BauO NRW 2018) ist bei vielen Bauvorhaben während der "
                "Bauausführung durch <b>stichprobenhafte Kontrollen</b> zu überprüfen, ob die Ausführung mit dem "
                "Standsicherheitsnachweis übereinstimmt. Diese Kontrollen führt – je nach Bauvorhaben – eine "
                "Prüfsachverständige bzw. ein Prüfsachverständiger für Standsicherheit oder eine berechtigte Person "
                "nach § 54 Abs. 4 BauO NRW (qualifizierte Tragwerksplanerin bzw. qualifizierter Tragwerksplaner) durch."),
         Spacer(1, 1.5 * mm),
         absatz("Sofern für Ihr Bauvorhaben keine Prüfsachverständige bzw. kein Prüfsachverständiger erforderlich "
                "ist und Sie uns mit den stichprobenhaften Kontrollen beauftragen, bitten wir Sie, die folgenden Punkte "
                "zu beachten und an Ihr Bauunternehmen bzw. Ihre Bauleitung weiterzugeben."),
         Spacer(1, 3.5 * mm),
         SectionHeading("Was wir von Ihnen benötigen"),
         punkte([
             "Bitte teilen Sie Ihrem Bauunternehmen bzw. Ihrer zuständigen Bauleitung mit, dass sie uns "
             "<b>rechtzeitig über den Baufortschritt informiert</b>, damit wir die stichprobenhaften Kontrollen "
             "durchführen können.",
             "Die Information muss <b>mindestens 3 Werktage (Mo–Fr) vor dem Betonieren</b> aller tragenden Bauteile "
             "sowie <b>nach der Herstellung</b> aller tragenden Stahl- oder Holzkonstruktionen – besonders auch der "
             "Dachkonstruktion – und vor deren Verkleidung erfolgen.",
             "Die Konstruktionen müssen <b>frei zugänglich</b> sein, damit eine einwandfreie Überprüfung möglich ist.",
             "Die Ausführungsunterlagen (z. B. Positions- und Bewehrungspläne) müssen <b>auf der Baustelle "
             "vorliegen</b>. Bitte veranlassen Sie rechtzeitig die entsprechende Weiterleitung.",
             "Die <b>Bauleitung muss auf dem Baustellenschild</b> („roter Punkt“ bzw. bei Genehmigungsfreistellung "
             "„grüner Punkt“) angegeben sein.",
         ], width),
         Spacer(1, 2 * mm),
         kasten(P(f"<b>Benachrichtigung bitte an:</b>&nbsp; {KORREKTUR_MAIL} &nbsp;·&nbsp; Tel. {TELEFON}",
                  size=9.3, color=NAVY), width),
         Spacer(1, 3.5 * mm),
         SectionHeading("Bitte Zeit einplanen"),
         punkte([
             "Werden bei der Kontrolle Mängel festgestellt, müssen diese vor dem Weiterbauen behoben werden. Bitte "
             "planen Sie <b>Zeit für Nacharbeiten bzw. Ausbesserungen</b> ein.",
             "<b>Abweichungen der Bauausführung von der Statik</b> müssen von uns statisch überprüft und ggf. "
             "nachgerechnet werden. Das benötigt Zeit – <b>vorher kann keine Freigabe erteilt werden</b>.",
             "Werden wir zu spät hinzugezogen und sind die Bauteile bereits betoniert, verkleidet oder anderweitig "
             "verdeckt, müssen wir ggf. <b>Bauteilöffnungen</b> veranlassen. Die dadurch entstehenden zusätzlichen "
             "Kosten und Verzögerungen liegen nicht in unserer Verantwortung.",
         ], width),
         Spacer(1, 3.5 * mm),
         SectionHeading("Ablauf der Kontrollen"),
         absatz("Da es sich um stichprobenhafte Kontrollen handelt, entscheiden wir von Fall zu Fall, ob eine Kontrolle "
                "erfolgt. Bei den Kontrollen werden die Ausführenden auf der Baustelle auf Fehler hingewiesen und in "
                "Ihrem Sinne zu sorgfältigem Arbeiten nach den geprüften Unterlagen angehalten."),
         Spacer(1, 1.5 * mm),
         absatz("Nach der Landesbauordnung müssen die Qualität und Zulässigkeit der eingesetzten Bauprodukte sowie die "
                "Qualifikation der beteiligten Firmen für bestimmte Arbeiten (z. B. Schweißarbeiten) durch "
                "Bescheinigungen nachgewiesen werden. Darüber hinausgehende Nachweise fordern wir unmittelbar auf der "
                "Baustelle an."),
         Spacer(1, 3.5 * mm),
         SectionHeading("Bescheinigung bei Fertigstellung"),
         absatz("Nach Fertigstellung der Bauausführung erhalten Sie von uns eine entsprechende Bescheinigung. Sie muss "
                "nach der Bauordnung bei Fertigstellung bei der Bauherrschaft vorliegen bzw. bei der "
                "Bauaufsichtsbehörde eingereicht werden."),
         Spacer(1, 2 * mm),
         kasten(P("<b>Wichtig:</b> Wir können die Bescheinigung nur ausstellen, wenn wir <b>rechtzeitig beauftragt</b> "
                  "und <b>rechtzeitig über den Baufortschritt informiert</b> wurden und die stichprobenhaften Kontrollen "
                  "durchführen konnten. Ohne entsprechende Benachrichtigung und Durchführung der Kontrollen können wir "
                  "die Bescheinigung leider nicht ausstellen.", size=9.3, color=ROT, leading=12.6), width,
                rand=ROT, grund=ROT_HELL),
         Spacer(1, 3.5 * mm),
         KeepTogether([
             SectionHeading("Keine Bauleitung, keine Abnahme"),
             absatz("Die stichprobenhaften Kontrollen sind <b>keine Abnahme</b> und <b>keine bauleitende Tätigkeit</b>. "
                    "Sie dienen ausschließlich der Überprüfung der Standsicherheit gemäß den gesetzlichen Vorgaben und "
                    "haben nicht den Charakter einer abschließenden Bauabnahme oder einer aktiven bauleitenden "
                    "Funktion."),
         ]),
         ]
    return s


def seite2(width):
    s = [SectionHeading("Rückmeldung der Bauherrschaft"),
         absatz(f"Bitte füllen Sie diese Seite aus und senden Sie sie unterschrieben mit der Beauftragung an "
                f"<b>{KORREKTUR_MAIL}</b> zurück. Die Felder können direkt im PDF ausgefüllt werden."),
         Spacer(1, 2.5 * mm),
         SectionHeading("Bauvorhaben / Bauherrschaft"),
         Feld("Bauvorhaben", "bv_bezeichnung", tooltip="Bezeichnung und Anschrift des Bauvorhabens"),
         Feldpaar(("Projekt-Nr.", "bv_projekt_nr"), ("Bauherrschaft", "bh_name"), breite_label2=25 * mm, anteil=0.3),
         Spacer(1, 3 * mm),
         SectionHeading("Bauleitung", "Ansprechpartner für die Benachrichtigung"),
         Feld("Name", "bl_name", tooltip="Name der Bauleiterin / des Bauleiters"),
         Feldpaar(("Telefon", "bl_telefon"), ("E-Mail", "bl_email")),
         Spacer(1, 3 * mm),
         SectionHeading("Vertretung der Bauleitung"),
         Feld("Name", "blv_name", tooltip="Name der Vertretung der Bauleitung"),
         Feldpaar(("Telefon", "blv_telefon"), ("E-Mail", "blv_email")),
         Spacer(1, 5 * mm),
         SectionHeading("Bestätigung"),
         Ankreuzfeld("chk_hinweise_gelesen",
                     "Ich habe / Wir haben die Hinweise zu den stichprobenhaften Kontrollen <b>gelesen und "
                     "verstanden</b>. Insbesondere ist mir / uns bekannt, dass die Bescheinigung bei Fertigstellung nur "
                     "ausgestellt werden kann, wenn das Ingenieurbüro rechtzeitig über den Baufortschritt informiert "
                     "wurde und die Kontrollen durchführen konnte, und dass für Nacharbeiten sowie für die statische "
                     "Überprüfung von Abweichungen Zeit einzuplanen ist. Die Hinweise gebe ich / geben wir an die "
                     "Bauleitung weiter.", width),
         Spacer(1, 2.5 * mm),
         absatz("Die <b>Bauleitung</b> bestätigt mit ihrer Unterschrift, die Hinweise zur Kenntnis genommen zu haben "
                "und das Ingenieurbüro rechtzeitig über den Baufortschritt zu informieren."),
         Spacer(1, 5 * mm),
         Unterschriften([("ort_datum", "Unterschrift Bauherrin / Bauherr"),
                         ("bl_ort_datum", "Unterschrift Bauleitung")]),
         ]
    return s


def _seitenrahmen(c, doc):
    """Ab Seite 2: kleiner Kopf mit Logo und Titel."""
    if doc.page < 2:
        return
    c.saveState()
    lh = 11 * mm
    c.drawImage(asset("logo.png"), MARGIN_X, PAGE_H - 8 * mm - lh, lh * 10 / 3, lh, mask="auto")
    c.setFillColor(NAVY)
    c.setFont(px.BOLD, 9.5)
    c.drawRightString(PAGE_W - MARGIN_X, PAGE_H - 12 * mm, "Stichprobenhafte Kontrollen")
    c.setFont(px.FONT, 7.5)
    c.setFillColor(GREY)
    c.drawRightString(PAGE_W - MARGIN_X, PAGE_H - 16 * mm, "Hinweise für die Bauherrschaft – Rückmeldung")
    c.setStrokeColor(px.GOLD)
    c.setLineWidth(0.8)
    c.line(MARGIN_X, PAGE_H - 22 * mm, PAGE_W - MARGIN_X, PAGE_H - 22 * mm)
    c.restoreState()


def erstellen(ziel):
    px._setup_fonts()
    width = PAGE_W - 2 * MARGIN_X
    doc = BaseDocTemplate(ziel, pagesize=A4, leftMargin=MARGIN_X, rightMargin=MARGIN_X, topMargin=10 * mm,
                          bottomMargin=MARGIN_BOTTOM, title="Stichprobenhafte Kontrollen – Hinweise für die Bauherrschaft",
                          author=FIRMA, creator="IK_StiKo")
    f1 = Frame(MARGIN_X, MARGIN_BOTTOM, width, PAGE_H - 10 * mm - MARGIN_BOTTOM, 0, 0, 0, 0, id="s1")
    f2 = Frame(MARGIN_X, MARGIN_BOTTOM, width, PAGE_H - 27 * mm - MARGIN_BOTTOM, 0, 0, 0, 0, id="s2")
    doc.addPageTemplates([PageTemplate("s1", [f1], onPage=_seitenrahmen, autoNextPageTemplate="s2"),
                          PageTemplate("s2", [f2], onPage=_seitenrahmen)])
    doc.build(seite1(width) + [Spacer(1, 6 * mm), KeepTogether(seite2(width))], canvasmaker=_NumberedCanvas)
    return doc.page


if __name__ == "__main__":
    ziel = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "vorlagen", "Hinweis_Stichprobenhafte_Kontrollen.pdf")
    os.makedirs(os.path.dirname(os.path.abspath(ziel)), exist_ok=True)
    print("Seiten:", erstellen(ziel), "->", os.path.normpath(ziel))
