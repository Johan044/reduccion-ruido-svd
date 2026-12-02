"""Métodos de realce de voz.

Líneas base clásicas:
- Sustracción espectral con sobresustracción (Boll, 1979; Berouti et al., 1979).
- MMSE-STSA con SNR a priori por decisión dirigida (Ephraim y Malah, 1984).

Métodos del proyecto (bajo rango):
- SVD truncada: el ruido es la aproximación de rango r del espectrograma.
- SVD por bloques: la misma idea en bloques de 1 a 2 s, porque el ruido de
  transporte cambia dentro de una frase.
- SVD con perfil de ruido: se calcula la base espectral de rango r de un tramo
  de ruido solo (grabado antes en el mismo lugar) y se proyecta la mezcla sobre
  ella. Así la voz no puede quedarse con la primera componente aunque domine.
- RPCA por ALM inexacto (Lin, Chen y Ma, 2010) con lambda = 1/sqrt(max(F, T))
  (Candès et al., 2011): bajo rango (ruido) + matriz rala (voz).

Las líneas base estiman el ruido por seguimiento de mínimos (idea de Martin,
2001, simplificada). Ningún método usa modelos entrenados ni detector de voz.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

import numpy as np
from scipy.special import i0e, i1e

from .espectro import FS, espectrograma, reconstruir, tramas_por_segundo
from .rango import rango_gavish_donoho, rango_por_energia

SUSTRACCION = "Sustracción espectral"
MMSE = "MMSE-STSA"
SVD = "SVD truncada"
SVD_BLOQUES = "SVD por bloques"
RPCA = "RPCA"
SVD_PERFIL = "SVD con perfil de ruido"

METODOS = [SVD_PERFIL, SVD, SVD_BLOQUES, RPCA, MMSE, SUSTRACCION]
METODOS_BAJO_RANGO = {SVD_PERFIL, SVD, SVD_BLOQUES, RPCA}
METODOS_CON_PERFIL = {SVD_PERFIL}

DESCRIPCION = {
    SVD_PERFIL: "Proyecta la mezcla sobre la base de rango r de un tramo de ruido solo.",
    SVD: "Aproximación de rango r de todo el espectrograma = ruido.",
    SVD_BLOQUES: "SVD truncada en bloques de tiempo cortos; sigue al ruido que cambia.",
    RPCA: "Separa bajo rango (ruido) y matriz rala (voz) por optimización convexa.",
    MMSE: "Estimador estadístico clásico de Ephraim y Malah (1984).",
    SUSTRACCION: "Resta el espectro de ruido estimado (Boll, 1979).",
}


@dataclass
class Config:
    """Parámetros de los métodos. Los valores por defecto son los del proyecto."""
    modo_rango: str = "energia"      # "energia" | "manual" | "gavish-donoho"
    r_manual: int = 1
    umbral_energia: float = 0.90
    bloque_s: float = 1.5
    piso: float = 0.1
    lam_factor: float = 1.0
    alfa_sustraccion: float = 2.0


@dataclass
class Resultado:
    metodo: str
    senal: np.ndarray
    Z: np.ndarray
    L: np.ndarray | None = None
    rango: int | None = None
    segundos: float = 0.0
    info: dict = field(default_factory=dict)


# ---------------- estimación de ruido para las líneas base ---------------
def ruido_minimos(P: np.ndarray, ventana: int = 150, alfa: float = 0.85,
                  sesgo: float = 1.5) -> np.ndarray:
    """PSD del ruido por seguimiento de mínimos del periodograma suavizado."""
    S = np.empty_like(P)
    S[:, 0] = P[:, 0]
    for t in range(1, P.shape[1]):
        S[:, t] = alfa * S[:, t - 1] + (1 - alfa) * P[:, t]
    N = np.empty_like(P)
    for t in range(P.shape[1]):
        a = max(0, t - ventana + 1)
        N[:, t] = S[:, a:t + 1].min(axis=1)
    return sesgo * N


def sustraccion_espectral(Y: np.ndarray, alfa: float = 2.0, piso: float = 0.02) -> np.ndarray:
    P = np.abs(Y) ** 2
    N = ruido_minimos(P)
    S = np.maximum(P - alfa * N, piso * P)
    return np.sqrt(S / np.maximum(P, 1e-12)) * Y


def mmse_stsa(Y: np.ndarray, a_dd: float = 0.98) -> np.ndarray:
    P = np.abs(Y) ** 2
    N = np.maximum(ruido_minimos(P), 1e-12)
    G = np.ones_like(P)
    A_prev = np.zeros(P.shape[0])
    for t in range(P.shape[1]):
        gamma = np.minimum(P[:, t] / N[:, t], 1e3)
        xi = a_dd * A_prev ** 2 / N[:, t] + (1 - a_dd) * np.maximum(gamma - 1, 0)
        xi = np.maximum(xi, 10 ** (-25 / 10))
        v = xi / (1 + xi) * gamma
        g = (np.sqrt(np.pi * v) / (2 * gamma)) * ((1 + v) * i0e(v / 2) + v * i1e(v / 2))
        g = np.nan_to_num(np.minimum(g, 1.0), nan=1.0)
        G[:, t] = g
        A_prev = g * np.sqrt(P[:, t])
    return G * Y


# ---------------- bajo rango ---------------------------------------------
def aproximacion_rango(A: np.ndarray, r: int) -> np.ndarray:
    """Mejor aproximación de rango r (Eckart-Young) de A."""
    U, s, Vt = np.linalg.svd(A, full_matrices=False)
    r = int(max(1, min(r, len(s))))
    return (U[:, :r] * s[:r]) @ Vt[:r]


def aproximacion_por_bloques(A: np.ndarray, r: int, bloque: int) -> np.ndarray:
    """Aproximación de rango r en bloques de `bloque` tramas, con 50 % de
    traslape y ventana de Hann para que no se noten los bordes."""
    T = A.shape[1]
    if bloque >= T:
        return aproximacion_rango(A, r)
    paso = max(1, bloque // 2)
    w = np.hanning(bloque + 2)[1:-1]
    L = np.zeros_like(A)
    peso = np.zeros(T)
    inicios = list(range(0, T - bloque + 1, paso))
    if inicios[-1] + bloque < T:
        inicios.append(T - bloque)
    for ini in inicios:
        Lb = aproximacion_rango(A[:, ini:ini + bloque], r)
        L[:, ini:ini + bloque] += Lb * w
        peso[ini:ini + bloque] += w
    return L / np.maximum(peso, 1e-12)


def proyeccion_perfil(A: np.ndarray, A_ruido: np.ndarray, r: int) -> np.ndarray:
    """Parte de A que cae en el subespacio espectral de rango r del ruido."""
    U, _, _ = np.linalg.svd(A_ruido, full_matrices=False)
    Ur = U[:, :max(1, min(r, U.shape[1]))]
    return np.maximum(Ur @ (Ur.T @ A), 0)


def rpca(M: np.ndarray, lam: float | None = None, tol: float = 1e-6,
         max_iter: int = 200) -> tuple[np.ndarray, np.ndarray, int]:
    """RPCA por ALM inexacto: M = L + S, L de bajo rango y S rala."""
    m, n = M.shape
    if lam is None:
        lam = 1.0 / np.sqrt(max(m, n))
    norm_two = np.linalg.norm(M, 2)
    Yd = M / max(norm_two, np.abs(M).max() / lam)
    mu = 1.25 / norm_two
    rho = 1.5
    L = np.zeros_like(M)
    S = np.zeros_like(M)
    nM = np.linalg.norm(M, "fro")
    k = 0
    for _ in range(max_iter):
        T = M - L + Yd / mu
        S = np.sign(T) * np.maximum(np.abs(T) - lam / mu, 0)
        U, s, Vt = np.linalg.svd(M - S + Yd / mu, full_matrices=False)
        s = np.maximum(s - 1 / mu, 0)
        k = int(np.sum(s > 0))
        L = (U[:, :k] * s[:k]) @ Vt[:k]
        Z = M - L - S
        Yd = Yd + mu * Z
        mu = min(mu * rho, 1e7)
        if np.linalg.norm(Z, "fro") / nM < tol:
            break
    return L, S, k


def sustraer(Y: np.ndarray, L: np.ndarray, piso: float = 0.1) -> np.ndarray:
    """Resta la magnitud del ruido L con un piso, y conserva la fase de Y."""
    A = np.abs(Y)
    S = np.maximum(A - L, piso * A)
    return S / np.maximum(A, 1e-12) * Y


# ---------------- interfaz común -----------------------------------------
def tramas_bloque(cfg: Config) -> int:
    return max(8, int(round(cfg.bloque_s * tramas_por_segundo())))


def elegir_rango(A: np.ndarray, cfg: Config, A_ruido: np.ndarray | None,
                 bloque: int | None = None) -> int:
    if cfg.modo_rango == "manual":
        return int(cfg.r_manual)
    if cfg.modo_rango == "gavish-donoho":
        return rango_gavish_donoho(A)
    if A_ruido is None:
        raise ValueError("Para elegir r por energía hace falta un tramo de ruido solo.")
    return rango_por_energia(A_ruido, cfg.umbral_energia, bloque)


def procesar(y: np.ndarray, metodo: str, cfg: Config | None = None,
             ruido_ref: np.ndarray | None = None) -> Resultado:
    """Aplica un método a la señal y (16 kHz, mono).

    ruido_ref es un tramo de ruido sin voz que se usa para elegir r por energía.
    """
    cfg = cfg or Config()
    t0 = time.perf_counter()
    Y = espectrograma(y)
    A = np.abs(Y)
    A_ruido = np.abs(espectrograma(ruido_ref)) if ruido_ref is not None else None
    L, r, info = None, None, {}

    if metodo == SUSTRACCION:
        Z = sustraccion_espectral(Y, alfa=cfg.alfa_sustraccion)
    elif metodo == MMSE:
        Z = mmse_stsa(Y)
    elif metodo == SVD:
        r = elegir_rango(A, cfg, A_ruido)
        L = aproximacion_rango(A, r)
        Z = sustraer(Y, L, cfg.piso)
    elif metodo == SVD_BLOQUES:
        b = tramas_bloque(cfg)
        r = elegir_rango(A, cfg, A_ruido, bloque=b)
        L = aproximacion_por_bloques(A, r, b)
        Z = sustraer(Y, L, cfg.piso)
        info["tramas_por_bloque"] = b
    elif metodo == SVD_PERFIL:
        if A_ruido is None:
            raise ValueError("La SVD con perfil de ruido necesita un tramo de ruido solo.")
        r = elegir_rango(A, cfg, A_ruido)
        L = proyeccion_perfil(A, A_ruido, r)
        Z = sustraer(Y, L, cfg.piso)
    elif metodo == RPCA:
        lam = cfg.lam_factor / np.sqrt(max(A.shape))
        L, S, r = rpca(A, lam=lam)
        Z = sustraer(Y, L, cfg.piso)
        info["lambda"] = lam
    else:
        raise ValueError(f"Método desconocido: {metodo}")

    x = reconstruir(Z, len(y))
    return Resultado(metodo, x, Z, L, r, time.perf_counter() - t0, info)


__all__ = [
    "FS", "Config", "Resultado", "METODOS", "METODOS_BAJO_RANGO", "DESCRIPCION",
    "SUSTRACCION", "MMSE", "SVD", "SVD_BLOQUES", "RPCA", "SVD_PERFIL",
    "METODOS_CON_PERFIL", "proyeccion_perfil",
    "procesar", "sustraccion_espectral", "mmse_stsa", "aproximacion_rango",
    "aproximacion_por_bloques", "rpca", "sustraer", "ruido_minimos",
]
