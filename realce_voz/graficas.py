"""Figuras interactivas (Plotly) de la aplicación.

Cada método tiene un color fijo, el mismo en todas las figuras, para que la
identidad no dependa del orden en que se elijan los métodos.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from .espectro import FS, HOP, a_db

TEXTO = "#1f1f29"
TEXTO_2 = "#6b6b78"
REJILLA = "#ececf2"
GRIS = "#8a8a8a"

COLORES = {
    "SVD con perfil de ruido": "#257de0",
    "SVD truncada": "#f47230",
    "SVD truncada r=1": "#f47230",
    "SVD por bloques": "#00b894",
    "RPCA": "#f2a600",
    "MMSE-STSA": "#ee7fac",
    "Sustracción espectral": "#008a17",
    "Sustraccion espectral": "#008a17",
    "SVD truncada (r por energía)": "#6a4ce2",
    "SVD truncada r Gavish-Donoho": "#ec4647",
    "Sin procesar": GRIS,
    # curvas de energía
    "Ruido solo": "#f47230",
    "Voz limpia": "#257de0",
    "Mezcla": GRIS,
}

# Rampa secuencial de un solo tono (violeta), de casi cero a máximo
ESCALA = [[0.0, "#ffffff"], [0.25, "#ece6ff"], [0.45, "#c9b8fb"], [0.6, "#a48af3"],
          [0.75, "#7f62e3"], [0.9, "#5a3fc0"], [1.0, "#35237a"]]


def color(nombre: str) -> str:
    return COLORES.get(nombre, GRIS)


def _estilo(fig: go.Figure, alto: int = 320, leyenda: bool = True) -> go.Figure:
    fig.update_layout(
        height=alto, margin=dict(l=64, r=16, t=48, b=56),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, system-ui, sans-serif", size=13, color=TEXTO),
        title_font=dict(size=13, color=TEXTO), title_x=0, title_xref="paper", showlegend=leyenda,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title_text="",
                    font=dict(size=12, color=TEXTO_2)),
        hoverlabel=dict(bgcolor="white", font_size=12, bordercolor=REJILLA),
    )
    fig.update_xaxes(showgrid=False, zeroline=False, linecolor=REJILLA, automargin=True, title_standoff=8, tickfont=dict(color=TEXTO_2),
                     title_font=dict(color=TEXTO_2, size=12))
    fig.update_yaxes(gridcolor=REJILLA, zeroline=False, linecolor=REJILLA, automargin=True, title_standoff=8,
                     tickfont=dict(color=TEXTO_2), title_font=dict(color=TEXTO_2, size=12))
    return fig


def espectrograma(A: np.ndarray, titulo: str, max_cols: int = 700, alto: int = 250,
                  ref: float | None = None) -> go.Figure:
    """Magnitud en dB relativa a `ref`. Usar el mismo `ref` en varias figuras
    permite compararlas (por defecto, el máximo de la propia matriz)."""
    D = a_db(A, ref=ref)
    paso = int(np.ceil(D.shape[1] / max_cols))
    if paso > 1:
        T = D.shape[1] // paso * paso
        D = D[:, :T].reshape(D.shape[0], -1, paso).max(axis=2)
    t = np.arange(D.shape[1]) * paso * HOP / FS
    f = np.linspace(0, FS / 2000, D.shape[0])
    fig = go.Figure(go.Heatmap(
        z=D, x=t, y=f, colorscale=ESCALA, zmin=-70, zmax=0, showscale=False,
        hovertemplate="t = %{x:.2f} s<br>f = %{y:.2f} kHz<br>%{z:.0f} dB<extra></extra>"))
    fig.update_layout(title=titulo)
    fig.update_xaxes(title="Tiempo (s)")
    fig.update_yaxes(title="kHz", showgrid=False)
    return _estilo(fig, alto, leyenda=False)


def curvas_energia(curvas: dict[str, np.ndarray], umbral: float, r: int | None,
                   k_max: int = 40) -> go.Figure:
    fig = go.Figure()
    for nombre, e in curvas.items():
        k = np.arange(1, min(k_max, len(e)) + 1)
        fig.add_trace(go.Scatter(
            x=k, y=100 * e[:len(k)], name=nombre, mode="lines",
            line=dict(color=color(nombre), width=2),
            hovertemplate=f"{nombre}<br>k = %{{x}}<br>%{{y:.1f}} % de la energía<extra></extra>"))
    fig.add_hline(y=100 * umbral, line=dict(color=TEXTO_2, width=1, dash="dot"),
                  annotation_text=f"{umbral:.0%} de la energía", annotation_position="bottom right",
                  annotation_font=dict(color=TEXTO_2, size=11))
    if r is not None and "Ruido solo" in curvas:
        e = curvas["Ruido solo"]
        fig.add_trace(go.Scatter(
            x=[r], y=[100 * e[r - 1]], mode="markers+text", showlegend=False,
            marker=dict(size=10, color=color("Ruido solo"), line=dict(color="white", width=2)),
            text=[f"  r = {r}"], textposition="middle right", textfont=dict(color=TEXTO, size=12),
            hoverinfo="skip"))
    fig.update_xaxes(title="Número de valores singulares k")
    fig.update_yaxes(title="Energía acumulada (%)", range=[0, 101])
    return _estilo(fig, 360)


def metricas_por_snr(df: pd.DataFrame, metrica: str, etiqueta: str, metodos: list[str]) -> go.Figure:
    """Media por SNR, una línea por método, con barras de error de ±1 error estándar."""
    fig = go.Figure()
    g = df[df.metodo.isin(metodos)].groupby(["metodo", "snr_db"], observed=True)[metrica]
    t = pd.DataFrame({"media": g.mean(), "ee": g.sem()}).reset_index()
    for m in metodos:
        d = t[t.metodo == m]
        if d.empty:
            continue
        guion = "dot" if m == "Sin procesar" else "solid"
        fig.add_trace(go.Scatter(
            x=d.snr_db, y=d.media, name=m, mode="lines+markers",
            line=dict(color=color(m), width=2, dash=guion), marker=dict(size=8),
            error_y=dict(type="data", array=d.ee, thickness=1, width=3, color=color(m)),
            hovertemplate=f"{m}<br>SNR %{{x}} dB<br>{etiqueta} %{{y:.3f}}<extra></extra>"))
    fig.update_xaxes(title="SNR de entrada (dB)", tickvals=sorted(df.snr_db.unique()))
    fig.update_yaxes(title=etiqueta)
    return _estilo(fig, 380)


def barras_mejora(tabla: pd.DataFrame, columna: str, etiqueta: str) -> go.Figure:
    """Barras horizontales de la mejora de un método frente a la señal ruidosa."""
    t = tabla.sort_values(columna)
    fig = go.Figure(go.Bar(
        x=t[columna], y=t.index, orientation="h",
        marker=dict(color="#6d5ce8", cornerradius=4),
        text=[f"{v:+.2f}" for v in t[columna]], textposition="outside",
        textfont=dict(color=TEXTO, size=12), cliponaxis=False,
        hovertemplate="%{y}<br>" + etiqueta + " %{x:+.2f}<extra></extra>"))
    fig.add_vline(x=0, line=dict(color=TEXTO_2, width=1))
    fig.update_xaxes(title=etiqueta, showgrid=True, gridcolor=REJILLA)
    fig.update_yaxes(showgrid=False)
    fig = _estilo(fig, 110 + 44 * len(t), leyenda=False)
    fig.update_layout(margin=dict(l=170, r=48, t=16, b=56))
    return fig
