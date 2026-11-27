"""Configuração central do survey: colunas, escalas, construtos e questões de pesquisa.

Tudo que é "decisão de protocolo" mora aqui. Se o protocolo da Parte 1 mudar
(ou se algo divergir dele), ajuste este arquivo e registre o desvio em
docs/metodologia.md.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Mapeamento das colunas do Google Forms -> nomes curtos
# Cada chave curta é encontrada procurando o trecho de texto no cabeçalho.
# A ordem importa: o primeiro cabeçalho que contém o trecho é usado.
# ---------------------------------------------------------------------------
COLUMNS: dict[str, str] = {
    "timestamp": "Carimbo de data/hora",
    "consent": "concorda em participar",
    "age18": "18 anos ou mais",
    "dev": "atua ou já atuou com desenvolvimento",
    "dp1": "[Escolho um design pattern antes",
    "dp2": "[Refatoro código para introduzir um pattern",
    "dp3": "[Verifico se o código novo segue os patterns",
    "attention": "[Para esta linha, marque",
    "dp4": "[Justifico a escolha de um pattern",
    "dp5": "[Escrevo código novo SEM pensar",
    "ia_freq": "Com que frequência você usa assistentes de IA",
    "ia_pct": "Em que parte das suas tarefas",
    "ia_rotina": "fazem parte da minha rotina",
    "ia_usos": "Para que você usa assistentes de IA",
    "exp": "Há quanto tempo você trabalha",
    "cargo": "Qual a sua situação atual",
    "lang": "Qual linguagem você mais usa",
    "porte": "Qual o porte da empresa",
    "canal": "Onde você viu este questionário",
}

# Rótulos legíveis para os itens (usados nos gráficos)
ITEM_LABELS: dict[str, str] = {
    "dp1": "Escolho um pattern antes de implementar",
    "dp2": "Refatoro para introduzir um pattern",
    "dp3": "Verifico se o código segue os patterns do projeto",
    "dp4": "Justifico a escolha de um pattern (revisão/doc/time)",
    "dp5": "Escrevo código SEM pensar em patterns (invertido)",
    "ia_freq": "Frequência de uso de IA",
    "ia_pct": "Parcela das tarefas com IA",
    "ia_rotina": "IA faz parte da minha rotina",
}

# Rótulos curtos (tabelas e gráficos estreitos)
ITEM_SHORT: dict[str, str] = {
    "dp1": "Escolhe pattern antes",
    "dp2": "Refatora para pattern",
    "dp3": "Verifica aderência",
    "dp4": "Justifica a escolha",
    "dp5": "Sem pensar em pattern (inv.)",
    "ia_freq": "Frequência de uso",
    "ia_pct": "Parcela das tarefas",
    "ia_rotina": "Faz parte da rotina",
}

# ---------------------------------------------------------------------------
# Escalas
# ---------------------------------------------------------------------------
FREQ5 = ["Nunca", "Raramente", "Às vezes", "Frequentemente", "Sempre"]
FREQ5_CODE = {v: i + 1 for i, v in enumerate(FREQ5)}

IA_FREQ_ORDER = ["Nunca", "Mensalmente", "Semanalmente", "Diariamente", "Várias vezes ao dia"]
IA_FREQ_CODE = {
    "Nunca": 1,
    "Raramente": 2,
    "Mensalmente": 2,
    "Semanalmente": 3,
    "Diariamente": 4,
    "Várias vezes ao dia": 5,
}

IA_PCT_ORDER = ["0%", "1–25%", "26–50%", "51–75%", "76–100%"]
IA_PCT_CODE = {"0%": 1, "Não uso": 1, "1–25%": 2, "26–50%": 3, "51–75%": 4, "76–100%": 5}

LIKERT5_LABELS = {
    1: "1 · Discordo totalmente",
    2: "2",
    3: "3 · Neutro",
    4: "4",
    5: "5 · Concordo totalmente",
}

EXP_ORDER = ["Menos de 1 ano", "De 1 a menos de 3 anos", "De 3 a 5 anos", "Mais de 5 anos"]
EXP_CODE = {v: i + 1 for i, v in enumerate(EXP_ORDER)}
EXP_SHORT = {
    "Menos de 1 ano": "< 1 ano",
    "De 1 a menos de 3 anos": "1–3 anos",
    "De 3 a 5 anos": "3–5 anos",
    "Mais de 5 anos": "> 5 anos",
}

CARGO_ORDER = [
    "Estudante sem atuação profissional",
    "Estagiário(a)",
    "Desenvolvedor(a) júnior",
    "Desenvolvedor(a) pleno",
    "Desenvolvedor(a) sênior",
    "Liderança técnica ou arquitetura",
]
PORTE_ORDER = ["Não se aplica", "Até 50 pessoas", "51 a 500 pessoas", "Mais de 500 pessoas"]

IA_USOS = [
    "Autocompletar código",
    "Tirar dúvidas em chat",
    "Gerar funções ou arquivos inteiros",
    "Agentes que editam vários arquivos",
    "Revisar ou explicar código",
    "Sugerir design ou arquitetura",
]

# Itens com escala invertida (codificados como 6 − x)
REVERSED_ITEMS = ["dp5"]

# Pergunta de atenção: resposta esperada
ATTENTION_EXPECTED = "Raramente"

# ---------------------------------------------------------------------------
# Construtos (medidos por mais de um item)
# ---------------------------------------------------------------------------
CONSTRUCTS: dict[str, dict] = {
    "DP": {
        "nome": "Prática de design patterns",
        "itens": ["dp1", "dp2", "dp3", "dp4", "dp5"],
        "escala": "Ordinal (frequência, 5 pontos: Nunca → Sempre)",
    },
    "IA": {
        "nome": "Intensidade de uso de assistentes de IA",
        "itens": ["ia_freq", "ia_pct", "ia_rotina"],
        "escala": "Ordinal (3 itens recodificados para 1–5)",
    },
}

# Índice do construto = média dos itens codificados (1–5).
# Limiar usado para relatar a proporção "alta aplicação de patterns" com IC de Wilson (QP1):
HIGH_THRESHOLD = 4.0

# ---------------------------------------------------------------------------
# Estratos de experiência (seção 5.1) e regras de agrupamento (seções 5.5 e 6.4)
# O protocolo previa < 3 · 3 a < 6 · ≥ 6 anos; as faixas do formulário permitem
# < 3 · 3 a 5 · mais de 5 anos (desvio declarado na metodologia).
# ---------------------------------------------------------------------------
EXP_STRATA = ["Menos de 3 anos", "De 3 a 5 anos", "Mais de 5 anos"]
EXP_TO_STRATUM = {
    "Menos de 1 ano": "Menos de 3 anos",
    "De 1 a menos de 3 anos": "Menos de 3 anos",
    "De 3 a 5 anos": "De 3 a 5 anos",
    "Mais de 5 anos": "Mais de 5 anos",
}
# nomes das categorias agregadas
MERGED_NAMES = {
    ("De 3 a 5 anos", "Mais de 5 anos"): "3 anos ou mais",
    ("Menos de 3 anos", "De 3 a 5 anos"): "Até 5 anos",
    ("Até 50 pessoas", "51 a 500 pessoas"): "Até 500 pessoas",
    ("51 a 500 pessoas", "Mais de 500 pessoas"): "Mais de 50 pessoas",
    ("0%", "1–25%"): "Até 25%",
    ("1–25%", "26–50%"): "1–50%",
    ("0%", "1–25%", "26–50%"): "Até 50%",
}
MIN_STRATUM = 10  # estratos com menos de 10 respostas são agregados ao vizinho
MIN_CELL = 5  # categorias/células com menos de 5 respondentes não aparecem isoladas

# ---------------------------------------------------------------------------
# Segmentos disponíveis como filtro (colunas já agrupadas pela regra de n < 5)
# ---------------------------------------------------------------------------
SEGMENTS: dict[str, dict] = {
    "exp_estrato": {"rotulo": "Experiência (estrato)"},
    "cargo_g": {"rotulo": "Situação atual"},
    "porte_g": {"rotulo": "Porte da empresa"},
    "lang_g": {"rotulo": "Linguagem principal"},
    "canal_g": {"rotulo": "Canal de origem"},
}

# ---------------------------------------------------------------------------
# Questões de pesquisa (seção 1.2) e plano de análise (seção 5.3)
# ---------------------------------------------------------------------------
RESEARCH_QUESTIONS = {
    "QP1": "Com que frequência os desenvolvedores da amostra usam assistentes de IA e aplicam design patterns?",
    "QP2": "Existe associação entre a frequência de uso de assistentes de IA e a frequência percebida de aplicação de design patterns?",
    "QP3": "O nível de aplicação de design patterns, e sua associação com o uso de IA, difere conforme o tempo de experiência do desenvolvedor?",
}

BOOTSTRAP_N = 10_000  # reamostragens para o IC do ρ de Spearman
LOW_VARIATION_SHARE = 0.75  # se ≥ 75% numa única categoria de frequência de IA → Mann-Whitney complementar
STUDENT_LABEL = "Estudante sem atuação profissional"

ALPHA = 0.05
Z95 = 1.96

# Regras automáticas de descarte (R1–R5).
# Desligadas: por decisão acordada com o professor, todas as respostas recebidas são válidas.
# As regras continuam sendo avaliadas e aparecem como "sinalizações de qualidade" (sem excluir ninguém).
# Descartes manuais em data/descartes_manuais.csv continuam valendo.
APPLY_DISCARD_RULES = False
