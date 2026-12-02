"""Aplicación de demostración: realce de voz con métodos de bajo rango.

Ejecutar con:  streamlit run app.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from realce_voz import datos, graficas
from realce_voz import interfaz as I
from realce_voz import metodos as M
from realce_voz.espectro import FS, espectrograma
from realce_voz.experimento import ORDEN, comparar, correr, resumen, tareas
from realce_voz.metricas import NOMBRES, evaluar
from realce_voz.rango import energia_acumulada, rango_por_energia

RAIZ = Path(__file__).resolve().parent
RESULTADOS = {
    "Experimento final (8 condiciones)": RAIZ / "resultados" / "resultados_final.csv",
    "Prueba de concepto de la ponencia": RAIZ / "resultados" / "resultados_ponencia.csv",
}

st.set_page_config(page_title="Realce de voz por bajo rango", page_icon="🎙️", layout="wide")
st.markdown(I.CSS, unsafe_allow_html=True)


def grafica(fig):
    st.plotly_chart(fig, theme=None, config={"displayModeBar": False})


def nombre_con_color(nombre: str) -> str:
    return f"<span class='chip-color' style='background:{graficas.color(nombre)}'></span>{nombre}"


def html(texto: str):
    st.markdown(texto, unsafe_allow_html=True)


# ---------------------------------------------------------------- cálculo
@st.cache_data(show_spinner=False, max_entries=64)
def procesar_cache(y: np.ndarray, metodo: str, cfg: dict, ruido_ref: np.ndarray | None):
    return M.procesar(y, metodo, M.Config(**cfg), ruido_ref)


@st.cache_data(show_spinner=False)
def leer_audio(contenido: bytes) -> np.ndarray:
    return datos.cargar(contenido)


@st.cache_data(show_spinner=False)
def mezcla_controlada(voz: str, ruido: str, snr: int, semilla: int):
    v = datos.cargar_voz(voz)
    r = datos.cargar_ruido(ruido)
    m = datos.mezclar(v, r, snr, np.random.default_rng(semilla))
    return m, datos.perfil_ruido(r, len(v), m.inicio)


@st.cache_data(show_spinner=False)
def leer_resultados(ruta: str) -> pd.DataFrame:
    df = pd.read_csv(ruta)
    df["metodo"] = df.metodo.replace({"Sustraccion espectral": "Sustracción espectral"})
    return df


@st.cache_data(show_spinner=False, max_entries=64)
def evaluar_cache(ref: np.ndarray, est: np.ndarray) -> dict:
    return evaluar(ref, est)


# ---------------------------------------------------------------- barra lateral
with st.sidebar:
    html(I.lateral_marca())
    html(I.seccion_lateral("Señal de entrada"))
    fuente = st.radio("Fuente", ["Mezcla controlada", "Subir un audio", "Grabar con el micrófono"],
                      label_visibility="collapsed")

    limpia = None
    y = None
    ruido_ref = None
    snr_entrada = None
    descripcion = ""

    if fuente == "Mezcla controlada":
        voces = datos.voces_disponibles()
        voz = st.selectbox("Frase (voz limpia de MS-SNSD)", voces, index=0)
        ruido = st.selectbox("Ruido", list(datos.RUIDOS), index=0)
        snr_entrada = st.slider("SNR de entrada (dB)", -10, 20, 0, 1)
        semilla = st.number_input("Semilla", 0, 10_000, 0, 1,
                                  help="Cambia el tramo de ruido que se suma a la voz.")
        mezcla, ruido_ref = mezcla_controlada(voz, ruido, snr_entrada, int(semilla))
        y, limpia = mezcla.ruidosa, mezcla.limpia
        descripcion = f"{voz} + {ruido.lower()} a {snr_entrada} dB"
    else:
        if fuente == "Subir un audio":
            archivo = st.file_uploader("Audio con ruido (WAV, FLAC, OGG o MP3)",
                                       type=["wav", "flac", "ogg", "mp3"])
        else:
            archivo = st.audio_input("Graba unos segundos", sample_rate=FS)
        if archivo is not None:
            try:
                y = leer_audio(archivo.getvalue())
                descripcion = getattr(archivo, "name", "grabación")
            except Exception as ex:  # formato no soportado
                st.error(f"No se pudo leer el audio: {ex}")
        html(I.seccion_lateral("Ruido de referencia"))
        ref_modo = st.radio("Ruido de referencia", ["Tramo inicial sin voz", "Otro archivo con ruido solo"],
                            label_visibility="collapsed",
                            help="Los métodos de bajo rango eligen r con la energía de un tramo de ruido "
                                 "sin voz, por ejemplo el ruido del bus antes de hablar.")
        if ref_modo == "Tramo inicial sin voz":
            seg_ref = st.slider("Duración del tramo (s)", 0.3, 3.0, 1.0, 0.1)
            if y is not None:
                n0 = int(seg_ref * FS)
                if len(y) <= n0 + FS // 2:
                    st.warning("El audio es muy corto para separar el tramo inicial.")
                else:
                    ruido_ref = y[:n0]
        else:
            arch_ref = st.file_uploader("Ruido solo", type=["wav", "flac", "ogg", "mp3"], key="ref")
            if arch_ref is not None:
                ruido_ref = leer_audio(arch_ref.getvalue())

    html(I.seccion_lateral("Ajustes"))
    with st.expander("Parámetros de los métodos"):
        modos = {"Energía del ruido": "energia", "Manual": "manual", "Gavish-Donoho": "gavish-donoho"}
        modo = st.radio("Rango r", list(modos), help="Objetivo 2: r es el número de valores singulares "
                        "que concentran el umbral de energía del ruido solo.")
        umbral = st.slider("Umbral de energía", 0.50, 0.99, 0.90, 0.01, disabled=modo != "Energía del ruido")
        r_manual = st.slider("r manual", 1, 30, 1, disabled=modo != "Manual")
        bloque = st.slider("Bloque de la SVD por bloques (s)", 0.5, 3.0, 1.5, 0.1)
        piso = st.slider("Piso espectral", 0.0, 0.5, 0.1, 0.01,
                         help="Fracción de la magnitud original que nunca se elimina.")
        lam = st.slider("Factor de λ del RPCA", 0.25, 4.0, 1.0, 0.25,
                        help="λ = factor / √máx(F, T). Con 1 es el valor de Candès et al. (2011).")
    cfg = dict(modo_rango=modos[modo], r_manual=r_manual, umbral_energia=umbral,
               bloque_s=bloque, piso=piso, lam_factor=lam)
    st.caption("Universidad Distrital Francisco José de Caldas · Metodología de la investigación, 2026-3")


# ---------------------------------------------------------------- encabezado y métodos
encabezado = st.empty()

html(I.seccion("Métodos", "toca para activar o quitar"))
elegidos = st.pills("Métodos", M.METODOS, selection_mode="multi", default=[M.SVD_PERFIL, M.SVD, M.MMSE],
                    format_func=lambda m: f":material/{I.ICONOS.get(m, 'graphic_eq')}: {m}",
                    label_visibility="collapsed") or []

# ---------------------------------------------------------------- procesamiento
resultados: dict[str, M.Resultado] = {}
errores: dict[str, str] = {}
if y is not None and elegidos:
    with st.spinner("Procesando…"):
        for metodo in elegidos:
            necesita_ref = metodo in M.METODOS_CON_PERFIL or (
                metodo in {M.SVD, M.SVD_BLOQUES} and cfg["modo_rango"] == "energia")
            if necesita_ref and ruido_ref is None:
                errores[metodo] = "necesita un tramo de ruido solo para elegir r"
                continue
            try:
                resultados[metodo] = procesar_cache(y, metodo, cfg, ruido_ref)
            except Exception as ex:
                errores[metodo] = str(ex)

r_ruido = rango_por_energia(np.abs(espectrograma(ruido_ref)), umbral) if ruido_ref is not None else None

tabla = mejora = None
mejor = next(iter(resultados), None)
if limpia is not None and resultados:
    filas = {"Sin procesar": evaluar_cache(limpia, y)}
    for m_, r_ in resultados.items():
        filas[m_] = evaluar_cache(limpia, r_.senal)
    tabla = pd.DataFrame(filas).T.rename(columns=NOMBRES)
    mejora = tabla.loc[list(resultados)] - tabla.loc["Sin procesar"]
    mejor = mejora["SI-SDR (dB)"].idxmax()


def energia_retirada(x: np.ndarray) -> float:
    return float(10 * np.log10(np.sum(y ** 2) / max(np.sum(x ** 2), 1e-12)))


if y is None:
    stats = [("señal", "—"), ("duración", "—"), ("métodos activos", str(len(elegidos))), ("r del ruido", "—")]
    acento = None
elif tabla is not None:
    stats = [("SNR de entrada", f"{snr_entrada} dB"),
             ("SI-SDR de entrada", f"{round(tabla.loc['Sin procesar', 'SI-SDR (dB)'], 1) + 0:.1f} dB"),
             ("mayor mejora de SI-SDR", f"{mejora.loc[mejor, 'SI-SDR (dB)']:+.1f} dB"),
             ("valores singulares del ruido (r)", str(r_ruido) if r_ruido else "—")]
    acento = 2
else:
    stats = [("duración", f"{len(y) / FS:.1f} s"),
             ("ruido de referencia", f"{len(ruido_ref) / FS:.1f} s" if ruido_ref is not None else "sin referencia"),
             ("métodos activos", str(len(resultados))),
             ("valores singulares del ruido (r)", str(r_ruido) if r_ruido else "—")]
    acento = None
encabezado.markdown(I.hero(stats, acento), unsafe_allow_html=True)

tab_res, tab_rango, tab_desc, tab_exp, tab_info = st.tabs(
    ["Resultado", "Estructura de rango", "Descomposición", "Experimento", "Acerca del proyecto"])

# ---------------------------------------------------------------- pestaña Resultado
with tab_res:
    if y is None:
        st.info("Sube o graba un audio en la barra lateral, o usa una mezcla controlada.")
    elif not elegidos:
        st.info("Activa al menos un método.")
    else:
        for m_, err in errores.items():
            st.warning(f"{m_}: {err}.")

        izq, der = st.columns([1, 2], gap="medium")
        with izq:
            with st.container(key="tarjeta_dial"):
                if resultados:
                    foco = st.selectbox("Método del dial", list(resultados),
                                        index=list(resultados).index(mejor), label_visibility="collapsed")
                    r_f = resultados[foco]
                    if tabla is not None:
                        d_si = mejora.loc[foco, "SI-SDR (dB)"]
                        html(I.dial(d_si, -5, 15, f"{d_si:+.1f} dB", "mejora de SI-SDR"))
                        pesq_v = tabla.loc[foco, "PESQ"]
                        html(I.pares([
                            ("PESQ", "n/d" if np.isnan(pesq_v) else f"{pesq_v:.2f}",
                             None if np.isnan(pesq_v) else mejora.loc[foco, "PESQ"], "+.2f"),
                            ("STOI", f"{tabla.loc[foco, 'STOI']:.3f}", mejora.loc[foco, "STOI"], "+.3f"),
                        ]))
                    else:
                        er = energia_retirada(r_f.senal)
                        html(I.dial(er, 0, 20, f"{er:.1f} dB", "energía retirada"))
                        html(I.pares([("r usado", str(r_f.rango) if r_f.rango is not None else "—", None, ""),
                                      ("tiempo", f"{r_f.segundos:.2f} s", None, "")]))
                    html(f"<p class='nota' style='text-align:center;margin-top:.7rem'>"
                         f"{'Comparado con la señal con ruido.' if tabla is not None else 'Sin voz limpia de referencia no hay PESQ, STOI ni SI-SDR.'}</p>")
                else:
                    st.info("Ningún método pudo correr con esta señal.")

        with der:
            pistas = []
            if limpia is not None:
                pistas.append(("Voz limpia (referencia)", limpia, ["referencia"], None))
            pistas.append(("Señal con ruido", y, [descripcion or "entrada"], None))
            for m_, r_ in resultados.items():
                chips = ([f"r = {r_.rango}"] if r_.rango is not None else []) + [f"{r_.segundos:.2f} s"]
                pistas.append((m_, r_.senal, chips, graficas.color(m_)))
            cols = st.columns(2, gap="small")
            for i, (nombre, x, chips, col) in enumerate(pistas):
                with cols[i % 2]:
                    with st.container(key=f"tarjeta_audio_{i}"):
                        html(I.cabeza_tarjeta(nombre, chips, col, destacado=nombre in resultados))
                        wav = datos.a_wav(x)
                        st.audio(wav, format="audio/wav")
                        st.download_button("Descargar WAV", wav, file_name=f"{nombre}.wav".replace(" ", "_"),
                                           mime="audio/wav", key=f"dl_{nombre}", icon=":material/download:")

        if tabla is not None:
            html(I.seccion("Métricas", "más alto es mejor en las tres"))
            with st.container(key="tarjeta_metricas"):
                st.caption("PESQ (1 a 4,6) y STOI (0 a 1) miden calidad e inteligibilidad; SI-SDR mide "
                           "cuánto se parece la salida a la voz limpia.")
                c1, c2 = st.columns([1.1, 1], gap="medium")
                with c1:
                    vista = tabla.copy()
                    vista.insert(0, "r", ["–"] + ["–" if resultados[m_].rango is None else str(resultados[m_].rango)
                                                  for m_ in resultados])
                    st.dataframe(vista.style.format({"PESQ": "{:.2f}", "STOI": "{:.3f}", "SI-SDR (dB)": "{:.2f}"})
                                 .highlight_max(subset=["PESQ", "STOI", "SI-SDR (dB)"], color="#ece6ff"),
                                 width="stretch")
                with c2:
                    metrica = st.segmented_control("Mejora frente a la señal con ruido",
                                                   ["SI-SDR (dB)", "STOI", "PESQ"],
                                                   default="SI-SDR (dB)", key="m_barras") or "SI-SDR (dB)"
                    grafica(graficas.barras_mejora(mejora, metrica, f"Δ {metrica}"))

        html(I.seccion("Espectrogramas", "misma escala, dB respecto al máximo de la señal con ruido"))
        paneles = []
        if limpia is not None:
            paneles.append(("Voz limpia", espectrograma(limpia)))
        paneles.append(("Señal con ruido", espectrograma(y)))
        paneles += [(m_, r_.Z) for m_, r_ in resultados.items()]
        ref_db = float(np.abs(espectrograma(y)).max())
        cols = st.columns(2, gap="medium")
        for i, (nombre, Z) in enumerate(paneles):
            with cols[i % 2]:
                with st.container(key=f"tarjeta_espec_{i}"):
                    grafica(graficas.espectrograma(np.abs(Z), nombre, ref=ref_db))

# ---------------------------------------------------------------- pestaña Estructura de rango
with tab_rango:
    st.markdown("El supuesto del proyecto es que el ruido de transporte concentra casi toda su energía en "
                "pocos valores singulares de su espectrograma y la voz no. El rango **r** que usan la SVD "
                "truncada y la SVD con perfil es el número de valores singulares del **ruido solo** que "
                "alcanzan el umbral de energía (objetivo específico 2).")
    if y is None:
        st.info("Primero elige una señal.")
    else:
        curvas = {}
        r_ruido = None
        if ruido_ref is not None:
            A_ref = np.abs(espectrograma(ruido_ref))
            curvas["Ruido solo"] = energia_acumulada(A_ref)
            r_ruido = rango_por_energia(A_ref, umbral)
        if limpia is not None:
            curvas["Voz limpia"] = energia_acumulada(np.abs(espectrograma(limpia)))
        curvas["Mezcla"] = energia_acumulada(np.abs(espectrograma(y)))
        izq, der = st.columns([2, 1])
        with izq:
            with st.container(key="tarjeta_energia"):
                grafica(graficas.curvas_energia(curvas, umbral, r_ruido))
        with der:
            for nombre, e in curvas.items():
                k = int(np.searchsorted(e, umbral) + 1)
                st.metric(f"{nombre}: valores singulares para el {umbral:.0%}", k)
            if r_ruido is None:
                st.caption("Sin ruido de referencia no se puede medir el rango del ruido.")

# ---------------------------------------------------------------- pestaña Descomposición
with tab_desc:
    st.markdown("Los métodos de bajo rango parten la magnitud del espectrograma en una parte de bajo rango "
                "**L** (el ruido estimado) y lo que queda (la voz). La salida resta L con un piso espectral "
                "y usa la fase de la señal con ruido.")
    con_L = [m for m, r in resultados.items() if r.L is not None]
    if not con_L:
        st.info("Elige al menos un método de bajo rango (SVD o RPCA).")
    else:
        m = st.segmented_control("Método", con_L, default=con_L[0], key="m_desc") or con_L[0]
        r = resultados[m]
        A = np.abs(espectrograma(y))
        c = st.columns(3)
        with c[0]:
            grafica(graficas.espectrograma(A, "|Y|: señal con ruido", alto=280, ref=A.max()))
        with c[1]:
            grafica(graficas.espectrograma(r.L, f"L: ruido estimado (r = {r.rango})", alto=280, ref=A.max()))
        with c[2]:
            grafica(graficas.espectrograma(np.abs(r.Z), "Voz realzada", alto=280, ref=A.max()))
        st.caption(M.DESCRIPCION[m])

# ---------------------------------------------------------------- pestaña Experimento
with tab_exp:
    disponibles = {k: v for k, v in RESULTADOS.items() if v.exists()}
    if not disponibles:
        st.warning("No hay archivos de resultados en la carpeta resultados/.")
    else:
        c = st.columns([1.3, 1, 1])
        fuente_res = c[0].selectbox("Resultados", list(disponibles))
        df = leer_resultados(str(disponibles[fuente_res]))
        ruidos = sorted(df.ruido.unique())
        filtro = c[1].multiselect("Ruidos", ruidos, default=ruidos)
        metrica_e = c[2].selectbox("Métrica", list(NOMBRES), format_func=NOMBRES.get, index=2)
        d = df[df.ruido.isin(filtro)]
        metodos_df = [m for m in ORDEN + sorted(df.metodo.unique()) if m in set(df.metodo)]
        metodos_df = list(dict.fromkeys(metodos_df))
        principales = ["Sin procesar", "Sustracción espectral", "MMSE-STSA", "SVD truncada r=1",
                       "SVD con perfil de ruido", "RPCA"]
        ver = st.multiselect("Métodos", metodos_df, default=[m for m in metodos_df if m in principales] or metodos_df)
        n_mezclas = d.groupby(["voz", "ruido", "snr_db"]).ngroups
        st.caption(f"{d.voz.nunique()} frases × {len(filtro)} ruidos × {d.snr_db.nunique()} SNR = "
                   f"{n_mezclas} mezclas. Media ± 1 error estándar.")
        with st.container(key="tarjeta_experimento"):
            grafica(graficas.metricas_por_snr(d, metrica_e, NOMBRES[metrica_e], ver))

        with st.expander("Tabla de medias y desviaciones"):
            t = resumen(d[d.metodo.isin(ver)])
            t.columns = [f"{NOMBRES[a]} {'media' if b == 'mean' else 'desv.'}" for a, b in t.columns]
            st.dataframe(t.round(3), width="stretch")

        html(I.seccion("Prueba de Wilcoxon pareada", "mismas mezclas, dos métodos"))
        st.caption("Compara dos métodos sobre las mismas mezclas. p < 0,05 indica que la diferencia no se "
                   "explica por azar.")
        c = st.columns(4)
        a_def = next((metodos_df.index(m) for m in ["SVD con perfil de ruido", "SVD truncada r=1", "RPCA"]
                      if m in metodos_df), 0)
        a = c[0].selectbox("Método A", metodos_df, index=a_def)
        b_def = metodos_df.index("MMSE-STSA") if "MMSE-STSA" in metodos_df else 0
        b = c[1].selectbox("Método B", metodos_df, index=b_def)
        snr_w = c[2].selectbox("SNR (dB)", sorted(d.snr_db.unique()))
        met_w = c[3].selectbox("Métrica ", list(NOMBRES), format_func=NOMBRES.get, index=2)
        if a == b:
            st.info("Elige dos métodos distintos.")
        else:
            w = comparar(d, a, b, met_w, snr_w)
            if np.isnan(w["p"]):
                st.info("No hay suficientes pares para la prueba.")
            else:
                gana = a if w["mediana_dif"] > 0 else b
                sig = "significativa" if w["p"] < 0.05 else "no significativa"
                st.markdown(
                    f"**{a}** supera a **{b}** en {w['gana_a']} de {w['n']} mezclas. Mediana de la diferencia "
                    f"en {NOMBRES[met_w]}: **{w['mediana_dif']:+.3f}**. p = {w['p']:.2g} "
                    f"(diferencia {sig}, a favor de {gana}).")

        with st.expander("Correr el experimento en vivo (versión corta)"):
            st.caption("Usa las mismas semillas del experimento completo. Para todas las mezclas corre "
                       "`python -m realce_voz.experimento` en la terminal.")
            c = st.columns(3)
            n_v = c[0].slider("Frases", 1, 12, 2)
            snrs_v = c[1].multiselect("SNR", [-5, 0, 5, 10], default=[-5, 5])
            ruidos_v = c[2].multiselect("Ruidos ", datos.RUIDOS_EXPERIMENTO, default=["Bus"])
            if st.button("Correr", type="primary") and snrs_v and ruidos_v:
                lista = tareas(n_v, ruidos_v, snrs_v)
                barra = st.progress(0.0, text="Procesando mezclas…")
                vivo = correr(lista, 1, lambda i, n: barra.progress(i / n, text=f"Mezcla {i} de {n}"))
                barra.empty()
                st.dataframe(resumen(vivo).round(3), width="stretch")

# ---------------------------------------------------------------- pestaña Acerca
with tab_info:
    izq, der = st.columns([1.2, 1])
    with izq:
        st.markdown("""
