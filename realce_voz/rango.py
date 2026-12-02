"""Selección del rango r de la componente de ruido.

La idea del proyecto (objetivo 2) es que el ruido de transporte concentra casi
toda su energía en pocos valores singulares del espectrograma de magnitud,
mientras que la voz la reparte en muchos. Por eso r se elige midiendo la
energía de un tramo de ruido solo: r es el número de valores singulares que
acumulan el umbral de energía (90 % por defecto).
"""
import numpy as np


def valores_singulares(A: np.ndarray) -> np.ndarray:
    return np.linalg.svd(A, compute_uv=False)


def energia_acumulada(A: np.ndarray) -> np.ndarray:
    """Fracción de energía acumulada sum(s_1..s_k)^2 / sum(s)^2 para k = 1..n."""
    s = valores_singulares(A)
    e = np.cumsum(s ** 2)
    return e / e[-1]


def rango_para_energia(e: np.ndarray, umbral: float) -> int:
    """Menor k tal que la energía acumulada alcanza el umbral."""
    return int(min(np.searchsorted(e, umbral) + 1, len(e)))


def rango_por_energia(A_ruido: np.ndarray, umbral: float = 0.9,
                      bloque: int | None = None) -> int:
    """Rango del ruido medido sobre su espectrograma de magnitud.

    Si se da `bloque` (en tramas), se mide en cada bloque y se toma la mediana,
    para que coincida con la SVD por bloques.
    """
    if bloque is None or bloque >= A_ruido.shape[1]:
        return rango_para_energia(energia_acumulada(A_ruido), umbral)
    rangos = []
    for ini in range(0, A_ruido.shape[1] - bloque // 2, bloque):
        sub = A_ruido[:, ini:ini + bloque]
        if sub.shape[1] >= 8:
            rangos.append(rango_para_energia(energia_acumulada(sub), umbral))
    return max(1, int(round(np.median(rangos)))) if rangos else 1


def omega_gd(beta: float) -> float:
    """Aproximación de Gavish y Donoho (2014) para sigma desconocida."""
    return 0.56 * beta ** 3 - 0.95 * beta ** 2 + 1.82 * beta + 1.43


def rango_gavish_donoho(A: np.ndarray) -> int:
    """Umbral óptimo de valores singulares (Gavish y Donoho, 2014).

    Se conserva como referencia: en la prueba de concepto dio r alrededor de 90
    porque también retiene la voz, y por eso el proyecto lo reemplazó.
    """
    s = valores_singulares(A)
    m, n = sorted(A.shape)
    tau = omega_gd(m / n) * np.median(s)
    return max(1, int(np.sum(s > tau)))
