"""Prueba de concepto: realce de voz con SVD truncada y RPCA frente a
sustraccion espectral y MMSE-STSA. Todo opera sobre la magnitud del
espectrograma; la fase es la de la senal ruidosa."""
import numpy as np
from scipy.signal import stft, istft
from scipy.special import i0e, i1e

FS = 16000
NFFT = 512      # 32 ms
HOP = 128       # 8 ms


def espectrograma(x):
    _, _, Z = stft(x, fs=FS, nperseg=NFFT, noverlap=NFFT - HOP, window="hann")
    return Z


def reconstruir(Z, n):
    _, x = istft(Z, fs=FS, nperseg=NFFT, noverlap=NFFT - HOP, window="hann")
    x = x[:n]
    if len(x) < n:
        x = np.pad(x, (0, n - len(x)))
    return x


def mezclar(voz, ruido, snr_db, rng):
    ini = rng.integers(0, len(ruido) - len(voz))
    r = ruido[ini:ini + len(voz)].copy()
    pv = np.mean(voz ** 2)
    pr = np.mean(r ** 2)
    r *= np.sqrt(pv / (pr * 10 ** (snr_db / 10)))
    y = voz + r
    esc = 0.9 / max(1.0, np.max(np.abs(y)) / 0.9) if np.max(np.abs(y)) > 0.99 else 1.0
    return y * esc, voz * esc


# ---------------- estimacion de ruido (minimos, linea base) -------------
def ruido_minimos(P, ventana=150, alfa=0.85, sesgo=1.5):
    """Estimacion sencilla de la PSD del ruido por seguimiento de minimos
    del periodograma suavizado (idea de Martin, 2001, simplificada)."""
    S = np.empty_like(P)
    S[:, 0] = P[:, 0]
    for t in range(1, P.shape[1]):
        S[:, t] = alfa * S[:, t - 1] + (1 - alfa) * P[:, t]
    N = np.empty_like(P)
    for t in range(P.shape[1]):
        a = max(0, t - ventana + 1)
        N[:, t] = S[:, a:t + 1].min(axis=1)
    return sesgo * N


# ---------------- lineas base -------------------------------------------
def sustraccion_espectral(Y, alfa=2.0, piso=0.02):
    """Boll (1979) con sobresustraccion y piso espectral (Berouti et al., 1979)."""
    P = np.abs(Y) ** 2
    N = ruido_minimos(P)
    S = np.maximum(P - alfa * N, piso * P)
    return np.sqrt(S / np.maximum(P, 1e-12)) * Y


def mmse_stsa(Y, a_dd=0.98):
    """Ephraim y Malah (1984), SNR a priori por decision dirigida."""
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


# ---------------- metodos de bajo rango ---------------------------------
def omega_gd(beta):
    """Aproximacion de Gavish y Donoho (2014) para sigma desconocida."""
    return 0.56 * beta ** 3 - 0.95 * beta ** 2 + 1.82 * beta + 1.43


def rango_gd(M):
    s = np.linalg.svd(M, compute_uv=False)
    m, n = sorted(M.shape)
    tau = omega_gd(m / n) * np.median(s)
    return max(1, int(np.sum(s > tau))), s


def mascara(Yabs, L, S, Y):
    """Mascara tipo Wiener a partir de la parte rala (voz) y la de bajo rango (ruido)."""
    S = np.maximum(S, 0)
    L = np.maximum(L, 0)
    M = S ** 2 / (S ** 2 + L ** 2 + 1e-12)
    return M * Y


def svd_truncada(Y, r=None):
    A = np.abs(Y)
    U, s, Vt = np.linalg.svd(A, full_matrices=False)
    if r is None:
        r, _ = rango_gd(A)
    L = (U[:, :r] * s[:r]) @ Vt[:r]
    S = A - L
    return mascara(A, L, S, Y), r


def rpca(M, lam=None, tol=1e-6, max_iter=200):
    """RPCA por ALM inexacto (Lin, Chen y Ma, 2010). lam = 1/sqrt(max(m,n)) (Candes et al., 2011)."""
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


def rpca_realce(Y, lam_factor=1.0):
    A = np.abs(Y)
    m, n = A.shape
    L, S, k = rpca(A, lam=lam_factor / np.sqrt(max(m, n)))
    return mascara(A, L, S, Y), k


def si_sdr(ref, est):
    ref = ref - ref.mean()
    est = est - est.mean()
    a = np.dot(est, ref) / np.dot(ref, ref)
    e = a * ref
    return 10 * np.log10(np.sum(e ** 2) / np.sum((est - e) ** 2))
