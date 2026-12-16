# 00 — Protocolo de comparação das features

**Estado:** rascunho — criado em 2026-10-07, revisado em 2026-11-21, em
2026-12-11 e em 2026-12-16

## Por que este arquivo existe

Este arquivo fixa o que **não pode variar** entre os conjuntos comparados. O artigo
pergunta se as features multimodais carregam sinal relevante e quais valem a pena
incluir, contra abordagens mais simples. Os conjuntos `histórico`, `+ clima`,
`+ busca` e `+ texto` são as quatro versões dessa pergunta, e a notícia é uma
instância de feature multimodal — o mecanismo pelo qual a pergunta é respondida,
não o assunto do paper.

Se um conjunto aparecer melhor porque usou um split diferente, um horizonte
diferente ou uma métrica que favorece o seu tipo de erro, o que se publica é ruído
com cara de achado. Comparar conjuntos só vale com o resto fixo.

## Revisão — 2026-11-20: o artigo compara features, não representações

Até 2026-11-20 este arquivo abria dizendo que 01, 02 e 03 eram **representações
concorrentes** do mesmo corpus e que o artigo respondia "qual representação da
notícia prevê dengue melhor?". Isso era **estreito demais, e errado no sujeito**: o
artigo não é sobre a notícia, nem sobre os boletins. As representações (01, 02, 03)
são instâncias de feature multimodal, não o assunto.

A revisão de 2026-11-20 tirou quatro coisas do lugar, e todas as quatro estavam
aqui escritas de outro jeito:

1. **Clima e busca saem das condições fixas e viram conjuntos comparados.** Eram
   iguais em todos os braços; passam a entrar um a um, porque a pergunta é quais
   features incluir. As demais condições fixas continuam valendo.
2. **O resultado é um conjunto de ganhos medidos, não um número só.** São três,
   cada um medido contra o conjunto imediatamente anterior e reportado em cada
   modelo. Não existe "o ganho do texto" em número único.
3. **Granularidade espacial: BR no número principal, UF como robustez
   declarada** — não como leitura exploratória. A leitura por UF é feita e
   reportada; o número principal não depende dela. Motivo em "Riscos".
4. **Horizonte: 1 semana no número principal, 4 semanas como robustez
   declarada.** O horizonte maior deixa de ser trabalho futuro e passa a ser
   medido, porque a literatura da linha trabalha em 1–4 semanas e um desenho só de
   1 semana seria o mais estreito do campo ([06](06-desenho-do-experimento.md),
   eixo 1).

## Revisão — 2026-12-11: a regra de decisão ganha uma família primária

A revisão veio de uma pergunta de desenho: dois tipos de modelo é um bom desenho, ou
formalismo? Duas coisas mudaram.

1. **As comparações continuam separadas, e a concordância entre os dois tipos de
   modelo é evidência, não porteira.** O [plano](plano.md) resumia esta decisão
   dizendo que "cada ganho precisa aparecer nos dois tipos de modelo", e isso é uma
   conjunção: um ganho medido só no modelo sequencial viraria nada. Esta seção sempre
   disse o contrário, seis comparações testadas por si. **Fica a versão daqui**, e o
   resumo do plano foi corrigido junto. Motivo: exigir o efeito em duas medições
   correlacionadas dobra o tamanho de efeito necessário para o mesmo poder, e
   suprimiria um ganho positivo como se fosse ausência de ganho — o oposto do que a
   seção "O que o paper faz com esses números" promete.

2. **A comparação primária é pré-declarada.** Ela é o conjunto `+ texto` contra o
   **ensemble sem texto do próprio modelo**, nos três modelos. É a pergunta do artigo e a mais
   difícil das duas comparações que o conjunto de texto enfrenta. As demais ficam
   como família secundária, reportadas do mesmo jeito. Pré-declarar devolve poder ao
   que o artigo afirma: a família primária tem duas comparações, não oito.

## Revisão — 2026-12-16: três modelos de três famílias, no lugar de dois tipos

