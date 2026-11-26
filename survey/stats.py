"""Estatística do survey: confiabilidade, testes, tamanhos de efeito e margem de erro."""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations

import numpy as np
import pandas as pd
from scipy import stats

from . import config as C


# ---------------------------------------------------------------------------
# Margem de erro
# ---------------------------------------------------------------------------
def margin_of_error(n: int, p: float = 0.5, z: float = C.Z95) -> float:
    """e = z · √(p(1−p)/n). Com p = 0,5 é o pior caso."""
    if n <= 0:
        return float("nan")
    return z * np.sqrt(p * (1 - p) / n)


def proportion_ci(k: int, n: int, z: float = C.Z95) -> tuple[float, float, float]:
    """Proporção, margem de erro (Wald, como no enunciado) e IC de Wilson (mais robusto p/ n pequeno)."""
    if n == 0:
        return float("nan"), float("nan"), float("nan")
    p = k / n
    return p, margin_of_error(n, p, z), margin_of_error(n, 0.5, z)


def wilson_ci(k: int, n: int, z: float = C.Z95) -> tuple[float, float]:
    if n == 0:
        return float("nan"), float("nan")
    p = k / n
    den = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / den
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / den
    return centre - half, centre + half


# ---------------------------------------------------------------------------
# Confiabilidade
# ---------------------------------------------------------------------------
def cronbach_alpha(items: pd.DataFrame) -> float:
    items = items.dropna()
    k = items.shape[1]
    if k < 2 or len(items) < 2:
        return float("nan")
    item_var = items.var(axis=0, ddof=1).sum()
    total_var = items.sum(axis=1).var(ddof=1)
    if total_var == 0:
        return float("nan")
    return (k / (k - 1)) * (1 - item_var / total_var)


def standardized_alpha(items: pd.DataFrame) -> float:
    """Alfa padronizado (baseado na correlação média entre itens)."""
    items = items.dropna()
    k = items.shape[1]
    if k < 2 or len(items) < 3:
        return float("nan")
    r = items.corr().to_numpy()
    rbar = r[np.triu_indices(k, 1)].mean()
    return k * rbar / (1 + (k - 1) * rbar)


def alpha_bootstrap_ci(items: pd.DataFrame, n_boot: int = 2000, seed: int = 42) -> tuple[float, float]:
    items = items.dropna().to_numpy()
    if len(items) < 5:
        return float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    n = len(items)
    vals = []
    for _ in range(n_boot):
        sample = pd.DataFrame(items[rng.integers(0, n, n)])
        a = cronbach_alpha(sample)
        if np.isfinite(a):
            vals.append(a)
    if not vals:
        return float("nan"), float("nan")
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))


def item_analysis(items: pd.DataFrame) -> pd.DataFrame:
    """Correlação item-total corrigida e alfa se o item for removido."""
    items = items.dropna()
    rows = []
    for col in items.columns:
        rest = items.drop(columns=col)
        r_it = stats.spearmanr(items[col], rest.sum(axis=1)).statistic if items[col].nunique() > 1 else np.nan
        rows.append(
            {
                "item": col,
                "média": items[col].mean(),
                "desvio-padrão": items[col].std(ddof=1),
                "correlação item-total (corrigida)": r_it,
                "alfa se removido": cronbach_alpha(rest) if rest.shape[1] >= 2 else np.nan,
            }
        )
    return pd.DataFrame(rows)


def interpret_alpha(a: float) -> str:
    """Faixas da seção 5.5 do protocolo."""
    if not np.isfinite(a):
        return "indefinido"
    if a >= 0.9:
        return "excelente"
    if a >= 0.8:
        return "bom"
    if a >= 0.7:
        return "aceitável"
    if a >= 0.6:
        return "aceitável com ressalva"
    return "abaixo de 0,60"


# ---------------------------------------------------------------------------
# Tamanhos de efeito
# ---------------------------------------------------------------------------
def interpret_rho(r: float) -> str:
    a = abs(r)
    if not np.isfinite(a):
        return "indefinido"
    if a < 0.1:
        return "desprezível"
    if a < 0.3:
        return "pequeno"
    if a < 0.5:
        return "médio"
    return "grande"


def interpret_epsilon2(e: float) -> str:
    # Rea & Parker (1992), usados com frequência para ε² / η²
    if not np.isfinite(e):
        return "indefinido"
    if e < 0.01:
        return "desprezível"
    if e < 0.08:
        return "pequeno"
    if e < 0.26:
        return "médio"
    return "grande"


