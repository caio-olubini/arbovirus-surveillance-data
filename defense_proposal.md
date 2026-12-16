# Previsão multimodal de casos de dengue com modelos de linguagem: o que cada fonte de dados acrescenta

*Uma aplicação ao Brasil, com uma semana de antecedência*

## Resumo

A dengue é a arbovirose de maior carga no Brasil, e a previsão semanal de casos orienta a preparação da rede de saúde. Os sistemas em operação combinam o histórico de casos com clima e busca na internet; texto jornalístico entra raramente como bloco de variáveis medido em separado. A literatura da área trata a leitura do texto e a previsão de casos como problemas separados. Para dengue, a ligação entre os dois não foi medida.

A pergunta é o que cada fonte de dados acrescenta à previsão semanal de casos de dengue no Brasil. Quatro conjuntos de variáveis entram na comparação, acumulados um sobre o outro: o histórico do alvo, o histórico com clima, com busca na internet e com texto. O modelo e as métricas não mudam entre os conjuntos. Só o bloco de variáveis muda. A diferença entre dois conjuntos mede o que ele acrescenta.

O alvo são os casos suspeitos de dengue notificados ao SINAN, por semana epidemiológica de início dos sintomas, para o Brasil, com uma semana de antecedência. Cada conjunto é avaliado em três modelos de famílias diferentes: LightGBM (árvores de gradient boosting), LASSO (regressão linear penalizada) e LSTM (rede recorrente sobre a sequência temporal). As previsões são medidas fora da amostra em 153 semanas, entre 2022 e 2024, com métricas pontuais e probabilísticas, e comparadas com os baselines da área, entre eles a persistência e o InfoDengue.

Os dados vêm da infraestrutura ARBOILI, que reúne casos do SINAN, clima ERA5-Land, Google Trends, notícias da Agência Brasil e boletins do Ministério da Saúde. A base publicada por Borges et al. (Zenodo, CC BY 4.0) é reaproveitada como semente. O texto entra por três representações: léxico, embeddings e tópicos. A extração por um modelo de linguagem de grande porte (LLM) é avaliada como representação candidata.

Os ganhos de cada bloco são reportados com a incerteza, e um ganho indistinguível de zero é um resultado como qualquer outro. A avaliação é retrospectiva e cobre uma semana à frente, duas escolhas mais estreitas que o padrão da área.

## Cronograma

| Período | Atividade | Situação |
|---|---|---|
| Jun–Ago/2026 | Formulação do problema, revisão inicial da literatura, definição do escopo e das fontes de dados, montagem do repositório reprodutível | Concluído |
| Set/2026 | Coleta das bases: casos de dengue do SINAN, clima ERA5-Land, Google Trends, notícias da Agência Brasil e boletins do Ministério da Saúde | Concluído |
| Out/2026 | Transformação das bases em séries semanais por unidade federativa e documentação do método de cada família de dados | Concluído |
| Nov/2026 | Revisão bibliográfica (quatro famílias de representação de texto, 118 artigos fichados, e a linha de previsão de dengue); protocolo de comparação; desenho do experimento; construção do avaliador; medição dos dois baselines mais simples | Concluído |
| Dez/2026 | Baselines restantes (SARIMA, SARIMAX com busca, só-busca e InfoDengue) e os conjuntos de features histórico, clima e busca, nos três modelos; redação da introdução | Previsto |
| Jan/2027 | Conjunto com texto; comparação entre as representações; controle negativo; teste estatístico das doze comparações | Previsto |
| Fev/2027 | Robustez (por estado e horizonte de quatro semanas); limitações; manuscrito completo; fechamento, com revisão de estilo, reprodução do zero e depósito dos artefatos | Previsto |
| Mar/2027 | Defesa | Previsto |

## O que já está pronto

As cinco bases foram coletadas e transformadas em séries semanais: 595.061 notificações de dengue do SINAN, 18.036 registros de clima, 216.720 registros de busca, 4.569 artigos de notícia e 204 boletins. O avaliador está completo, com métricas pontuais e probabilísticas e 286 testes automatizados. A barra de comparação já está medida: a persistência erra 9.022 casos por semana na janela do estudo.

<!-- fora-do-pdf -->
## Parágrafo para o convite da banca

O trabalho mede o que cada fonte de dados acrescenta à previsão semanal de casos de dengue no Brasil, com uma semana de antecedência. Quatro conjuntos de variáveis se acumulam na comparação: o histórico de casos; o histórico com clima; os dois com busca na internet; e os três com texto de notícias e de boletins do Ministério da Saúde. O texto entra por vocabulário, vetores densos, tópicos e extração por modelos de linguagem. Cada conjunto roda em três modelos de famílias diferentes: árvores de gradient boosting (LightGBM), regressão linear penalizada (LASSO) e rede recorrente (LSTM). As previsões são medidas em semanas que os modelos não viram, 153 no total entre 2022 e 2024, e comparadas com os modelos de referência da área, entre eles a persistência e o InfoDengue, por métricas de erro e de probabilidade.
<!-- /fora-do-pdf -->
