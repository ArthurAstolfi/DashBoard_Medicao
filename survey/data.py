"""Leitura dos dados brutos, limpeza (descartes) e codificação das respostas."""

from __future__ import annotations

import io
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from . import config as C

ROOT = Path(__file__).resolve().parent.parent
RAW_CSV = ROOT / "data" / "raw" / "respostas.csv"
MANUAL_DISCARDS_CSV = ROOT / "data" / "descartes_manuais.csv"


# ---------------------------------------------------------------------------
# Leitura
# ---------------------------------------------------------------------------
def read_csv_bytes(content: bytes) -> pd.DataFrame:
    """Lê um CSV exportado do Google Sheets (vírgula ou ponto e vírgula)."""
    text = content.decode("utf-8-sig")
    sep = ";" if text.splitlines()[0].count(";") > text.splitlines()[0].count(",") else ","
    return pd.read_csv(io.StringIO(text), sep=sep, dtype=str, keep_default_na=False)


def read_local_csv(path: Path = RAW_CSV) -> pd.DataFrame:
    return read_csv_bytes(path.read_bytes())


def read_manual_discards(path: Path = MANUAL_DISCARDS_CSV) -> pd.DataFrame:
    """Descartes decididos pelo grupo (linha, motivo, data, responsavel)."""
    cols = ["linha", "motivo", "data", "responsavel"]
    if not path.exists():
        return pd.DataFrame(columns=cols)
    df = pd.read_csv(path, dtype=str, keep_default_na=False, comment="#")
    df = df[[c for c in cols if c in df.columns]]
    df = df[df["linha"].str.strip() != ""]
    df["linha"] = df["linha"].astype(int)
    return df


# ---------------------------------------------------------------------------
# Normalização
# ---------------------------------------------------------------------------
def _norm(s: str) -> str:
    s = unicodedata.normalize("NFC", str(s)).strip()
    s = re.sub(r"\s+", " ", s)
    return s.replace("‑", "–").replace("—", "–")


def _norm_pct(s: str) -> str:
    s = _norm(s)
    return re.sub(r"(\d+)\s*[-–]\s*(\d+)", r"\1–\2", s)


def rename_columns(raw: pd.DataFrame) -> pd.DataFrame:
    """Troca os cabeçalhos longos do Forms pelos nomes curtos de config.COLUMNS."""
    headers = [_norm(h) for h in raw.columns]
    mapping: dict[str, str] = {}
    for short, needle in C.COLUMNS.items():
        needle_n = _norm(needle).lower()
        match = next((h for h, n in zip(raw.columns, headers) if needle_n in n.lower() and h not in mapping), None)
        if match is None:
            raise KeyError(f"Coluna não encontrada nos dados brutos: '{needle}' ({short})")
        mapping[match] = short
    df = raw.rename(columns=mapping)[list(C.COLUMNS)]
    return df.map(lambda v: _norm(v) if isinstance(v, str) else v)


# ---------------------------------------------------------------------------
# Limpeza e codificação
# ---------------------------------------------------------------------------
@dataclass
class Dataset:
    raw: pd.DataFrame  # dados brutos com nomes curtos + coluna "linha"
    coded: pd.DataFrame  # todas as respostas codificadas (inclui descartadas)
    valid: pd.DataFrame  # apenas respostas válidas
    discards: pd.DataFrame  # log de descartes: linha, data_resposta, motivo, regra, responsavel
    flags: pd.DataFrame  # verificações de qualidade (critérios R1–R6), mesmo quando não excluem
    orders: dict[str, list[str]]  # ordem das categorias das colunas agrupadas
    warnings: list[str]


def _code_series(s: pd.Series, mapping: dict[str, int], name: str, warnings: list[str]) -> pd.Series:
    out = s.map(mapping)
    unknown = sorted(set(s[(s != "") & out.isna()]))
    if unknown:
        warnings.append(f"Valores não previstos em '{name}' (ficaram como ausentes): {unknown}")
    return out.astype("float")


