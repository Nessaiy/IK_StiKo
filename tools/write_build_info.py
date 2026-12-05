"""Schreibt die Build-Uhrzeit in stiko_doku/build_info.py (Anzeige in der Titelleiste)."""
import datetime
import os

ziel = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "stiko_doku", "build_info.py")
with open(ziel, "w", encoding="utf-8") as f:
    f.write(f'BUILD = "{datetime.datetime.now():%Y-%m-%d %H:%M}"\n')
print("Build-Zeit eingetragen.")
