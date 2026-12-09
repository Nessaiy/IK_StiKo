"""Spracheinbindung: Sprachmemo -> Text (lokal mit faster-whisper) -> Zuordnung zu den Fotos über die Uhrzeit.

Alles läuft auf dem eigenen Rechner. Das Modell liegt in einem Ordner (siehe modell_ordner_finden).
Ist neben der EXE ein Ordner "cuda" mit den NVIDIA-Bibliotheken vorhanden, wird die Grafikkarte genutzt,
sonst der Prozessor.
"""
from __future__ import annotations

import datetime as dt
import glob
import os
import sys

AUDIO_EXT = {".m4a", ".mp3", ".wav", ".aac", ".mp4", ".webm"}
FACHBEGRIFFE = ("Stichprobenhafte Kontrolle auf der Baustelle. Sparren, Pfette, Bewehrung, Bügel, Betondeckung, "
                "Durchmesser, Achse, Position, Nägel, Schrauben, Stütze, Unterzug, Bodenplatte, Mangel, "
                "Abweichung, nachrechnen, Zentimeter, Millimeter.")
UNSICHER_AB = 0.6          # Wortwahrscheinlichkeit darunter = unsicher
MAX_ABSTAND = dt.timedelta(seconds=90)  # Satzbeginn höchstens 90 s nach dem Foto, sonst allgemeine Feststellung
FORTSETZUNG = dt.timedelta(seconds=5)   # durchgehendes Weitersprechen bleibt beim selben Foto
VORLAUF = dt.timedelta(seconds=1.0)     # Ungenauigkeit der Zeitmarken: Satz beginnt knapp vor dem Auslösen

_MODELL = {"pfad": None, "obj": None, "geraet": None}


def programmordner() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ist_modell(pfad: str) -> bool:
    return bool(pfad) and os.path.isfile(os.path.join(pfad, "model.bin"))


def modell_ordner_finden(einstellung: str = "") -> str | None:
    """Reihenfolge: Einstellung, Ordner 'modell' neben dem Programm, %LOCALAPPDATA%\\IK_Modelle."""
    kandidaten = [einstellung] if einstellung else []
    for basis in (os.path.join(programmordner(), "modell"),
                  os.path.join(os.environ.get("LOCALAPPDATA", ""), "IK_Modelle")):
        kandidaten.append(basis)
        kandidaten += sorted(glob.glob(os.path.join(basis, "*")))
    for k in kandidaten:
        if ist_modell(k):
            return k
    return None


CUDA_PFLICHT = ("cublas64_12.dll", "cublasLt64_12.dll", "cudnn64_9.dll", "cudnn_ops64_9.dll")


_CUDA = {"einstellung": "", "modell": ""}


def setze_cuda(einstellung: str = "", modellpfad: str = ""):
    """Vom Programm gesetzt: Ordner aus den Einstellungen und der Modellordner (für die Suche daneben)."""
    _CUDA.update(einstellung=(einstellung or "").strip(), modell=(modellpfad or "").strip())


def _cuda_vollstaendig(ordner: str) -> bool:
    return bool(ordner) and all(os.path.isfile(os.path.join(ordner, d)) for d in CUDA_PFLICHT)


def cuda_ordner(einstellung: str | None = None, modellpfad: str | None = None) -> str:
    """Suchreihenfolge: Ordner aus den Einstellungen, „cuda“ neben dem Programm, „cuda“ neben dem Modellordner
    (z. B. D:\\Programme\\cuda bei D:\\Programme\\whisper-large-v3-turbo), %LOCALAPPDATA%\\IK_Modelle\\cuda.
    So können mehrere Programme dieselben Grafikkarten-Dateien und dasselbe Modell nutzen."""
    einstellung = _CUDA["einstellung"] if einstellung is None else einstellung
    modellpfad = _CUDA["modell"] if modellpfad is None else modellpfad
    kandidaten = [einstellung] if einstellung else []
    kandidaten.append(os.path.join(programmordner(), "cuda"))
    if modellpfad:
        kandidaten.append(os.path.join(os.path.dirname(os.path.abspath(modellpfad.rstrip("/\\"))), "cuda"))
    kandidaten.append(os.path.join(os.environ.get("LOCALAPPDATA", ""), "IK_Modelle", "cuda"))
    for k in kandidaten:
        if _cuda_vollstaendig(k):
            return k
    return next((k for k in kandidaten if os.path.isdir(k)), kandidaten[0])