def code_responses(df: pd.DataFrame, warnings: list[str]) -> pd.DataFrame:
    out = df.copy()
    out["timestamp"] = pd.to_datetime(df["timestamp"], dayfirst=True, errors="coerce")
    out["ia_pct"] = df["ia_pct"].map(_norm_pct)

    for item in ["dp1", "dp2", "dp3", "dp4", "dp5", "attention"]:
        out[f"{item}_n"] = _code_series(df[item], C.FREQ5_CODE, item, warnings)
    for item in C.REVERSED_ITEMS:
        out[f"{item}_n"] = 6 - out[f"{item}_n"]

    out["ia_freq_n"] = _code_series(df["ia_freq"], C.IA_FREQ_CODE, "ia_freq", warnings)
    out["ia_pct_n"] = _code_series(out["ia_pct"], C.IA_PCT_CODE, "ia_pct", warnings)
    out["ia_rotina_n"] = pd.to_numeric(df["ia_rotina"], errors="coerce")
    out["exp_n"] = _code_series(df["exp"], C.EXP_CODE, "exp", warnings)

    usos = df["ia_usos"].fillna("")
    for uso in C.IA_USOS:
        col = "uso_" + _slug(uso)
        out[col] = usos.apply(lambda v, u=uso: u in v)
    out["uso_sugerir_design"] = out["uso_" + _slug("Sugerir design ou arquitetura")]
    out["n_usos"] = out[[c for c in out.columns if c.startswith("uso_") and c != "uso_sugerir_design"]].sum(axis=1)

    for key, cons in C.CONSTRUCTS.items():
        cols = [f"{i}_n" for i in cons["itens"]]
        out[key] = out[cols].mean(axis=1, skipna=False)

    out["exp_curto"] = df["exp"].map(C.EXP_SHORT).fillna(df["exp"])
    return out


def _slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


LOG_COLUMNS = ["linha", "data_resposta", "regra", "motivo", "responsavel"]


def _duplicates(coded: pd.DataFrame) -> pd.Series:
    """Regra 6: linhas idênticas em todas as respostas, com carimbos a menos de 5 min (marca a mais nova)."""
    cols = [c for c in C.COLUMNS if c != "timestamp"]
    d = coded.sort_values("timestamp")
    dup = pd.Series(False, index=coded.index)
    for _, g in d.groupby(cols, dropna=False):
        if len(g) < 2:
            continue
        ts = g["timestamp"]
        dup[g.index[1:]] = (ts.diff().dt.total_seconds().iloc[1:] < 5 * 60).to_numpy()
    return dup


def evaluate_quality_rules(coded: pd.DataFrame) -> pd.DataFrame:
    """Avalia os 6 critérios de descarte da seção 5.2 do protocolo, nesta ordem.

    Cada resposta recebe apenas o PRIMEIRO motivo aplicável. O resultado é usado como
    log de descartes (se config.APPLY_DISCARD_RULES) ou como verificação de qualidade.
    Itens em branco NÃO são motivo de descarte: a resposta sai só das análises que dependem deles.
    """
    dp_raw = coded[["dp1", "dp2", "dp3", "dp4", "dp5"]]
    straight = (dp_raw.nunique(axis=1) == 1) & (dp_raw["dp1"] != "")
    rules: list[tuple[str, str, pd.Series]] = [
        ("R1", "Não aceitou o TCLE", coded["consent"] != "Li e concordo em participar"),
        ("R2", "Declarou ter menos de 18 anos", coded["age18"] != "Sim"),
        ("R3", "Não atua nem atuou com desenvolvimento de software", coded["dev"] != "Sim"),
        ("R4", f"Pergunta de atenção diferente de \"{C.ATTENTION_EXPECTED}\"", coded["attention"] != C.ATTENTION_EXPECTED),
        ("R5", "Mesma opção nos 5 itens de patterns, incluindo o invertido (incoerente)", straight),
        ("R6", "Duplicata evidente (linhas idênticas com menos de 5 min de diferença)", _duplicates(coded)),
    ]
    log = []
    excluded = pd.Series(False, index=coded.index)
    for code, reason, mask in rules:
        hit = mask & ~excluded
        for idx in coded.index[hit]:
            log.append(
                {
                    "linha": int(coded.at[idx, "linha"]),
                    "data_resposta": coded.at[idx, "timestamp"],
                    "regra": code,
                    "motivo": reason,
                    "responsavel": "Regra automática (dashboard)",
                }
            )
        excluded |= hit
    return pd.DataFrame(log, columns=LOG_COLUMNS)


# ---------------------------------------------------------------------------
# Estratos e agrupamento de categorias pequenas (seções 5.1, 5.5 e 6.4)
# ---------------------------------------------------------------------------
def merge_small_ordinal(s: pd.Series, order: list[str], minimum: int, names: dict | None = None) -> tuple[pd.Series, list[str]]:
    """Agrega categorias ordinais com menos de `minimum` casos à vizinha menor (empate → a de cima)."""
    groups = [[o] for o in order if (s == o).any()]
    counts = lambda g: int(s.isin(g).sum())  # noqa: E731
    while len(groups) > 1:
        small = [i for i, g in enumerate(groups) if counts(g) < minimum]
        if not small:
            break
        i = min(small, key=lambda j: counts(groups[j]))
        nb = [j for j in (i - 1, i + 1) if 0 <= j < len(groups)]
        j = min(nb, key=lambda k: (counts(groups[k]), -k))
        lo, hi = sorted((i, j))
        groups[lo:hi + 1] = [groups[lo] + groups[hi]]
    label = {}
    for g in groups:
        name = (names or {}).get(tuple(g)) or (g[0] if len(g) == 1 else f"{g[0]} + {g[-1]}")
        for o in g:
            label[o] = name
    return s.map(label).fillna(""), list(dict.fromkeys(label[g[0]] for g in groups))