O modelo sequencial único (TFT) saiu do desenho. Rodam agora três modelos, cada um
de uma família diferente, e cada um nos quatro conjuntos de feature:

| Família | Modelo | Por que está aqui |
|---|---|---|
| árvore de gradient boosting | LightGBM | já era o modelo simples |
| linear penalizado | LASSO (regressão linear com penalização L1) | o piso interpretável, o mais próximo do que Koplewitz et al. 2022 (PLoS NTD) usaram |
| recorrente | LSTM (rede recorrente de memória de longo prazo) | Chen & Moraga 2025 deram ao LSTM com covariáveis de clima o melhor resultado de aprendizado de máquina no Rio, exceto em horizonte de 12 semanas |

A conta muda: 3 modelos × 4 conjuntos = **12 células**, e 3 + 9 = **12 comparações**
(3 primárias, 9 secundárias). O restante deste arquivo já está escrito com os números
novos. As duas seções de revisão acima descrevem o desenho de quando foram escritas
(dois tipos de modelo, duas comparações primárias e seis secundárias) e ficam como
registro. O TFT (Lim et al. 2021) fica na bibliografia como citação de contexto, e
não como modelo usado. O LSTM precisa de torch, que já existe como extra `embeddings`
do `pyproject.toml`; o `pyproject.toml` não mudou.

## Condições fixas (não podem variar entre os conjuntos)

| Item | Fixo em | Onde |
|---|---|---|
| Corpus | mesma versão congelada dos HTMLs (registrar hash + data) | `data/news/dengue/articles/` |
| Calendário | semana epidemiológica ancorada no domingo | `src/pipeline/epiweek.py` |
| Alvo | casos SINAN dengue **suspeitos** (toda notificação menos os descartados), na semana de **início de sintomas** | `SINAN_dengue_cases.parquet` |
| Grão espacial | **BR** no número principal; **UF como robustez declarada** | — |
| Horizonte | **1 semana**; **4 semanas** como robustez declarada | — |
| Janela pontuada | de **2022-01-30 a 2024-12-29** (**153 semanas**) para a grade inteira, com treino desde 2014; os conjuntos sem busca cobrem desde 2022-01-02 (157) | [plano](plano.md) §6 |
| Modelo | **não varia entre os conjuntos**: o mesmo LightGBM, o mesmo LASSO e o mesmo LSTM rodam nos quatro. Cada família tem um só representante, fixado em [desenho da grade](desenho-da-grade.md) | — |
| Split | rolling-origin, refit só com passado | `rolling_origin` |
| Métricas | MAE, RMSE, MAPE **e** WIS/CRPS/cobertura | `src/forecast/README.md` |

**Só varia o bloco de feature.** Um conjunto = um bloco de features → o mesmo
modelo → as mesmas métricas.

A janela pontuada é curta por uma razão que não se contorna: a série de busca
congelada começa em 2020-01-26 e termina em 2024-12-29, e o desenho exige 104
semanas de histórico antes da primeira previsão. Os conjuntos que usam busca só têm
feature a partir de 2022-01-23, então têm **153** semanas pontuadas em vez de 157. A
diferença entra declarada, não escondida.

**Correção em 2026-11-30.** Aqui dizia 154, e a tabela acima dizia 157 como janela
da grade. A conta antiga tomava 104 semanas de *série de busca*, disponíveis a partir
de 2022-01-23, sem descontar a defasagem de uma semana da covariável. O avaliador
exige 104 **pares** (caso da semana t, busca da semana t−1): o 104º par cai em
2022-01-23, mas ali é a última semana de treino, e a primeira semana com previsão é
2022-01-30. Medido nos parquets: 157 semanas nos três baselines sem busca e 153 nos
dois com busca. Como a comparação exige todos os conjuntos nas mesmas semanas, a
grade inteira sai sobre 153. Onde este arquivo diz 157 mais adiante, é a **janela
própria** dos dois ingênuos, medida de 2022-01-02 em diante, e não a janela da
comparação.