def cuda_status(einstellung: str | None = None, modellpfad: str | None = None) -> tuple[bool, str]:
    """(bereit, Text) – Grafikkarten-Dateien gefunden und vollständig?"""
    ordner = cuda_ordner(einstellung, modellpfad)
    if not os.path.isdir(ordner):
        return False, "kein Ordner „cuda“ gefunden (cuda_laden.bat)"
    fehlt = [d for d in CUDA_PFLICHT if not os.path.isfile(os.path.join(ordner, d))]
    if fehlt:
        return False, f"Ordner {ordner} unvollständig, es fehlt: " + ", ".join(fehlt)
    return True, f"Grafikkarten-Dateien vollständig ({ordner})"


def _cuda_vorbereiten():
    cuda = cuda_ordner()
    if os.path.isdir(cuda):
        os.environ["PATH"] = cuda + os.pathsep + os.environ.get("PATH", "")
        if hasattr(os, "add_dll_directory"):
            try:
                os.add_dll_directory(cuda)
            except OSError:
                pass


def lade_modell(pfad: str):
    """Lädt das Modell (einmal je Programmstart). Gibt (modell, 'Grafikkarte'|'Prozessor (Grund)') zurück.
    Die Grafikkarte wird nur versucht, wenn der Ordner „cuda“ vollständig ist – fehlen dort Teile (cuDNN),
    würde das Programm sonst erst mitten in der Umwandlung hart abbrechen."""
    if _MODELL["obj"] is not None and _MODELL["pfad"] == pfad:
        return _MODELL["obj"], _MODELL["geraet"]
    _cuda_vorbereiten()
    from faster_whisper import WhisperModel
    bereit, grund = cuda_status()
    m = None
    if bereit:
        try:
            import ctranslate2
            if ctranslate2.get_cuda_device_count() < 1:
                grund = "keine Grafikkarte sichtbar (Treiber / Sitzung)"
            else:
                m = WhisperModel(pfad, device="cuda", compute_type="float16")
                geraet = "Grafikkarte"
        except Exception as e:
            grund = f"Grafikkarte nicht nutzbar: {type(e).__name__}: {str(e)[:200]}"
            m = None
    if m is None:
        m = WhisperModel(pfad, device="cpu", compute_type="int8")
        geraet = f"Prozessor ({grund})"
    _MODELL.update(pfad=pfad, obj=m, geraet=geraet)
    return m, geraet


def aufnahme_info(pfad: str) -> tuple[dt.datetime, float, str]:
    """Startzeit (Ortszeit) und Dauer einer Aufnahme. Startzeit aus den Metadaten, sonst Dateidatum."""
    dauer = 0.0
    try:
        import av
        with av.open(pfad) as c:
            roh = c.metadata.get("creation_time")
            dauer = (c.duration or 0) / 1_000_000
        if roh:
            t = dt.datetime.fromisoformat(roh.replace("Z", "+00:00"))
            return t.astimezone().replace(tzinfo=None, microsecond=0), dauer, "Aufnahme"
    except Exception:
        pass
    return dt.datetime.fromtimestamp(os.path.getmtime(pfad)).replace(microsecond=0), dauer, "Dateidatum"


