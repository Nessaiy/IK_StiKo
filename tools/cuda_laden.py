"""Lädt die NVIDIA-Bibliotheken für die Spracherkennung auf der Grafikkarte (cuBLAS 12 + cuDNN 9)
und legt die DLLs in den Ordner „cuda“ neben IK_StiKo.exe.

Quelle: die offiziellen NVIDIA-Pakete auf PyPI (Windows-Versionen). Kein Administrator nötig.
Aufruf: python tools/cuda_laden.py [Zielordner]   (Standard: dist/IK_StiKo/cuda)
"""
import glob
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

# ctranslate2 >= 4.5 braucht CUDA 12 + cuDNN 9
PAKETE = ["nvidia-cublas-cu12==12.9.2.10", "nvidia-cudnn-cu12>=9.1,<10", "nvidia-cuda-runtime-cu12>=12.4,<13",
          "nvidia-cuda-nvrtc-cu12>=12.4,<13"]  # NVRTC: für zur Laufzeit übersetzte cuDNN-Rechenwege

if __name__ == "__main__":
    basis = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    ziel = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].strip() else os.path.join(basis, "dist", "IK_StiKo", "cuda")
    ziel = os.path.abspath(ziel)
    os.makedirs(ziel, exist_ok=True)
    print(f"Ziel: {ziel}\nDownload der NVIDIA-Pakete (ca. 1,8 GB) …\n")
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, "-m", "pip", "download", "--no-deps", "--only-binary=:all:",
                        "--platform", "win_amd64", "-d", tmp] + PAKETE, check=True)
        anzahl, groesse = 0, 0
        for whl in glob.glob(os.path.join(tmp, "*.whl")):
            with zipfile.ZipFile(whl) as z:
                for name in z.namelist():
                    if name.lower().endswith(".dll") and "/bin/" in name.replace("\\", "/"):
                        datei = os.path.join(ziel, os.path.basename(name))
                        with z.open(name) as q, open(datei, "wb") as f:
                            shutil.copyfileobj(q, f)
                        anzahl += 1
                        groesse += os.path.getsize(datei)
    pflicht = ("cublas64_12.dll", "cublasLt64_12.dll", "cudnn64_9.dll", "cudnn_ops64_9.dll")
    fehlt = [d for d in pflicht if not os.path.isfile(os.path.join(ziel, d))]
    print(f"\n{anzahl} DLL-Dateien, {groesse / 1024 ** 3:.2f} GB in {ziel}")
    print("ACHTUNG, es fehlt: " + ", ".join(fehlt) if fehlt else "Fertig – Grafikkarten-Dateien vollständig.")
    sys.exit(1 if fehlt else 0)