#### Pregunta de investigación
¿En qué medida la SVD truncada y el RPCA, sin modelos supervisados ni detectores de actividad de voz,
mejoran la calidad (PESQ) y la inteligibilidad (STOI) y reducen la tasa de error de palabras (WER) de la
voz contaminada con ruido no estacionario grabado en el transporte público de Bogotá, con una relación
señal-ruido entre -5 dB y 10 dB?

#### Hipótesis
Cada una de las técnicas, la SVD truncada y el RPCA, aumenta en promedio los valores de PESQ y STOI y
reduce la WER con respecto a la señal sin procesar, a la sustracción espectral y al estimador MMSE.

#### Cómo funciona
1. Se calcula la STFT (ventana de Hann de 32 ms, avance de 8 ms, 16 kHz) y se toma la magnitud,
   una matriz de 257 frecuencias por T tramas.
2. Se mide el rango del ruido: cuántos valores singulares de un tramo de ruido solo concentran el 90 %
   de su energía.
3. Se estima el ruido como una componente de bajo rango L (SVD truncada, por bloques, con perfil, o RPCA).
4. Se resta L con un piso espectral, se conserva la fase de la mezcla y se vuelve al tiempo con la ISTFT.
""")
    with der:
        st.markdown("#### Métodos")
        for m in M.METODOS:
            st.markdown(f"{nombre_con_color(m)}<br><span style='color:#666;font-size:.9rem'>"
                        f"{M.DESCRIPCION[m]}</span>", unsafe_allow_html=True)
        st.markdown("""