def lade_audio(pfad: str, rate: int = 16000):
    """Liest eine Tondatei (m4a, mp3, wav, webm …) als 16-kHz-Mono-float32-Array.
    Eigene Umsetzung statt faster_whisper.decode_audio – die passt nicht zu neueren PyAV-Versionen
    (dort fehlt der Parameter 'metadata_errors')."""
    import av
    import numpy as np
    teile = []
    with av.open(pfad, mode="r") as container:
        resampler = av.audio.resampler.AudioResampler(format="s16", layout="mono", rate=rate)
        for frame in container.decode(audio=0):
            try:
                frames = resampler.resample(frame)
            except Exception:  # einzelne defekte Blöcke überspringen
                continue
            for f in (frames if isinstance(frames, list) else [frames]):
                if f is not None:
                    teile.append(f.to_ndarray().reshape(-1))
        for f in resampler.resample(None) or []:  # Rest aus dem Resampler holen
            teile.append(f.to_ndarray().reshape(-1))
    if not teile:
        return np.zeros(0, dtype=np.float32)
    return np.concatenate(teile).astype(np.float32) / 32768.0


def transkribiere(modellpfad: str, audio: str, fortschritt=None) -> tuple[list[dict], str]:
    """-> ([{'von','bis','text','unsicher':[…]}, …], geraet)"""
    modell, geraet = lade_modell(modellpfad)
    import importlib.util
    vad = importlib.util.find_spec("onnxruntime") is not None  # Pausenerkennung nur, wenn vorhanden
    segs, info = modell.transcribe(lade_audio(audio), language="de", word_timestamps=True, vad_filter=vad,
                                   initial_prompt=FACHBEGRIFFE, beam_size=5)
    dauer = getattr(info, "duration", 0) or 0
    out = []
    for s in segs:
        unsicher = [w.word.strip(" ,.") for w in (s.words or []) if w.probability < UNSICHER_AB]
        out.append({"von": round(s.start, 2), "bis": round(s.end, 2), "text": s.text.strip(),
                    "unsicher": [u for u in unsicher if u]})
        if fortschritt and dauer:
            fortschritt(min(1.0, s.end / dauer))
    return out, geraet


def ordne_zu(projekt, datei: str, start: dt.datetime, segmente: list[dict]) -> dict:
    """Regel „erst Foto, dann sprechen“: Was nach einem Foto gesagt wird, gehört zu diesem Foto
    (bzw. dessen Befund), bis das nächste Foto gemacht wird.
    Gesagtes nach dem Foto vom Stiko-Zettel, vor dem ersten Foto oder lange nach dem letzten Foto
    wird zu allgemeinen Feststellungen."""
    erlaubt = ("exif", "name", "handy")
    fotos = [p for p in projekt.photos + projekt.panos if p.taken_dt and p.zeitquelle in erlaubt]
    blaetter = [z for z in projekt.zettel_fotos() if z.taken_dt and z.zeitquelle in erlaubt]
    fotos += blaetter
    fotos.sort(key=lambda p: p.taken_dt)
    zu_foto, allgemein = 0, []
    vorher_ziel, vorher_ende = None, None
    for seg in segmente:
        if not seg["text"]:
            continue
        beginn = start + dt.timedelta(seconds=seg["von"])
        davor = [p for p in fotos if p.taken_dt <= beginn + VORLAUF]
        ziel = davor[-1] if davor else None
        if ziel is not None:
            nah = beginn - ziel.taken_dt <= MAX_ABSTAND
            weiter = vorher_ziel is ziel and vorher_ende is not None and beginn - vorher_ende <= FORTSETZUNG
            if not (nah or weiter):
                ziel = None
        vorher_ziel, vorher_ende = ziel, start + dt.timedelta(seconds=seg["bis"])
        if ziel is None or any(ziel is b for b in blaetter):
            allgemein.append(seg["text"])
            continue
        # Text gehört zum jeweiligen Foto (M1.1, M1.2 …); im Bericht werden die Texte je Befund zusammengefasst
        ziel.text = (ziel.text.rstrip() + " " + seg["text"]).strip()
        ziel.audio.append([datei, seg["von"], seg["bis"]])
        ziel.unsicher += [u for u in seg["unsicher"] if u not in ziel.unsicher]
        zu_foto += 1
    if allgemein:
        alt = projekt.form.get("feststellungen", "").rstrip()
        projekt.form["feststellungen"] = (alt + "\n" if alt else "") + " ".join(allgemein)
    projekt.sprache.append({"datei": datei, "start": start.isoformat(), "segmente": segmente})
    return {"zu_foto": zu_foto, "allgemein": len(allgemein)}