## Os conjuntos acumulados: o que entra em cada um

| Conjunto | O que esse conjunto soma |
|---|---|
| `histórico` | lags e sazonalidade do próprio alvo |
| `+ clima` | ERA5 por UF e semana epidemiológica |
| `+ busca` | Google Trends |
| `+ texto` | a representação de texto escolhida |

Três modelos de três famílias — LightGBM (árvore de gradient boosting), LASSO
(linear penalizado) e LSTM (recorrente) — × quatro conjuntos = **12 células da
grade**.

**O que o artigo reporta são três ganhos, um por conjunto:** `+clima − histórico`,
`+busca − +clima`, `+texto − +busca`. Não existe "o ganho da notícia" em número
único, e um paper que reporte um só não mostra de onde o número saiu.

**Cada ganho é reportado em cada modelo, separadamente**, com a incerteza das
semanas em que foi medido. A concordância entre os três modelos é evidência de
que o ganho não é artefato de uma família de modelo, e entra na discussão como força
do achado. Ela não é condição de validade: um ganho que aparece em um modelo só é um
resultado a reportar e discutir.

**São doze comparações pareadas**, em duas famílias declaradas antes da medição, com
a correção aplicada dentro de cada uma:

- **Família primária, três comparações.** O conjunto `+ texto` contra o **ensemble
  sem texto do próprio modelo**, uma por modelo (3 modelos).
- **Família secundária, nove comparações.** Os três ganhos entre conjuntos
  consecutivos (`+clima − histórico`, `+busca − +clima`, `+texto − +busca`) em cada
  modelo (3 ganhos × 3 modelos).

Total: 3 + 9 = 12.

O conjunto de texto é comparado com os dois vizinhos — o conjunto anterior e a média
de tudo que não usa texto —, porque em horizonte curto a média de vários modelos é um
número difícil de superar (Johansson 2019; Wu 2025), e um ganho medido apenas contra
o conjunto anterior pode vir do texto compensando um modelo mal ajustado, não da
informação que ele carrega.

**O que o paper faz com esses números:** reporta cada ganho nas semanas em que foi
medido, no grão declarado, com a incerteza, e discute o que eles indicam. Não existe
ganho mínimo abaixo do qual um resultado seria descartado, e o paper não declara
conjunto vencedor: um ganho pequeno ou indistinguível de zero é um resultado a
reportar como tal.

**O modelo é instrumento, não assunto.** O que varia entre as células é o bloco de
feature; o modelo fica parado. Por isso o artigo não compara os três modelos
entre si nem declara vencedor de arquitetura: os três existem para replicar o
achado sob estruturas de aprendizado diferentes (árvore, linear e recorrente). Um paper lido como benchmark de modelos
está respondendo outra pergunta.

**Dentro do conjunto `+ texto`**, as representações (léxico, embeddings, tópicos e
extração por LLM) são comparadas entre si, sob a mesma regra de decisão — com uma
exceção: a **extração por LLM está em standby desde 2026-11-21**, dependente de a
anotação manual terminar (passo 6 do [plano](plano.md); ver
[04](04-llm-extracao-estruturada.md)). Entram na grade **uma ou duas codificadoras
de embedding**; as outras variantes ficam como robustez declarada, porque cada
codificadora é uma grade inteira e não uma coluna a mais.

**A ablação sem texto é o conjunto `+ busca`** — tudo menos texto, alvo e clima e
busca juntos. É o delta que o artigo precisa reportar. O conjunto `histórico` é o
conjunto mais simples, não a ablação: sem clima nem busca, ele mede outra coisa.

**Controle negativo:** substituir o texto por vazio / constante / embaralhado. Se o
erro não mudar, o texto não está sendo usado e o ganho é artefato de arquitetura.
Ver `Tan et al. 2024` (arXiv:2406.16964; registrado em `articles/references.csv` em
2026-11-21) — remover o LLM de arquiteturas tipo Time-LLM empata ou melhora. **Não
confundir com Tam et al. 2024** (EMNLP Industry), que é sobre restrição de formato,
não sobre ablação.

