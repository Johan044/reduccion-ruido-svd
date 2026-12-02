"""Estilo visual de la aplicación: tema, encabezado, dial y tarjetas.

Todo es HTML y CSS en línea para que funcione sin conexión (si no hay
Internet, la fuente cae a la del sistema).
"""
from __future__ import annotations

import html
import math

# Degradado principal (azul violeta -> violeta -> rosa)
G1, G2, G3 = "#6f7cf6", "#a66cf0", "#ef6fae"
TINTA = "#2d2a4a"
TINTA_2 = "#8a87a8"
LAVANDA = "#f5f4fc"

ICONOS = {
    "SVD con perfil de ruido": "graphic_eq",
    "SVD truncada": "stacked_line_chart",
    "SVD por bloques": "view_week",
    "RPCA": "grid_on",
    "MMSE-STSA": "functions",
    "Sustracción espectral": "remove_circle_outline",
    "Voz limpia (referencia)": "record_voice_over",
    "Señal con ruido": "directions_bus",
}

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Nunito+Sans:opsz,wght@6..12,400;6..12,600;6..12,700;6..12,800&display=swap');

html, body, [data-testid="stAppViewContainer"], .stMarkdown, button, input, textarea, select {{
  font-family: 'Nunito Sans', system-ui, -apple-system, 'Segoe UI', sans-serif;
}}
[data-testid="stAppViewContainer"] {{ background: {LAVANDA}; }}
[data-testid="stHeader"] {{ background: transparent; }}
.block-container {{ padding-top: 1.2rem; padding-bottom: 3rem; max-width: 1320px; }}
h1, h2, h3, h4 {{ color: {TINTA}; letter-spacing: -0.01em; }}

