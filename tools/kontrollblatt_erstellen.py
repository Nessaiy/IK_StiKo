"""Erzeugt vorlagen/Kontrollblatt_leer.pdf (stichprobenhafte Kontrolle) und vorlagen/Terminblatt_leer.pdf
(allgemeiner Baustellentermin) – je Blatt 1 + 2 mit QR-Codes.

Das ausgefüllte Kontrollblatt mit eingedruckten Projektdaten gibt es im Programm unter „Kontrollblatt drucken…“.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from stiko_doku.formular import export_formular  # noqa: E402
from stiko_doku.model import Projekt  # noqa: E402

if __name__ == "__main__":
    ordner = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "vorlagen")
    os.makedirs(ordner, exist_ok=True)
    for art, name in (("stiko", "Kontrollblatt_leer.pdf"), ("termin", "Terminblatt_leer.pdf")):
        pr = Projekt()
        pr.art = art
        ziel = os.path.join(ordner, name)
        export_formular(pr, ziel)
        print("Erstellt:", os.path.normpath(ziel))
