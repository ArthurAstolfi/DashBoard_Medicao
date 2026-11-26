# Survey · IA e Design Patterns — Dashboard

Dashboard em **Streamlit** do trabalho final de *Experimentação em Engenharia de Software* (2º/2026):
um survey pré-registrado sobre a relação entre o uso de assistentes de IA e a prática de design
patterns por desenvolvedores de software.

O dashboard **lê os dados brutos do formulário** a cada carregamento e refaz a limpeza, a codificação e
a análise no código, de modo que qualquer resultado pode ser rastreado até a linha da planilha original.

## O que o dashboard mostra

**Dashboard** (o que o enunciado exige)

| Página | Requisito atendido |
|---|---|
| 👥 **Perfil da amostra** | respostas recebidas, descartadas e válidas; coleta no tempo; perfil dos respondentes |
| 📶 **Itens Likert** | barras divergentes dos itens de patterns e de IA; comparação entre segmentos |
| 🔬 **Questões de pesquisa** | QP1–QP3 com teste, p-valor (bruto e Holm), tamanho de efeito, IC e margem de erro; regras de contingência |
| 🧮 **Confiabilidade (α)** | α de Cronbach (bruto, padronizado, IC bootstrap) e decisão da seção 5.5 |
| 📝 **Metodologia e desvios** | desenho, plano executado e desvios em relação ao protocolo |

**Apoio** (extras, úteis na defesa)

| Página | Para quê |
|---|---|
| 🧭 **Explorador** | análises exploratórias da seção 5.4 (χ² / V de Cramér, escore por segmento): ajuda na "mudança de cenário" |
| 🗂️ **Dados e codificação** | verificações de qualidade (critérios da seção 5.2), dados brutos e codificados, dicionário |

Os **filtros por segmento** (estrato de experiência, situação, porte, linguagem, canal) ficam na barra lateral
e valem para todas as páginas. Recortes com menos de 5 pessoas não são exibidos (seção 6.4).

## Questões de pesquisa e plano de análise (protocolo, seção 5.3)

| Análise | Teste | Efeito | Correção |
|---|---|---|---|
| QP1 · descritiva | frequências, mediana, IQR, proporções com IC de Wilson | IC e margem de erro | — |
| **QP2 · principal** | Spearman: frequência de uso de IA × escore de patterns | ρ com IC bootstrap (10.000) | nenhuma |
| QP2 · complementar | Spearman: parte das tarefas e “faz parte da rotina” × escore | ρ com IC bootstrap | Holm |
| QP3 (a) | Kruskal-Wallis do escore por estrato de experiência (+ Dunn se significativo) | ε² = (H − k + 1)/(n − k) | Holm |
| QP3 (b) | Spearman dentro de cada estrato | ρ com IC bootstrap | Holm |

Plano, escalas e regras ficam em [`survey/config.py`](survey/config.py) e [`survey/analysis.py`](survey/analysis.py).

## Como executar

Pré-requisito: Python 3.10 ou mais recente.

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

O dashboard abre em <http://localhost:8501>.

## De onde vêm os dados

O dashboard lê o export bruto do formulário em `data/raw/respostas.csv` (no Google Sheets:
*Arquivo › Fazer download › Valores separados por vírgula*). A planilha original fica **somente leitura**
e **não é publicada na web** (seção 6.4 do protocolo), por isso `data/raw/` está no `.gitignore`:
quem clonar o repositório precisa colocar o CSV nessa pasta antes de rodar.

## Publicação (Streamlit Community Cloud)

O app publicado lê os dados de um *secret* em vez do arquivo, para que a planilha não vá para o GitHub:

1. Em [share.streamlit.io](https://share.streamlit.io), **Create app** → repositório `DashBoard_Medicao`, branch `main`, arquivo `app.py`.
2. Em **Advanced settings › Secrets**, cole o conteúdo no formato:
   ```toml
   respostas_csv = '''
   Carimbo de data/hora,Você concorda em participar?,...
   16/11/2026 15:34:42,Li e concordo em participar,...
   '''
   ```
3. Depois do deploy, em **Settings › Sharing**, deixe o app privado e convide por e-mail só o grupo e o professor (seção 6.4).

Cada `git push` no `main` atualiza o app publicado automaticamente.

## Limpeza e codificação

Por decisão acordada com o professor, **todas as 52 respostas são válidas** (`APPLY_DISCARD_RULES = False`
em `survey/config.py`). Os 6 critérios da seção 5.2 continuam calculados como *verificações de qualidade*:
TCLE, 18 anos ou mais, população-alvo, pergunta de atenção, mesma opção nos 5 itens de patterns e duplicata
evidente. Itens em branco tiram a resposta só das análises que dependem deles (casos completos).

- Itens de patterns: *Nunca = 1 … Sempre = 5*; o item invertido vira 6 − x; escore = média dos 5 itens.
- Experiência: estratos < 3 · 3 a 5 · > 5 anos; estratos com menos de 10 respostas são agregados ao vizinho.
- Categorias com menos de 5 pessoas não aparecem isoladas (porte agregado à vizinha; nominais → "Outras").
- Descartes manuais, se precisarem, vão em [`data/descartes_manuais.csv`](data/descartes_manuais.csv).

## Estrutura do repositório

```
app.py                     # entrada do Streamlit: fonte dos dados, filtros e navegação
survey/
  config.py                # colunas, escalas, construtos, segmentos e questões de pesquisa
  data.py                  # leitura do CSV, verificações de qualidade, codificação e agrupamentos
  stats.py                 # Cronbach, Spearman (IC bootstrap), Kruskal-Wallis, Dunn, Mann-Whitney, χ², Holm, margem de erro
  analysis.py              # plano de análise pré-registrado (QP1–QP3, família de Holm, contingências)
  charts.py                # gráficos Plotly (Likert divergente, perfis, sunburst, dispersão, boxplots, gauge)
  theme.py                 # tema escuro: paleta, CSS e componentes (cards, seções, badges)
  views.py                 # páginas do dashboard
docs/metodologia.md        # texto da página "Metodologia e desvios" (editável)
data/
  raw/                     # dados brutos (fora do Git)
  descartes_manuais.csv    # log de descartes decididos pelo grupo
tests/test_stats.py        # testes das funções estatísticas e do pipeline
.streamlit/                # tema escuro
```

## Testes

```bash
pip install pytest
pytest -q
```

## Ética e LGPD

- O formulário não coleta nome, e-mail nem outros dados identificáveis.
- Dados brutos e credenciais ficam fora do repositório (`.gitignore`).
- O dashboard não usa "Publicar na web"; a leitura via API usa escopo somente leitura.
