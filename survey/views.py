"""Páginas do dashboard (Streamlit)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from . import analysis as A
from . import charts as G
from . import config as C
from . import stats as S
from . import theme as T
from .data import ROOT, Dataset

PLOTLY_CFG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}
PLANNED_START, PLANNED_END = pd.Timestamp("2026-11-14"), pd.Timestamp("2026-11-24 23:59:59")


@dataclass
class Context:
    ds: Dataset
    df: pd.DataFrame  # respostas válidas após filtros
    filters: list[str]


# ---------------------------------------------------------------------------
# Formatação (pt-BR)
# ---------------------------------------------------------------------------
def num(x: float | None, d: int = 2) -> str:
    if x is None or not np.isfinite(x):
        return "—"
    return f"{x:.{d}f}".replace(".", ",")


def pval(p: float | None) -> str:
    if p is None or not np.isfinite(p):
        return "—"
    return "< 0,001" if p < 0.001 else num(p, 3)


def pct(x: float | None, d: int = 1) -> str:
    return "—" if x is None or not np.isfinite(x) else num(x * 100, d) + "%"


def pp(x: float | None, d: int = 1) -> str:
    return "—" if x is None or not np.isfinite(x) else "±" + num(x * 100, d) + " p.p."


def ci(t, d: int = 2, as_pct: bool = False) -> str:
    if t is None or not np.isfinite(t[0]):
        return "—"
    f = (lambda v: pct(v, 1)) if as_pct else (lambda v: num(v, d))
    return f"[{f(t[0])}; {f(t[1])}]"


def chart(fig, key: str | None = None):
    st.plotly_chart(fig, width="stretch", config=PLOTLY_CFG, key=key)


def short(v: str) -> str:
    return C.EXP_SHORT.get(v, v)


@st.cache_data(show_spinner="Rodando o plano de análise (bootstrap com 10.000 reamostragens)…")
def run_plan(df: pd.DataFrame, strata: tuple[str, ...]) -> A.Plan:
    return A.run_plan(df, list(strata))


def guard(ctx: Context) -> bool:
    """Mostra o aviso de filtro; bloqueia recortes com menos de 5 pessoas (seção 6.4)."""
    if ctx.filters:
        st.markdown(
            f'<div class="verdict mid">🔎 <b>Filtro ativo</b> · {" · ".join(ctx.filters)} → '
            f'<b class="mono">n = {len(ctx.df)}</b>. Recortes filtrados são exploratórios.</div>',
            unsafe_allow_html=True,
        )
        if len(ctx.df) < C.MIN_CELL:
            st.info(f"Recortes com menos de {C.MIN_CELL} respondentes não são exibidos (seção 6.4 do protocolo).")
            return False
    return True


def answered(df: pd.DataFrame) -> int:
    return int(df["DP"].notna().sum())


def verdict(html: str, kind: str = ""):
    st.markdown(f'<div class="verdict {kind}">{html}</div>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# 1. Visão geral
# ---------------------------------------------------------------------------
def page_overview(ctx: Context):
    ds, df = ctx.ds, ctx.df
    T.hero("Survey pré-registrado · Medição e Experimentação em ES · 2º/2026", "IA &amp; <em>Design Patterns</em>")
    if not guard(ctx):
        return

    n_raw, n_disc, n_valid = len(ds.raw), len(ds.discards), len(ds.valid)
    start, end = ds.coded["timestamp"].min(), ds.coded["timestamp"].max()
    T.kpis(
        [
            {"label": "Respostas recebidas", "count": n_raw, "sub": f"{start:%d/%m} → {end:%d/%m/%Y}"},
            {"label": "Descartadas", "count": n_disc, "sub": "ver log em Dados" if n_disc else "nenhuma exclusão"},
            {"label": "Válidas", "count": n_valid, "accent": True, "sub": "meta do protocolo: 50"},
            {"label": "No recorte atual", "count": len(df), "sub": "com filtros" if ctx.filters else "sem filtros"},
            {"label": "Margem de erro", "value": pp(S.margin_of_error(len(df)), 1), "sub": "95% · pior caso p = 0,5"},
        ]
    )

    T.section("01", "Coleta ao longo do tempo",
              f"planejado {PLANNED_START:%d/%m}–{PLANNED_END:%d/%m} · realizado {start:%d/%m}–{end:%d/%m}")
    left, right = st.columns([2.2, 1])
    with left:
        chart(G.timeline(ds.coded))
    with right:
        chart(G.category_bars(df["canal_g"], ds.orders["canal_g"], "Canal de origem"))

    T.section("02", "Quem respondeu", f"categorias com menos de {C.MIN_CELL} pessoas são agrupadas")
    left, right = st.columns([1.25, 1])
    with left:
        segs = {"exp": "Experiência", "cargo_g": "Situação", "porte_g": "Porte", "lang_g": "Linguagem"}
        dim = st.pills("Dimensão", list(segs), format_func=segs.get, default="exp",
                                   label_visibility="collapsed", key="ov_dim") or "exp"
        chart(G.category_bars(df[dim], ds.orders[dim]), key=f"ov_{dim}")
    with right:
        chart(G.donut(df["cargo_g"], ds.orders["cargo_g"], "Situação atual"))

    T.section("03", "Para que usam assistentes de IA", "múltipla escolha · uso descritivo · barra = margem de erro")
    left, right = st.columns([2.2, 1])
    with left:
        chart(G.multiselect_bars(df[df["ia_usos"] != ""]))
    with right:
        chart(G.category_bars(df["ia_freq"], C.IA_FREQ_ORDER, "Frequência de uso de IA"))


# ---------------------------------------------------------------------------
# 2. Likert
# ---------------------------------------------------------------------------
def page_likert(ctx: Context):
    ds, df = ctx.ds, ctx.df
    T.hero("QP1 · Descritiva", "Itens em escala <em>Likert</em>")
    if not guard(ctx):
        return

    dp_items = {i: C.ITEM_LABELS[i] for i in C.CONSTRUCTS["DP"]["itens"]}
    dp_items["dp5"] = "Escrevo código SEM pensar em patterns<br><i>(invertido: à esquerda = mais patterns)</i>"
    T.section("DP", "Aplicação de design patterns", "respostas originais, antes da inversão")
    chart(G.likert_diverging(df, dp_items, C.FREQ5, C.FREQ5))

    T.section("IA", "“Assistentes de IA fazem parte da minha rotina”", "concordância 1–5")
    chart(G.likert_diverging(df, {"ia_rotina_n": C.ITEM_LABELS["ia_rotina"]}, [1, 2, 3, 4, 5],
                             list(C.LIKERT5_LABELS.values())))

    _likert_ia_pct(ctx, dp_items)

    T.section("⇄", "Comparar um item entre segmentos", f"grupos com menos de {C.MIN_CELL} pessoas são ocultados")
    c1, c2 = st.columns([1.3, 2])
    item = c1.selectbox("Item", list(dp_items) + ["ia_rotina_n"],
                        format_func=lambda i: C.ITEM_LABELS.get(i.removesuffix("_n"), i))
    with c2:
        seg = st.pills("Segmento", list(C.SEGMENTS), format_func=lambda s: C.SEGMENTS[s]["rotulo"],
                                   default="exp_estrato", key="lk_seg") or "exp_estrato"
    wide, labels = pd.DataFrame(index=df.index), {}
    for g in [o for o in ds.orders[seg] if o in set(df[seg])]:
        col = f"__{g}"
        wide[col] = df[item].where(df[seg] == g)
        k = int(wide[col].replace("", np.nan).notna().sum())
        if k >= C.MIN_CELL:
            labels[col] = f"{short(g)} (n={k})"
    if item == "ia_rotina_n":
        chart(G.likert_diverging(wide, labels, [1, 2, 3, 4, 5], list(C.LIKERT5_LABELS.values())))
    else:
        chart(G.likert_diverging(wide, labels, C.FREQ5, C.FREQ5))

    st.caption("O item “Escrevo código SEM pensar em patterns” é mostrado com as respostas originais: nele, responder "
               "Nunca/Raramente indica MAIS uso de patterns, por isso ele é recodificado como 6 − x no escore. "
               "A pergunta de atenção não entra em nenhum escore. Escala de concordância (1–5) no item de IA: "
               "à esquerda discordância, à direita concordância.")


def _likert_ia_pct(ctx: Context, dp_items: dict[str, str]):
    """Parte das tarefas feitas com IA × aplicação de design patterns."""
    ds, df = ctx.ds, ctx.df
    T.section("IA × DP", "Parte das tarefas com IA × uso de design patterns",
              f"faixas com menos de {C.MIN_CELL} pessoas são agregadas à vizinha")
    order = [g for g in ds.orders["ia_pct_g"] if g in set(df["ia_pct_g"])]
    if not order:
        st.info("Sem respostas sobre a parte das tarefas feita com IA nos filtros atuais.")
        return

    item = st.selectbox("Item de patterns", list(dp_items),
                        format_func=lambda i: C.ITEM_LABELS[i], key="lk_iapct_item")
    wide, labels = pd.DataFrame(index=df.index), {}
    for g in order:
        col = f"__{g}"
        wide[col] = df[item].where(df["ia_pct_g"] == g)
        k = int(wide[col].replace("", np.nan).notna().sum())
        if k >= C.MIN_CELL:
            labels[col] = f"IA em {g} das tarefas (n={k})"
    left, right = st.columns([1.4, 1])
    with left:
        chart(G.likert_diverging(wide, labels, C.FREQ5, C.FREQ5), key="lk_iapct_div")
        st.caption("Distribuição das respostas ao item escolhido em cada faixa de uso de IA. "
                   + ("No item invertido, à esquerda = mais patterns." if item in C.REVERSED_ITEMS else ""))
    with right:
        chart(G.box_by_group(df, "DP", "ia_pct_g", order, "Escore de patterns (1–5)"), key="lk_iapct_box")
        st.caption("Escore de patterns (média dos 5 itens, DP5 já invertido) por faixa. Losango = média.")

    if answered(df) >= 5:
        rc = run_plan(df, tuple(ds.orders["exp_estrato"])).complementares["pct"]
        sig = bool(np.isfinite(rc.p_ajustado) and rc.p_ajustado < C.ALPHA)
        verdict(
            f"Correlação de Spearman entre a parte das tarefas com IA e o escore de patterns: "
            f"ρ = <b class='mono'>{num(rc.efeito)}</b> (efeito {rc.efeito_interp}), IC95% {ci(rc.efeito_ic)}, "
            f"p ajustado (Holm) = {pval(rc.p_ajustado)}, n = {rc.n}. "
            + ("A associação é estatisticamente significativa." if sig else
               "A associação não é estatisticamente significativa.")
            + " É uma análise complementar da QP2 e, por ser survey transversal, indica associação, não causa.",
            "" if sig else "neutral")


# ---------------------------------------------------------------------------
# 3. Questões de pesquisa
# ---------------------------------------------------------------------------
def page_questions(ctx: Context):
    ds, df = ctx.ds, ctx.df
    T.hero("Inferência · seção 5.3", "Questões de <em>pesquisa</em>")
    if not guard(ctx):
        return
    if answered(df) < 5:
        st.info("Poucas respostas com os filtros atuais para executar os testes.")
        return

    plan = run_plan(df, tuple(ds.orders["exp_estrato"]))
    r = plan.principal
    sig = bool(np.isfinite(r.p) and r.p < C.ALPHA)
    T.kpis([
        {"label": "QP2 · ρ principal", "value": num(r.efeito), "sub": f"IC95% {ci(r.efeito_ic)}", "accent": sig},
        {"label": "QP2 · p-valor", "value": pval(r.p), "sub": "teste principal · sem correção", "accent": sig},
        {"label": "QP3 · Kruskal-Wallis", "value": pval(plan.kruskal.p), "sub": f"p Holm {pval(plan.kruskal.p_ajustado)}"},
        {"label": "Escore de patterns", "value": num(df["DP"].median()), "sub": f"mediana · n = {answered(df)}"},
    ])

    tabs = st.tabs(["QP1 · Descritiva", "QP2 · Associação", "QP3 · Experiência", "Família (Holm)", "Contingências"])
    with tabs[0]:
        _qp1(df)
    with tabs[1]:
        _qp2(df, plan, ds.orders)
    with tabs[2]:
        _qp3(df, plan)
    with tabs[3]:
        _family(plan)
    with tabs[4]:
        _contingencies(plan)


def _qp_head(qid: str):
    st.markdown(f'<div class="qp-head"><span class="id">{qid}</span><span class="q">{C.RESEARCH_QUESTIONS[qid]}</span></div>',
                unsafe_allow_html=True)


def _qp1(df: pd.DataFrame):
    _qp_head("QP1")
    d = A.describe_qp1(df)
    e = d["escore"]
    daily = d["ia"].loc[d["ia"]["categoria"].isin(["Diariamente", "Várias vezes ao dia"]), "%"].sum()
    T.kpis([
        {"label": "Escore de patterns", "value": num(e["mediana"]), "sub": f"mediana · IQR {num(e['Q1'])}–{num(e['Q3'])}"},
        {"label": f"Escore ≥ {num(C.HIGH_THRESHOLD, 1)}", "value": pct(e["p_alto"]),
         "sub": f"Wilson {ci(e['IC95% Wilson'], as_pct=True)}", "accent": True},
        {"label": "Margem de erro", "value": pp(e["margem de erro"]), "sub": f"n = {e['n']}"},
        {"label": "Usa IA diariamente ou mais", "value": pct(daily), "sub": "frequência de uso de IA"},
    ])
    left, right = st.columns([1, 1.3])
    with left:
        T.section("A", "Frequência de uso de IA", "IC 95% de Wilson")
        ia = d["ia"].copy()
        ia["%"] = ia["%"].map(pct)
        ia["IC95% Wilson"] = ia["IC95% Wilson"].map(lambda t: ci(t, as_pct=True))
        ia["margem de erro"] = ia["margem de erro"].map(pp)
        st.dataframe(ia, hide_index=True, width="stretch")
    with right:
        T.section("B", "Itens de patterns", "respostas originais · DP5 é o item invertido")
        it = d["itens"].copy()
        it["% Freq.+Sempre"] = it["% Freq.+Sempre"].map(pct)
        it["IC95% Wilson"] = it["IC95% Wilson"].map(lambda t: ci(t, as_pct=True))
        st.dataframe(it, hide_index=True, width="stretch",
                     column_config={"mediana": st.column_config.NumberColumn(format="%.1f"),
                                    "IQR": st.column_config.NumberColumn(format="%.1f")})
    verdict(
        f"Na amostra, <b>{pct(daily, 0)}</b> usam IA diariamente ou mais, e <b>{pct(e['p_alto'], 0)}</b> têm escore de "
        f"patterns ≥ 4 (IC95% de Wilson {ci(e['IC95% Wilson'], as_pct=True)}). Por ser amostra por conveniência, "
        "os números descrevem esta amostra e não são generalizados.", "neutral")


def _qp2(df: pd.DataFrame, plan: A.Plan, orders: dict):
    _qp_head("QP2")
    r = plan.principal
    sig = bool(np.isfinite(r.p) and r.p < C.ALPHA)
    T.kpis([
        {"label": "Teste principal", "value": "Spearman", "sub": "bilateral · α = 0,05 · empates tratados"},
        {"label": "ρ", "value": num(r.efeito), "sub": f"efeito {r.efeito_interp}", "accent": sig},
        {"label": "IC 95% (bootstrap)", "value": ci(r.efeito_ic), "sub": f"{C.BOOTSTRAP_N:,} reamostragens".replace(",", ".")},
        {"label": "p-valor", "value": pval(r.p), "sub": "único teste principal · sem correção"},
        {"label": "Margem de erro", "value": pp(S.margin_of_error(r.n)), "sub": f"n = {r.n}"},
    ])
    left, right = st.columns([1.3, 1])
    with left:
        chart(G.box_by_group(df, "DP", "ia_freq", C.IA_FREQ_ORDER, "Escore de patterns (1–5)"), key="qp2_box")
        st.caption("Escore de patterns por categoria de frequência de uso de IA (medida principal, seção 5.1).")
    with right:
        rows = [("Principal · frequência de uso", r.efeito, r.efeito_ic, r.p)]
        for k, lab in (("pct", "Compl. · parte das tarefas"), ("rotina", "Compl. · faz parte da rotina")):
            rc = plan.complementares[k]
            rows.append((lab, rc.efeito, rc.efeito_ic, rc.p_ajustado))
        chart(G.ci_forest(rows), key="qp2_forest")
        st.caption("ρ e IC 95% por bootstrap. Em destaque: IC que não cruza o zero. "
                   "Nas complementares, o p do tooltip já é o ajustado por Holm.")

    if sig:
        verdict(
            f"<b>Rejeita-se H₀.</b> Há associação monotônica positiva entre a frequência de uso de IA e o escore de patterns "
            f"(ρ = <b class='mono'>{num(r.efeito)}</b>, IC95% {ci(r.efeito_ic)}, p = {pval(r.p)}, n = {r.n}). "
            f"O efeito é {r.efeito_interp}, e o IC largo mostra que a força real pode ir de quase nula a moderada. "
            "Por ser um survey transversal, é associação percebida, não causa.")
    else:
        verdict(f"<b>Não se rejeita H₀</b> (ρ = {num(r.efeito)}, IC95% {ci(r.efeito_ic)}, p = {pval(r.p)}).", "neutral")

    rc, rp = plan.complementares["rotina"], plan.complementares["pct"]
    st.markdown(
        f'<p class="muted"><b>Complementares (Holm):</b> “faz parte da rotina” × escore: ρ = {num(rc.efeito)}, '
        f'p ajustado = {pval(rc.p_ajustado)} · parte das tarefas × escore: ρ = {num(rp.efeito)}, '
        f'p ajustado = {pval(rp.p_ajustado)}.</p>',
        unsafe_allow_html=True,
    )
    with st.expander("Dispersão: frequência de uso de IA × escore de patterns"):
        opts = {"": "Sem cor", "exp_estrato": "Experiência (estrato)", "porte_g": "Porte"}
        color_by = st.pills("Colorir por", list(opts), format_func=opts.get, default="", key="qp2_color")
        chart(G.scatter_jitter(df, "ia_freq_n", "DP", "Frequência de uso de IA (codificada)", "Escore de patterns",
                               color_by or None, orders.get(color_by) if color_by else None), key=f"qp2_sc_{color_by}")


def _qp3(df: pd.DataFrame, plan: A.Plan):
    _qp_head("QP3")
    kw = plan.kruskal
    T.kpis([
        {"label": "Kruskal-Wallis · H", "value": num(kw.estatistica), "sub": f"{len(plan.strata_order)} estratos"},
        {"label": "p (bruto)", "value": pval(kw.p)},
        {"label": "p (Holm)", "value": pval(kw.p_ajustado), "accent": bool((kw.p_ajustado or 1) < C.ALPHA)},
        {"label": "ε²", "value": num(kw.efeito, 3), "sub": "(H − k + 1) / (n − k)"},
        {"label": "Margem de erro", "value": pp(S.margin_of_error(kw.n)), "sub": f"n = {kw.n}"},
    ])
    left, right = st.columns([1.3, 1])
    with left:
        T.section("a", "Escore de patterns por estrato de experiência")
        chart(G.box_by_group(df, "DP", "exp_estrato", plan.strata_order, "Escore de patterns (1–5)"), key="qp3_box")
    with right:
        T.section("b", "Uso de IA × patterns em cada estrato", "exploratória")
        rows = [(f"{g} (n={r.n})", r.efeito, r.efeito_ic, r.p_ajustado) for g, r in plan.por_estrato.items()]
        chart(G.ci_forest(rows), key="qp3_forest")

    if (kw.p_ajustado or 1) < C.ALPHA:
        verdict(f"<b>O escore de patterns difere entre os estratos</b> (H = {num(kw.estatistica)}, "
                f"p Holm = {pval(kw.p_ajustado)}).")
        if kw.posthoc is not None:
            st.dataframe(kw.posthoc.round(4), hide_index=True, width="stretch")
    else:
        verdict(
            f"<b>(a) Não se rejeita H₀</b>: não há evidência de diferença no escore de patterns entre os estratos "
            f"(H = {num(kw.estatistica)}, p = {pval(kw.p)}, p Holm = {pval(kw.p_ajustado)}, ε² = {num(kw.efeito, 3)}). "
            "Como o Kruskal-Wallis não foi significativo, as comparações de Dunn não se aplicam. "
            "<b>(b)</b> Os ρ por estrato têm ICs que se sobrepõem e cruzam o zero (n pequeno por estrato): "
            "não há indício de que a associação mude com a experiência.", "neutral")
    if kw.detalhes is not None:
        with st.expander("Estatística descritiva por estrato"):
            st.dataframe(kw.detalhes.round(3), hide_index=True, width="stretch")
    st.caption("Estratos planejados: menos de 3 anos · 3 a 5 anos · mais de 5 anos. Pela regra da seção 5.5, "
               f"estratos com menos de {C.MIN_STRATUM} respostas são agregados ao vizinho.")


def _family(plan: A.Plan):
    T.section("Σ", "Família secundária: correção de Holm (α = 0,05)", f"{len(plan.familia)} testes")
    f = plan.familia.copy()
    f["efeito"] = f["efeito"].map(lambda v: num(v, 3))
    f["IC95%"] = f["IC95%"].map(lambda t: ci(t) if t else "—")
    f["p"] = f["p"].map(pval)
    f["p (Holm)"] = f["p (Holm)"].map(pval)
    st.dataframe(f, hide_index=True, width="stretch")
    st.caption("A QP2 principal não entra na família. As comparações de Dunn, quando existem, têm correção de Holm própria. "
               f"O protocolo previa 6 testes (3 estratos); com a agregação de estratos, a família tem {len(plan.familia)}.")
    T.panel(
        "<h4>Como ler os tamanhos de efeito</h4><ul>"
        "<li><b>ρ de Spearman / correlação bisserial por postos:</b> |r| &lt; 0,1 desprezível · &lt; 0,3 pequeno · "
        "&lt; 0,5 médio · ≥ 0,5 grande</li>"
        "<li><b>ε² (Kruskal-Wallis):</b> (H − k + 1)/(n − k); &lt; 0,01 desprezível · &lt; 0,08 pequeno · &lt; 0,26 médio · "
        "≥ 0,26 grande</li>"
        "<li><b>Poder:</b> com n = 50, o teste detecta |ρ| ≈ 0,39 com 80% de poder; efeitos menores podem passar despercebidos.</li></ul>"
    )


def _contingencies(plan: A.Plan):
    T.section("5.5", "Regras de contingência e análises de sensibilidade")
    a = plan.alpha_dp
    top, share = plan.maior_categoria
    s = plan.sem_estudantes
    same_dir = bool(np.isfinite(s.efeito) and np.sign(s.efeito) == np.sign(plan.principal.efeito))
    rows = [
        ("Confiabilidade do escore de patterns", f"α = {num(a, 3)} ({S.interpret_alpha(a)})",
         "≥ 0,60: escore mantido; QP2 não precisa ser repetida item a item" if a >= 0.60
         else "< 0,60: QP2 repetida item a item com Holm; limitação declarada"),
        ("α sem o item invertido (sensibilidade)", f"α = {num(plan.alpha_dp_sem_invertido, 3)}",
         "Apenas sensibilidade: nenhum item sai do escore principal"),
        ("α padronizado dos 3 itens de IA", f"α = {num(plan.alpha_ia_padronizado, 3)}",
         "≥ 0,70: poderiam formar um escore; a QP2 mantém a frequência como medida principal"
         if plan.alpha_ia_padronizado >= 0.7 else "< 0,70: itens de IA ficam separados"),
        ("Pouca variação no uso de IA", f"{pct(share, 0)} em “{top}”",
         "< 75%: Mann-Whitney complementar não é acionado" if share < C.LOW_VARIATION_SHARE
         else "≥ 75%: Mann-Whitney complementar executado"),
        ("QP2 sem estudantes sem vínculo profissional",
         f"ρ = {num(s.efeito)}, IC95% {ci(s.efeito_ic)}, p = {pval(s.p)} (n = {s.n})",
         f"Mesma direção e magnitude parecida; o p sobe com a saída de {plan.n_estudantes} casos" if same_dir
         else "A conclusão muda: relatar"),
    ]
    st.dataframe(pd.DataFrame(rows, columns=["regra", "resultado", "decisão"]), hide_index=True, width="stretch")
    if plan.item_a_item:
        st.dataframe(pd.DataFrame([{"item": C.ITEM_LABELS[i], "ρ": r.efeito, "p": r.p, "p (Holm)": r.p_ajustado}
                                   for i, r in plan.item_a_item.items()]).round(4), hide_index=True, width="stretch")
    if plan.pouca_variacao:
        mw = plan.pouca_variacao
        st.markdown(f"Mann-Whitney: U = {num(mw.estatistica)}, p = {pval(mw.p)}, r = {num(mw.efeito)}")


# ---------------------------------------------------------------------------
# 4. Explorador
# ---------------------------------------------------------------------------
def page_explorer(ctx: Context):
    ds, df = ctx.ds, ctx.df
    T.hero("Exploratório · seção 5.4", "Explorador de <em>cruzamentos</em>")
    if not guard(ctx):
        return
    segs = {k: v["rotulo"] for k, v in C.SEGMENTS.items()}

    T.section("A", "Viés de amostra: cruzamento de duas variáveis categóricas", "χ² + V de Cramér")
    cats = segs | {"ia_freq": "Frequência de uso de IA", "ia_pct": "Parcela das tarefas com IA"}
    orders = ds.orders | {"ia_freq": C.IA_FREQ_ORDER, "ia_pct": C.IA_PCT_ORDER}
    keys = list(cats)
    c1, c2 = st.columns(2)
    a = c1.selectbox("Linhas", keys, format_func=cats.get, index=keys.index("canal_g"), key="ex_a")
    rest = [k for k in keys if k != a]
    b = c2.selectbox("Colunas", rest, format_func=cats.get,
                     index=rest.index("ia_freq") if "ia_freq" in rest else 0, key="ex_b")
    sub = df[(df[a] != "") & (df[b] != "")]
    if len(sub) >= 5:
        table = pd.crosstab(sub[a], sub[b])
        table = table.reindex([o for o in orders[a] if o in table.index])
        table = table[[o for o in orders[b] if o in table.columns]]
        rc = S.chi2_test(sub[a], sub[b])
        left, right = st.columns([2.2, 1])
        with left:
            chart(G.crosstab_heatmap(table, cats[b], cats[a]), key=f"ex_ct_{a}_{b}")
        with right:
            T.kpis([
                {"label": "χ²", "value": num(rc.estatistica)},
                {"label": "p-valor", "value": pval(rc.p)},
                {"label": "V de Cramér", "value": num(rc.efeito), "sub": f"efeito {rc.efeito_interp} · n = {rc.n}"},
            ])
            for w in rc.avisos:
                st.caption("ℹ️ " + w)
        st.caption(f"Células com menos de {C.MIN_CELL} respondentes aparecem como “<{C.MIN_CELL}” (seção 6.4).")

    T.section("B", "Escore por segmento", "Kruskal-Wallis")
    c1, c2 = st.columns([1, 2.5])
    with c1:
        idx = st.pills("Escore", ["DP", "IA"], default="DP", key="ex_idx",
                                   format_func={"DP": "Patterns", "IA": "Uso de IA (3 itens)"}.get) or "DP"
    with c2:
        seg = st.pills("Segmento", list(segs), format_func=segs.get, default="porte_g", key="ex_seg") or "porte_g"
    order = ds.orders[seg]
    r = S.kruskal_test(df[idx], df[seg].replace("", np.nan), order)
    left, right = st.columns([2.2, 1])
    with left:
        chart(G.box_by_group(df, idx, seg, order, f"Escore {idx}"), key=f"ex_box_{idx}_{seg}")
    with right:
        T.kpis([
            {"label": "H", "value": num(r.estatistica)},
            {"label": "p-valor", "value": pval(r.p)},
            {"label": "ε²", "value": num(r.efeito, 3), "sub": f"efeito {r.efeito_interp} · n = {r.n}"},
        ])


# ---------------------------------------------------------------------------
# 5. Confiabilidade
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def _alpha_ci(values: np.ndarray) -> tuple[float, float]:
    return S.alpha_bootstrap_ci(pd.DataFrame(values))


def page_reliability(ctx: Context):
    df = ctx.df
    T.hero("Qualidade da medida · seção 5.5", "Confiabilidade dos <em>construtos</em>")
    if not guard(ctx):
        return

    def decision(key: str, a: float) -> str:
        if key == "DP":
            if a >= 0.7:
                return "Escore mantido."
            if a >= 0.6:
                return "Escore mantido (pré-registrado). Faixa 0,60–0,70: aceitável com ressalva, limitação declarada."
            return "Escore mantido; QP2 repetida item a item com Holm (aba Contingências)."
        if a >= 0.7:
            return ("α padronizado ≥ 0,70: os 3 itens poderiam formar um escore. A QP2 usa a frequência de uso como "
                    "medida principal; os outros dois itens são medidas alternativas.")
        return "α padronizado < 0,70: os itens de IA ficam separados."

    cols_ui = st.columns(len(C.CONSTRUCTS), gap="large")
    for col_ui, (key, cons) in zip(cols_ui, C.CONSTRUCTS.items()):
        cols = [f"{i}_n" for i in cons["itens"]]
        items = df[cols]
        a = S.cronbach_alpha(items)
        a_std = S.standardized_alpha(items)
        lo, hi = _alpha_ci(items.dropna().to_numpy())
        main = a_std if key == "IA" else a
        with col_ui:
            st.markdown(
                f'<div class="qp-head"><span class="id">{key}</span><span class="q">{cons["nome"]}</span></div>'
                f'<p class="muted">{len(cols)} itens · {cons["escala"]}</p>',
                unsafe_allow_html=True,
            )
            chart(G.alpha_gauge(a, lo, hi), key=f"g_{key}")
            T.kpis([
                {"label": "Interpretação", "value": S.interpret_alpha(main), "accent": bool(main >= 0.7)},
                {"label": "α padronizado", "value": num(a_std, 3)},
                {"label": "IC 95% do α", "value": ci((lo, hi)), "sub": "bootstrap"},
                {"label": "Casos completos", "count": int(items.dropna().shape[0])},
            ])
            verdict(decision(key, main), "mid" if main < 0.7 else "")

            ia = S.item_analysis(items)
            ia["item"] = [f"{key}{k + 1} · {C.ITEM_SHORT[c.removesuffix('_n')]}" for k, c in enumerate(ia["item"])]
            st.dataframe(
                ia, hide_index=True, width="stretch",
                column_config={
                    "item": st.column_config.TextColumn("item", width="medium"),
                    "média": st.column_config.NumberColumn("média", format="%.2f", width="small"),
                    "desvio-padrão": st.column_config.NumberColumn("dp", format="%.2f", width="small"),
                    "correlação item-total (corrigida)": st.column_config.ProgressColumn(
                        "item-total", min_value=0, max_value=1, format="%.2f", width="small"),
                    "alfa se removido": st.column_config.NumberColumn("α sem o item", format="%.3f", width="small"),
                },
            )
            with st.expander("Correlações entre itens (Spearman)"):
                chart(G.corr_heatmap(items, [C.ITEM_SHORT[c.removesuffix("_n")] for c in cols],
                                     [f"{key}{k + 1}" for k in range(len(cols))]), key=f"hm_{key}")

    st.caption("“Alfa se removido” é só diagnóstico: pelo protocolo, nenhum item sai do escore principal depois de ver os dados.")


# ---------------------------------------------------------------------------
# 6. Dados
# ---------------------------------------------------------------------------
def page_data(ctx: Context):
    ds = ctx.ds
    T.hero("Rastreabilidade", "Dados e <em>codificação</em>")
    for w in ds.warnings:
        st.caption("ℹ️ " + w)

    t2, t3, t4, t5 = st.tabs(["Brutos", "Codificados", "Descartes", "Dicionário"])
    with t2:
        st.dataframe(ds.raw, hide_index=True, width="stretch")
    with t3:
        cols = ["linha", "timestamp"] + [c for c in ds.valid.columns if c.endswith("_n") and c != "attention_n"] + \
               list(C.CONSTRUCTS) + ["exp_estrato", "cargo_g", "porte_g", "lang_g", "canal_g"] + \
               [c for c in ds.valid.columns if c.startswith("uso_") and c != "uso_sugerir_design"]
        st.dataframe(ds.valid[cols], hide_index=True, width="stretch")
        st.download_button("⬇ Baixar CSV codificado", ds.valid[cols].to_csv(index=False).encode("utf-8-sig"),
                           "respostas_codificadas.csv", "text/csv")
    with t4:
        if ds.discards.empty:
            st.caption("Nenhuma resposta descartada. Descartes manuais podem ser registrados em `data/descartes_manuais.csv` "
                       "(linha, motivo, data, responsável).")
        else:
            st.dataframe(ds.discards, hide_index=True, width="stretch")
            st.download_button("⬇ Baixar log de descartes", ds.discards.to_csv(index=False).encode("utf-8-sig"),
                               "log_descartes.csv", "text/csv")
    with t5:
        rows = []
        for i in ["dp1", "dp2", "dp3", "dp4", "dp5"]:
            rows.append({"variável": C.ITEM_LABELS[i], "escala": "ordinal", "codificação":
                         ("6 − x (invertido); " if i in C.REVERSED_ITEMS else "")
                         + ", ".join(f"{k}={v}" for k, v in C.FREQ5_CODE.items())})
        rows += [
            {"variável": "Escore de patterns", "escala": "ordinal", "codificação": "média dos 5 itens pontuados (1–5)"},
            {"variável": C.ITEM_LABELS["ia_freq"] + " (medida principal)", "escala": "ordinal",
             "codificação": "categorias em ordem crescente"},
            {"variável": C.ITEM_LABELS["ia_pct"], "escala": "ordinal", "codificação": "faixas em ordem crescente"},
            {"variável": C.ITEM_LABELS["ia_rotina"], "escala": "ordinal (Likert 1–5)", "codificação": "valor marcado"},
            {"variável": "Experiência", "escala": "ordinal", "codificação": "estratos: " + " · ".join(ds.orders["exp_estrato"])},
            {"variável": "Porte da empresa", "escala": "ordinal", "codificação": " · ".join(ds.orders["porte_g"])},
            {"variável": "Situação, linguagem, canal", "escala": "nominal",
             "codificação": f"categorias com < {C.MIN_CELL} pessoas → “Outras”"},
            {"variável": "Tipos de uso de IA", "escala": "nominal", "codificação": "0/1 por opção; uso descritivo"},
        ]
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")


# ---------------------------------------------------------------------------
# 7. Metodologia
# ---------------------------------------------------------------------------
def page_methodology(ctx: Context):
    T.hero("Protocolo", "Metodologia e <em>desvios</em>")
    md = Path(ROOT / "docs" / "metodologia.md")
    st.markdown(md.read_text(encoding="utf-8") if md.exists() else "_docs/metodologia.md não encontrado._")