def group_small_nominal(s: pd.Series, minimum: int, other: str = "Outras") -> pd.Series:
    counts = s[s != ""].value_counts()
    small = set(counts[counts < minimum].index)
    if len(small) == 1:  # uma categoria isolada não vira "Outras" sozinha: junta com a menor restante
        rest = counts[~counts.index.isin(small)].sort_values()
        if len(rest):
            small.add(rest.index[0])
    return s.where(~s.isin(small), other)


def add_groupings(valid: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, list[str]]]:
    """Cria as colunas agrupadas e devolve a ordem das categorias de cada uma."""
    out = valid.copy()
    orders: dict[str, list[str]] = {}
    # experiência: 3 estratos planejados (seção 5.1), depois regra de n < 10 (seção 5.5)
    out["exp3"] = out["exp"].map(C.EXP_TO_STRATUM).fillna("")
    out["exp_estrato"], orders["exp_estrato"] = merge_small_ordinal(out["exp3"], C.EXP_STRATA, C.MIN_STRATUM, C.MERGED_NAMES)
    # categorias com menos de 5 respondentes não aparecem isoladas (seção 6.4)
    # "Não se aplica" (sem empresa) fica fora da escala ordinal de porte
    na = out["porte"] == "Não se aplica"
    merged, porte_order = merge_small_ordinal(out["porte"].where(~na, ""), [o for o in C.PORTE_ORDER if o != "Não se aplica"],
                                              C.MIN_CELL, C.MERGED_NAMES)
    out["porte_g"] = merged.where(~na, "Não se aplica")
    orders["porte_g"] = (["Não se aplica"] if na.any() else []) + porte_order
    for col in ("cargo", "lang", "canal"):
        out[f"{col}_g"] = group_small_nominal(out[col], C.MIN_CELL)
        base = C.CARGO_ORDER if col == "cargo" else None
        vals = [v for v in out[f"{col}_g"].unique() if v]
        ordered = [v for v in (base or []) if v in vals] or sorted(v for v in vals if v != "Outras")
        orders[f"{col}_g"] = ordered + [v for v in vals if v not in ordered and v != "Outras"] + (["Outras"] if "Outras" in vals else [])
    # parte das tarefas com IA: faixas com menos de 5 respondentes vão para a vizinha (seção 6.4)
    out["ia_pct_g"], orders["ia_pct_g"] = merge_small_ordinal(out["ia_pct"], C.IA_PCT_ORDER, C.MIN_CELL, C.MERGED_NAMES)
    orders["exp"] = C.EXP_ORDER
    return out, orders


def apply_manual_discards(coded: pd.DataFrame, manual: pd.DataFrame, already: set[int]) -> pd.DataFrame:
    log = []
    excluded = coded["linha"].isin(already)
    for _, m in manual.iterrows():
        idx = coded.index[coded["linha"] == m["linha"]]
        if len(idx) and not excluded[idx[0]]:
            log.append(
                {
                    "linha": int(m["linha"]),
                    "data_resposta": coded.at[idx[0], "timestamp"],
                    "regra": "M",
                    "motivo": m.get("motivo", "Descarte manual"),
                    "responsavel": f"{m.get('responsavel', '')} em {m.get('data', '')}".strip(),
                }
            )
            excluded[idx[0]] = True

    return pd.DataFrame(log, columns=LOG_COLUMNS)


def build_dataset(raw: pd.DataFrame, manual: pd.DataFrame | None = None,
                  apply_rules: bool | None = None) -> Dataset:
    warnings: list[str] = []
    df = rename_columns(raw)
    # "linha" = número da linha na planilha original (cabeçalho é a linha 1)
    df.insert(0, "linha", np.arange(2, len(df) + 2))
    coded = code_responses(df, warnings)
    apply_rules = C.APPLY_DISCARD_RULES if apply_rules is None else apply_rules
    flags = evaluate_quality_rules(coded)
    auto = flags if apply_rules else pd.DataFrame(columns=LOG_COLUMNS)
    manual_log = apply_manual_discards(coded, manual if manual is not None else pd.DataFrame(columns=["linha"]),
                                       set(auto["linha"]))
    discards = pd.concat([auto, manual_log], ignore_index=True) if len(manual_log) else auto
    valid, orders = add_groupings(coded[~coded["linha"].isin(discards["linha"])])
    return Dataset(raw=df, coded=coded, valid=valid, discards=discards, flags=flags, orders=orders, warnings=warnings)
