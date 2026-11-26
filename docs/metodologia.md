> Este texto é lido de `docs/metodologia.md`. Edite o arquivo para manter a página atualizada.

## 1. Desenho do estudo (protocolo, seções 1 e 2)

| Elemento | Descrição |
|---|---|
| Estratégia | Survey transversal, autoaplicado, anônimo, via Google Forms, com pré-registro (Parte 1) |
| Objetivo (GQM) | **Analisar** o uso de assistentes de IA no desenvolvimento de software **com o propósito de** caracterizar esse uso e verificar sua associação com a aplicação de design patterns, **com respeito à** frequência percebida de aplicação de design patterns, **do ponto de vista de** desenvolvedores de software, **no contexto de** profissionais e estudantes com prática de desenvolvimento, maiores de 18 anos, em novembro de 2026 |
| QP1 | Com que frequência os desenvolvedores da amostra usam assistentes de IA e aplicam design patterns? |
| QP2 | Existe associação entre a frequência de uso de assistentes de IA e a frequência percebida de aplicação de design patterns? |
| QP3 | O nível de aplicação de design patterns, e sua associação com o uso de IA, difere conforme o tempo de experiência? |
| População-alvo | Pessoas com 18 anos ou mais que atuam ou já atuaram com desenvolvimento de software (profissionais e estudantes) |
| Amostragem | Não probabilística, por conveniência e bola de neve; meta de 50 respostas válidas (±14 p.p. no pior caso) |
| Pré-teste | 4 pessoas, antes da divulgação; respostas em planilha separada, fora da amostra |

## 2. Codificação (seção 5.1)

- Itens de patterns: Nunca = 1 … Sempre = 5; o item *"Escrevo código novo SEM pensar em nenhum pattern conhecido"* é invertido (6 − x).
- **Escore de patterns** = média dos 5 itens pontuados. A pergunta de atenção não entra em nenhum escore.
- **Frequência de uso de IA** é a medida principal; *parte das tarefas* e *"faz parte da minha rotina"* são medidas alternativas.
- Itens em branco: a resposta sai só das análises que dependem deles (casos completos), e o *n* de cada análise é informado.
- Categorias com menos de 5 respondentes não aparecem isoladas (seção 6.4).

## 3. Plano de análise executado (seções 5.3 a 5.5)

| Análise | Teste | Efeito | Correção |
|---|---|---|---|
| QP1 (descritiva) | Frequências, mediana, IQR; proporções com IC 95% de Wilson; barras divergentes | IC e margem de erro | — |
| **QP2 (principal)** | Spearman bilateral, frequência de uso de IA × escore | ρ com IC 95% por bootstrap (10.000) | nenhuma (único teste principal) |
| QP2 (complementar) | Spearman: parte das tarefas × escore; "faz parte da rotina" × escore | ρ com IC 95% bootstrap | Holm |
| QP3 (a) | Kruskal-Wallis do escore por estrato; Dunn só se significativo | ε² = (H − k + 1)/(n − k) | Holm |
| QP3 (b) | Spearman dentro de cada estrato (exploratório) | ρ com IC 95% bootstrap | Holm |
| Exploratórias | χ² / V de Cramér (ex.: canal × uso de IA, viés de amostra) | V de Cramér | marcadas como exploratórias |

Regras de contingência avaliadas automaticamente na aba *Contingências*: faixa do α do escore de patterns,
α sem o item invertido (sensibilidade), α padronizado dos itens de IA, pouca variação no uso de IA (≥ 75% numa
categoria) e QP2 sem estudantes sem vínculo profissional.

## 4. Desvios em relação ao protocolo da Parte 1

| # | Planejado | Executado | Justificativa |
|---|---|---|---|
| D1 | Descartar respostas pelos 6 critérios da seção 5.2 | **Nenhuma resposta descartada: as 52 são válidas.** Os critérios continuam calculados como *verificações de qualidade* (página Dados e codificação) | Decisão acordada com o professor |
| D2 | Coleta de 14/11 a 24/11/2026 às 23:59 | Primeira resposta em 16/11 e última em 25/11 às 17:43; 13 respostas chegaram depois do prazo e foram mantidas | Divulgação começou depois do previsto e o formulário não foi fechado no prazo |
| D3 | Estratos de experiência: < 3 · 3 a < 6 · ≥ 6 anos | Faixas do formulário permitem < 3 · 3 a 5 · mais de 5 anos. O estrato "3 a 5 anos" teve 9 respostas (< 10) e foi agregado a "mais de 5" pela regra da seção 5.5, formando **"3 anos ou mais"** | O protocolo já marcava os cortes como "a conferir"; a agregação segue a regra pré-registrada. A QP3 ficou com 2 estratos e a família de Holm com 5 testes (eram 6) |
| D4 | Categorias com < 5 respondentes agregadas à vizinha | Porte "Até 50 pessoas" (3) agregado a "51 a 500" → **"Até 500 pessoas"**; "Não se aplica" mantido à parte (fora da escala de porte). Nas nominais, categorias pequenas viram **"Outras"** | Regra da seção 6.4; "vizinha" não é definida para variáveis nominais |
| D5 | Cópia de análise na planilha, com aba de log | Limpeza, codificação e log feitos em código (Python), lendo a planilha original só para leitura | Torna o processo reprodutível e auditável sem editar a planilha original |

## 5. Ameaças à validade e limitações observadas (seção 7)

- **Amostra por conveniência e bola de neve:** a maioria veio de WhatsApp, repasse em empresas e indicação de colega.
  Os resultados descrevem esta amostra, e a margem de erro não é garantia para a população.
- **Concentração:** predominância de empresas com mais de 500 pessoas e de estagiários e juniores.
- **Efeito teto e pouca variação no uso de IA**, como antecipado no pré-teste: ninguém respondeu "Nunca" ou
  "Mensalmente", o que limita a força das correlações.
- **Confiabilidade do escore de patterns** na faixa "aceitável com ressalva" (0,60–0,70): o escore é mantido,
  como pré-registrado, e a limitação é declarada.
- **Respostas que falhariam nos critérios de descarte** (atenção, straightlining, fora da população) foram mantidas
  (D1). A aba *Verificações de qualidade* mostra quais são, para transparência.
- **Desenho transversal:** associação percebida, não causa; a direção da relação pode ser inversa.
- **Poder:** com n ≈ 50, só efeitos de |ρ| ≈ 0,39 ou mais têm 80% de poder; por isso os resultados vêm com IC.
