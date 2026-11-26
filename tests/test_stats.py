"""Testes das funções estatísticas e do pipeline de limpeza (pytest)."""

import numpy as np
import pandas as pd
import pytest

from survey import config as C
from survey import data as D
from survey import stats as S


def test_margin_of_error_matches_statement():
    # enunciado: n = 50, p = 0,5 → ±14 p.p. aproximadamente
    assert S.margin_of_error(50) == pytest.approx(0.1386, abs=1e-3)


def test_cronbach_alpha_known_value():
    # itens perfeitamente correlacionados → α = 1
    x = pd.DataFrame({"a": [1, 2, 3, 4, 5], "b": [1, 2, 3, 4, 5], "c": [1, 2, 3, 4, 5]})
    assert S.cronbach_alpha(x) == pytest.approx(1.0)
    # exemplo clássico calculado manualmente
    y = pd.DataFrame({"a": [2, 3, 3, 4, 5], "b": [1, 3, 2, 4, 4], "c": [2, 2, 3, 5, 5]})
    k, iv, tv = 3, y.var(ddof=1).sum(), y.sum(axis=1).var(ddof=1)
    assert S.cronbach_alpha(y) == pytest.approx(k / (k - 1) * (1 - iv / tv))


def test_holm():
    adj = S.holm([0.01, 0.04, 0.03, 0.20])
    np.testing.assert_allclose(adj, [0.04, 0.09, 0.09, 0.20])


def test_rank_biserial_sign():
    y = pd.Series([5, 5, 4, 4, 1, 1, 2, 2])
    g = pd.Series([True] * 4 + [False] * 4)
    r = S.mannwhitney_test(y, g, {True: "A", False: "B"})
    assert r.efeito == pytest.approx(1.0)


def _synthetic_raw():
    header = [
        "Carimbo de data/hora", "Você concorda em participar?", "Você tem 18 anos ou mais?",
        "Você atua ou já atuou com desenvolvimento de software?",
        "x [Escolho um design pattern antes de começar]", "x [Refatoro código para introduzir um pattern]",
        "x [Verifico se o código novo segue os patterns]", 'x [Para esta linha, marque "Raramente"]',
        "x [Justifico a escolha de um pattern]", "x [Escrevo código novo SEM pensar em nenhum pattern]",
        "Com que frequência você usa assistentes de IA ao programar?",
        "Em que parte das suas tarefas de programação você usa assistentes de IA?",
        "Assistentes de IA fazem parte da minha rotina de programação.",
        "Para que você usa assistentes de IA?", "Há quanto tempo você trabalha com desenvolvimento de software?",
        "Qual a sua situação atual?", "Qual linguagem você mais usa?", "Qual o porte da empresa onde você trabalha?",
        "Onde você viu este questionário?",
    ]
    ok = ["16/11/2026 10:00:00", "Li e concordo em participar", "Sim", "Sim", "Sempre", "Sempre", "Sempre",
          "Raramente", "Sempre", "Nunca", "Diariamente", "51-75%", "5", "Sugerir design ou arquitetura",
          "Mais de 5 anos", "Desenvolvedor(a) sênior", "Python", "Mais de 500 pessoas", "LinkedIn"]
    attn = ok.copy()
    attn[7] = "Sempre"
    notdev = ok[:3] + ["Não"] + [""] * 15
    return pd.DataFrame([ok, attn, notdev], columns=header)


def test_pipeline_on_synthetic_data():
    ds = D.build_dataset(_synthetic_raw(), apply_rules=True)
    assert len(ds.valid) == 1
    assert list(ds.discards["regra"]) == ["R4", "R3"] or sorted(ds.discards["regra"]) == ["R3", "R4"]
    v = ds.valid.iloc[0]
    assert v["dp5_n"] == 5  # "Nunca" invertido → 5
    assert v["ia_pct_n"] == 4  # hífen normalizado para traço
    assert v["DP"] == 5
    assert bool(v["uso_sugerir_design"]) is True
    assert set(C.CONSTRUCTS) <= set(ds.valid.columns)


def test_rules_off_keeps_everyone_but_flags():
    ds = D.build_dataset(_synthetic_raw(), apply_rules=False)
    assert len(ds.valid) == 3
    assert ds.discards.empty
    assert sorted(ds.flags["regra"]) == ["R3", "R4"]


def test_merge_small_strata_goes_to_smaller_neighbor():
    s = pd.Series(["A"] * 26 + ["B"] * 9 + ["C"] * 13)
    out, order = D.merge_small_ordinal(s, ["A", "B", "C"], 10, {("B", "C"): "B ou mais"})
    assert order == ["A", "B ou mais"]
    assert (out == "B ou mais").sum() == 22


def test_epsilon_squared_protocol_formula():
    y = pd.Series([1, 2, 3, 4, 5, 6, 7, 8, 9])
    g = pd.Series(["a"] * 3 + ["b"] * 3 + ["c"] * 3)
    r = S.kruskal_test(y, g, ["a", "b", "c"])
    assert r.efeito == pytest.approx((r.estatistica - 3 + 1) / (9 - 3))


def test_straightlining_flagged():
    raw = _synthetic_raw()
    raw.iloc[0, 4:10] = ["Às vezes", "Às vezes", "Às vezes", "Raramente", "Às vezes", "Às vezes"]
    ds = D.build_dataset(raw, apply_rules=False)
    assert "R5" in set(ds.flags["regra"])


def test_spearman_bootstrap_ci_contains_estimate():
    rng = np.random.default_rng(1)
    x = pd.Series(rng.integers(1, 6, 60).astype(float))
    y = x + rng.normal(0, 1.5, 60)
    r = S.spearman_test(x, y, n_boot=2000)
    assert r.efeito_ic[0] < r.efeito < r.efeito_ic[1]
