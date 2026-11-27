"""Tema visual do dashboard: fundo preto + destaque verde-limão."""

from __future__ import annotations

import html
import re

import streamlit as st

# ---------------------------------------------------------------------------
# Paleta
# ---------------------------------------------------------------------------
BG = "#07080a"
SURFACE = "#101215"
SURFACE_2 = "#16191d"
BORDER = "#23272e"
INK = "#f3f4f6"
INK2 = INK  # textos secundários também em branco
INK3 = INK
LINE = "#5d6470"  # linhas de referência / bordas neutras
GRID = "#1f2329"

ACCENT = "#c8ff3d"  # cor de contraste principal
ACCENT_DIM = "#7d9e27"
ACCENT_SOFT = "rgba(200,255,61,0.12)"

# categórica (ordem fixa) — destaque primeiro, depois hues que separam bem no escuro
SERIES = [ACCENT, "#38bdf8", "#ff8a4c", "#f472b6", "#a78bfa", "#2dd4bf", "#facc15", "#fb7185"]

# divergente: rosa ↔ cinza ↔ limão (Nunca … Sempre)
DIVERGING5 = ["#ff4d78", "#8f3550", "#3a3f47", "#7d9e27", ACCENT]

FONT = '"Inter", system-ui, -apple-system, "Segoe UI", sans-serif'
MONO = '"JetBrains Mono", ui-monospace, "Cascadia Code", Consolas, monospace'


# ---------------------------------------------------------------------------
# CSS global
# ---------------------------------------------------------------------------
CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap');

@property --num {{ syntax: '<integer>'; initial-value: 0; inherits: false; }}

html, body, [class*="css"], .stMarkdown, .stText {{ font-family: {FONT}; }}