## Baselines — fora dos quatro conjuntos, e com citação

| Baseline | Citação | O que ele testa |
|---|---|---|
| Persistência (casos da semana anterior) | Xiao 2025 ("naive"); tradição de Tashman 2000 | o resultado mais simples que existe; serve de referência para os demais |
| Naive sazonal (mesma semana do ano anterior) | tradição de competição (Tashman 2000) | quanto custa ignorar a tendência entre anos |
| SARIMA só com casos | Xiao 2025 ("DC"); Chen & Moraga 2025 (ARIMA) | o que o histórico sozinho entrega |
| SARIMAX casos + Google Trends | Xiao 2025 ("DCGT"); Chen & Moraga 2025 (SARIMAX) | o que a busca acrescenta ao histórico, num modelo estatístico em vez de aprendizado de máquina |
| Modelo linear **só** com Google Trends | Xiao 2025 ("GT") | se a busca substitui o alvo |
| InfoDengue bayesiano (binomial negativa hierárquica) | Codeço 2018; Bastos 2019; Xiao 2025 | o padrão operacional brasileiro |
| **Ensemble de todos os modelos** | Johansson 2019; Wu 2025 | em Johansson 2019 é o que fica à frente; em Wu 2025, o que fica no top-3 em 180+ localidades |

Os DOIs estão em [06](06-desenho-do-experimento.md).

**O baseline só-busca fica fora dos quatro conjuntos**, como comparação independente: ele
responde "a busca substitui o alvo?", que não é um dos conjuntos.

**O ensemble entra de dois jeitos, com papéis diferentes.** Os ensembles **sem texto**
(um por modelo, cada um a média dos conjuntos daquele modelo que não usam texto) entram
na regra de decisão: cada um é uma das duas comparações do conjunto de texto no seu modelo. O ensemble **global** (a média de tudo, texto
incluído) é descritivo — ele contém as mesmas células que estão sendo comparadas,
então não serve de referência para compará-las.

**O InfoDengue entra com prazo fechado.** Ele é reimplementado aqui, com um prazo
declarado de uma semana; se não convergir dentro do prazo, ele sai do experimento,
vira citação do sistema original e o desvio fica registrado. O que não acontece é
ele consumir o prazo inteiro do paper.

**Os dois ingênuos já medidos** (persistência e naive sazonal, BR, horizonte 1) têm
três números, porque o medidor pontua três janelas. "A janela longa" sozinho não diz
qual — há duas —, então cada uma vai nomeada:

| Janela | Semanas pontuadas | Persistência (MAE) | Naive sazonal |
|---|---|---|---|
| Painel padrão (2014–2026) | 557 | 4.047 | 30.714 |
| Longa (2016–2024) | 470 | 4.358 | 23.618 |
| **Do paper** (2022-01-02 a 2024-12-29) | **157** | **9.022** | **39.552** |

O número do paper é o da terceira linha. As duas primeiras são robustez declarada, e
citar a de 557 semanas como referência faz o problema parecer mais fácil do que ele
é. As três vivem em `data/forecast/`, e a tabela com o comando que produz cada uma
está em [`src/forecast/README.md`](../src/forecast/README.md) §1. A janela do paper
exige as duas flags juntas (`--to-year 2024 --score-from 2022`); só `--score-from`
deixa o painel ir até 2026 e devolve 244 semanas pontuadas, não 157.

## Regras de vazamento

- Nenhum artigo publicado **depois** da origem da previsão entra no braço.
- O corpus vai até 2026 e os modelos pré-treinados podem "conhecer" os desfechos
  (dengue 2024 foi recorde e está em toda parte). Preferir pesos abertos com data
  de corte conhecida; registrar o corte de cada modelo usado.
