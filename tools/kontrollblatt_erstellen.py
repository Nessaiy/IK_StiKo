"""Erzeugt vorlagen/Kontrollblatt_leer.pdf – leeres Kontrollblatt (Blatt 1 + 2) mit QR-Codes.

Das ausgefüllte Kontrollblatt mit eingedruckten Projektdaten gibt es im Programm unter „Kontrollblatt drucken…“.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from stiko_doku.formular import export_formular  # noqa: E402
from stiko_doku.model import Projekt  # noqa: E402

if __name__ == "__main__":
    ziel = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "vorlagen", "Kontrollblatt_leer.pdf")
    os.makedirs(os.path.dirname(ziel), exist_ok=True)
    export_formular(Projekt(), ziel)
    print("Erstellt:", os.path.normpath(ziel))