.stApp {{
  background:
    radial-gradient(1200px 600px at 85% -10%, rgba(200,255,61,0.07), transparent 60%),
    radial-gradient(900px 500px at -10% 110%, rgba(56,189,248,0.05), transparent 60%),
    {BG};
}}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stSidebar"] {{ background: {SURFACE}; border-right: 1px solid {BORDER}; }}
[data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {{
  font-size: .72rem; letter-spacing: .14em; text-transform: uppercase; color: {INK2}; font-weight: 700;
}}
.block-container {{ padding-top: 2.2rem; max-width: 1400px; }}

h1, h2, h3 {{ font-family: {FONT}; letter-spacing: -0.02em; }}
h2 {{ font-weight: 700; }}

/* ---------- hero ---------- */
.hero {{ margin: 0 0 1.6rem 0; animation: rise .6s ease both; }}
.hero .eyebrow {{
  display: inline-flex; align-items: center; gap: .5rem;
  font: 700 .72rem/1 {MONO}; letter-spacing: .16em; text-transform: uppercase; color: {ACCENT};
}}
.hero .eyebrow::before {{
  content: ""; width: 8px; height: 8px; border-radius: 50%; background: {ACCENT};
  box-shadow: 0 0 0 0 rgba(200,255,61,.6); animation: pulse 2s infinite;
}}
.hero h1 {{ font-size: 2.6rem; font-weight: 800; margin: .55rem 0 .35rem; line-height: 1.05; color: {INK}; }}
.hero h1 em {{ font-style: normal; color: {ACCENT}; }}
.hero p {{ color: {INK2}; font-size: 1.02rem; max-width: 900px; margin: 0; }}

/* ---------- cards ---------- */
.kpi-grid {{ display: grid; gap: 14px; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); margin: .2rem 0 1.4rem; }}
.kpi {{
  position: relative; overflow: hidden;
  background: linear-gradient(180deg, {SURFACE_2}, {SURFACE});
  border: 1px solid {BORDER}; border-radius: 16px; padding: 18px 20px 16px;
  animation: rise .55s ease both; transition: transform .2s ease, border-color .2s ease, box-shadow .2s ease;
}}
.kpi:hover {{ transform: translateY(-3px); border-color: {ACCENT_DIM}; box-shadow: 0 10px 30px -12px rgba(200,255,61,.35); }}
.kpi .label {{ font: 600 .72rem/1.2 {FONT}; letter-spacing: .1em; text-transform: uppercase; color: {INK2}; }}
.kpi .value {{ font: 700 clamp(1.4rem, 2.2vw, 2.3rem)/1.1 {MONO}; color: {INK}; margin-top: 10px; letter-spacing: -0.03em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.kpi .value.sm {{ font-size: clamp(1.05rem, 1.4vw, 1.45rem); padding-top: .35rem; white-space: normal; line-height: 1.25; }}
.kpi .value.count {{ animation: count 1.1s cubic-bezier(.2,.8,.2,1) both; counter-reset: num var(--num); }}
.kpi .value.count::after {{ content: counter(num); }}
.kpi .sub {{ color: {INK3}; font-size: .82rem; margin-top: 6px; }}
.kpi.accent {{ border-color: rgba(200,255,61,.45); background: linear-gradient(180deg, rgba(200,255,61,.10), {SURFACE} 70%); }}
.kpi.accent .value {{ color: {ACCENT}; text-shadow: 0 0 24px rgba(200,255,61,.35); }}
.kpi::after {{
  content: ""; position: absolute; inset: auto -40% -60% auto; width: 140px; height: 140px; border-radius: 50%;
  background: radial-gradient(circle, rgba(200,255,61,.10), transparent 70%); pointer-events: none;
}}

.panel {{
  background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 16px; padding: 18px 22px; margin: .4rem 0 1rem;
  animation: rise .6s ease both;
}}
.panel h4 {{ margin: 0 0 .4rem; font-size: 1rem; color: {INK}; }}
.panel p, .panel li {{ color: {INK2}; }}

.section {{ display: flex; align-items: baseline; gap: .8rem; margin: 2rem 0 .6rem; }}
.section .n {{ font: 700 .78rem/1 {MONO}; color: {ACCENT}; }}
.section h3 {{ margin: 0; font-size: 1.35rem; color: {INK}; }}
.section .hint {{ color: {INK3}; font-size: .85rem; margin-left: auto; }}

.badge {{
  display: inline-flex; align-items: center; gap: .4rem; padding: 4px 10px; border-radius: 999px;
  font: 700 .72rem/1 {MONO}; letter-spacing: .06em; text-transform: uppercase; border: 1px solid;
}}
.badge.ok {{ color: {ACCENT}; border-color: rgba(200,255,61,.5); background: {ACCENT_SOFT}; }}
.badge.mid {{ color: #facc15; border-color: rgba(250,204,21,.45); background: rgba(250,204,21,.10); }}
.badge.no {{ color: {INK2}; border-color: {BORDER}; background: {SURFACE_2}; }}

.qp-head {{ display: flex; gap: 1rem; align-items: center; flex-wrap: wrap; margin-bottom: .3rem; }}
.qp-head .id {{ font: 800 .9rem/1 {MONO}; color: {BG}; background: {ACCENT}; padding: 6px 10px; border-radius: 8px; }}
.qp-head .q {{ font-size: 1.3rem; font-weight: 700; color: {INK}; }}
.muted {{ color: {INK2}; }}
.st-key-metodologia p, .st-key-metodologia li {{ font-size: 1.2rem; line-height: 1.6; }}
.st-key-metodologia h2 {{ font-size: 1.7rem; margin-top: 1.4rem; }}
.st-key-metodologia li {{ margin-bottom: .3rem; }}
.mono {{ font-family: {MONO}; }}

.verdict {{
  border-left: 3px solid {ACCENT}; background: {SURFACE}; border-radius: 0 12px 12px 0;
  padding: 12px 16px; color: {INK}; margin: .6rem 0 1rem;
}}
.verdict.neutral {{ border-left-color: {LINE}; }}
.verdict.mid {{ border-left-color: #facc15; }}

/* ---------- widgets ---------- */
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {{ color: {INK} !important; }}

/* filtros (multiselect da barra lateral) */
[data-testid="stSidebar"] [data-baseweb="select"] > div,
[data-testid="stSidebar"] [data-testid="stMultiSelect"] div:has(> [data-testid="stMultiSelectTagsContainer"]) {{
  background: {SURFACE_2}; border: 1px solid #3a414b; border-radius: 10px;
}}
[data-testid="stSidebar"] [data-baseweb="select"] > div:hover,
[data-testid="stSidebar"] [data-baseweb="select"] > div:focus-within,
[data-testid="stSidebar"] [data-testid="stMultiSelect"] div:has(> [data-testid="stMultiSelectTagsContainer"]):hover,
[data-testid="stSidebar"] [data-testid="stMultiSelect"] div:has(> [data-testid="stMultiSelectTagsContainer"]):focus-within {{
  border-color: {ACCENT};
}}
[data-testid="stSidebar"] [data-baseweb="select"] input::placeholder,
[data-testid="stSidebar"] [data-testid="stMultiSelect"] input::placeholder,
[data-testid="stSidebar"] [data-baseweb="select"] [aria-hidden="true"] {{ color: {INK} !important; opacity: 1; }}
[data-testid="stSidebar"] [data-baseweb="select"] svg,
[data-testid="stSidebar"] [data-testid="stMultiSelect"] > div svg {{ color: {INK}; }}
/* itens selecionados: fundo verde, texto preto */
[data-baseweb="tag"], [data-testid="stMultiSelect"] [data-tag] {{ background: {ACCENT} !important; }}
[data-baseweb="tag"] *, [data-testid="stMultiSelect"] [data-tag],
[data-testid="stMultiSelect"] [data-tag] * {{ color: #000 !important; font-weight: 600; }}
[data-testid="stMultiSelect"] [data-tag] svg {{ fill: #000 !important; }}
[data-testid="stSidebar"] label p {{ color: {INK}; font-weight: 600; }}
[data-testid="stMetric"] {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 14px; padding: 12px 16px; }}
[data-testid="stMetricValue"] {{ font-family: {MONO}; }}
[data-testid="stDataFrame"], [data-testid="stTable"] {{ border: 1px solid {BORDER}; border-radius: 12px; overflow: hidden; }}
[data-testid="stExpander"] details {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 12px; }}
.stTabs [data-baseweb="tab-list"] {{ gap: 6px; border-bottom: 1px solid {BORDER}; }}
.stTabs [data-baseweb="tab"] {{ background: transparent; border-radius: 10px 10px 0 0; padding: 8px 16px; font-weight: 600; }}
.stTabs [aria-selected="true"] {{ color: {ACCENT} !important; }}
.stTabs [data-baseweb="tab-highlight"] {{ background: {ACCENT}; }}
[data-testid="stPlotlyChart"] {{
  background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 16px; padding: 6px 8px; animation: rise .6s ease both;
}}
[data-testid="stSidebarNav"] a[aria-current="page"] {{ background: {ACCENT_SOFT}; }}
[data-testid="stSidebarNav"] a[aria-current="page"] span {{ color: {ACCENT}; font-weight: 700; }}
hr {{ border-color: {BORDER} !important; }}

@keyframes rise {{ from {{ opacity: 0; transform: translateY(10px); }} to {{ opacity: 1; transform: none; }} }}
@keyframes count {{ from {{ --num: 0; }} }}
@keyframes pulse {{
  0% {{ box-shadow: 0 0 0 0 rgba(200,255,61,.55); }}
  70% {{ box-shadow: 0 0 0 10px rgba(200,255,61,0); }}
  100% {{ box-shadow: 0 0 0 0 rgba(200,255,61,0); }}
}}
@media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; transition: none !important; }} }}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Componentes HTML
# ---------------------------------------------------------------------------
def _e(s) -> str:
    return html.escape(str(s))


def _label(s) -> str:
    """Escapa o texto e protege letras gregas do caixa-alta (ρ viraria Ρ, parecido com P)."""
    return re.sub(r"([α-ωΑ-Ω²]+)", r'<span style="text-transform:none">\1</span>', _e(s))


def hero(eyebrow: str, title_html: str, subtitle: str = "") -> None:
    st.markdown(
        f'<div class="hero"><span class="eyebrow">{_e(eyebrow)}</span><h1>{title_html}</h1>'
        f'{f"<p>{subtitle}</p>" if subtitle else ""}</div>',
        unsafe_allow_html=True,
    )


def kpis(cards: list[dict]) -> None:
    """cards: {label, value, sub?, accent?, count?(int → anima contagem)}"""
    parts = []
    for i, c in enumerate(cards):
        cls = "kpi accent" if c.get("accent") else "kpi"
        delay = f"animation-delay:{i * 70}ms"
        if isinstance(c.get("count"), int):
            value = f'<div class="value count" style="--num:{c["count"]};{delay}"></div>'
        else:
            size = " sm" if len(str(c["value"])) > 8 else ""
            value = f'<div class="value{size}">{_e(c["value"])}</div>'
        sub = f'<div class="sub">{_e(c["sub"])}</div>' if c.get("sub") else ""
        parts.append(f'<div class="{cls}" style="{delay}"><div class="label">{_label(c["label"])}</div>{value}{sub}</div>')
    st.markdown(f'<div class="kpi-grid">{"".join(parts)}</div>', unsafe_allow_html=True)


def section(number: str, title: str, hint: str = "") -> None:
    st.markdown(
        f'<div class="section"><span class="n">{_e(number)}</span><h3>{_e(title)}</h3>'
        f'{f"<span class=hint>{_e(hint)}</span>" if hint else ""}</div>',
        unsafe_allow_html=True,
    )


def panel(inner_html: str) -> None:
    st.markdown(f'<div class="panel">{inner_html}</div>', unsafe_allow_html=True)


def badge(text: str, kind: str = "ok") -> str:
    return f'<span class="badge {kind}">{_e(text)}</span>'
