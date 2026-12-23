import os
import sys

VERSION = "0.0.10"

try:
    from .build_info import BUILD  # wird von build_exe.bat erzeugt
except Exception:  # pragma: no cover
    BUILD = "Entwicklung"

FIRMA = "Ingenieurbüro Kuhlmann GbR"
FUSSZEILE = (
    "Ingenieurbüro Kuhlmann GbR  ·  Fröhlenstraße 6  ·  40599 Düsseldorf  ·  "
    "Tel. 0211 / 71 32 20  ·  info@kuhlmann-ing.de"
)

HINWEIS_TEXT = (
    "Die Kontrolle erfolgte als stichprobenhafte Kontrolle gemäß § 68 Abs. 3 BauO NRW 2018 und "
    "stellt keine vollständige Überwachung sämtlicher Ausführungsarbeiten dar. Festgestellte Mängel aus statischer Sicht "
    "sind vor dem Betonieren, Verkleiden oder sonstigen Verdecken der betroffenen Bauteile zu beseitigen. "
    "Die Ausführung darf erst nach schriftlicher Freigabe durch den qTWP / die berechtigte Person fortgesetzt "
    "werden. Die Freigabe kann nach Vorlage geeigneter Nachweise oder nach erneuter Kontrolle erfolgen."
)
KORREKTUR_MAIL = "info@kuhlmann-ing.de"  # Adresse für Nachweise / Korrekturen (steht auch in der Fußzeile)
HINWEIS_TEXT_BASIS = HINWEIS_TEXT  # ohne Mail-Satz (Kontrollblatt druckt den Mail-Hinweis hervorgehoben)
HINWEIS_TEXT = HINWEIS_TEXT + f" Nachweise der Mängelbeseitigung (z. B. Fotos) bitte an {KORREKTUR_MAIL} senden."


def asset(name: str) -> str:
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base, "assets", name)

# Freigabe-Entscheidung auf dem Deckblatt der Kontrolle
ENTSCHEIDUNG = {
    "erteilt": "Freigabe erteilt",
    "nicht_erteilt": "Freigabe nicht erteilt",
}
NICHT_ERTEILT_TEXT = ("Nachweis der Mängelbeseitigung durch die Bauleitung bzw. Bestätigung der Abweichung "
                      "erforderlich – bitte an info@kuhlmann-ing.de senden.")


# ---------------------------------------------------------------------------
# Art des Termins: stichprobenhafte Kontrolle oder allgemeiner Baustellentermin (nur Notizen)
# ---------------------------------------------------------------------------
TERMIN_HINWEIS_BASIS = (
    "Dieses Protokoll enthält Notizen zu einem allgemeinen Baustellentermin. Es handelt sich nicht um eine "
    "Abnahme und nicht um eine bauleitende Tätigkeit. Festgestellte Mängel aus statischer Sicht sind vor dem Weiterbauen zu beseitigen."
)
TERMIN_HINWEIS = TERMIN_HINWEIS_BASIS + f" Nachweise der Mängelbeseitigung (z. B. Fotos) bitte an {KORREKTUR_MAIL} senden."

ARTEN = {
    "stiko": {
        "name": "Stichprobenhafte Kontrolle",
        "titel": "STICHPROBENHAFTE KONTROLLE",
        "unter": "Kontrolle der Bauausführung gemäß § 68 Abs. 3 BauO NRW",
        "unter_blatt": "Protokoll vor Ort – Kontrolle der Bauausführung gemäß § 68 Abs. 3 BauO NRW",
        "kurz": "Kontrolle",          # Seitentitel, Dateiname des PDF
        "nr": "Kontroll-Nr.",
        "nr_hint": "Laufende Nummer der Kontrolle in diesem Projekt",
        "nr_beispiel": "z. B. K01",
        "bauzustand": "Kontrollierter Bauzustand / Bauteile",
        "bauzustand_ph": "z. B. Bewehrung Bodenplatte vor dem Betonieren",
        "feststellungen": "Feststellungen",
        "unterschrift": "qTWP / Berechtigte Person",
        "hinweis": HINWEIS_TEXT,
        "hinweis_basis": HINWEIS_TEXT_BASIS,
        "freigabe": True,
        "blatt": "Kontrollblatt",
        "zip": "StiKo",
    },
    "termin": {
        "name": "Allgemeiner Baustellentermin",
        "titel": "BAUSTELLENTERMIN",
        "unter": "Notizen zum allgemeinen Baustellentermin",
        "unter_blatt": "Notizen vor Ort – allgemeiner Baustellentermin",
        "kurz": "Baustellentermin",
        "nr": "Termin-Nr.",
        "nr_hint": "Laufende Nummer des Termins in diesem Projekt (optional)",
        "nr_beispiel": "z. B. T01",
        "bauzustand": "Anlass / Besprochene Bauteile",
        "bauzustand_ph": "z. B. Abstimmung Unterzug Achse B, Teilnehmer",
        "feststellungen": "Notizen / Feststellungen",
        "unterschrift": "Verfasser/in",
        "hinweis": TERMIN_HINWEIS,
        "hinweis_basis": TERMIN_HINWEIS_BASIS,
        "freigabe": False,
        "blatt": "Terminblatt",
        "zip": "Termin",
    },
}


def art_texte(art: str) -> dict:
    return ARTEN.get(art or "stiko", ARTEN["stiko"])
