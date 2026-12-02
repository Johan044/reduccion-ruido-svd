"""Experimento completo de la prueba de concepto. Uso:
python experimento.py <carpeta_poc> <carpeta_datos> <salida.csv>"""
import sys, os, glob, csv, numpy as np, soundfile as sf
from multiprocessing import Pool
sys.path.insert(0, sys.argv[1])
os.environ["OMP_NUM_THREADS"] = "1"
from realce import *
from pesq import pesq
from pystoi import stoi

D = sys.argv[2]
RUIDOS = ["Bus_1", "Metro_1", "Station_1"]
SNRS = [-5, 0, 5, 10]
VOCES = sorted(glob.glob(D + "/clean/*.wav"))[:12]

def sustraer(Y, L, floor=0.1):
    A = np.abs(Y)
    S = np.maximum(A - L, floor * A)
    return S / np.maximum(A, 1e-12) * Y

def tarea(args):
    iv, voz, ruido, snr = args
    v, _ = sf.read(voz)
    r, _ = sf.read(f"{D}/noise/{ruido}.wav")
    rng = np.random.default_rng(1000 * iv + 10 * RUIDOS.index(ruido) + SNRS.index(snr))
    y, c = mezclar(v, r, snr, rng)
    Y = espectrograma(y); n = len(y)
    A = np.abs(Y)
    U, s, Vt = np.linalg.svd(A, full_matrices=False)
    r_gd, _ = rango_gd(A)
    L1 = (U[:, :1] * s[:1]) @ Vt[:1]
    Lgd = (U[:, :r_gd] * s[:r_gd]) @ Vt[:r_gd]
    Lr, Sr, k = rpca(A)
    salidas = {
        "Sin procesar": Y,
        "Sustraccion espectral": sustraccion_espectral(Y),
        "MMSE-STSA": mmse_stsa(Y),
        "SVD truncada r=1": sustraer(Y, L1),
        "SVD truncada r Gavish-Donoho": sustraer(Y, Lgd),
        "RPCA": sustraer(Y, Lr),
    }
    filas = []
    for m, Z in salidas.items():
        x = reconstruir(Z, n)
        filas.append([os.path.basename(voz), ruido, snr, m, pesq(FS, c, x, "wb"),
                      stoi(c, x, FS), si_sdr(c, x), r_gd, k])
    return filas

if __name__ == "__main__":
    tareas = [(i, v, rr, s) for i, v in enumerate(VOCES) for rr in RUIDOS for s in SNRS]
    with Pool(4) as p, open(sys.argv[3], "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["voz", "ruido", "snr_db", "metodo", "pesq_wb", "stoi", "si_sdr_db", "rango_gd", "rango_rpca"])
        for i, filas in enumerate(p.imap_unordered(tarea, tareas)):
            w.writerows(filas); f.flush()
            print(i + 1, "/", len(tareas), flush=True)
