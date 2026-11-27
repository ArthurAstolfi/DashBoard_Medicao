## 1. Desenho do estudo

- **Estratégia:** survey transversal, anônimo, via Google Forms, com pré-registro (Parte 1)
- **Objetivo:** verificar se o uso de assistentes de IA está associado à aplicação de design patterns
- **QP1:** com que frequência a amostra usa IA e aplica patterns?
- **QP2:** o uso de IA está associado à aplicação de patterns?
- **QP3:** isso muda com o tempo de experiência?
- **Público:** pessoas com 18 anos ou mais que atuam ou já atuaram com desenvolvimento
- **Amostragem:** por conveniência e bola de neve · meta de 50 respostas (±14 p.p.)
- **Pré-teste:** 4 pessoas, fora da amostra

## 2. Codificação

- Itens de patterns: Nunca = 1 … Sempre = 5
- Item "SEM pensar em patterns" é invertido (6 − x)
- **Escore de patterns** = média dos 5 itens
- Pergunta de atenção não entra no escore
- Medida principal de IA: **frequência de uso**
- Respostas em branco saem só da análise afetada
- Grupos com menos de 5 pessoas não aparecem sozinhos

## 3. Testes usados

- **QP1:** frequências, mediana e IC 95% de Wilson
- **QP2 (principal):** correlação de Spearman, IC por bootstrap (10.000)
- **QP2 (complementares):** parte das tarefas e rotina × escore · correção de Holm
- **QP3:** Kruskal-Wallis entre estratos de experiência · correção de Holm
- **Exploratórias:** χ² e V de Cramér

## 4. Desvios do protocolo

- **D1 · Descartes:** nenhuma resposta descartada, as 52 são válidas (decisão com o professor)
- **D2 · Prazo:** coleta de 16/11 a 25/11; 13 respostas após o prazo foram mantidas
- **D3 · Experiência:** "3 a 5 anos" teve 9 respostas e foi juntado a "mais de 5" → **"3 anos ou mais"**
- **D4 · Grupos pequenos:** porte "Até 50" juntado a "51 a 500" → **"Até 500 pessoas"**; nominais pequenas viram "Outras"
- **D5 · Planilha:** limpeza e codificação feitas em Python, para ser reprodutível

## 5. Ameaças à validade

Ameaças à validade são os fatores que podem enfraquecer as conclusões deste estudo. Elas foram agrupadas em quatro tipos.

**Validade externa: dá para generalizar?** A amostra é por conveniência: a maior parte das respostas veio de grupos de WhatsApp, de divulgação dentro de empresas e de indicação de colegas. Há também concentração de pessoas de empresas grandes (mais de 500 funcionários) e de estagiários e juniores. Por isso, os resultados descrevem esta amostra, e não os desenvolvedores em geral.

**Validade de construto: medimos o que queríamos medir?** O escore de patterns teve α de Cronbach de 0,62, aceitável com ressalva. Além disso, houve efeito teto no uso de IA: ninguém respondeu "Nunca" ou "Mensalmente", o que deixa pouca variação para comparar.

**Validade interna: a relação é de causa?** O desenho é transversal, então os resultados mostram associação, não causa. A direção pode até ser a inversa: talvez quem já aplica patterns seja quem mais adota IA, e não a IA que leva aos patterns.

**Validade de conclusão: a análise tem força suficiente?** Com cerca de 50 respostas, o estudo só tem 80% de poder estatístico (a chance de detectar um efeito que realmente existe) para correlações de |ρ| ≥ 0,39. Efeitos menores podem passar despercebidos. Além disso, foram mantidas respostas que falhariam nos critérios de descarte; elas aparecem marcadas no dashboard, por transparência.

Por isso, todo resultado vem acompanhado de intervalo de confiança: para mostrar não só o número, mas também o quanto ele é incerto.