- SINAN tem atraso de notificação e revisão — a série de uma EW é reescrita depois.
  Isso afeta qualquer avaliação de nowcasting.
- O nosso alvo é **forecast** de casos suspeitos por início de sintomas, com 1
  semana à frente. Não é nowcast e não tem corte de maturidade; a diferença em
  relação ao Xiao 2025 (nowcast com 15 semanas de maturidade) tem que estar escrita
  no texto ([06](06-desenho-do-experimento.md), eixo 2).

## Riscos do desenho

- **Descompasso espacial, com o tamanho medido.** O corpus é de **uma fonte
  nacional** (Agência Brasil, 4.569 artigos), mas as tabelas de features têm
  **28 localidades** — BR e as 27 UF — de 2002-02-17 a 2026-09-13. As linhas de UF
  são **atribuição por indicação locativa** no texto, não contagem por estado: um
  artigo que cita três estados conta nos três, e por isso as linhas de UF somam
  7.223 menções para 4.369 artigos nacionais — elas **não somam a linha BR e não
  devem ser lidas como contagem por estado**. A linha BR contém todo artigo, por
  construção. É a razão de o número principal ser BR.
- **Semanas sem artigo.** A linha BR tem **965 semanas com pelo menos um artigo**
  dentro de um intervalo de 1.283 semanas — 318 semanas sem nenhum artigo, que
  não aparecem na tabela. Mascarar semana sem artigo e usar um
  indicador explícito de "sem notícia", para o modelo distinguir ausência de sinal
  de sinal neutro. Nacionalmente são ~3,6 artigos/semana; numa UF, a maioria das
  semanas fica em zero.
- **Poder estatístico.** 153 semanas pontuadas é pouco para um teste pareado com
  correção, e o horizonte de 1 semana é onde o histórico sozinho explica quase tudo
  ([06](06-desenho-do-experimento.md), eixo 1). A família primária pré-declarada
  (três comparações) protege a pergunta do artigo; a família secundária (nove) é
  onde o poder é fino, e um ganho pequeno ali pode não ser detectável. Isso entra
  como limitação declarada, não como desculpa depois.
- **Endogeneidade.** Cobertura segue casos. Granger aqui é ordenação temporal
  preditiva, nunca mecanismo. Ver a literatura de viés de notificação (caxumba,
  Cryptosporidium) citada em 01.
- **Comparação de métricas.** Métricas pontuais e probabilísticas podem escolher
  modelos diferentes. Reportar as duas e dizer quando divergirem.

## Pendências / próximo passo

- [ ] Congelar e versionar a versão do corpus usada (hash dos HTMLs + data).
- [x] Definir o horizonte de previsão. **1 semana** no número principal, **4
      semanas** como robustez declarada — os dois medidos, porque a linha trabalha
      em 1–4 semanas e o avaliador já aceita horizonte maior.
- [x] Decidir alvo em nível ou log, e por UF ou BR. **Nível, BR** no número
      principal; **UF como robustez declarada**, com o tamanho do descompasso
      medido (ver "Riscos"). Log é decisão de modelo e pertence ao modelo.
- [x] Escrever o baseline "sem texto" antes de qualquer representação — ele é a
      referência. **Medido:** persistência MAE **9.022** e naive sazonal **39.552**
      casos/semana na janela própria dos dois ingênuos (157 semanas, 2022-01-02 a
      2024-12-29), com
      treino desde 2014; na janela longa de 2016–2024 (470 semanas), 4.358 e 23.618.
      A persistência é a referência que vale: em horizonte de 1 semana a curva é
      quase toda autocorrelação, e o naive sazonal paga 4,4× por ignorar a tendência
      entre anos. Falta o "sem texto" com busca e clima, que é o conjunto `+ busca`.
- [ ] Decidir quais **uma ou duas codificadoras de embedding** entram na grade, e
      declarar as outras como robustez.

Números, comandos e o contrato compartilhado: [`src/forecast/README.md`](../src/forecast/README.md).
