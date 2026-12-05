"""Lädt das Spracherkennungs-Modell (Whisper large-v3-turbo, CTranslate2-Format) einmalig herunter.

Aufruf: python modell_laden.py [Zielordner]
Standard-Ziel: <IK_StiKo>\\modell\\whisper-large-v3-turbo
"""
import os
import sys

REPO = "mobiuslabsgmbh/faster-whisper-large-v3-turbo"  # dasselbe Modell, das faster-whisper als "large-v3-turbo" nutzt


def main():
    basis = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    ziel = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].strip() else os.path.join(basis, "modell")
    ziel = os.path.abspath(os.path.join(ziel, "whisper-large-v3-turbo"))
    os.makedirs(ziel, exist_ok=True)
    print(f"Modell: {REPO}\nZiel:   {ziel}\n\nDownload läuft (ca. 1,6 GB) …")
    from huggingface_hub import snapshot_download
    snapshot_download(REPO, local_dir=ziel)
    groesse = sum(os.path.getsize(os.path.join(r, f)) for r, _d, fs in os.walk(ziel) for f in fs)
    ok = os.path.isfile(os.path.join(ziel, "model.bin"))
    print(f"\n{'Fertig' if ok else 'ACHTUNG: model.bin fehlt'} – {groesse / 1024 ** 3:.2f} GB in {ziel}")
    print("In IK_StiKo unter „Einstellungen“ diesen Ordner (oder den übergeordneten) eintragen.")
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
