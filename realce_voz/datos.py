"""Carga de audio y construcción de mezclas controladas.

Los audios de ejemplo son de MS-SNSD (Reddy et al., 2019), licencia MIT,
https://github.com/microsoft/MS-SNSD. Están en datos/ms-snsd/ en FLAC (sin
pérdida), así que la aplicación funciona sin conexión.
"""
from __future__ import annotations

import io
from dataclasses import dataclass
from math import gcd
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

from .espectro import FS

RAIZ = Path(__file__).resolve().parent.parent / "datos" / "ms-snsd"

# Nombre visible -> archivo de MS-SNSD (noise_train)
RUIDOS = {"Bus": "Bus_1", "Metro": "Metro_1", "Estación": "Station_1", "Tráfico": "Traffic_1"}
RUIDOS_EXPERIMENTO = ["Bus", "Metro", "Estación"]


def voces_disponibles() -> list[str]:
    """Frases limpias de MS-SNSD (clean_test), en orden alfabético como en la ponencia."""
    return sorted(p.stem for p in (RAIZ / "voz").glob("*.flac"))


def a_mono_16k(x: np.ndarray, fs: int) -> np.ndarray:
    x = np.asarray(x, dtype=np.float64)
    if x.ndim == 2:
        x = x.mean(axis=1)
    if fs != FS:
        g = gcd(int(fs), FS)
        x = resample_poly(x, FS // g, int(fs) // g)
    return x


def cargar(origen) -> np.ndarray:
    """Lee un audio (ruta, bytes o archivo abierto) y lo deja mono a 16 kHz."""
    if isinstance(origen, (bytes, bytearray)):
        origen = io.BytesIO(origen)
    x, fs = sf.read(origen, dtype="float64", always_2d=False)
    return a_mono_16k(x, fs)


def cargar_voz(nombre: str) -> np.ndarray:
    return cargar(RAIZ / "voz" / f"{nombre}.flac")


def cargar_ruido(nombre_visible: str) -> np.ndarray:
    return cargar(RAIZ / "ruido" / f"{RUIDOS[nombre_visible]}.flac")


def a_wav(x: np.ndarray) -> bytes:
    """Bytes WAV de 16 bits para reproducir o descargar."""
    pico = np.max(np.abs(x)) if len(x) else 0.0
    if pico > 0.999:
        x = x * (0.999 / pico)
    buf = io.BytesIO()
    sf.write(buf, x, FS, format="WAV", subtype="PCM_16")
    return buf.getvalue()


@dataclass
class Mezcla:
    ruidosa: np.ndarray
    limpia: np.ndarray
    ruido: np.ndarray
    inicio: int
    snr_db: float


def mezclar(voz: np.ndarray, ruido: np.ndarray, snr_db: float,
            rng: np.random.Generator) -> Mezcla:
    """Suma voz y un tramo aleatorio del ruido escalado a la SNR pedida.

    Es el mismo procedimiento de la prueba de concepto (misma semilla, mismos
    números): si la mezcla satura, voz y ruido se escalan juntos.
    """
    ini = int(rng.integers(0, len(ruido) - len(voz)))
    r = ruido[ini:ini + len(voz)].copy()
    pv = np.mean(voz ** 2)
    pr = np.mean(r ** 2)
    r *= np.sqrt(pv / (pr * 10 ** (snr_db / 10)))
    y = voz + r
    esc = 0.9 / max(1.0, np.max(np.abs(y)) / 0.9) if np.max(np.abs(y)) > 0.99 else 1.0
    return Mezcla(y * esc, voz * esc, r * esc, ini, snr_db)


def perfil_ruido(ruido: np.ndarray, n: int, inicio_mezcla: int) -> np.ndarray:
    """Tramo de ruido solo, distinto del que se sumó a la voz.

    Simula haber grabado antes el ruido del lugar: se toma n muestras a media
    grabación de distancia del tramo usado en la mezcla.
    """
    ini = (inicio_mezcla + len(ruido) // 2) % max(1, len(ruido) - n)
    return ruido[ini:ini + n].copy()
