"""Métricas objetivas de calidad e inteligibilidad.

- PESQ de banda ancha (ITU-T P.862.2), paquete `pesq`.
- STOI (Taal et al., 2011), paquete `pystoi`.
- SI-SDR (Le Roux et al., 2019).

Las tres necesitan la voz limpia de referencia, así que solo se pueden calcular
en mezclas controladas.
"""
from __future__ import annotations

import numpy as np

from .espectro import FS

NOMBRES = {"pesq_wb": "PESQ", "stoi": "STOI", "si_sdr_db": "SI-SDR (dB)"}


def si_sdr(ref: np.ndarray, est: np.ndarray) -> float:
    ref = ref - ref.mean()
    est = est - est.mean()
    a = np.dot(est, ref) / max(np.dot(ref, ref), 1e-12)
    e = a * ref
    return float(10 * np.log10(np.sum(e ** 2) / max(np.sum((est - e) ** 2), 1e-12)))


def pesq_wb(ref: np.ndarray, est: np.ndarray) -> float:
    try:
        from pesq import pesq
        return float(pesq(FS, ref, est, "wb"))
    except Exception:  # sin voz detectable, señal muy corta o paquete ausente
        return float("nan")


def stoi(ref: np.ndarray, est: np.ndarray) -> float:
    try:
        from pystoi import stoi as _stoi
        return float(_stoi(ref, est, FS))
    except Exception:
        return float("nan")


def evaluar(ref: np.ndarray, est: np.ndarray) -> dict[str, float]:
    return {"pesq_wb": pesq_wb(ref, est), "stoi": stoi(ref, est), "si_sdr_db": si_sdr(ref, est)}
