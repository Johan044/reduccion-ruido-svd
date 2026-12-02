"""Estilo visual de la aplicación.

Diseño sobrio: un solo color de acento, tarjetas blancas con borde fino y
una escala tipográfica corta. Todo es HTML y CSS en línea para que funcione
sin conexión (si no hay Internet, la fuente cae a la del sistema).
"""
from __future__ import annotations

import html
import math

ACENTO = "#6d5ce8"
ACENTO_SUAVE = "#f1effd"
TINTA = "#1f1f29"
TINTA_2 = "#6b6b78"
BORDE = "#e8e8ee"
FONDO = "#f7f7f9"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');

html, body, [data-testid="stAppViewContainer"], .stMarkdown, button, input, textarea, select {{
  font-family: 'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif;
}}
[data-testid="stAppViewContainer"] {{ background: {FONDO}; }}
[data-testid="stHeader"] {{ background: transparent; }}
.block-container {{ padding-top: 2rem; padding-bottom: 3rem; max-width: 1200px; }}
h1, h2, h3, h4 {{ color: {TINTA}; letter-spacing: -0.01em; font-weight: 600; }}
p, li, label {{ font-size: .92rem; }}

/* barra lateral */
[data-testid="stSidebar"] {{ background: #fff; border-right: 1px solid {BORDE}; }}
.marca {{ font-weight: 600; font-size: 1.05rem; color: {TINTA}; margin: 0 0 1rem 0; }}
.seccion-lateral {{ font-size: .75rem; font-weight: 500; color: {TINTA_2}; margin: 1.2rem 0 .35rem 0; }}

/* encabezado */
.encabezado h1 {{ font-size: 1.6rem; margin: 0 0 1.1rem 0; padding: 0; }}
.encabezado p {{ color: {TINTA_2}; margin: .3rem 0 1.25rem 0; font-size: .95rem; }}
.stats {{ margin-bottom: 1.4rem; display: grid; grid-template-columns: repeat(4, 1fr); background: #fff;
  border: 1px solid {BORDE}; border-radius: 14px; }}
.stat {{ padding: .9rem 1.1rem; border-right: 1px solid {BORDE}; }}
.stat:last-child {{ border-right: none; }}
.stat-valor {{ font-size: 1.35rem; font-weight: 600; color: {TINTA}; line-height: 1.25; }}
.stat-etiqueta {{ font-size: .78rem; color: {TINTA_2}; margin-top: .1rem; }}

/* títulos de sección */
.seccion {{ display:flex; align-items: baseline; justify-content: space-between; margin: 1.75rem 0 .6rem 0; }}
.seccion h3 {{ font-size: .95rem; margin: 0; padding: 0; }}
.seccion span {{ color: {TINTA_2}; font-size: .78rem; }}

/* pestañas: subrayado simple */
[data-testid="stTabs"] [role="tab"] p {{ font-size: .9rem; font-weight: 500; }}
[data-testid="stTabs"] [role="tabpanel"] {{ padding-top: 1rem; }}

/* tarjetas */
div[class*="st-key-tarjeta"] {{ background: #fff; border: 1px solid {BORDE}; border-radius: 14px;
  padding: 1rem 1.1rem; }}
.tarjeta-titulo {{ font-weight: 600; color: {TINTA}; font-size: .92rem; }}
.tarjeta-meta {{ color: {TINTA_2}; font-size: .78rem; margin: .1rem 0 .55rem 0; }}

/* dial */
.dial {{ text-align:center; }}
.dial svg {{ width: 100%; max-width: 240px; height: auto; }}
.pares {{ display:grid; grid-template-columns: 1fr 1fr; border-top: 1px solid {BORDE}; margin-top: .4rem; }}
.par {{ padding: .75rem .25rem .1rem .25rem; text-align:center; }}
.par + .par {{ border-left: 1px solid {BORDE}; }}
.par-valor {{ font-weight: 600; color: {TINTA}; font-size: 1.1rem; }}
.par-etiqueta {{ font-size: .78rem; color: {TINTA_2}; }}
.cambio {{ font-size: .75rem; color: {TINTA_2}; }}

/* fichas de métodos (pills): mismo alto y estilo; activa = acento suave */
button[data-variant="pills"], [data-testid="stBaseButton-pills"], [data-testid="stBaseButton-pillsActive"] {{
  border-radius: 10px !important; border: 1px solid {BORDE} !important; background: #fff !important;
  color: {TINTA} !important; box-shadow: none !important; }}
button[data-variant="pills"] p {{ font-size: .88rem; font-weight: 500; color: inherit !important; }}
button[data-variant="pills"][data-selected="true"], button[data-variant="pills"][aria-pressed="true"],
[data-testid="stBaseButton-pillsActive"] {{
  background: {ACENTO_SUAVE} !important; border-color: {ACENTO} !important; color: {ACENTO} !important; }}

/* controles */
[data-testid="stDownloadButton"] button {{ border: none; background: transparent; padding: 0;
  min-height: auto; color: {ACENTO}; }}
[data-testid="stDownloadButton"] button p {{ font-size: .8rem; font-weight: 500; }}
[data-testid="stDownloadButton"] button:hover {{ background: transparent; text-decoration: underline; }}
[data-baseweb="select"] > div, [data-baseweb="input"] {{ border-radius: 10px !important; }}
[data-baseweb="tag"], [data-testid="stMultiSelectTagsContainer"] [data-tag] {{
  background: {ACENTO_SUAVE} !important; color: {ACENTO} !important; border-radius: 8px !important; }}
[data-baseweb="tag"] *, [data-testid="stMultiSelectTagsContainer"] [data-tag] * {{ color: {ACENTO} !important; }}
[data-testid="stExpander"] details {{ border-radius: 12px; border-color: {BORDE}; background: #fff; }}
[data-testid="stMetric"] {{ background:#fff; border-radius: 14px; padding: .8rem 1rem; border: 1px solid {BORDE}; }}
[data-testid="stMetricValue"] {{ color: {TINTA}; font-weight: 600; font-size: 1.35rem; }}
[data-testid="stMetricLabel"] p {{ font-size: .78rem; color: {TINTA_2}; }}
[data-testid="stDataFrame"] {{ border-radius: 10px; overflow: hidden; }}
[data-testid="stAlert"] {{ border-radius: 12px; }}
.nota {{ color: {TINTA_2}; font-size: .78rem; margin: .5rem 0 0 0; text-align: center; }}

/* columnas que se acomodan solas en pantallas angostas (tablet) */
[data-testid="stMain"] [data-testid="stHorizontalBlock"] {{ flex-wrap: wrap; row-gap: 1rem; }}
[data-testid="stMain"] [data-testid="stColumn"] {{ min-width: min(300px, 100%); }}
@media (max-width: 900px) {{
  .stats {{ grid-template-columns: repeat(2, 1fr); }}
  .stat:nth-child(2) {{ border-right: none; }}
  .stat:nth-child(-n+2) {{ border-bottom: 1px solid {BORDE}; }}
}}
</style>
"""


def e(texto) -> str:
    return html.escape(str(texto))


def lateral_marca() -> str:
    return "<div class='marca'>Realce de voz</div>"


def seccion_lateral(texto: str) -> str:
    return f"<div class='seccion-lateral'>{e(texto)}</div>"


def seccion(titulo: str) -> str:
    return f"<div class='seccion'><h3>{e(titulo)}</h3></div>"


def hero(stats: list[tuple[str, str]], acento: int | None = None) -> str:
    celdas = "".join(f"<div class='stat'><div class='stat-valor'>{e(v)}</div>"
                     f"<div class='stat-etiqueta'>{e(k)}</div></div>" for k, v in stats)
    return (f"<div class='encabezado'><h1>Realce de voz</h1></div>"
            f"<div class='stats'>{celdas}</div>")


def cabeza_tarjeta(nombre: str, chips: list[str], color: str | None = None, destacado: bool = False) -> str:
    meta = " · ".join(e(c) for c in chips)
    return f"<div class='tarjeta-titulo'>{e(nombre)}</div><div class='tarjeta-meta'>{meta or '&nbsp;'}</div>"


def dial(valor: float, vmin: float, vmax: float, texto: str, sub: str) -> str:
    """Indicador circular de 270°: pista gris y arco en el color de acento."""
    cx, cy, R = 120, 120, 92
    ini, fin = 135.0, 405.0
    f = 0.0 if vmax == vmin else min(max((valor - vmin) / (vmax - vmin), 0.0), 1.0)
    ang = ini + f * (fin - ini)

    def punto(a, r=R):
        rad = math.radians(a)
        return cx + r * math.cos(rad), cy + r * math.sin(rad)

    def arco(a0, a1):
        x0, y0 = punto(a0)
        x1, y1 = punto(a1)
        grande = 1 if (a1 - a0) > 180 else 0
        return f"M {x0:.1f} {y0:.1f} A {R} {R} 0 {grande} 1 {x1:.1f} {y1:.1f}"

    xa, ya = punto(ini, R + 2)
    xb, yb = punto(fin, R + 2)
    return f"""
<div class='dial'>
<svg viewBox='0 0 240 210' role='img' aria-label='{e(texto)} {e(sub)}'>
  <path d='{arco(ini, fin)}' stroke='#ececf2' stroke-width='8' fill='none' stroke-linecap='round'/>
  <path d='{arco(ini, max(ang, ini + 0.5))}' stroke='{ACENTO}' stroke-width='8' fill='none' stroke-linecap='round'/>
  <text x='120' y='120' text-anchor='middle' font-size='30' font-weight='600' fill='{TINTA}'>{e(texto)}</text>
  <text x='120' y='144' text-anchor='middle' font-size='12' fill='{TINTA_2}'>{e(sub)}</text>
  <text x='{xa:.1f}' y='{ya + 18:.1f}' text-anchor='middle' font-size='10' fill='{TINTA_2}'>{vmin:+.0f}</text>
  <text x='{xb:.1f}' y='{yb + 18:.1f}' text-anchor='middle' font-size='10' fill='{TINTA_2}'>{vmax:+.0f}</text>
</svg>
</div>
"""


def pares(items: list[tuple[str, str, float | None, str]]) -> str:
    """Dos valores lado a lado: (etiqueta, valor, cambio, formato del cambio)."""
    out = ""
    for etiqueta, valor, cambio, fmt in items:
        extra = ""
        if cambio is not None and not math.isnan(cambio):
            extra = f"<div class='cambio'>{format(cambio, fmt)}</div>"
        out += (f"<div class='par'><div class='par-valor'>{e(valor)}</div>"
                f"<div class='par-etiqueta'>{e(etiqueta)}</div>{extra}</div>")
    return f"<div class='pares'>{out}</div>"