/* ---------- barra lateral ---------- */
[data-testid="stSidebar"] {{ background: #ffffff; border-right: 1px solid #ecebf7; }}
[data-testid="stSidebar"] .block-container {{ padding-top: 1.5rem; }}
.lateral-marca {{ display:flex; align-items:center; gap:.65rem; margin: 0 0 1.25rem 0; }}
.lateral-logo {{ width: 40px; height: 40px; border-radius: 12px; display:flex; align-items:center;
  justify-content:center; background: linear-gradient(135deg, {G1}, {G2} 55%, {G3}); color:#fff;
  box-shadow: 0 6px 16px rgba(166,108,240,.35); }}
.lateral-logo svg {{ width: 22px; height: 22px; }}
.lateral-titulo {{ font-weight: 800; color: {TINTA}; line-height: 1.1; font-size: 1rem; }}
.lateral-sub {{ color: {TINTA_2}; font-size: .78rem; }}
.seccion-lateral {{ font-size: .72rem; font-weight: 800; letter-spacing: .09em; text-transform: uppercase;
  color: {TINTA_2}; margin: 1.1rem 0 .4rem 0; }}

/* ---------- encabezado ---------- */
.hero {{ position: relative; border-radius: 28px; padding: 1.9rem 2rem 4.6rem 2rem; color: #fff;
  background: linear-gradient(120deg, {G1} 0%, {G2} 55%, {G3} 110%); overflow: hidden;
  box-shadow: 0 18px 40px rgba(124, 92, 230, .28); }}
.hero::after {{ content: "SVD"; position:absolute; right: 1.6rem; top: .6rem; font-size: 6.5rem; line-height: 1;
  font-weight: 800; color: rgba(255,255,255,.08); letter-spacing: -0.03em; white-space: nowrap;
  pointer-events: none; }}
.hero-kicker {{ font-size: .78rem; font-weight: 700; letter-spacing: .1em; text-transform: uppercase;
  opacity: .85; }}
.hero h1 {{ color: #fff; font-size: 2.35rem; font-weight: 800; line-height: 1.1; margin: .35rem 0 .45rem 0;
  padding: 0; }}
.hero p {{ margin: 0; opacity: .92; font-size: .98rem; max-width: 760px; }}
.hero-autores {{ margin-top: .7rem !important; font-size: .85rem !important; opacity: .8 !important; }}
.stats {{ position: relative; z-index: 2; margin: -3.4rem 1.5rem 0 1.5rem; background: #fff;
  border-radius: 22px; display: grid; grid-template-columns: repeat(4, 1fr);
  box-shadow: 0 14px 34px rgba(76, 62, 160, .12); overflow: hidden; }}
.stat {{ padding: 1.05rem 1rem; text-align: center; border-right: 1px solid #f0eff8; }}
.stat:last-child {{ border-right: none; }}
.stat-valor {{ font-size: 1.55rem; font-weight: 700; color: {TINTA}; line-height: 1.2; }}
.stat-etiqueta {{ font-size: .8rem; color: {TINTA_2}; margin-top: .15rem; }}
.stat-acento .stat-valor {{ background: linear-gradient(90deg, {G2}, {G3}); -webkit-background-clip: text;
  background-clip: text; color: transparent; }}

/* ---------- títulos de sección ---------- */
.seccion {{ display:flex; align-items: baseline; justify-content: space-between; margin: 1.6rem 0 .6rem 0; }}
.seccion h3 {{ font-size: 1.12rem; font-weight: 700; margin: 0; padding: 0; }}
.seccion span {{ color: {TINTA_2}; font-size: .85rem; }}

/* ---------- pestañas en píldora (Streamlit nuevo: react-aria; anterior: baseweb) ---------- */
[role="tablist"] {{ gap: .4rem; background: #fff; padding: .4rem; border-radius: 18px; border: none !important;
  box-shadow: 0 6px 20px rgba(76,62,160,.07); width: fit-content; max-width: 100%; overflow-x: auto; }}
[role="tablist"] [role="tab"] {{ border-radius: 13px !important; padding: .5rem 1rem !important; height: auto !important;
  color: {TINTA_2} !important; background: transparent; border: none !important; margin: 0 !important; }}
[role="tablist"] [role="tab"] p {{ font-weight: 700; font-size: .92rem; color: inherit !important; }}
[role="tablist"] [role="tab"][aria-selected="true"], [role="tablist"] [role="tab"][data-selected="true"] {{
  background: linear-gradient(120deg, {G1}, {G2} 60%, {G3}); color: #fff !important;
  box-shadow: 0 6px 16px rgba(166,108,240,.35); }}
[data-baseweb="tab-highlight"], [data-baseweb="tab-border"] {{ display: none !important; }}
[data-testid="stTabs"] [role="tablist"] + div, [data-testid="stTabs"] [role="tablist"]::after {{ border: none !important; }}
[data-testid="stTabs"] [role="tabpanel"] {{ padding-top: .6rem; }}

/* ---------- tarjetas ---------- */
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"]),
div[data-testid="stVerticalBlock"][class*="borderWrapper"], .st-key-tarjeta {{ }}
[data-testid="stVerticalBlockBorderWrapper"] {{ border-radius: 22px !important; }}
div[class*="st-key-tarjeta"] {{ background: #fff; border-radius: 22px; padding: 1.1rem 1.2rem 1.15rem 1.2rem;
  box-shadow: 0 8px 26px rgba(76, 62, 160, .07); border: 1px solid #f0eff8; }}
.tarjeta-cabeza {{ display:flex; align-items:center; gap:.75rem; margin-bottom: .55rem; }}
.icono {{ width: 42px; height: 42px; border-radius: 50%; display:flex; align-items:center; justify-content:center;
  flex: 0 0 auto; font-family: 'Material Symbols Rounded'; font-size: 22px; line-height: 1; }}
.icono-grad {{ color: #fff; background: linear-gradient(135deg, {G1}, {G2} 60%, {G3});
  box-shadow: 0 6px 14px rgba(166,108,240,.3); }}
.icono-suave {{ color: {G2}; background: #f1edff; }}
.tarjeta-titulo {{ font-weight: 700; color: {TINTA}; font-size: 1rem; line-height: 1.2; }}
.chips {{ display:flex; gap:.35rem; flex-wrap: wrap; margin-top: .2rem; }}
.chip {{ font-size: .74rem; color: {TINTA_2}; background: {LAVANDA}; border-radius: 999px; padding: .08rem .55rem; }}
.chip-color {{ display:inline-block; width:.55rem; height:.55rem; border-radius:50%; margin-right:.3rem; }}

/* ---------- dial ---------- */
.dial {{ text-align:center; }}
.dial svg {{ width: 100%; max-width: 300px; height: auto; }}
.dial-pie {{ color: {TINTA_2}; font-size: .88rem; margin-top: -.4rem; }}
.dial-pie b {{ color: {TINTA}; }}
.pares {{ display:grid; grid-template-columns: 1fr 1fr; gap:.6rem; margin-top: .9rem; }}
.par {{ background: {LAVANDA}; border-radius: 16px; padding: .6rem .4rem; text-align:center; }}
.par-valor {{ font-weight: 700; color: {TINTA}; font-size: 1.15rem; }}
.par-etiqueta {{ font-size: .75rem; color: {TINTA_2}; }}
.sube {{ color: #0f9d58; font-size: .75rem; font-weight: 700; }}
.baja {{ color: #d93a63; font-size: .75rem; font-weight: 700; }}

/* ---------- fichas de métodos (pills) ---------- */
[data-testid="stButtonGroup"] [role="toolbar"], [data-testid="stButtonGroup"] > div {{ gap: .6rem; }}
button[data-variant="pills"], [data-testid="stBaseButton-pills"], [data-testid="stBaseButton-pillsActive"] {{
  border-radius: 18px !important; padding: .55rem 1rem !important; min-height: 2.8rem;
  border: 1px solid #ecebf7 !important; background: #fff !important; color: {TINTA} !important;
  box-shadow: 0 6px 18px rgba(76,62,160,.07); }}
button[data-variant="pills"] p, button[data-variant="pills"] span {{ font-weight: 700; color: inherit !important; }}
button[data-variant="pills"][data-selected="true"], button[data-variant="pills"][aria-pressed="true"],
[data-testid="stBaseButton-pillsActive"] {{
  background: linear-gradient(120deg, {G2}, {G3}) !important; color: #fff !important;
  border-color: transparent !important; box-shadow: 0 8px 20px rgba(239,111,174,.35); }}
[data-testid="stBaseButton-pillsActive"] p, [data-testid="stBaseButton-pillsActive"] span {{ color: #fff !important; }}

/* ---------- controles ---------- */
.stButton > button[kind="primary"], [data-testid="stBaseButton-primary"] {{
  background: linear-gradient(120deg, {G1}, {G2} 60%, {G3}) !important; border: none !important;
  border-radius: 14px !important; font-weight: 700 !important; box-shadow: 0 8px 20px rgba(166,108,240,.3); }}
[data-testid="stDownloadButton"] button {{ border-radius: 12px; border-color: #ecebf7; color: {G2};
  font-weight: 700; padding: .25rem .8rem; min-height: 2.1rem; }}
[data-testid="stDownloadButton"] button p {{ font-size: .82rem; }}
[data-baseweb="select"] > div, [data-baseweb="input"] {{ border-radius: 14px !important; }}
[data-testid="stExpander"] details {{ border-radius: 18px; border-color: #ecebf7; background: #fff; }}
[data-testid="stMetric"] {{ background:#fff; border-radius: 18px; padding: .85rem 1rem;
  box-shadow: 0 6px 20px rgba(76,62,160,.06); border: 1px solid #f0eff8; }}
[data-testid="stMetricValue"] {{ color: {TINTA}; font-weight: 700; }}
[data-testid="stAudio"] audio, audio {{ width: 100%; }}
[data-testid="stDataFrame"] {{ border-radius: 16px; overflow: hidden; }}
[data-testid="stAlert"] {{ border-radius: 16px; }}
.nota {{ color: {TINTA_2}; font-size: .85rem; margin: .1rem 0 .6rem 0; }}

/* columnas que se acomodan solas en pantallas angostas (tablet) */
[data-testid="stMain"] [data-testid="stHorizontalBlock"] {{ flex-wrap: wrap; row-gap: 1rem; }}
[data-testid="stMain"] [data-testid="stColumn"] {{ min-width: min(300px, 100%); }}

@media (max-width: 900px) {{
  .stats {{ grid-template-columns: repeat(2, 1fr); margin: -3.4rem .6rem 0 .6rem; }}
  .stat:nth-child(2) {{ border-right: none; }}
  .stat:nth-child(-n+2) {{ border-bottom: 1px solid #f0eff8; }}
  .hero {{ padding: 1.5rem 1.3rem 4.4rem 1.3rem; }}
  .hero h1 {{ font-size: 1.8rem; }}
  .hero::after {{ font-size: 4.5rem; }}
}}
</style>
"""

LOGO = ("<svg viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2.2' stroke-linecap='round'>"
        "<path d='M3 12h2M7 8v8M11 5v14M15 9v6M19 11v2M21 12h0'/></svg>")


def e(texto) -> str:
    return html.escape(str(texto))


def lateral_marca() -> str:
    return (f"<div class='lateral-marca'><div class='lateral-logo'>{LOGO}</div><div>"
            f"<div class='lateral-titulo'>Realce de voz</div>"
            f"<div class='lateral-sub'>SVD · RPCA · sin entrenamiento</div></div></div>")


def seccion_lateral(texto: str) -> str:
    return f"<div class='seccion-lateral'>{e(texto)}</div>"


def seccion(titulo: str, derecha: str = "") -> str:
    return f"<div class='seccion'><h3>{e(titulo)}</h3><span>{e(derecha)}</span></div>"


def hero(stats: list[tuple[str, str]], acento: int | None = None) -> str:
    celdas = "".join(
        f"<div class='stat{' stat-acento' if i == acento else ''}'><div class='stat-valor'>{e(v)}</div>"
        f"<div class='stat-etiqueta'>{e(k)}</div></div>" for i, (k, v) in enumerate(stats))
    return f"""
<div class='hero'>
  <div class='hero-kicker'>Metodología de la investigación · UDFJC · 2026-3</div>
  <h1>Realce de voz en el transporte público</h1>
  <p>Separa el ruido de bus, metro y estación con SVD truncada y RPCA sobre el espectrograma,
     sin redes neuronales ni detector de voz.</p>
  <p class='hero-autores'>Sara Nicolle Martínez Moreno · Nahin José Peñaranda Mejía · Johan Sebastián Gutiérrez Pérez</p>
</div>
<div class='stats'>{celdas}</div>
"""


def cabeza_tarjeta(nombre: str, chips: list[str], color: str | None = None, destacado: bool = False) -> str:
    icono = ICONOS.get(nombre, "graphic_eq")
    clase = "icono-grad" if destacado else "icono-suave"
    punto = f"<span class='chip-color' style='background:{color}'></span>" if color else ""
    chips_html = "".join(f"<span class='chip'>{punto if i == 0 else ''}{e(c)}</span>" for i, c in enumerate(chips))
    return (f"<div class='tarjeta-cabeza'><div class='icono {clase}'>{icono}</div>"
            f"<div><div class='tarjeta-titulo'>{e(nombre)}</div><div class='chips'>{chips_html}</div></div></div>")


def dial(valor: float, vmin: float, vmax: float, texto: str, sub: str) -> str:
    """Dial circular tipo termostato: arco de 270° con degradado y marcas."""
    cx, cy, R = 150, 150, 112
    ini, fin = 135.0, 405.0
    f = 0.0 if vmax == vmin else min(max((valor - vmin) / (vmax - vmin), 0.0), 1.0)
    ang = ini + f * (fin - ini)

    def punto(a, r=R):
        rad = math.radians(a)
        return cx + r * math.cos(rad), cy + r * math.sin(rad)

    def arco(a0, a1, r=R):
        x0, y0 = punto(a0, r)
        x1, y1 = punto(a1, r)
        grande = 1 if (a1 - a0) > 180 else 0
        return f"M {x0:.1f} {y0:.1f} A {r} {r} 0 {grande} 1 {x1:.1f} {y1:.1f}"

    marcas = ""
    for i in range(28):
        a = ini + i * (fin - ini) / 27
        x, y = punto(a, R - 26)
        marcas += f"<circle cx='{x:.1f}' cy='{y:.1f}' r='1.6' fill='#c9c5e6'/>"
    etiquetas = ""
    for v in (vmin, (vmin + vmax) / 2, vmax):
        a = ini + (v - vmin) / (vmax - vmin) * (fin - ini)
        x, y = punto(a, R - 44)
        etiquetas += (f"<text x='{x:.1f}' y='{y + 4:.1f}' text-anchor='middle' font-size='11' "
                      f"fill='#b3b0cf'>{v:+.0f}</text>")
    xk, yk = punto(ang)
    activo = f"<path d='{arco(ini, max(ang, ini + 0.5))}' stroke='url(#gd)' stroke-width='14' fill='none' stroke-linecap='round'/>"
    return f"""
<div class='dial'>
<svg viewBox='0 0 300 260' role='img' aria-label='{e(texto)} {e(sub)}'>
  <defs><linearGradient id='gd' x1='0' y1='1' x2='1' y2='0'>
    <stop offset='0' stop-color='{G3}'/><stop offset='.55' stop-color='{G2}'/><stop offset='1' stop-color='{G1}'/>
  </linearGradient></defs>
  <path d='{arco(ini, fin)}' stroke='#eeecf8' stroke-width='14' fill='none' stroke-linecap='round'/>
  {activo}
  {marcas}{etiquetas}
  <circle cx='{xk:.1f}' cy='{yk:.1f}' r='12' fill='{G2}' stroke='#fff' stroke-width='4'/>
  <text x='150' y='150' text-anchor='middle' font-size='40' font-weight='600' fill='{TINTA}'>{e(texto)}</text>
  <text x='150' y='178' text-anchor='middle' font-size='13' fill='{G2}' font-weight='700'>{e(sub)}</text>
</svg>
</div>
"""


def pares(items: list[tuple[str, str, float | None, str]]) -> str:
    """Cuadritos de métrica: (etiqueta, valor, cambio, formato del cambio)."""
    out = ""
    for etiqueta, valor, cambio, fmt in items:
        extra = ""
        if cambio is not None and not math.isnan(cambio):
            clase = "sube" if cambio >= 0 else "baja"
            flecha = "▲" if cambio >= 0 else "▼"
            extra = f"<div class='{clase}'>{flecha} {format(cambio, fmt)}</div>"
        out += (f"<div class='par'><div class='par-valor'>{e(valor)}</div>"
                f"<div class='par-etiqueta'>{e(etiqueta)}</div>{extra}</div>")
    return f"<div class='pares'>{out}</div>"
