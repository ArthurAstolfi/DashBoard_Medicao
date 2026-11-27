"""Gráficos Plotly do dashboard (tema escuro)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from . import config as C
from . import stats as S
from . import theme as T

SERIES = T.SERIES
DIVERGING5 = T.DIVERGING5


def wrap(label, width: int = 16) -> str:
    """Quebra rótulos longos em linhas (<br>) para não girarem na diagonal."""
    import textwrap

    text = str(C.EXP_SHORT.get(label, label))
    return "<br>".join(textwrap.wrap(text, width)) or text


def _layout(fig: go.Figure, height: int = 380, title: str | None = None, **kw) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=12, r=16, t=56 if title else 40, b=12),
        title=dict(text=title, font=dict(size=16, color=T.INK), x=0.01, y=0.97) if title else None,
        font=dict(family=T.FONT, color=T.INK, size=14),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        hoverlabel=dict(bgcolor=T.SURFACE_2, bordercolor=T.ACCENT_DIM, font=dict(family=T.FONT, color=T.INK)),
        legend=dict(orientation="h", yanchor="top", y=-0.12, xanchor="left", x=0, font=dict(color=T.INK2),
                    bgcolor="rgba(0,0,0,0)") if title else
               dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, font=dict(color=T.INK2),
                    bgcolor="rgba(0,0,0,0)"),
        transition=dict(duration=500, easing="cubic-in-out"),
        separators=",.",
        **kw,
    )
    fig.update_xaxes(gridcolor=T.GRID, zerolinecolor=T.BORDER, linecolor=T.BORDER, tickfont=dict(color=T.INK2),
                     title_font=dict(color=T.INK2), tickangle=0, automargin=True)
    fig.update_yaxes(gridcolor=T.GRID, zerolinecolor=T.BORDER, linecolor=T.BORDER, tickfont=dict(color=T.INK2),
                     title_font=dict(color=T.INK2))
    return fig


# ---------------------------------------------------------------------------
# Likert divergente
# ---------------------------------------------------------------------------
def likert_diverging(df: pd.DataFrame, items: dict[str, str], levels: list, level_labels: list[str]) -> go.Figure:
    """Barras divergentes: categoria neutra centrada em 0, negativas à esquerda."""
    k = len(levels)
    mid = k // 2 if k % 2 else None
    rows = []
    for col, label in items.items():
        s = df[col].replace("", np.nan).dropna()
        n = len(s)
        pct = [(s == lv).sum() / n * 100 if n else 0 for lv in levels]
        cnt = [int((s == lv).sum()) for lv in levels]
        rows.append((label, pct, cnt, n))
    rows.sort(key=lambda r: sum(r[1][(mid + 1 if mid is not None else k // 2):]))

    fig = go.Figure()
    labels = [r[0] for r in rows]
    for j, lv_label in enumerate(level_labels):
        x, base = [], []
        for _, pct, _, _ in rows:
            neg = sum(pct[:mid]) if mid is not None else sum(pct[: k // 2])
            half_mid = pct[mid] / 2 if mid is not None else 0
            base.append(-neg - half_mid + sum(pct[:j]))
            x.append(pct[j])
        fig.add_trace(
            go.Bar(
                y=labels, x=x, base=base, orientation="h", name=lv_label,
                marker=dict(color=DIVERGING5[j] if k == 5 else None, line=dict(color=T.SURFACE, width=2)),
                text=[f"{v:.0f}%" if v >= 9 else "" for v in x], textposition="inside", insidetextanchor="middle",
                textfont=dict(color=T.BG if j == 4 else T.INK, size=11, family=T.MONO),
                customdata=np.array([[r[2][j], r[3]] for r in rows]),
                hovertemplate="<b>%{y}</b><br>" + lv_label + ": %{x:.1f}% (%{customdata[0]} de %{customdata[1]})<extra></extra>",
            )
        )
    fig.add_vline(x=0, line=dict(color=T.LINE, width=1, dash="dot"))
    fig.update_layout(barmode="overlay", bargap=0.3)
    fig.update_xaxes(range=[-104, 104], title=None, zeroline=False,
                     tickvals=[-100, -50, 0, 50, 100], ticktext=["100%", "50%", "0", "50%", "100%"])
    fig.update_yaxes(title=None, automargin=True, showgrid=False)
    return _layout(fig, height=120 + 58 * len(items))


# ---------------------------------------------------------------------------
# Perfil
# ---------------------------------------------------------------------------
def category_bars(s: pd.Series, order: list[str] | None = None, title: str | None = None,
                  color: str = T.ACCENT) -> go.Figure:
    counts = s[s != ""].value_counts()
    if order:
        counts = counts.reindex([o for o in order if o in counts.index] + [i for i in counts.index if i not in order])
        counts = counts.iloc[::-1]
    else:
        counts = counts.sort_values()
    n = counts.sum()
    top = counts.max() if len(counts) else 0
    colors = [color if v == top else T.ACCENT_DIM for v in counts.values]
    short = [wrap(lbl, 24) for lbl in counts.index.astype(str)]
    fig = go.Figure(
        go.Bar(
            y=short, x=counts.values, orientation="h",
            marker=dict(color=colors, cornerradius=6),
            text=[f"{v} · {v / n:.0%}" for v in counts.values], textposition="outside",
            textfont=dict(color=T.INK2, family=T.MONO, size=12),
            customdata=counts.index, cliponaxis=False,
            hovertemplate="%{customdata}: %{x} respostas<extra></extra>",
        )
    )
    fig.update_xaxes(visible=False, range=[0, top * 1.6 if top else 1])
    fig.update_yaxes(automargin=True, showgrid=False)
    return _layout(fig, height=90 + 44 * max(len(counts), 2), title=title)


def timeline(coded: pd.DataFrame) -> go.Figure:
    d = coded[["timestamp"]].dropna().sort_values("timestamp").copy()
    d["acumulado"] = np.arange(1, len(d) + 1)
    fig = go.Figure()
    fig.add_scatter(x=d["timestamp"], y=d["acumulado"], mode="lines", name="acumulado", line=dict(color=T.ACCENT, width=3, shape="hv"),
                    fill="tozeroy", fillcolor="rgba(200,255,61,0.08)",
                    hovertemplate="%{x|%d/%m %H:%M}<br>%{y} respostas acumuladas<extra></extra>")
    fig.add_scatter(x=[d["timestamp"].iloc[-1]], y=[d["acumulado"].iloc[-1]], mode="markers+text", showlegend=False,
                    marker=dict(size=12, color=T.ACCENT, line=dict(color=T.BG, width=3)),
                    text=[f"{len(d)} respostas"], textposition="top left", textfont=dict(color=T.ACCENT, family=T.MONO, size=16),
                    hoverinfo="skip")
    fig.update_layout(yaxis=dict(title="respostas acumuladas", rangemode="tozero"), showlegend=False)
    pad = (d["timestamp"].max() - d["timestamp"].min()) * 0.08
    fig.update_xaxes(tickformat="%d/%m", dtick=86400000, showgrid=False,
                     range=[d["timestamp"].min() - pad / 4, d["timestamp"].max() + pad])
    return _layout(fig, height=340)


def donut(s: pd.Series, order: list[str], title: str | None = None) -> go.Figure:
    counts = s[s != ""].value_counts().reindex([o for o in order if (s == o).any()])
    colors = SERIES[: len(counts)]
    missing = int((s == "").sum() + s.isna().sum())
    if missing:  # quem não respondeu entra como fatia própria, para o total bater com a amostra
        counts = pd.concat([counts, pd.Series({"Não informado": missing})])
        colors = colors + [T.LINE]
    fig = go.Figure(
        go.Pie(
            labels=[str(l).replace("Desenvolvedor(a)", "Dev.") for l in counts.index], values=counts.values, hole=0.62, sort=False, direction="clockwise",
            marker=dict(colors=colors, line=dict(color=T.SURFACE, width=3)),
            textinfo="percent", textposition="inside", insidetextorientation="horizontal",
            textfont=dict(family=T.MONO, color=T.BG, size=13),
            hovertemplate="<b>%{label}</b><br>%{value} respostas · %{percent}<extra></extra>", pull=[0.03] + [0] * (len(counts) - 1),
        )
    )
    fig.add_annotation(text=f"<b>{int(counts.sum())}</b><br><span style='font-size:12px;color:{T.INK2}'>respostas</span>",
                       x=0.5, y=0.5, showarrow=False, font=dict(size=30, color=T.INK, family=T.MONO))
    _layout(fig, height=400, title=title)
    fig.update_layout(legend=dict(orientation="v", x=1.02, y=0.5, yanchor="middle", xanchor="left",
                                  font=dict(color=T.INK2)), margin=dict(l=12, r=12, t=56, b=12),
                      # fatia pequena demais para o rótulo: esconde o % (continua no hover) em vez de jogá-lo para fora
                      uniformtext=dict(minsize=11, mode="hide"))
    return fig


def ci_forest(rows: list[tuple[str, float, tuple[float, float] | None, float]], xlabel: str = "ρ de Spearman") -> go.Figure:
    """rows: (rótulo, estimativa, (lo, hi), p). Ponto + IC 95%; linha de referência em 0."""
    rows = rows[::-1]
    fig = go.Figure()
    for i, (label, est, ci, p) in enumerate(rows):
        sig = np.isfinite(p) and ci is not None and (ci[0] > 0 or ci[1] < 0)
        col = T.ACCENT if sig else T.INK2
        if ci is not None and np.isfinite(ci[0]):
            fig.add_scatter(x=[ci[0], ci[1]], y=[label, label], mode="lines", line=dict(color=col, width=3),
                            showlegend=False, hoverinfo="skip")
        fig.add_scatter(x=[est], y=[label], mode="markers+text", showlegend=False,
                        marker=dict(size=14, color=col, line=dict(color=T.BG, width=3), symbol="diamond"), cliponaxis=False,
                        text=[f"  {est:.2f}".replace(".", ",")], textposition="top center",
                        textfont=dict(family=T.MONO, color=col, size=12),
                        hovertemplate=f"<b>{label}</b><br>ρ = {est:.3f}<br>IC95% [{ci[0]:.2f}; {ci[1]:.2f}]<br>p = {p:.4f}<extra></extra>"
                        if ci else None)
    fig.add_vline(x=0, line=dict(color=T.LINE, width=1, dash="dot"))
    fig.update_xaxes(title=xlabel, range=[-1, 1], zeroline=False)
    fig.update_yaxes(showgrid=False, automargin=True, range=[-0.6, len(rows) - 0.3])
    return _layout(fig, height=120 + 66 * len(rows))


def multiselect_bars(df: pd.DataFrame) -> go.Figure:
    from .data import _slug

    n = len(df)
    rows = []
    for uso in C.IA_USOS:
        k = int(df["uso_" + _slug(uso)].sum())
        p, moe, _ = S.proportion_ci(k, n)
        rows.append((uso, p * 100, moe * 100, k))
    rows.sort(key=lambda r: r[1])
    fig = go.Figure(
        go.Bar(
            y=[r[0] for r in rows], x=[r[1] for r in rows], orientation="h",
            marker=dict(color=[T.ACCENT if r == rows[-1] else T.ACCENT_DIM for r in rows], cornerradius=6),
            error_x=dict(type="data", array=[r[2] for r in rows], color=T.INK2, thickness=1.5, width=5),
            customdata=[[r[3], r[2]] for r in rows],
            hovertemplate="%{y}<br>%{x:.0f}% (%{customdata[0]} de " + str(n) + ") ± %{customdata[1]:.0f} p.p.<extra></extra>",
        )
    )
    fig.update_xaxes(ticksuffix="%", range=[0, 112], title="% dos respondentes · barra de erro = margem de erro 95%")
    fig.update_yaxes(automargin=True, showgrid=False)
    return _layout(fig, height=380)


# ---------------------------------------------------------------------------
# Questões de pesquisa
# ---------------------------------------------------------------------------
def scatter_jitter(df: pd.DataFrame, x: str, y: str, xlabel: str, ylabel: str, color_by: str | None = None,
                   order: list | None = None) -> go.Figure:
    d = df[[x, y] + ([color_by] if color_by else [])].dropna()
    rng = np.random.default_rng(0)
    d = d.assign(jx=d[x] + rng.uniform(-0.07, 0.07, len(d)), jy=d[y] + rng.uniform(-0.07, 0.07, len(d)))
    fig = go.Figure()
    groups = [(None, d)] if not color_by else [
        (g, d[d[color_by] == g]) for g in (order or sorted(d[color_by].unique()))
        if g in set(d[color_by])
    ]
    for i, (g, part) in enumerate(groups):
        name = C.EXP_SHORT.get(g, g) if g else "respondente"
        fig.add_scatter(
            x=part["jx"], y=part["jy"], mode="markers", name=name,
            marker=dict(size=12, color=SERIES[i % len(SERIES)], opacity=0.85, line=dict(color=T.BG, width=2)),
            customdata=part[[x, y]].to_numpy(),
            hovertemplate=f"<b>{name}</b><br>{xlabel}: %{{customdata[0]:.2f}}<br>{ylabel}: %{{customdata[1]:.2f}}<extra></extra>",
        )
    if len(d) >= 3 and d[x].nunique() > 1:
        b, a = np.polyfit(d[x], d[y], 1)
        xs = np.linspace(d[x].min(), d[x].max(), 20)
        fig.add_scatter(x=xs, y=a + b * xs, mode="lines", line=dict(color=T.INK, width=2, dash="dash"),
                        name="tendência (visual)", hoverinfo="skip")
    fig.update_xaxes(title=xlabel, range=[0.8, 5.3])
    fig.update_yaxes(title=ylabel, range=[0.8, 5.3])
    return _layout(fig, height=440)


def box_by_group(df: pd.DataFrame, y: str, group: str, order: list, ylabel: str, labels: dict | None = None) -> go.Figure:
    fig = go.Figure()
    present = [g for g in order if g in set(df[group])]
    for i, g in enumerate(present):
        vals = df.loc[df[group] == g, y].dropna()
        name = (labels or {}).get(g, C.EXP_SHORT.get(g, g) if isinstance(g, str) else g)
        col = SERIES[i % len(SERIES)]
        fig.add_box(
            y=vals, name=f"{wrap(name)}<br><span style='font-size:11px;color:{T.INK3}'>n={len(vals)}</span>",
            boxpoints="all", jitter=0.45, pointpos=0, boxmean=True,
            marker=dict(color=col, size=9, opacity=0.8, line=dict(color=T.BG, width=1.5)),
            line=dict(color=col, width=2), fillcolor="rgba(255,255,255,0.03)",
            hovertemplate="%{y:.2f}<extra>" + str(name) + "</extra>",
        )
    fig.update_yaxes(title=ylabel, range=[0.8, 5.4])
    fig.update_xaxes(showgrid=False)
    fig.update_layout(showlegend=False)
    return _layout(fig, height=440)


def crosstab_heatmap(table: pd.DataFrame, xlabel: str, ylabel: str, min_cell: int = C.MIN_CELL) -> go.Figure:
    """Células com menos de `min_cell` respondentes aparecem como "<5" (seção 6.4)."""
    z = table.to_numpy()
    txt = np.where((z > 0) & (z < min_cell), f"<{min_cell}", z.astype(str))
    fig = go.Figure(
        go.Heatmap(
            z=np.where((z > 0) & (z < min_cell), min_cell / 2, z), x=[wrap(c, 14) for c in table.columns.astype(str)],
            y=[wrap(r, 22) for r in table.index.astype(str)],
            colorscale=[[0, T.SURFACE_2], [0.5, T.ACCENT_DIM], [1, T.ACCENT]],
            text=txt, texttemplate="%{text}", textfont=dict(family=T.MONO, size=14),
            hovertemplate=f"{ylabel}: %{{y}}<br>{xlabel}: %{{x}}<br>%{{text}} respostas<extra></extra>",
            xgap=3, ygap=3, showscale=False,
        )
    )
    fig.update_xaxes(title=xlabel, showgrid=False, automargin=True)
    fig.update_yaxes(title=ylabel, showgrid=False, automargin=True)
    return _layout(fig, height=140 + 50 * len(table.index))


# ---------------------------------------------------------------------------
# Confiabilidade
# ---------------------------------------------------------------------------
def alpha_gauge(alpha: float, lo: float, hi: float) -> go.Figure:
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number", value=alpha if np.isfinite(alpha) else 0,
            number=dict(valueformat=".3f", font=dict(family=T.MONO, size=44, color=T.ACCENT if alpha >= 0.7 else "#facc15")),
            gauge=dict(
                axis=dict(range=[0, 1], tickvals=[0, 0.5, 0.6, 0.7, 0.8, 0.9, 1], tickfont=dict(color=T.INK2, size=11)),
                bar=dict(color=T.ACCENT if alpha >= 0.7 else "#facc15", thickness=0.28),
                bgcolor=T.SURFACE_2, borderwidth=0,
                steps=[
                    dict(range=[0, 0.6], color="#1b1e23"),
                    dict(range=[0.6, 0.7], color="#23262c"),
                    dict(range=[0.7, 1], color="#2a2f22"),
                ],
                threshold=dict(line=dict(color=T.INK, width=2), thickness=0.8, value=0.7),
            ),
        )
    )
    return _layout(fig, height=250)


def corr_heatmap(items: pd.DataFrame, labels: list[str], codes: list[str]) -> go.Figure:
    """Códigos curtos no eixo X (evita rótulos encavalados) e código + texto no eixo Y."""
    r = items.corr(method="spearman")
    fig = go.Figure(
        go.Heatmap(
            z=r.to_numpy(), x=codes, y=[f"<b>{c}</b> · {wrap(l, 30)}" for c, l in zip(codes, labels)], zmin=-1, zmax=1,
            colorscale=[[0, "#ff4d78"], [0.5, T.SURFACE_2], [1, T.ACCENT]],
            texttemplate="%{z:.2f}", textfont=dict(family=T.MONO),
            customdata=np.array([[f"{labels[i]} × {labels[j]}" for j in range(len(labels))] for i in range(len(labels))]),
            hovertemplate="%{customdata}<br>ρ = %{z:.2f}<extra></extra>", xgap=3, ygap=3,
            colorbar=dict(title="ρ", tickfont=dict(color=T.INK2), thickness=10),
        )
    )
    fig.update_xaxes(tickangle=0, showgrid=False, side="bottom")
    fig.update_yaxes(automargin=True, autorange="reversed", showgrid=False)
    return _layout(fig, height=160 + 64 * len(labels))
