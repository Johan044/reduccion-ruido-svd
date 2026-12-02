"""Experimento completo: frases x ruidos x SNR, con PESQ, STOI y SI-SDR.

Uso:
    python -m realce_voz.experimento --salida resultados/resultados_final.csv

Las semillas son las de la prueba de concepto, así que "Sin procesar",
"Sustracción espectral", "MMSE-STSA", "SVD truncada r=1" y "RPCA" dan los mismos
números que la ponencia.
"""
from __future__ import annotations

import os

if __name__ == "__main__":
    # Un hilo de BLAS por proceso: con varios procesos en paralelo es mucho más rápido.
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import time
from multiprocessing import Pool

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

from . import datos
from . import metodos as M
from .metricas import evaluar

SNRS = [-5, 0, 5, 10]
SIN_PROCESAR = "Sin procesar"
SVD_R1 = "SVD truncada r=1"
SVD_ENERGIA = "SVD truncada (r por energía)"

# Etiqueta en el CSV -> (método, configuración)
VARIANTES = {
    "Sustracción espectral": (M.SUSTRACCION, M.Config()),
    "MMSE-STSA": (M.MMSE, M.Config()),
    SVD_R1: (M.SVD, M.Config(modo_rango="manual", r_manual=1)),
    SVD_ENERGIA: (M.SVD, M.Config()),
    "SVD por bloques": (M.SVD_BLOQUES, M.Config()),
    "SVD con perfil de ruido": (M.SVD_PERFIL, M.Config()),
    "RPCA": (M.RPCA, M.Config()),
}
ORDEN = [SIN_PROCESAR] + list(VARIANTES)


def semilla(iv: int, ir: int, isnr: int) -> int:
    return 1000 * iv + 10 * ir + isnr


def _tarea(args):
    iv, voz, ir, ruido, isnr, snr, variantes = args
    v = datos.cargar_voz(voz)
    r = datos.cargar_ruido(ruido)
    m = datos.mezclar(v, r, snr, np.random.default_rng(semilla(iv, ir, isnr)))
    perfil = datos.perfil_ruido(r, len(v), m.inicio)
    filas = [dict(voz=voz, ruido=ruido, snr_db=snr, metodo=SIN_PROCESAR, rango=np.nan,
                  segundos=0.0, **evaluar(m.limpia, m.ruidosa))]
    for etiqueta in variantes:
        metodo, cfg = VARIANTES[etiqueta]
        res = M.procesar(m.ruidosa, metodo, cfg, perfil)
        filas.append(dict(voz=voz, ruido=ruido, snr_db=snr, metodo=etiqueta,
                          rango=res.rango if res.rango is not None else np.nan,
                          segundos=res.segundos, **evaluar(m.limpia, res.senal)))
    return filas


def tareas(n_voces: int = 12, ruidos=None, snrs=None, variantes=None):
    ruidos = ruidos or datos.RUIDOS_EXPERIMENTO
    snrs = snrs or SNRS
    variantes = variantes or list(VARIANTES)
    voces = datos.voces_disponibles()[:n_voces]
    return [(iv, v, datos.RUIDOS_EXPERIMENTO.index(rn), rn, SNRS.index(s), s, variantes)
            for iv, v in enumerate(voces) for rn in ruidos for s in snrs]


def correr(lista, procesos: int = 1, progreso=None) -> pd.DataFrame:
    """Ejecuta las tareas; `progreso(i, n)` se llama al terminar cada una."""
    filas = []
    if procesos > 1:
        with Pool(procesos) as p:
            for i, f in enumerate(p.imap_unordered(_tarea, lista)):
                filas += f
                if progreso:
                    progreso(i + 1, len(lista))
    else:
        for i, t in enumerate(lista):
            filas += _tarea(t)
            if progreso:
                progreso(i + 1, len(lista))
    return pd.DataFrame(filas)


def resumen(df: pd.DataFrame) -> pd.DataFrame:
    """Media y desviación estándar por método y SNR."""
    t = df.groupby(["metodo", "snr_db"])[["pesq_wb", "stoi", "si_sdr_db"]].agg(["mean", "std"])
    orden = [m for m in ORDEN if m in t.index.get_level_values(0)]
    otros = [m for m in t.index.get_level_values(0).unique() if m not in orden]
    return t.reindex(orden + otros, level=0)


def comparar(df: pd.DataFrame, a: str, b: str, metrica: str, snr: float) -> dict:
    """Prueba de rangos con signo de Wilcoxon pareada (misma mezcla) entre a y b."""
    sel = df[df.snr_db == snr].pivot_table(index=["voz", "ruido"], columns="metodo", values=metrica)
    sel = sel[[a, b]].dropna()
    dif = sel[a] - sel[b]
    if len(dif) < 6 or np.allclose(dif, 0):
        return dict(n=len(dif), mediana_dif=float(np.median(dif)) if len(dif) else np.nan,
                    gana_a=int((dif > 0).sum()), p=np.nan)
    p = wilcoxon(sel[a], sel[b]).pvalue
    return dict(n=len(dif), mediana_dif=float(np.median(dif)), gana_a=int((dif > 0).sum()), p=float(p))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--salida", default="resultados/resultados_final.csv")
    ap.add_argument("--voces", type=int, default=12)
    ap.add_argument("--procesos", type=int, default=os.cpu_count() or 1)
    a = ap.parse_args()
    lista = tareas(a.voces)
    t0 = time.time()
    df = correr(lista, a.procesos, lambda i, n: print(f"{i}/{n}", flush=True))
    df["metodo"] = pd.Categorical(df.metodo, ORDEN, ordered=True)
    df = df.sort_values(["voz", "ruido", "snr_db", "metodo"])
    os.makedirs(os.path.dirname(a.salida) or ".", exist_ok=True)
    df.to_csv(a.salida, index=False)
    print(f"Listo en {time.time() - t0:.0f} s -> {a.salida}")
    print(resumen(df).round(2).to_string())


if __name__ == "__main__":
    main()
