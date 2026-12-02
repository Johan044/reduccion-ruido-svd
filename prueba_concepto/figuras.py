import sys, glob, numpy as np, soundfile as sf, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
sys.path.insert(0, sys.argv[1]); from realce import *
from pystoi import stoi
D, OUT, CSV = sys.argv[2], sys.argv[3], sys.argv[4]
plt.rcParams.update({"font.size": 15, "axes.titlesize": 16, "axes.labelsize": 15, "legend.fontsize": 12,
                     "font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False})
NOMBRES = {"Bus_1": "Bus", "Metro_1": "Metro", "Station_1": "Estación", "Traffic_1": "Tráfico"}
# ---- 1. estructura de rango: ruido solo vs voz limpia
res = []
plt.figure(figsize=(8, 5.2))
for k, nz in enumerate(["Bus_1", "Metro_1", "Station_1", "Traffic_1"]):
    r, _ = sf.read(f"{D}/noise/{nz}.wav")
    cur = []; r90 = []
    for i in range(10):  # 10 segmentos de 10 s
        seg = r[i * 160000:(i + 1) * 160000]
        s = np.linalg.svd(np.abs(espectrograma(seg)), compute_uv=False)
        e = np.cumsum(s ** 2) / np.sum(s ** 2); cur.append(e[:60])
        r90.append(int(np.searchsorted(e, 0.9) + 1))
    res.append((NOMBRES[nz], np.mean(r90), np.std(r90), np.mean([c[0] for c in cur])))
    plt.plot(np.arange(1, 61), np.mean(cur, 0), lw=2.5, label=NOMBRES[nz])
cur = []; r90 = []
for f in sorted(glob.glob(D + "/clean/*.wav"))[:12]:
    v, _ = sf.read(f); s = np.linalg.svd(np.abs(espectrograma(v)), compute_uv=False)
    e = np.cumsum(s ** 2) / np.sum(s ** 2); cur.append(e[:60]); r90.append(int(np.searchsorted(e, 0.9) + 1))
res.append(("Voz limpia", np.mean(r90), np.std(r90), np.mean([c[0] for c in cur])))
plt.plot(np.arange(1, 61), np.mean(cur, 0), "k--", lw=2.5, label="Voz limpia")
plt.axhline(0.9, color="gray", lw=1); plt.text(42, 0.915, "90 % de energía", color="gray", fontsize=12)
plt.xlabel("Número de valores singulares r"); plt.ylabel("Energía acumulada (fracción)")
plt.title("Energía capturada por los r primeros valores singulares"); plt.ylim(0.5, 1.0); plt.legend(loc="lower right")
plt.tight_layout(); plt.savefig(f"{OUT}/energia_rango.png", dpi=200); plt.close()
pd.DataFrame(res, columns=["senal", "r90_media", "r90_std", "energia_r1"]).round(3).to_csv(f"{OUT}/rango_90.csv", index=False)
print(pd.DataFrame(res))
# ---- 2. metricas vs SNR
d = pd.read_csv(CSV)
orden = ["Sin procesar", "Sustraccion espectral", "MMSE-STSA", "SVD truncada r=1", "RPCA", "SVD truncada r Gavish-Donoho"]
etq = {"Sin procesar": "Sin procesar", "Sustraccion espectral": "Sustracción espectral", "MMSE-STSA": "MMSE-STSA",
       "SVD truncada r=1": "SVD truncada (r = 1)", "RPCA": "RPCA", "SVD truncada r Gavish-Donoho": "SVD (r de Gavish-Donoho)"}
est = {"Sin procesar": ("k", "o", "-"), "Sustraccion espectral": ("#7f7f7f", "s", "-"), "MMSE-STSA": ("#4d4d4d", "^", "-"),
       "SVD truncada r=1": ("#c0392b", "D", "-"), "RPCA": ("#1f6fb2", "v", "-"), "SVD truncada r Gavish-Donoho": ("#e69f00", "x", "--")}
fig, ax = plt.subplots(1, 3, figsize=(17, 5.3))
for a, (m, lab) in zip(ax, [("pesq_wb", "PESQ (banda ancha)"), ("stoi", "STOI"), ("si_sdr_db", "SI-SDR (dB)")]):
    for met in orden:
        g = d[d.metodo == met].groupby("snr_db")[m]; mu = g.mean(); sd = g.std()
        c, mk, ls = est[met]
        a.errorbar(mu.index + (orden.index(met) - 2.5) * 0.18, mu.values, yerr=sd.values, color=c, marker=mk, ls=ls, lw=2, ms=7, capsize=3, label=etq[met])
    a.set_xlabel("SNR de entrada (dB)"); a.set_title(lab); a.set_xticks([-5, 0, 5, 10])
ax[0].set_ylabel("Media ± desv. estándar")
h, l = ax[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=6, frameon=False, fontsize=13)
plt.tight_layout(rect=(0, 0.08, 1, 1)); plt.savefig(f"{OUT}/metricas_snr.png", dpi=200); plt.close()
# tabla de mejora frente a sin procesar
base = d[d.metodo == "Sin procesar"].set_index(["voz", "ruido", "snr_db"])
filas = []
for met in orden[1:]:
    x = d[d.metodo == met].set_index(["voz", "ruido", "snr_db"])[["pesq_wb", "stoi", "si_sdr_db"]]
    for snr in [-5, 0, 5, 10]:
        dd = (x - base[x.columns]).xs(snr, level="snr_db")
        filas.append([etq[met], snr, dd.pesq_wb.mean(), (dd.pesq_wb > 0).mean() * 100, dd.stoi.mean(), dd.si_sdr_db.mean()])
t = pd.DataFrame(filas, columns=["metodo", "snr", "dPESQ", "pct_mejora_pesq", "dSTOI", "dSISDR"]).round(3)
t.to_csv(f"{OUT}/mejoras.csv", index=False); print(t.to_string())
print(d.groupby(["ruido", "metodo"])[["pesq_wb", "stoi", "si_sdr_db"]].mean().round(2).to_string())
# ---- 3. espectrogramas ejemplo
v, _ = sf.read(f"{D}/clean/clnsp1.wav"); r, _ = sf.read(f"{D}/noise/Bus_1.wav")
y, c = mezclar(v, r, 0, np.random.default_rng(7)); Y = espectrograma(y); A = np.abs(Y)
U, s, Vt = np.linalg.svd(A, full_matrices=False); L1 = (U[:, :1] * s[:1]) @ Vt[:1]
Lr, Sr, k = rpca(A)
Zs = np.maximum(A - L1, 0.1 * A); C = np.abs(espectrograma(c))
paneles = [(C, "Voz limpia"), (A, "Mezcla con ruido de bus (0 dB)"), (L1, "Componente de rango 1 (ruido estimado)"), (Zs, "Voz estimada con SVD truncada (r = 1)"), (np.maximum(Lr, 1e-6), f"RPCA: componente de bajo rango (rango {k})"), (np.abs(Sr) + 1e-6, "RPCA: componente rala")]
fig, ax = plt.subplots(3, 2, figsize=(15, 10.5), sharex=True, sharey=True)
ref = 20 * np.log10(C.max())
for a, (M, tt) in zip(ax.flat, paneles):
    im = a.imshow(20 * np.log10(M + 1e-8) - ref, origin="lower", aspect="auto", cmap="magma", vmin=-80, vmax=0,
                  extent=[0, A.shape[1] * HOP / FS, 0, FS / 2000])
    a.set_title(tt)
for a in ax[:, 0]: a.set_ylabel("Frecuencia (kHz)")
for a in ax[-1]: a.set_xlabel("Tiempo (s)")
fig.colorbar(im, ax=ax, shrink=0.6, label="Magnitud (dB rel. al máximo)")
plt.savefig(f"{OUT}/espectrogramas.png", dpi=170, bbox_inches="tight"); plt.close()
# ---- 4. sensibilidad al rango
filas = []
for f in sorted(glob.glob(D + "/clean/*.wav"))[:6]:
    v, _ = sf.read(f)
    for nz in ["Bus_1", "Station_1"]:
        r, _ = sf.read(f"{D}/noise/{nz}.wav")
        y, c = mezclar(v, r, 0, np.random.default_rng(3)); Y = espectrograma(y); A = np.abs(Y)
        U, s, Vt = np.linalg.svd(A, full_matrices=False)
        for rr in [1, 2, 3, 5, 10, 20, 40]:
            L = (U[:, :rr] * s[:rr]) @ Vt[:rr]
            x = reconstruir(np.maximum(A - L, 0.1 * A) / np.maximum(A, 1e-12) * Y, len(y))
            filas.append([rr, stoi(c, x, FS), si_sdr(c, x)])
s = pd.DataFrame(filas, columns=["r", "stoi", "sisdr"]).groupby("r").agg(["mean", "std"])
print(s.round(3)); s.to_csv(f"{OUT}/sensibilidad_rango.csv")
fig, a1 = plt.subplots(figsize=(8, 5.2)); a2 = a1.twinx(); a2.spines.right.set_visible(True)
a1.errorbar(s.index, s[("sisdr", "mean")], s[("sisdr", "std")], color="#c0392b", marker="D", lw=2.5, capsize=3, label="SI-SDR")
a2.errorbar(s.index, s[("stoi", "mean")], s[("stoi", "std")], color="#1f6fb2", marker="o", lw=2.5, capsize=3, label="STOI")
a1.axhline(0, color="#c0392b", ls=":", lw=1.5); a1.text(1.05, 0.3, "SI-SDR sin procesar (0 dB)", color="#c0392b", fontsize=12)
a1.set_xscale("log"); a1.set_xticks([1, 2, 3, 5, 10, 20, 40]); a1.set_xticklabels([1, 2, 3, 5, 10, 20, 40])
a1.set_xlabel("Rango de truncamiento r"); a1.set_ylabel("SI-SDR (dB)", color="#c0392b"); a2.set_ylabel("STOI", color="#1f6fb2")
a1.set_title("Sensibilidad de la SVD truncada al rango (0 dB, n = 12)")
plt.tight_layout(); plt.savefig(f"{OUT}/sensibilidad_rango.png", dpi=200); plt.close()