#### Datos de ejemplo
Voz de `clean_test` y ruidos `Bus_1`, `Metro_1`, `Station_1` y `Traffic_1` de MS-SNSD
(Reddy et al., 2019, licencia MIT). No son grabaciones de Bogotá: la recolección propia es la
siguiente etapa del proyecto.
""")
    with st.expander("Referencias"):
        st.markdown("""
- Berouti, M., Schwartz, R. y Makhoul, J. (1979). Enhancement of speech corrupted by acoustic noise. *ICASSP*, 208-211.
- Boll, S. F. (1979). Suppression of acoustic noise in speech using spectral subtraction. *IEEE Trans. ASSP*, 27(2), 113-120.
- Candès, E. J., Li, X., Ma, Y. y Wright, J. (2011). Robust principal component analysis? *Journal of the ACM*, 58(3), 11.
- Ephraim, Y. y Malah, D. (1984). Speech enhancement using a minimum mean-square error short-time spectral amplitude estimator. *IEEE Trans. ASSP*, 32(6), 1109-1121.
- Gavish, M. y Donoho, D. L. (2014). The optimal hard threshold for singular values is 4/√3. *IEEE Trans. Information Theory*, 60(8), 5040-5053.
- Huang, P.-S., Chen, S. D., Smaragdis, P. y Hasegawa-Johnson, M. (2012). Singing-voice separation from monaural recordings using robust principal component analysis. *ICASSP*, 57-60.
- Le Roux, J., Wisdom, S., Erdogan, H. y Hershey, J. R. (2019). SDR – half-baked or well done? *ICASSP*, 626-630.
- Lin, Z., Chen, M. y Ma, Y. (2010). The augmented Lagrange multiplier method for exact recovery of corrupted low-rank matrices. arXiv:1009.5055.
- Martin, R. (2001). Noise power spectral density estimation based on optimal smoothing and minimum statistics. *IEEE Trans. Speech and Audio Processing*, 9(5), 504-512.
- Reddy, C. K. A., Beyrami, E., Pool, J., Cutler, R., Srinivasan, S. y Gehrke, J. (2019). A scalable noisy speech dataset and online subjective test framework. *Interspeech*, 1816-1820.
- Rix, A. W., Beerends, J. G., Hollier, M. P. y Hekstra, A. P. (2001). Perceptual evaluation of speech quality (PESQ). *ICASSP*, 749-752.
- Taal, C. H., Hendriks, R. C., Heusdens, R. y Jensen, J. (2011). An algorithm for intelligibility prediction of time-frequency weighted noisy speech. *IEEE Trans. ASLP*, 19(7), 2125-2136.
""")
