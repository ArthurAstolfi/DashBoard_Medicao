"""Dashboard do survey "IA e Design Patterns" — Experimentação em Engenharia de Software.

Execute com:  streamlit run app.py
"""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from survey import config as C
from survey import data as D
from survey import theme as T
from survey import views as V

st.set_page_config(page_title="Survey · IA e Design Patterns", page_icon="📊", layout="wide")
T.inject_css()
st.logo(
    "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='200' height='40'>"
    "<rect width='40' height='40' rx='10' fill='%23c8ff3d'/>"
    "<text x='20' y='27' font-family='monospace' font-weight='800' font-size='17' text-anchor='middle' fill='%2307080a'>IA</text>"
    "<text x='52' y='27' font-family='sans-serif' font-weight='700' font-size='16' fill='%23f3f4f6'>Design Patterns</text></svg>",
    size="large",
)


# ---------------------------------------------------------------------------
# Dados brutos: export do formulário em data/raw/respostas.csv
# ---------------------------------------------------------------------------
def code_version() -> str:
    """Assinatura do código que monta o Dataset.

    O st.cache_data só olha o corpo de load_dataset; sem isso, um deploy novo no
    Streamlit Cloud (que recarrega o código sem reiniciar o processo) reaproveita
    um Dataset montado pelo código antigo.
    """
    import hashlib

    h = hashlib.sha256()
    for mod in (D, C):
        h.update(Path(mod.__file__).read_bytes())
    h.update(D.MANUAL_DISCARDS_CSV.read_bytes() if D.MANUAL_DISCARDS_CSV.exists() else b"")
    return h.hexdigest()


@st.cache_data(show_spinner=False)
def load_dataset(content: bytes, version: str) -> D.Dataset:
    return D.build_dataset(D.read_csv_bytes(content), D.read_manual_discards())


def raw_bytes() -> bytes | None:
    """Local: data/raw/respostas.csv. Publicado (Streamlit Cloud): secret `respostas_csv`."""
    if D.RAW_CSV.exists():
        return D.RAW_CSV.read_bytes()
    try:
        return st.secrets["respostas_csv"].strip().encode("utf-8")
    except (KeyError, FileNotFoundError, st.errors.StreamlitSecretNotFoundError):
        return None


content = raw_bytes()
if content is None:
    st.error("Dados não encontrados: coloque o CSV exportado do formulário em `data/raw/respostas.csv` "
             "ou configure o secret `respostas_csv` no Streamlit Cloud.")
    st.stop()
ds = load_dataset(content, code_version())

# ---------------------------------------------------------------------------
# Filtros por segmento (aplicados às respostas válidas)
# ---------------------------------------------------------------------------
st.sidebar.header("Filtros por segmento")
filtered = ds.valid
active = []
for key, seg in C.SEGMENTS.items():
    present = set(ds.valid[key].replace("", None).dropna())
    values = [v for v in ds.orders[key] if v in present]
    chosen = st.sidebar.multiselect(seg["rotulo"], values, placeholder="Todos", key=f"f_{key}")
    if chosen:
        filtered = filtered[filtered[key].isin(chosen)]
        active.append(f"{seg['rotulo']}: {', '.join(chosen)}")

if active:
    st.sidebar.warning(f"Filtro ativo: **{len(filtered)}** de {len(ds.valid)} respostas válidas.")
    if st.sidebar.button("Limpar filtros"):
        for key in C.SEGMENTS:
            st.session_state.pop(f"f_{key}", None)
        st.rerun()

ctx = V.Context(ds=ds, df=filtered, filters=active)

pages = {
    "Dashboard": [
        st.Page(lambda: V.page_overview(ctx), title="Perfil da amostra", icon="👥", url_path="perfil", default=True),
        st.Page(lambda: V.page_likert(ctx), title="Itens Likert", icon="📶", url_path="likert"),
        st.Page(lambda: V.page_questions(ctx), title="Questões de pesquisa", icon="🔬", url_path="questoes"),
        st.Page(lambda: V.page_reliability(ctx), title="Confiabilidade (α)", icon="🧮", url_path="confiabilidade"),
        st.Page(lambda: V.page_methodology(ctx), title="Metodologia e desvios", icon="📝", url_path="metodologia"),
    ],
    "Apoio": [
        st.Page(lambda: V.page_explorer(ctx), title="Explorador", icon="🧭", url_path="explorador"),
        st.Page(lambda: V.page_data(ctx), title="Dados e codificação", icon="🗂️", url_path="dados"),
    ],
}
st.navigation(pages).run()
