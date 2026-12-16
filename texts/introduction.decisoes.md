# Decisões — introduction

Revisão de 2026-12-08, sobre o texto no commit `bb24ea8`.
Argumentos: 20. Ratificados: 8. Alterados: 12. Abertos: 1.

(O aberto é a citação do EPIFORGE, que ficou sem referente: ver D14.)

Como ler: `ratificada` quer dizer que a escolha que já estava no texto foi
confirmada por você; `alterada`, que o texto mudou. Toda entrada alterada diz
qual frase caiu e o que quebrava se a escolha fosse outra. Uma unidade só sai de
`aberta` com a escolha vinda do autor, com motivo.

A revisão de 2026-12-08 foi uma rodada de perguntas, uma por argumento, com os
trechos do texto à vista. As entradas D02 a D18 são o resultado dela.

A **segunda passada**, na mesma data, nasceu de duas correções suas sobre o texto
que a rodada tinha produzido: a frase das duas escolhas declaradas (D14) e a voz
do manuscrito (D19). As duas entradas dizem o que caiu.

A **terceira passada**, ainda na mesma data, nasceu de uma terceira correção sua:
o último parágrafo da introdução tinha ficado redundante, e a frase da avaliação
retrospectiva não significava nada. D14 voltou a mudar, D15 mudou de lugar e D20
nasceu do recado. As três entradas dizem o que caiu.

**Uma escolha está aberta:** a citação do EPIFORGE (Pollett et al., 2021) ficou
sem referente e saiu da lista de referências, que passou de 28 para 27 entradas.
Ver D14.

---

## D01 — a contagem de casos é medição deste repositório

- **Pergunta:** de onde vêm os 1.696.058 casos de 2023 e os 6.540.507 de 2024, e o
  que a citação cobre?
- **No texto:** `texts/introduction.md`, primeiro parágrafo
- **Opções:**
  - **A** — manter os números, declarando a regra de contagem
  - **B** — tirar os números e manter só a citação
  - **C** — buscar boletim publicado que afirme o total de 2024
- **Escolhida:** A
- **Motivo:** os dois totais são medição deste repositório sobre o SINAN, e o
  paper citado (Borges et al., 2026) não publica contagem anual — nenhum total
  com separador de milhar aparece no texto dele. Sem a regra de contagem, a
  citação fica presa a uma afirmação que a fonte não faz.
- **O que sustenta:** `data/epidemiological/SINAN/SINAN_dengue_cases.parquet`
  (idêntico ao `.csv.gz` no total), somando `case_count` por ano de
  `ew_symptom_onset`: 2023 = 1.696.058; 2024 = 6.540.507.
  A variação de 3,86× é divisão desses dois: 6.540.507 ÷ 1.696.058 = 3,8566.
- **Onde o 3,86 nasceu:** `notebooks/baselines.ipynb`, na frase "2023 teve
  1.696.058 casos e 2024 teve 6.540.507, um salto de 3,86 vezes". `src/forecast/README.md`
  traz o mesmo arredondado em uma casa ("a factor of 3.9").
- **Ratificado:** 2026-11-30, por você, sobre `bb24ea8`.
- **Estado:** fechada

**Cuidado medido, para quem for conferir depois.** A soma por ano nesse arquivo
**não** se faz somando `case_count` direto: a série é chaveada por
`final_classification`, e é por isso que o README do SINAN manda cada usuário
aplicar a própria definição de caso. `src/pipeline/sinan/README.md` traz uma
tabela anual própria em que 2024 aparece como 6.540.531 — 24 casos acima do
número acima. **Não consegui explicar essa diferença, e não mexi no arquivo.**
A tabela do README e a agregação atual também discordam em anos anteriores a
2022, nos dois sentidos, e a soma por ano que fiz não é a medição certa para
comparar as duas. Fica registrado como pendência da frente SINAN, não do texto.