def interpret_cramer(v: float, df_min: int) -> str:
    # Cohen (1988) ajustado pelos graus de liberdade (min(r,c) − 1)
    if not np.isfinite(v):
        return "indefinido"
    thresholds = {1: (0.1, 0.3, 0.5), 2: (0.07, 0.21, 0.35), 3: (0.06, 0.17, 0.29)}
    s, m, g = thresholds.get(df_min, (0.05, 0.15, 0.25))
    if v < s:
        return "desprezível"
    if v < m:
        return "pequeno"
    if v < g:
        return "médio"
    return "grande"


# ---------------------------------------------------------------------------
# Resultado padronizado
# ---------------------------------------------------------------------------
@dataclass
class TestResult:
    teste: str
    estatistica_nome: str
    estatistica: float
    p: float
    efeito_nome: str
    efeito: float
    efeito_interp: str
    n: int
    efeito_ic: tuple[float, float] | None = None
    p_ajustado: float | None = None
    detalhes: pd.DataFrame | None = None
    posthoc: pd.DataFrame | None = None
    avisos: list[str] = field(default_factory=list)


def spearman_bootstrap_ci(x: np.ndarray, y: np.ndarray, n_boot: int = C.BOOTSTRAP_N, seed: int = 42) -> tuple[float, float]:
    """IC 95% percentil do ρ de Spearman por bootstrap (vetorizado)."""
    n = len(x)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    rx = stats.rankdata(x[idx], axis=1)
    ry = stats.rankdata(y[idx], axis=1)
    rx -= rx.mean(axis=1, keepdims=True)
    ry -= ry.mean(axis=1, keepdims=True)
    den = np.sqrt((rx**2).sum(axis=1) * (ry**2).sum(axis=1))
    with np.errstate(invalid="ignore", divide="ignore"):
        rho = (rx * ry).sum(axis=1) / den
    rho = rho[np.isfinite(rho)]
    if rho.size == 0:
        return float("nan"), float("nan")
    return float(np.percentile(rho, 2.5)), float(np.percentile(rho, 97.5))


def spearman_test(x: pd.Series, y: pd.Series, n_boot: int = C.BOOTSTRAP_N) -> TestResult:
    d = pd.concat([x, y], axis=1).dropna()
    n = len(d)
    if n < 4 or d.iloc[:, 0].nunique() < 2 or d.iloc[:, 1].nunique() < 2:
        return TestResult("Correlação de Spearman", "ρ", np.nan, np.nan, "ρ de Spearman", np.nan, "indefinido", n,
                          avisos=["Dados insuficientes ou sem variação para o teste."])
    res = stats.spearmanr(d.iloc[:, 0], d.iloc[:, 1])  # trata empates por postos médios
    rho = float(res.statistic)
    ci = spearman_bootstrap_ci(d.iloc[:, 0].to_numpy(float), d.iloc[:, 1].to_numpy(float), n_boot)
    return TestResult("Correlação de Spearman (bilateral)", "ρ", rho, float(res.pvalue), "ρ de Spearman", rho,
                      interpret_rho(rho), n, efeito_ic=ci)


def kruskal_test(y: pd.Series, group: pd.Series, order: list[str] | None = None) -> TestResult:
    d = pd.DataFrame({"y": y, "g": group}).dropna()
    d = d[d["g"] != ""]
    levels = [g for g in (order or sorted(d["g"].unique())) if g in set(d["g"])]
    samples = [d.loc[d["g"] == g, "y"].to_numpy() for g in levels]
    n = len(d)
    avisos = []
    small = [f"{g} (n={len(s)})" for g, s in zip(levels, samples) if len(s) < 5]
    if small:
        avisos.append("Grupos com menos de 5 respostas: " + ", ".join(small) + ". Interprete com cautela.")
    if len(samples) < 2 or n < 5 or np.unique(d["y"]).size < 2:
        return TestResult("Kruskal-Wallis", "H", np.nan, np.nan, "ε²", np.nan, "indefinido", n,
                          avisos=avisos + ["Dados insuficientes para o teste."])
    h, p = stats.kruskal(*samples)
    k = len(samples)
    eps2 = float((h - k + 1) / (n - k)) if n > k else float("nan")  # fórmula da seção 5.3 do protocolo
    detalhes = pd.DataFrame(
        {
            "grupo": levels,
            "n": [len(s) for s in samples],
            "mediana": [np.median(s) for s in samples],
            "média": [np.mean(s) for s in samples],
            "IQR": [np.subtract(*np.percentile(s, [75, 25])) for s in samples],
        }
    )
    return TestResult("Kruskal-Wallis", "H", float(h), float(p), "ε² (épsilon²)", eps2, interpret_epsilon2(eps2),
                      n, detalhes=detalhes, posthoc=dunn_test(d["y"], d["g"], levels) if p < C.ALPHA else None, avisos=avisos)


