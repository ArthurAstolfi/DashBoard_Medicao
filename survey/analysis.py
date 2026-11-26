"""Execução do plano de análise pré-registrado (seções 5.3 a 5.5 do protocolo)."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import config as C
from . import stats as S


@dataclass
class Plan:
    # QP2
    principal: S.TestResult
    complementares: dict[str, S.TestResult]
    # QP3
    kruskal: S.TestResult
    por_estrato: dict[str, S.TestResult]
    strata_order: list[str]
    # família secundária (Holm)
    familia: pd.DataFrame
    # contingências (seção 5.5)
    alpha_dp: float
    alpha_dp_sem_invertido: float
    alpha_ia_padronizado: float
    item_a_item: dict[str, S.TestResult] | None
    maior_categoria: tuple[str, float]
    pouca_variacao: S.TestResult | None
    sem_estudantes: S.TestResult
    n_estudantes: int
    notas: list[str] = field(default_factory=list)


SECONDARY_LABELS = {
    "pct": "QP2 compl. · parte das tarefas com IA × escore",
    "rotina": "QP2 compl. · “IA faz parte da rotina” × escore",
    "kw": "QP3 (a) · escore por estrato (Kruskal-Wallis)",
}


def run_plan(df: pd.DataFrame, strata_order: list[str], n_boot: int = C.BOOTSTRAP_N) -> Plan:
    d = df[df["DP"].notna()]

    # --- QP2 principal: frequência de uso de IA × escore de patterns (sem correção)
    principal = S.spearman_test(d["ia_freq_n"], d["DP"], n_boot)

    # --- QP2 complementar
    comp = {
        "pct": S.spearman_test(d["ia_pct_n"], d["DP"], n_boot),
        "rotina": S.spearman_test(d["ia_rotina_n"], d["DP"], n_boot),
    }

    # --- QP3 (a) e (b)
    present = [g for g in strata_order if (d["exp_estrato"] == g).any()]
    kw = S.kruskal_test(d["DP"], d["exp_estrato"].replace("", np.nan), present)
    by_stratum = {g: S.spearman_test(d.loc[d["exp_estrato"] == g, "ia_freq_n"],
                                     d.loc[d["exp_estrato"] == g, "DP"], n_boot) for g in present}

    # --- família secundária com Holm
    fam = [(SECONDARY_LABELS["pct"], comp["pct"]), (SECONDARY_LABELS["rotina"], comp["rotina"]),
           (SECONDARY_LABELS["kw"], kw)] + [(f"QP3 (b) · ρ no estrato {g}", r) for g, r in by_stratum.items()]
    adj = S.holm([r.p for _, r in fam])
    for (_, r), pa in zip(fam, adj):
        r.p_ajustado = float(pa)
    familia = pd.DataFrame(
        [{"teste": name, "estatística": f"{r.estatistica_nome} = {r.estatistica:.3f}".replace(".", ",") if np.isfinite(r.estatistica) else "—",
          "efeito": r.efeito, "IC95%": r.efeito_ic, "p": r.p, "p (Holm)": r.p_ajustado, "n": r.n}
         for name, r in fam]
    )
    principal.p_ajustado = principal.p  # teste único principal: sem correção

    # --- confiabilidade e contingências
    dp_items = d[[f"{i}_n" for i in C.CONSTRUCTS["DP"]["itens"]]]
    alpha_dp = S.cronbach_alpha(dp_items)
    alpha_sem_inv = S.cronbach_alpha(dp_items.drop(columns=[f"{i}_n" for i in C.REVERSED_ITEMS]))
    alpha_ia = S.standardized_alpha(d[[f"{i}_n" for i in C.CONSTRUCTS["IA"]["itens"]]])

    notas = []
    item_wise = None
    if np.isfinite(alpha_dp) and alpha_dp < 0.60:
        item_wise = {i: S.spearman_test(d["ia_freq_n"], d[f"{i}_n"], n_boot) for i in C.CONSTRUCTS["DP"]["itens"]}
        for r, pa in zip(item_wise.values(), S.holm([r.p for r in item_wise.values()])):
            r.p_ajustado = float(pa)
        notas.append("α do escore de patterns < 0,60: a QP2 foi repetida item a item (Holm), como prevê a seção 5.5.")

    freq = d["ia_freq"].replace("", np.nan).dropna().value_counts(normalize=True)
    top_cat, top_share = (freq.index[0], float(freq.iloc[0])) if len(freq) else ("—", float("nan"))
    low_var = None
    if np.isfinite(top_share) and top_share >= C.LOW_VARIATION_SHARE:
        grp = d["ia_freq"] == top_cat
        low_var = S.mannwhitney_test(d["DP"], grp, {True: top_cat, False: "Demais categorias"})
        notas.append(f"{top_share:.0%} das respostas em “{top_cat}”: QP2 complementada com Mann-Whitney (seção 5.5).")

    no_students = d[d["cargo"] != C.STUDENT_LABEL]
    sens = S.spearman_test(no_students["ia_freq_n"], no_students["DP"], n_boot)

    return Plan(principal=principal, complementares=comp, kruskal=kw, por_estrato=by_stratum, strata_order=present,
                familia=familia, alpha_dp=alpha_dp, alpha_dp_sem_invertido=alpha_sem_inv, alpha_ia_padronizado=alpha_ia,
                item_a_item=item_wise, maior_categoria=(top_cat, top_share), pouca_variacao=low_var,
                sem_estudantes=sens, n_estudantes=int((d["cargo"] == C.STUDENT_LABEL).sum()), notas=notas)


def describe_qp1(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """QP1 (descritiva): frequências, mediana, IQR e proporções com IC 95% de Wilson."""
    d = df[df["DP"].notna()]
    n = len(d)

    def prop_row(label: str, k: int, total: int) -> dict:
        lo, hi = S.wilson_ci(k, total)
        return {"categoria": label, "n": k, "%": k / total if total else np.nan, "IC95% Wilson": (lo, hi),
                "margem de erro": S.margin_of_error(total, k / total) if total else np.nan}

    ia = d["ia_freq"].replace("", np.nan).dropna()
    ia_rows = [prop_row(c, int((ia == c).sum()), len(ia)) for c in C.IA_FREQ_ORDER if (ia == c).any()]
    ia_rows += [prop_row(c, int((ia == c).sum()), len(ia)) for c in ia.unique() if c not in C.IA_FREQ_ORDER]

    item_rows = []
    for i in C.CONSTRUCTS["DP"]["itens"]:
        v = d[f"{i}_n"].dropna()
        raw = d[i]
        k_pos = int(raw.isin(["Frequentemente", "Sempre"]).sum())
        lo, hi = S.wilson_ci(k_pos, len(v))
        q1, med, q3 = np.percentile(v, [25, 50, 75]) if len(v) else (np.nan,) * 3
        code = f"DP{C.CONSTRUCTS['DP']['itens'].index(i) + 1}"
        item_rows.append({"item": f"{code} · {C.ITEM_SHORT[i]}", "n": len(v), "mediana": med, "IQR": q3 - q1,
                          "% Freq.+Sempre": k_pos / len(v) if len(v) else np.nan, "IC95% Wilson": (lo, hi)})

    score = d["DP"]
    q1, med, q3 = np.percentile(score, [25, 50, 75]) if n else (np.nan,) * 3
    k_high = int((score >= C.HIGH_THRESHOLD).sum())
    lo, hi = S.wilson_ci(k_high, n)
    score_row = {"n": n, "mediana": med, "Q1": q1, "Q3": q3, "IQR": q3 - q1, "média": score.mean(),
                 "k_alto": k_high, "p_alto": k_high / n if n else np.nan, "IC95% Wilson": (lo, hi),
                 "margem de erro": S.margin_of_error(n, k_high / n) if n else np.nan}
    return {"ia": pd.DataFrame(ia_rows), "itens": pd.DataFrame(item_rows), "escore": score_row}
