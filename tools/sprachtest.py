"""Sprachtest für IK_StiKo.

Wandelt Sprachmemos (.m4a) in einem Ordner in Text um und legt sie zeitlich neben die Fotos im selben Ordner.
Aufruf:  python sprachtest.py <Ordner> [--modell NAME_ODER_PFAD] [--modellordner PFAD]
Ergebnis: Ausgabe im Fenster und Datei "Sprachtest_Ergebnis.txt" im Ordner.
"""
import argparse
import datetime as dt
import glob
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from stiko_doku.sprache import lade_audio  # eigener Decoder (passt zu allen PyAV-Versionen)

FACHBEGRIFFE = ("Stichprobenhafte Kontrolle. Bauteile: Sparren, Pfette, Bewehrung, Bügel, Betondeckung, "
                "Durchmesser, Achse, Position, Nägel, Schrauben, Stütze, Unterzug, Bodenplatte, Mangel, "
                "Abweichung, nachrechnen.")
BILDENDUNGEN = (".jpg", ".jpeg", ".heic", ".heif", ".png")


def fotozeit(pfad):
    from PIL import Image
    try:
        from pillow_heif import register_heif_opener
        register_heif_opener()
    except Exception:
        pass
    try:
        with Image.open(pfad) as im:
            ex = im.getexif()
            sub = ex.get_ifd(0x8769)
            val = sub.get(36867) or ex.get(306)
            if val:
                return dt.datetime.strptime(str(val)[:19], "%Y:%m:%d %H:%M:%S"), "EXIF"
    except Exception:
        pass
    return dt.datetime.fromtimestamp(os.path.getmtime(pfad)).replace(microsecond=0), "Dateidatum (unsicher)"


def aufnahmestart(pfad):
    """Startzeit der Sprachmemo aus den Metadaten (UTC) -> Ortszeit."""
    import av
    with av.open(pfad) as c:
        roh = c.metadata.get("creation_time")
        dauer = (c.duration or 0) / 1_000_000
    if roh:
        t = dt.datetime.fromisoformat(roh.replace("Z", "+00:00"))
        return t.astimezone().replace(tzinfo=None), dauer, "Metadaten der Aufnahme"
    return dt.datetime.fromtimestamp(os.path.getmtime(pfad)), dauer, "Dateidatum (unsicher)"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ordner")
    ap.add_argument("--modell", default="large-v3-turbo")
    ap.add_argument("--modellordner", default=os.path.join(os.environ.get("LOCALAPPDATA", "."), "IK_Modelle"))
    a = ap.parse_args()

    from faster_whisper import WhisperModel
    import importlib.util
    vad = importlib.util.find_spec("onnxruntime") is not None  # nur für Pausenerkennung

    aufnahmen = sorted(glob.glob(os.path.join(a.ordner, "*.m4a")))
    fotos = sorted(p for p in glob.glob(os.path.join(a.ordner, "*")) if p.lower().endswith(BILDENDUNGEN))
    if not aufnahmen:
        sys.exit("Keine .m4a-Datei im Ordner gefunden.")

    print(f"Modell: {a.modell}  (Ablage: {a.modellordner})")
    print("Modell wird geladen – beim ersten Mal wird es heruntergeladen (ca. 1,5 GB) …")
    t0 = time.time()
    try:
        model = WhisperModel(a.modell, device="cuda", compute_type="float16", download_root=a.modellordner)
        geraet = "Grafikkarte"
    except Exception:
        model = WhisperModel(a.modell, device="cpu", compute_type="int8", download_root=a.modellordner)
        geraet = "Prozessor"
    print(f"Geladen in {time.time() - t0:.0f} s, Rechenwerk: {geraet}\n")

    zeilen = []  # (Uhrzeit, Art, Text)
    for f in fotos:
        t, quelle = fotozeit(f)
        zeilen.append((t, "FOTO", f"{os.path.basename(f)}   [Zeit aus {quelle}]"))

    ausgabe = [f"Rechenwerk: {geraet}"]
    for auf in aufnahmen:
        start, dauer, quelle = aufnahmestart(auf)
        ausgabe.append(f"Aufnahme {os.path.basename(auf)}: Start {start:%H:%M:%S} ({quelle}), Dauer {dauer:.0f} s")
        t1 = time.time()
        segs, info = model.transcribe(lade_audio(auf), language="de", word_timestamps=True, vad_filter=vad,
                                      initial_prompt=FACHBEGRIFFE, beam_size=5)
        for s in segs:
            woerter = []
            for w in s.words or []:
                txt = w.word.strip()
                woerter.append(f"[{txt}?]" if w.probability < 0.6 else txt)
            t = start + dt.timedelta(seconds=s.start)
            zeilen.append((t, "SPRACHE", " ".join(woerter) or s.text.strip()))
        ausgabe.append(f"  umgewandelt in {time.time() - t1:.0f} s")

    ausgabe.append("")
    ausgabe.append("ZEITLEISTE  ([Wort?] = unsicher erkannt)")
    for t, art, txt in sorted(zeilen, key=lambda z: z[0]):
        ausgabe.append(f"{t:%H:%M:%S}  {art:<8} {txt}")

    text = "\n".join(ausgabe)
    print(text)
    ziel = os.path.join(a.ordner, "Sprachtest_Ergebnis.txt")
    with open(ziel, "w", encoding="utf-8") as fh:
        fh.write(text + "\n")
    print(f"\nGespeichert: {ziel}")


if __name__ == "__main__":
    main()