def dunn_test(y: pd.Series, g: pd.Series, levels: list[str]) -> pd.DataFrame:
    """Teste post-hoc de Dunn com correção de empates e ajuste de Holm."""
    ranks = stats.rankdata(y)
    n = len(y)
    _, counts = np.unique(ranks, return_counts=True)
    tie = (counts**3 - counts).sum() / (12 * (n - 1))
    rows = []
    for a, b in combinations(levels, 2):
        ra, rb = ranks[(g == a).to_numpy()], ranks[(g == b).to_numpy()]
        se = np.sqrt((n * (n + 1) / 12 - tie) * (1 / len(ra) + 1 / len(rb)))
        z = (ra.mean() - rb.mean()) / se
        rows.append({"comparação": f"{a} × {b}", "z": z, "p": 2 * stats.norm.sf(abs(z))})
    out = pd.DataFrame(rows)
    if len(out):
        out["p (Holm)"] = holm(out["p"].to_numpy())
    return out


def mannwhitney_test(y: pd.Series, group: pd.Series, labels: dict) -> TestResult:
    d = pd.DataFrame({"y": y, "g": group}).dropna()
    a = d.loc[d["g"] == True, "y"].to_numpy()  # noqa: E712
    b = d.loc[d["g"] == False, "y"].to_numpy()  # noqa: E712
    n = len(a) + len(b)
    avisos = []
    if min(len(a), len(b)) < 5:
        avisos.append(f"Um dos grupos tem menos de 5 respostas (n={len(a)} × n={len(b)}).")
    if len(a) == 0 or len(b) == 0:
        return TestResult("Mann-Whitney U", "U", np.nan, np.nan, "r rank-biserial", np.nan, "indefinido", n,
                          avisos=avisos + ["Um dos grupos está vazio."])
    res = stats.mannwhitneyu(a, b, alternative="two-sided")
    u = float(res.statistic)
    r_rb = 2 * u / (len(a) * len(b)) - 1  # > 0: grupo "True" tende a valores maiores
    detalhes = pd.DataFrame(
        {
            "grupo": [labels[True], labels[False]],
            "n": [len(a), len(b)],
            "mediana": [np.median(a), np.median(b)],
            "média": [np.mean(a), np.mean(b)],
            "IQR": [np.subtract(*np.percentile(a, [75, 25])), np.subtract(*np.percentile(b, [75, 25]))],
        }
    )
    return TestResult("Mann-Whitney U (bicaudal)", "U", u, float(res.pvalue), "r rank-biserial", r_rb,
                      interpret_rho(r_rb), n, detalhes=detalhes, avisos=avisos)


def chi2_test(a: pd.Series, b: pd.Series) -> TestResult:
    table = pd.crosstab(a, b)
    n = int(table.to_numpy().sum())
    if table.shape[0] < 2 or table.shape[1] < 2:
        return TestResult("χ² de independência", "χ²", np.nan, np.nan, "V de Cramér", np.nan, "indefinido", n,
                          avisos=["Tabela de contingência com menos de 2 linhas/colunas."])
    chi2, p, dof, expected = stats.chi2_contingency(table, correction=False)
    k = min(table.shape) - 1
    v = float(np.sqrt(chi2 / (n * k)))
    avisos = []
    if (expected < 5).mean() > 0.2:
        avisos.append("Mais de 20% das células têm frequência esperada < 5: o χ² pode não ser confiável.")
        if table.shape == (2, 2):
            _, p_f = stats.fisher_exact(table)
            avisos.append(f"Teste exato de Fisher (2×2): p = {p_f:.4f}.")
    return TestResult("χ² de independência", "χ²", float(chi2), float(p), "V de Cramér", v, interpret_cramer(v, k), n,
                      detalhes=table.reset_index(), avisos=avisos)


# ---------------------------------------------------------------------------
# Múltiplas comparações
# ---------------------------------------------------------------------------
def holm(pvals) -> np.ndarray:
    """Correção de Holm-Bonferroni (controla FWER)."""
    p = np.asarray(pvals, dtype=float)
    out = np.full_like(p, np.nan)
    ok = np.isfinite(p)
    pv = p[ok]
    m = len(pv)
    if m == 0:
        return out
    order = np.argsort(pv)
    adj = np.empty(m)
    running = 0.0
    for rank, idx in enumerate(order):
        running = max(running, (m - rank) * pv[idx])
        adj[idx] = min(running, 1.0)
    out[ok] = adj
    return out
