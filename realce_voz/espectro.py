"""Transformada de Fourier de tiempo corto (STFT) y su inversa.

Todos los métodos trabajan sobre la magnitud de la STFT con ventana de Hann
de 512 muestras (32 ms a 16 kHz) y avance de 128 muestras (8 ms). La fase que
se usa para reconstruir es la de la señal ruidosa.
"""
import numpy as np
from scipy.signal import istft, stft

FS = 16000
NFFT = 512
HOP = 128


def espectrograma(x: np.ndarray) -> np.ndarray:
    """STFT compleja de forma (frecuencias, tramas) = (257, T)."""
    _, _, Z = stft(x, fs=FS, nperseg=NFFT, noverlap=NFFT - HOP, window="hann")
    return Z


def reconstruir(Z: np.ndarray, n: int) -> np.ndarray:
    """Señal de n muestras a partir de una STFT compleja."""
    _, x = istft(Z, fs=FS, nperseg=NFFT, noverlap=NFFT - HOP, window="hann")
    x = x[:n]
    if len(x) < n:
        x = np.pad(x, (0, n - len(x)))
    return x


def tramas_por_segundo() -> float:
    return FS / HOP


def a_db(A: np.ndarray, piso_db: float = -80.0, ref: float | None = None) -> np.ndarray:
    """Magnitud en dB relativa a `ref` (por defecto, el máximo de A), con un piso."""
    ref = max(float(np.max(A)) if ref is None else float(ref), 1e-12)
    return np.maximum(20 * np.log10(np.maximum(A, 1e-12) / ref), piso_db)