**Consequência da revisão de 2026-12-08.** A citação saiu da frase dos números.
Ela prendia os dois totais a Borges et al. (2026), que não os publica. Os números
ficaram como medição declarada, com a regra de contagem ("by week of symptom
onset"), e a citação do descriptor passou a nomear a fonte dos dados no parágrafo
que lista as quatro fontes.

---

## D02 — a previsão que serve os serviços é probabilística

- **Pergunta:** a introdução deve exigir da previsão o erro esperado, ou basta
  pedir que ela seja precisa?
- **No texto:** `texts/introduction.md`, primeiro parágrafo
- **Opções:**
  - **A** — manter a exigência: acertar a semana **e** dizer o erro esperado
  - **B** — trocar por "previsões precisas", deixando o intervalo implícito
  - **C** — tirar a frase
- **Escolhida:** A
- **Motivo:** as métricas do paper são WIS e cobertura, que só medem alguma coisa
  se o requisito declarado for probabilístico. Com "precise", o último parágrafo
  responderia a uma pergunta que a introdução não fez.
- **O que sustenta:** `notes/00-protocolo-comparacao.md`, linha de métricas
  ("MAE, RMSE, MAPE **e** WIS/CRPS/cobertura"); `texts/evaluation_methods.md`.
- **Ratificado:** 2026-12-08, por você.
- **Estado:** ratificada

---

## D03 — os sistemas em operação e a fonte que nenhum deles lê

- **Pergunta:** o pivô do segundo parágrafo — "Text is the one source none of these
  systems reads" — alcança quais sistemas?
- **No texto:** `texts/introduction.md`, segundo parágrafo, última frase
- **Opções:**
  - **A** — manter "none of these systems"
  - **B** — restringir a "none of these **forecasting** systems"
  - **C** — tirar a frase e deixar a lacuna só no parágrafo seguinte
- **Escolhida:** B
- **Motivo:** como estava, "these systems" alcançava também os sistemas de
  vigilância por evento descritos duas frases depois, que **leem** notícia. O
  pivô virava falso no parágrafo seguinte. Com "forecasting systems", a frase se
  refere só aos sistemas de previsão citados acima.
- **O que quebrava se fosse A:** a frase que abre o terceiro parágrafo descreve
  sistemas que leem texto, e a leitura literal de "none" contradiz isso.
- **Ratificado:** 2026-12-08, por você.
- **Estado:** alterada

---

## D04 — o clima entra na previsão de dengue, não só como produto de reanálise

- **Pergunta:** a frase que diz que o clima entra nos sistemas deve ser ancorada
  em quê?
- **No texto:** `texts/introduction.md`, segundo parágrafo
- **Opções:**
  - **A** — manter Muñoz-Sabater et al. (2021), que descreve o ERA5-Land
  - **B** — trocar por Sebastianelli et al. (2024), que usa clima para prever
    dengue no Brasil
  - **C** — tirar a frase
- **Escolhida:** B
- **Motivo:** a frase afirmava que o clima **entra nos sistemas**; o artigo do
  ERA5-Land descreve o produto, não o uso. Sebastianelli faz exatamente o que a
  frase afirma, e no Brasil.
- **O que sustenta:** `articles/03_sebastianelli_2024_ensemble_ml_climate_fu.pdf`,
  resumo: "providing one-month-ahead DIR estimates at the state level...
  across the 27 Brazilian Federal Units". Conferido no PDF em 2026-12-08 com
  `pdftotext`, não de memória.
- **O que mudou:** saiu a oração sobre "detalhe espacial que a reanálise cobre";
  Muñoz-Sabater continua citado no parágrafo de dados, onde nomeia o produto.
- **Ratificado:** 2026-12-08, por você.
- **Estado:** alterada

---

## D05 — as duas linhas de literatura

- **Pergunta:** o terceiro parágrafo abre dizendo que duas linhas **cresceram em
  torno de texto de notícia**. As duas linhas são sobre isso?
- **No texto:** `texts/introduction.md`, terceiro parágrafo, primeira frase
- **Opções:**
  - **A** — manter "Two research lines have grown around news text"
  - **B** — "Two research lines bear on the question"
  - **C** — separar as duas linhas em dois parágrafos
- **Escolhida:** B
- **Motivo:** o enunciado prometia duas linhas em torno de texto, e a segunda
  (previsão a partir de séries numéricas) não tem texto nenhum. Quem lê chega ao
  fim do parágrafo procurando texto e não acha.
- **O que quebrava se fosse A:** a segunda linha do parágrafo contradiz o próprio
  enunciado dele.
- **Ratificado:** 2026-12-08, por você.
- **Estado:** alterada

---

## D06 — o que os estudos de texto não isolam

- **Pergunta:** como a lacuna é declarada — "poucos isolaram" ou "nenhum isolou"?
- **No texto:** `texts/introduction.md`, quarto parágrafo, última frase
- **Opções:**
  - **A** — "Few of them isolate what text adds over the sources a dengue forecast
    already holds"
  - **B** — "None of the studies in that line has isolated that contribution for
    dengue, where a forecast already holds the case history, the climate and the
    search volume"
  - **C** — tirar a frase
- **Escolhida:** B
- **Motivo:** "few" é vago e não delimita o alvo. A versão escolhida restringe a
  dengue e ancora o verbo em **isolar**, e não em *usar notícia para prever*, que
  a linha já fez.
- **O que sustenta:** Ghosh et al. (2017), doi:10.1038/srep40841, avalia
  coqueluche nos Estados Unidos e surtos de dengue na Índia (2013) e na China
  (2014) a partir de tendências de tópicos em notícia. Isso derruba a leitura
  ampla de "ninguém fez isso", e é o motivo de o verbo ser *isolar*.
- **Pendência declarada:** a conferência do texto completo do Ghosh pertence ao
  passo 4 (revisão de literatura), não a esta revisão.
- **Ratificado:** 2026-12-08, por você.
- **Estado:** alterada

---

## D07 — os quatro conjuntos de features

- **Pergunta:** os conjuntos continuam acumulados, com a diferença entre
  consecutivos medindo o bloco acrescentado?
- **No texto:** `texts/introduction.md`, parágrafo do desenho
- **Opções:**
  - **A** — manter: quatro conjuntos acumulados, diferença entre consecutivos
  - **B** — comparar cada conjunto contra o `histórico` apenas
  - **C** — descrever os conjuntos sem dizer o que a diferença mede
- **Escolhida:** A
- **Motivo:** é o desenho do protocolo; B somaria o efeito do clima dentro do
  efeito da busca, e o artigo deixaria de reportar três ganhos separados.
- **O que sustenta:** `notes/00-protocolo-comparacao.md`, "Os conjuntos
  acumulados" e "O que o artigo reporta são três ganhos, um por conjunto".
- **Ratificado:** 2026-12-08, por você.
- **Estado:** ratificada

---

## D08 — os dois tipos de modelo, e onde a citação do TFT fica

- **Pergunta:** a frase que diz que os dois tipos de modelo separam ganho de
  feature de ganho de arquitetura pode ser ancorada no TFT (Lim et al., 2021)?
- **No texto:** `texts/introduction.md`, parágrafo do desenho
- **Opções:**
  - **A** — manter a citação onde estava, no fim dessa frase
  - **B** — mover a citação para onde o texto descreve a fusão de blocos
    heterogêneos
  - **C** — tirar a citação
- **Escolhida:** B
- **Motivo:** o TFT não é a evidência de que dois tipos de modelo separam feature
  de arquitetura. Ele é a arquitetura que funde entradas de tipos diferentes, que
  é como o protocolo o chama.
- **O que quebrava se fosse A:** `notes/00-protocolo-comparacao.md` contradiz a
  frase — lá o TFT é "a citação de fusão", não a citação de separação.
- **Obrigação criada, para o passo 4:** o texto agora afirma que "the model and
  the metrics do not change between sets". O passo 4 tem de honrar isso, ou a
  frase fica falsa. Não mexi em `notes/plano.md`; fica proposto.
- **Ratificado:** 2026-12-08, por você.
- **Estado:** alterada

### Revisão da D08 — 2026-12-16

- **O que mudou:** o desenho passou de dois tipos de modelo para três modelos de
  três famílias (LightGBM, LASSO e LSTM). O TFT saiu do desenho; o LSTM entra como
  o modelo recorrente, com Chen & Moraga (2025) de citação.
- **No texto:** `texts/introduction.md`, parágrafo do desenho. A frase agora diz
  três modelos, cita Koplewitz et al. (2022) para o LASSO e Chen & Moraga (2025)
  para o LSTM. Lim et al. (2021) continua na bibliografia, citado só para dizer que
  modelos de fusão por atenção ficam fora do desenho.
- **O que fica da decisão original:** a escolha B acima vale como registro. A
  citação do TFT deixou de ser a de fusão porque o TFT não é mais modelo do estudo.
- **Ratificado:** em 2026-12-16, pelo Caio, junto com a introdução aprovada.

---

## D09 — o alvo

- **Pergunta:** o alvo continua sendo casos suspeitos, por semana de início de
  sintomas, no Brasil inteiro?
- **No texto:** `texts/introduction.md`, parágrafo de dados, primeira frase
- **Opções:**
  - **A** — manter suspeitos, por início de sintomas, Brasil inteiro
  - **B** — passar para semana de notificação
  - **C** — passar a UF como grão principal
- **Escolhida:** A
- **Motivo:** contar por início mantém cada caso na semana em que aconteceu, e o
  grão nacional é o número principal do protocolo, com a UF como robustez
  declarada.
- **O que sustenta:** `notes/00-protocolo-comparacao.md`, condições fixas: alvo
  ("casos SINAN dengue **suspeitos**... na semana de **início de sintomas**") e
  grão espacial ("**BR** no número principal; **UF** como robustez declarada").
- **Ratificado:** 2026-12-08, por você.
- **Estado:** ratificada

---

## D10 — as quatro fontes

- **Pergunta:** as quatro fontes continuam sendo notificação, ERA5-Land, busca e
  corpus de notícia?
- **No texto:** `texts/introduction.md`, parágrafo de dados
- **Opções:**
  - **A** — manter as quatro, com o corpus de 4.569 artigos da Agência Brasil
  - **B** — trocar o corpus pelo de boletins do Ministério da Saúde
  - **C** — descrever as fontes sem nomear cada uma
- **Escolhida:** A
- **Motivo:** é o que a grade usa. Os boletins existem como PDF bruto sem
  extrator, e não entram.
- **O que sustenta:** `AGENTS.md`, Checkout State: `EBC_dengue_text.parquet` com
  4.569 artigos; boletins "204 PDFs (raw)", sem extração de texto.
- **O que mudou na revisão:** o parágrafo que carregava as quatro fontes foi
  separado do parágrafo de avaliação, que era um bloco único de 264 palavras.
- **Ratificado:** 2026-12-08, por você.
- **Estado:** ratificada

---

## D11 — a janela avaliada

- **Pergunta:** a janela continua sendo 153 semanas, de 2022-01-30 a 2024-12-29?
- **No texto:** `texts/introduction.md`, último parágrafo
- **Opções:**
  - **A** — manter 153 semanas e as duas datas
  - **B** — declarar a janela própria dos conjuntos sem busca, 157 semanas
  - **C** — não declarar janela
- **Escolhida:** A
- **Motivo:** a comparação exige todos os conjuntos nas mesmas semanas, e os dois
  conjuntos que leem busca só têm feature a partir de 2022-01-23. Onde houver
  dúvida, a janela vai junto do número.
- **O que sustenta:** `notes/00-protocolo-comparacao.md`, correção de
  2026-11-30: "Medido nos parquets: 157 semanas nos três baselines sem busca e 153
  nos dois com busca."
- **Ratificado:** 2026-12-08, por você.
- **Estado:** ratificada

---

## D12 — os baselines

- **Pergunta:** a lista de baselines continua como está?
- **No texto:** `texts/introduction.md`, último parágrafo
- **Opções:**
  - **A** — manter persistência, naive sazonal, SARIMA, SARIMAX com busca, busca
    só, e o ensemble sem texto
  - **B** — cortar o ensemble sem texto
  - **C** — acrescentar o InfoDengue como baseline em vez de citação
- **Escolhida:** A
- **Motivo:** o ensemble sem texto é a referência dura em horizonte curto; sem
  ele, um ganho do texto pode ser só o ganho de ter ensemble. O InfoDengue entra
  como citação porque não é reprodutível aqui.
- **O que sustenta:** `notes/00-protocolo-comparacao.md`; `notes/plano.md`,
  Passo 3 ("os quatro baselines que faltam").
- **Ratificado:** 2026-12-08, por você.
- **Estado:** ratificada

---

## D13 — as métricas

- **Pergunta:** o texto continua declarando WIS e cobertura, com ganho reportado
  com incerteza e ganho zero valendo como resultado?
- **No texto:** `texts/introduction.md`, último parágrafo
- **Opções:**
  - **A** — manter, incluindo a frase de que ganho indistinguível de zero é
    resultado como qualquer outro
  - **B** — manter as métricas e cortar a frase do ganho zero
  - **C** — trocar WIS por erro absoluto
- **Escolhida:** A
- **Motivo:** a frase do ganho zero é a que impede o texto de arbitrar o
  resultado, e ela casa com a regra do `AGENTS.md` ("Report results; do not
  referee them"). Sem ela, um ganho pequeno passaria a precisar de defesa.
- **O que sustenta:** `AGENTS.md`, "Report results; do not referee them";
  `notes/00-protocolo-comparacao.md`, linha de métricas.
- **Ratificado:** 2026-12-08, por você.
- **Estado:** ratificada

---

## D14 — as duas escolhas declaradas

- **Pergunta:** a avaliação retrospectiva e o horizonte de uma semana continuam
  declarados como mais estreitos que o padrão do campo?
- **No texto:** `texts/introduction.md`, última frase
- **Opções:**
  - **A** — manter as duas, declaradas
  - **B** — declarar só o horizonte
  - **C** — não declarar nenhuma
- **Escolhida:** A
- **Motivo:** as duas são mais estreitas que o que a linha publica, e declarar o
  estreitamento é o que o EPIFORGE pede. Escolher C deixaria a banca encontrar
  sozinha o que o texto sabia.
- **O que sustenta:** `articles/17_pollett_2021_reporting_items_epidemic_forecasting.pdf`;
  `notes/00-protocolo-comparacao.md`, horizonte "1 semana no número principal".
- **Ratificado:** 2026-12-08, por você.
- **Estado:** ratificada

**Revisada depois, na mesma data.** A opção A escolhida acima produziu esta
frase: "Two choices are narrower than the standard in the field, and both are
declared: the evaluation is retrospective, and the horizon is one week (Pollett et
al., 2021)." Você a recusou, e o motivo ficou registrado no `AGENTS.md` como vício
a evitar: a frase **conta** as duas escolhas e anuncia que elas estão declaradas.
A contagem, o rótulo e os dois-pontos são andaime em volta de dois fatos, e o
efeito é o texto se creditando pela própria honestidade em vez de dizer o que
quer que seja.

A **escolha** continua a mesma — as duas seguem declaradas, e continua sendo A.
O que caiu foi a forma. No lugar entraram duas frases que afirmam os fatos:

> Dengue forecast horizons in this line run from one week to a full season, and
> ours is the shortest (Johansson et al., 2019; Xiao et al., 2025; Chen & Moraga,
> 2025). The evaluation is retrospective (Pollett et al., 2021).

O horizonte passa a ser dito como fato sobre o campo, com as obras da linha que
cobrem a faixa (1–4 semanas em Xiao e Chen & Moraga; temporada inteira em
Johansson), e não como escolha mais estreita que a nossa. A avaliação
retrospectiva continua citando o EPIFORGE, sem o anúncio de que está declarada.

- **Estado:** alterada

**Revisada uma terceira vez, na mesma data.** Sobre as duas frases acima você
disse: o último parágrafo ficou redundante e rodeando, e "The evaluation is
retrospective (Pollett et al., 2021)" é sem sentido. As duas frases saíram.

O motivo da segunda é preciso e vale registrar: **retrospectiva é o caso
padrão.** Avaliar previsão contra dado já registrado é o que quase todo paper
faz; prospectiva é a exceção, e é por isso que o EPIFORGE pede que se declare
qual das duas. Dizer só "é retrospectiva" não informa nada, e o parágrafo já
dizia isso duas vezes em termos operacionais ("out of sample", "using past data
only"). O motivo da primeira é que "ours is the shortest" repetia o horizonte,
que a primeira frase do parágrafo já declara.

**A escolha de D14 foi revertida por você**, e o texto hoje não declara nenhuma
das duas. Onde as duas continuam verdadeiras e passam a ter consequência é na
seção de limitações, que não é desta revisão.

**O que quebra.** A citação do EPIFORGE (Pollett et al., 2021) ficou **sem
referente**: era o único lugar que a usava. Tirei a entrada da lista de
referências, que passou de 28 para 27, e renumerei. Se você quiser o EPIFORGE de
volta, ele precisa de uma frase que o sustente, e o lugar natural é o Métodos,
como padrão de relato seguido. **Essa escolha é sua e está aberta.**

- **Estado:** alterada

---

## D15 — as três representações de texto

- **Pergunta:** o texto continua listando léxico, embeddings e tópicos, com o
  extrator por modelo de linguagem como candidato?
- **No texto:** `texts/introduction.md`, parágrafo dos dados (antes, o último)
- **Opções:**
  - **A** — manter as três representações e a ressalva sobre o extrator
  - **B** — listar só embeddings, que é a representação principal
  - **C** — afirmar que o extrator por modelo de linguagem ajuda
- **Escolhida:** A
- **Motivo:** as três rodam sobre o mesmo corpus congelado, e a ressalva sobre o
  extrator é o que separa "medimos" de "assumimos".
- **O que sustenta:** `AGENTS.md`, Checkout State: `EBC_dengue_lexicon_EW.parquet`,
  `EBC_dengue_embeddings_*.parquet` e `EBC_dengue_topics_EW.parquet`;
  `articles/26_tan_2024_language_models_useful_time_series.pdf`.
- **Ratificado:** 2026-12-08, por você.
- **Estado:** ratificada
- **Revisão posterior, na mesma data:** a frase inteira **mudou de parágrafo**, a
  pedido seu, junto com o corte de D20. Ela estava no parágrafo de avaliação, onde
  era frase de desenho em meio a métricas. Foi para o parágrafo dos dados, logo
  depois da frase que nomeia o corpus da Agência Brasil, que é o antecedente de
  "Text". O argumento não mudou; só o lugar. O estado acima passa a `alterada`
  por causa da mudança de posição.
- **Estado:** alterada

---

## D16 — o que o texto não diz: chikungunya e SARI

- **Pergunta:** a introdução declara por que chikungunya e SARI ficam fora?
- **No texto:** `texts/introduction.md`, parágrafo de dados, última frase
- **Opções:**
  - **A** — não dizer nada, como estava
  - **B** — declarar as duas e o motivo
  - **C** — declarar sem motivo
- **Escolhida:** B
- **Motivo:** as duas estão na infraestrutura do repositório e fora da
  comparação. Sem a frase, a primeira pergunta da banca é essa, e ninguém tem a
  resposta escrita.
- **O que sustenta:** `AGENTS.md`, Checkout State — chikungunya: "no `CHIKBR*`
  files and no collector"; SIVEP: "No `data/epidemiological/SIVEP/`, no Python
  collector". O motivo é a ausência de coleta e de transformação neste pipeline,
  não uma escolha científica.
- **O que mudou:** a frase de declaração entrou; antes, o texto não falava das
  duas doenças.
- **Ratificado:** 2026-12-08, por você.
- **Estado:** alterada

---

## D17 — a metáfora do primeiro parágrafo

- **Pergunta:** o primeiro parágrafo abre com "Dengue carries the largest case
  burden of any arbovirus in Brazil, and its case count moves faster than the
  health system can absorb it"?
- **No texto:** `texts/introduction.md`, primeiro parágrafo, primeira frase
- **Opções:**
  - **A** — manter a metáfora como abertura
  - **B** — cortar a metáfora e abrir no fato, deixando o número falar
  - **C** — manter a metáfora e acrescentar o número depois
- **Escolhida:** B
- **Motivo:** "moves faster than the health system can absorb it" não diz nada que
  a contagem medida não diga, e o `AGENTS.md` proíbe metáfora como nome de coisa.
  A abertura fica com o fato.
- **O que mudou:** a primeira frase virou "Dengue is the arbovirus with the largest
  case count in Brazil."; a segunda parte saiu inteira.
- **Argumento novo:** não estava no inventário de 2026-11-30. Entrou porque o
  `AGENTS.md` o tornava uma falha, não uma preferência.
- **Ratificado:** 2026-12-08, por você.
- **Estado:** alterada

---

## D18 — o bloco de mecanismo

- **Pergunta:** o que faz a notícia acrescentar sinal que as outras três fontes
  não têm, e onde isso é dito na introdução?
- **No texto:** `texts/introduction.md`, quinto parágrafo (entre a lacuna e o
  desenho)
- **Opções:**
  - **A** — não escrever: ir da lacuna direto ao desenho
  - **B** — escrever um parágrafo que diga o que cada uma das três fontes mede e o
    que a notícia reporta
  - **C** — diluir a explicação pelos parágrafos que já existiam
- **Escolhida:** B
- **Motivo:** das sete introduções da amostra da Nature, nenhuma vai da lacuna
  direto ao desenho; todas explicam antes o mecanismo pelo qual o objeto age. A
  introdução tinha zero parágrafos de mecanismo e um fecho de 264 palavras com
  forma de Métodos, 34% do texto.
- **O que sustenta:** o fato da série incompleta vem de Bastos et al. (2019), já
  na lista. As demais frases do parágrafo são definições do que cada fonte mede,
  não afirmações sobre o campo.
- **Ressalva declarada:** é a única prosa nova da revisão, não ajuste de prosa
  existente. Medido em 2026-12-08, contando palavra por espaço: 151 palavras,
  contra 879 do corpo inteiro, os oito parágrafos somados, depois do corte de D20.
  (Antes do corte o corpo tinha 923. A contagem de 152/871 que esta entrada trazia
  na primeira versão usava a régua do linter no total e a régua crua no parágrafo,
  e por isso não bate com nenhuma das duas.)
- **Argumento novo:** não estava no inventário de 2026-11-30; nasceu da comparação
  com a amostra.
- **Ratificado:** 2026-12-08, por você.
- **Estado:** alterada

---

## D19 — a voz do manuscrito é a primeira pessoa do plural

- **Pergunta:** a introdução fala das escolhas do estudo na primeira pessoa do
  plural, como a linha faz, ou mantém o impessoal?
- **No texto:** `texts/introduction.md` inteiro
- **Opções:**
  - **A** — manter impessoal, como a rodada de 2026-12-08 deixou
  - **B** — passar a primeira pessoa do plural onde o estudo age: comparar,
    fixar, rodar, reportar
  - **C** — usar "we" em toda frase, inclusive nas que são fundo e não escolha
- **Escolhida:** B
- **Motivo:** você pediu "o padrão da área". Medido, o padrão da área é a
  primeira pessoa: as sete introduções da amostra usam "we/our/us" de 3,8 a 25,5
  vezes por mil palavras, e a nossa tinha zero. Não é erro ficar impessoal, mas
  destoa de todas as sete, e destoa justamente quando o texto descreve escolha
  própria. A opção C espalharia "we" por frases que são fundo, e o efeito seria o
  oposto do pretendido: primeira pessoa virando tique em vez de marcar onde o
  estudo age.
- **O que sustenta:** medição de 2026-12-08 sobre a amostra de sete introduções
  da família Nature levantada nesta sessão (Nature Communications e npj), feita
  contando ocorrências de "we/our/us" por mil palavras em cada uma. A nossa,
  depois da revisão e contando só o corpo: 10 ocorrências em 923 palavras, 10,8
  por mil, dentro da faixa. (Mesma régua da entrada D18: palavra contada por
  espaço.)
- **O que NÃO sustenta o impessoal virar regra:** `notes/voz-de-referencia.md`
  diz que a amostra de voz calibra ritmo e aninhamento e "não autoriza o
  relatório a virar primeira pessoa". Essa nota é sobre os **relatórios de
  literatura em português**, que descrevem trabalho alheio e por isso não têm
  autor para dizer "nós". Ela não foi escrita para o manuscrito, e não o alcança.
- **O que mudou:** as frases de desenho, dados e avaliação passaram a ter sujeito
  — "We compare four feature sets", "We hold the model and the metrics fixed",
  "Our target is", "We make forecasts one week ahead", "we report error". As
  frases que descrevem o campo e as fontes continuam impessoais, que é onde a
  primeira pessoa não teria o que fazer.
- **Estado:** alterada

---

## D20 — o que a introdução carrega e o que fica para os Métodos

- **Pergunta:** o parágrafo de avaliação lista o desenho inteiro (horizonte,
  janela, seis baselines, regra de não vazamento, métricas, três representações de
  texto, incerteza) ou só o que o leitor precisa para ler o paper?
- **No texto:** `texts/introduction.md`, último parágrafo; antes, 192 palavras em
  sete frases
- **Opções:**
  - **A** — manter tudo, porque cada item tem lastro
  - **B** — manter o escopo (horizonte, janela, baselines, métrica) e a postura
    sobre resultado, e devolver o resto aos Métodos
  - **C** — cortar o parágrafo e deixar a avaliação inteira para os Métodos
- **Escolhida:** B
- **Motivo:** você apontou o parágrafo como redundante e rodeando, e a medição
  confirma: sete frases para quatro fatos. O horizonte aparecia duas vezes, a
  natureza retrospectiva três, e a métrica duas. O resto era postura sem fato
  atrás naquele lugar. A introdução diz o que o paper faz e como lê-lo; o
  inventário é dos Métodos.
- **O que sustenta:** contagem das frases do parágrafo antes e depois;
  `notes/00-protocolo-comparacao.md` para janela, baselines e métricas, que
  continuam declarados.
- **O que mudou:** de 192 para 118 palavras. Saíram a comparação de horizonte com
  a linha, a frase da avaliação retrospectiva e a lista das três representações de
  texto, que passou para o parágrafo dos dados, onde o corpus é nomeado. Ficaram
  janela, baselines, métrica e a frase de que ganho indistinguível de zero é
  resultado como qualquer outro.
- **Nota de escopo:** este argumento não existia no inventário. Ele nasceu do seu
  recado sobre o parágrafo, e é o que governa o tamanho da introdução daqui para
  frente: fato com lastro fica, inventário vai para os Métodos.
- **Estado:** alterada

---

## O que fica pendurado, e não é decisão desta seção

1. **O passo 4 tem de honrar "o modelo não varia entre os conjuntos".** O texto
   passou a afirmar isso em voz alta. Ou o passo 4 usa o mesmo modelo simples e o
   mesmo sequencial nos quatro conjuntos, ou a frase fica falsa. Proposta:
   registrar no `notes/plano.md`; não editei.
2. **A conferência do texto completo do Ghosh et al. (2017)** pertence à revisão
   de literatura (passo 4), junto com o resto da linha de texto.
3. **A frase de achado é do passo 12.** A introdução para no desenho e não
   antecipa resultado. O `notes/plano.md` chama o passo 12 de "O texto inteiro,
   em uma peça".
4. **Tizzoni et al. (2020), doi:10.1371/journal.pcbi.1007633**, está em
   `articles/topicos/` e mede o que o bloco de mecanismo afirma de passagem:
   atenção e volume de notícia não acompanham o tamanho da epidemia. Se você
   quiser essa afirmação com lastro em vez de definição, ela entra com uma frase
   e uma referência nova, que ainda não está em `articles/references.csv`.
   Não escrevi isso sem sua escolha.
