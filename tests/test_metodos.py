import numpy as np
import pytest

from realce_voz import datos, metodos as M
from realce_voz.espectro import FS, espectrograma, reconstruir
from realce_voz.metricas import evaluar, si_sdr
from realce_voz.rango import energia_acumulada, rango_gavish_donoho, rango_por_energia


@pytest.fixture(scope="module")
def mezcla():
    v = datos.cargar_voz("clnsp1")
    r = datos.cargar_ruido("Bus")
    # Semilla 1 = clnsp1, Bus, 0 dB en el experimento de la ponencia
    m = datos.mezclar(v, r, 0, np.random.default_rng(1))
    return m, datos.perfil_ruido(r, len(v), m.inicio)


def test_stft_reconstruye():
    x = np.random.default_rng(0).standard_normal(FS)
    assert np.allclose(reconstruir(espectrograma(x), len(x)), x, atol=1e-8)


def test_mezcla_tiene_la_snr_pedida(mezcla):
    m, _ = mezcla
    snr = 10 * np.log10(np.sum(m.limpia ** 2) / np.sum(m.ruido ** 2))
    assert abs(snr - m.snr_db) < 1e-6
    assert np.allclose(m.limpia + m.ruido, m.ruidosa)


def test_perfil_es_otro_tramo_de_ruido(mezcla):
    m, perfil = mezcla
    assert len(perfil) == len(m.limpia)
    c = np.corrcoef(perfil, m.ruido)[0, 1]
    assert abs(c) < 0.2


def test_reproduce_la_ponencia():
    """clnsp1 + Bus a 10 dB, semilla 3: SI-SDR del CSV de la ponencia."""
    v = datos.cargar_voz("clnsp1")
    m = datos.mezclar(v, datos.cargar_ruido("Bus"), 10, np.random.default_rng(3))
    assert si_sdr(m.limpia, m.ruidosa) == pytest.approx(9.9983, abs=1e-3)
    x = M.procesar(m.ruidosa, M.SVD, M.Config(modo_rango="manual", r_manual=1)).senal
    assert si_sdr(m.limpia, x) == pytest.approx(3.3098, abs=1e-3)


def test_ruido_de_transporte_es_de_bajo_rango(mezcla):
    m, perfil = mezcla
    r_ruido = rango_por_energia(np.abs(espectrograma(perfil)), 0.9)
    r_voz = rango_por_energia(np.abs(espectrograma(m.limpia)), 0.9)
    assert r_ruido <= 3 < r_voz


def test_energia_acumulada_monotona():
    A = np.abs(np.random.default_rng(0).standard_normal((40, 60)))
    e = energia_acumulada(A)
    assert np.all(np.diff(e) >= -1e-12) and e[-1] == pytest.approx(1.0)


def test_gavish_donoho_en_matriz_de_rango_bajo():
    rng = np.random.default_rng(0)
    A = rng.standard_normal((200, 3)) @ rng.standard_normal((3, 300)) * 5 + rng.standard_normal((200, 300))
    assert rango_gavish_donoho(A) == 3


def test_rpca_recupera_bajo_rango_y_ralo():
    rng = np.random.default_rng(1)
    L0 = rng.standard_normal((60, 2)) @ rng.standard_normal((2, 80))
    S0 = np.zeros_like(L0)
    idx = rng.random(L0.shape) < 0.05
    S0[idx] = rng.standard_normal(idx.sum()) * 10
    L, S, k = M.rpca(L0 + S0)
    assert np.linalg.norm(L - L0) / np.linalg.norm(L0) < 1e-3
    assert k == 2


def test_bloques_igual_a_global_si_el_bloque_cubre_todo():
    A = np.abs(np.random.default_rng(2).standard_normal((30, 50)))
    assert np.allclose(M.aproximacion_por_bloques(A, 2, 100), M.aproximacion_rango(A, 2))


@pytest.mark.parametrize("metodo", M.METODOS)
def test_todos_los_metodos_corren(mezcla, metodo):
    m, perfil = mezcla
    res = M.procesar(m.ruidosa, metodo, M.Config(), perfil)
    assert res.senal.shape == m.ruidosa.shape
    assert np.all(np.isfinite(res.senal))
    met = evaluar(m.limpia, res.senal)
    assert np.isfinite(met["si_sdr_db"])


def test_svd_con_perfil_mejora_si_sdr_a_0_db(mezcla):
    m, perfil = mezcla
    x = M.procesar(m.ruidosa, M.SVD_PERFIL, M.Config(), perfil).senal
    assert si_sdr(m.limpia, x) > si_sdr(m.limpia, m.ruidosa) + 3


def test_energia_sin_referencia_da_error(mezcla):
    m, _ = mezcla
    with pytest.raises(ValueError):
        M.procesar(m.ruidosa, M.SVD_PERFIL, M.Config(), None)


def test_cargar_remuestrea_y_mezcla_canales(tmp_path):
    import soundfile as sf
    x = np.random.default_rng(0).standard_normal((44100, 2)) * 0.1
    ruta = tmp_path / "estereo.wav"
    sf.write(ruta, x, 44100)
    y = datos.cargar(ruta)
    assert y.ndim == 1 and abs(len(y) - FS) <= 1
