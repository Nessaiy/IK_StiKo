"""Umrechnung eines 360°-Panoramas (equirektangular, 2:1) in sechs Blickrichtungen."""
from __future__ import annotations

import numpy as np
from PIL import Image

# Koordinaten: x = rechts, y = oben, z = vorn (Bildmitte des Panoramas)
# je Richtung: (Blickrichtung, Bild-rechts, Bild-oben)
FACES = [
    ("Vorn", (0, 0, 1), (1, 0, 0), (0, 1, 0)),
    ("Rechts", (1, 0, 0), (0, 0, -1), (0, 1, 0)),
    ("Hinten", (0, 0, -1), (-1, 0, 0), (0, 1, 0)),
    ("Links", (-1, 0, 0), (0, 0, 1), (0, 1, 0)),
    ("Oben", (0, 1, 0), (1, 0, 0), (0, 0, -1)),   # unterer Bildrand zeigt nach vorn
    ("Unten", (0, -1, 0), (1, 0, 0), (0, 0, 1)),  # oberer Bildrand zeigt nach vorn
]


def _sample(a: np.ndarray, px: np.ndarray, py: np.ndarray) -> np.ndarray:
    """Bilineare Abtastung, waagerecht umlaufend."""
    h, w = a.shape[:2]
    x0 = np.floor(px).astype(np.int64)
    y0 = np.floor(py).astype(np.int64)
    fx = (px - x0).astype(np.float32)[..., None]
    fy = (py - y0).astype(np.float32)[..., None]
    x1 = (x0 + 1) % w
    x0 = x0 % w
    y1 = np.clip(y0 + 1, 0, h - 1)
    y0 = np.clip(y0, 0, h - 1)
    out = (
        a[y0, x0] * ((1 - fx) * (1 - fy))
        + a[y0, x1] * (fx * (1 - fy))
        + a[y1, x0] * ((1 - fx) * fy)
        + a[y1, x1] * (fx * fy)
    )
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


def faces(pano: Image.Image, size: int = 800, fov_deg: float = 90.0) -> list[tuple[str, Image.Image]]:
    """Gibt [(Name, Bild), ...] für Vorn, Rechts, Hinten, Links, Oben, Unten zurück."""
    a = np.asarray(pano.convert("RGB"), dtype=np.uint8)
    h, w = a.shape[:2]
    t = np.tan(np.radians(fov_deg) / 2)
    lin = ((np.arange(size, dtype=np.float32) + 0.5) / size * 2 - 1) * t
    gx, gy = np.meshgrid(lin, -lin)  # gx: nach rechts, gy: nach oben
    result = []
    for name, f, r, u in FACES:
        f, r, u = (np.array(v, dtype=np.float32) for v in (f, r, u))
        d = f + gx[..., None] * r + gy[..., None] * u
        x, y, z = d[..., 0], d[..., 1], d[..., 2]
        lon = np.arctan2(x, z)
        lat = np.arctan2(y, np.hypot(x, z))
        px = (lon / (2 * np.pi) + 0.5) * w - 0.5
        py = (0.5 - lat / np.pi) * h - 0.5
        result.append((name, Image.fromarray(_sample(a, px, py))))
    return result
