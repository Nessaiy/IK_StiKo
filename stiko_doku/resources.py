import os
import sys

VERSION = "0.0.7"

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
    "Die Kontrolle erfolgte als stichprobenhafte Kontrolle gemäß § 68 Abs. 3 Satz 3 BauO NRW 2018 und "
    "stellt keine vollständige Überwachung sämtlicher Ausführungsarbeiten dar. Festgestellte Beanstandungen "
    "sind vor dem Betonieren, Verkleiden oder sonstigen Verdecken der betroffenen Bauteile zu beseitigen. "
    "Die Ausführung darf erst nach schriftlicher Freigabe durch den qTWP / die berechtigte Person fortgesetzt "
    "werden. Die Freigabe kann nach Vorlage geeigneter Nachweise oder nach erneuter Kontrolle erfolgen."
)


def asset(name: str) -> str:
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base, "assets", name)

# Freigabe-Entscheidung auf dem Deckblatt der Kontrolle
ENTSCHEIDUNG = {
    "erteilt": "Freigabe erteilt",
    "nicht_erteilt": "Freigabe nicht erteilt",
}
NICHT_ERTEILT_TEXT = ("Nachweis der Mängelbeseitigung durch die Bauleitung bzw. Bestätigung der Abweichung "
                      "erforderlich.")
