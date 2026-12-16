# Plano de entrega — paper de previsão multimodal

**O que fica pronto:** um paper. O programa não exige dissertação.
**Prazo:** 2027-02-19, 13 semanas a partir de 2026-11-20.
**Defesa:** 2027-03-19.
**Pronto quer dizer:** manuscrito pronto para submeter. Escolher a revista,
formatar e submeter ficam fora dessas 13 semanas.
**Tempo:** cerca de 12 h por semana, em 2 ou 3 sessões. As semanas 5 e 6 caem no
Natal e no Ano Novo, então contam meio período.
**Versão desta lista:** 2026-12-11 — a regra de decisão passou a ter uma família
primária pré-declarada, e o resumo do item 1 foi corrigido para bater com o
[protocolo 00](00-protocolo-comparacao.md); nenhuma data de passo mudou. A versão
anterior era de 2026-12-08, quando a introdução fechou e o passo 3 com ela.

## Como esta lista funciona

- **A lista abaixo é a fonte da verdade.** A ordem é sequencial: cada passo
  assume o anterior fechado.
- **O status é decisão humana, e só vale preenchido por você**, ou por ordem
  explícita sua. Nada está pronto até você marcar — nem o que já existe no disco.
  Nenhum script, medição ou agente decide status.
- Uma tarefa fecha quando a linha de confirmação se verifica. A confirmação é um
  caminho de arquivo, ou `caminho#palavra` — aí o que se confere é o documento
  passar a **dizer** algo que ainda não diz.

## A lista

### Passo 0 — Colocar no git o que já existe · até 2026-11-21

- [x] commitar o avaliador, as fichas das quatro famílias e os relatórios —
      confirma: esses caminhos fora do `git status`.
      **Feito em 2026-11-30**, por você: a árvore está limpa
- [x] commitar o levantamento de literatura e a revisão do protocolo 00 —
      confirma: idem. **Feito em 2026-11-30**, por você

### Passo 1 — Conferir o levantamento de literatura · até 2026-11-27

- [x] ler [06](06-desenho-do-experimento.md) e decidir o que fica — confirma: as
      cinco fontes marcadas como não verificadas ficam resolvidas ou cortadas.
      **Feito em 2026-11-21**: as cinco confirmadas por Crossref, OpenAlex e
      Europe PMC, nenhuma cortada, e os metadados entraram no
      [references.csv](../articles/references.csv)
- [x] conferir a revisão do protocolo 00: clima e busca saíram das condições
      fixas, viraram conjuntos comparados; 8 células; oito comparações —
      confirma: `00-protocolo-comparacao.md` aceito ou corrigido por você.
      **Feito em 2026-11-21**: corrigido por você — a abertura passou a dizer o
      que o artigo pergunta, a linha do modelo deixou de fixar um modelo único,
      a extração por LLM ficou marcada como standby e as três janelas de
      pontuação passaram a ter nome

### Passo 2 — O avaliador fechado · até 2026-12-04

- [x] conferir o avaliador como ele está hoje — painel do alvo (BR e por UF),
      rolling origin, métricas pontuais, janela de pontuação, registro de execução.
      **Feito em 2026-11-26**, por você: o avaliador ratificado
- [x] distribuições para todos os modelos, inclusive os dois ingênuos —
      confirma: `src/forecast/README.md#quantile`. **Feito em 2026-11-26**, por você
- [x] Métodos §avaliação escrito — confirma:
      [`texts/evaluation_methods.md`](../texts/evaluation_methods.md).
      **Feito em 2026-11-26**, por você

### Passo 3 — Os quatro baselines que faltam · até 2026-12-11

- [x] conferir os dois ingênuos já medidos na janela do paper — confirma:
      `data/forecast/dengue_br_h1_metrics.parquet`.
      **Feito em 2026-11-29**, por você: os dois medidos na janela comum, as 153
      semanas em que os cinco preveem a mesma semana, com cobertura e largura da
      faixa de 95% ao lado do erro pontual
- [x] SARIMA e SARIMAX com busca — confirma: `data/forecast/baselines/*.parquet`.
      **Feito em 2026-11-29**, por você: os dois sobre a ordem congelada
      (1,1,0) sazonal (1,1,1,52), e o SARIMAX lendo a busca defasada de uma semana
- [x] só-busca — confirma: idem.
      **Feito em 2026-11-29**, por você: mesmo desenho defasado, sem termo
      autorregressivo
- [x] InfoDengue, com prazo de uma semana; se não convergir, vira citação do
      sistema original e o desvio fica registrado — confirma: o desvio, e não o
      parquet. **Feito em 2026-11-29**, por você: não medido; entra como citação
      do sistema original no texto do artigo, e o desvio está registrado na seção
      "O alcance desta comparação", do notebook
- [x] Introdução escrita — confirma:
      [`texts/introduction.md`](../texts/introduction.md).
      **Feito em 2026-12-08**, por você: escrita e revisada argumento por
      argumento, com o registro das escolhas em
      [`texts/introduction.decisoes.md`](../texts/introduction.decisoes.md)

### Passo 4 — Só histórico, nos três modelos · até 2026-12-18

- [ ] conjunto `histórico` no LightGBM, no LASSO e no LSTM — confirma:
      `data/forecast/grid/historico__*_metrics.parquet`
- [ ] Trabalho relacionado: juntar as quatro famílias de literatura

### Passo 5 — Clima e busca entram · meio período, até 2026-12-25

- [ ] conjunto `+ clima` nos três modelos — confirma:
      `data/forecast/grid/clima__*_metrics.parquet`
- [ ] conjunto `+ busca` nos três modelos — confirma:
      `data/forecast/grid/busca__*_metrics.parquet`

### Passo 6 — A anotação manual termina · meio período, até 2027-01-01

- [ ] 150 a 200 artigos anotados à mão — confirma:
      `data/news/reference/amostra_anotada.csv` e
      [07](07-anotacao-amostra.md)
- [ ] commitado: é o único artefato que não se refaz rodando código

### Passo 7 — Texto entra, e os ensembles sem texto · até 2027-01-08

- [ ] conjunto `+ texto` nos três modelos — confirma:
      `data/forecast/grid/texto__*_metrics.parquet`
- [ ] ensembles sem texto, um por modelo, a segunda comparação do `+ texto` — confirma:
      `data/forecast/ensemble/*_metrics.parquet`
- [ ] Resultados §conjuntos de features escrito

### Passo 8 — Qual representação de texto · até 2027-01-15

- [ ] léxico, embeddings (uma ou duas codificadoras) e tópicos sob a mesma regra
      — confirma: `data/forecast/texto/*_metrics.parquet`
- [ ] decisão sobre a extração por LLM, tomada pelo estado da anotação —
      confirma: decisão registrada, entrando ou ficando de fora
- [ ] Métodos §representações de texto escrito

### Passo 9 — Controle negativo · até 2027-01-22

- [ ] texto embaralhado e texto constante no conjunto `+ texto` — confirma:
      `data/forecast/controle/*_metrics.parquet`
- [ ] Métodos §controle negativo escrito

### Passo 10 — O teste estatístico · até 2027-01-29

- [ ] as doze comparações pareadas por semana, com correção para comparações
      múltiplas — confirma: `data/forecast/comparacoes.parquet`
- [ ] a regra de decisão aplicada a cada conjunto — confirma: idem
- [ ] Resultados §o que vale incluir escrito

### Passo 11 — Robustez declarada e vazamento · até 2027-02-05

- [ ] UF, horizonte de 4 semanas, janela sem 2024, 2020 dentro e fora, data de
      corte de cada codificadora, sensibilidade ao valor mínimo — confirma:
      `data/forecast/robustez/*_metrics.parquet` e `src/forecast/README.md#leakage`
- [ ] decisão sobre os boletins do Ministério da Saúde
- [ ] Limitações escrita

### Passo 12 — O texto inteiro, em uma peça · até 2027-02-12

- [ ] revisão adversarial contra o próprio paper
- [ ] manuscrito em `texts/multimodal_forecasting.md`

### Passo 13 — Fechamento · até 2027-02-19

- [ ] estilo
- [ ] reprodução do zero
- [ ] artefatos depositados — confirma:
      `texts/multimodal_forecasting.md#Disponibilidade`

### Passo 14 — A defesa · até 2027-03-19

Marco posterior à entrega do manuscrito, e por isso fora das 13 semanas.

- [ ] proposta de defesa escrita — confirma:
      [`defense_proposal.md`](../defense_proposal.md)

## O que já existe no disco, medido

Existir não é estar pronto: esta tabela é inventário, não status.

| Peça | Onde | O que ainda falta nela |
|---|---|---|
| Avaliador: painel do alvo (BR e por UF), rolling origin, métricas pontuais, janela de pontuação, registro de execução | [src/forecast/](../src/forecast/README.md) | distribuições; o modelo sem texto |
| Os dois ingênuos, medidos na janela do paper | `data/forecast/dengue_br_h1_metrics.parquet` | — |
| Representações de notícia (braços 01, 02 e 03) por semana epidemiológica | `data/pipeline/news/` | — |
| Seis codificadoras de embedding calculadas | `data/pipeline/news/` | escolher uma ou duas para a grade |
| Corpus de texto congelado: 4.569 artigos | `data/pipeline/news/` | — |
| Quatro famílias de literatura fichadas (23, 37, 48 e 10 artigos) | [articles/](../articles/README.md) | — |
| Três seções de manuscrito em inglês | [texts/](../texts/README.md) | — |
| Voz de referência para o medidor de estilo | [voz-de-referencia.md](voz-de-referencia.md) | — |

## Decisões de desenho já tomadas, todas em 2026-11-20

As regras completas estão no [protocolo 00](00-protocolo-comparacao.md); aqui fica
a frase que resume cada decisão, porque cada passo da lista depende delas.

1. **O resultado são os ganhos entre conjuntos consecutivos, não uma manchete** —
   `+ clima − histórico`, `+ busca − + clima`, `+ texto − + busca`. Cada ganho é
   reportado **em cada modelo, separadamente**; a concordância entre os
   três é evidência, não condição.
2. **Modelos:** três, de três famílias — LightGBM (árvore de gradient boosting),
   LASSO (regressão linear com penalização L1) e LSTM (rede recorrente). Com um
   só, um ganho não distingue *a feature ajudou* de *a arquitetura é melhor*.
3. **Conjuntos de features:** quatro, acumulados — `histórico`, `+ clima`,
   `+ busca`, `+ texto`. Três modelos × quatro conjuntos = 12 células.
4. **Dois horizontes:** h=1 é o número principal, h=4 é robustez declarada. Se o
   prazo apertar, h=4 cai para o LightGBM apenas, e a queda fica escrita.
5. **Brasil é o número principal; UF é robustez declarada** — declarado quer dizer
   medido e reportado à parte.
6. **Métrica principal: WIS/CRPS**, que pontua a distribuição; MAE ao lado.
7. **Regra de decisão:** o conjunto `+ texto` é comparado com dois resultados — o
   conjunto anterior e o ensemble sem texto do próprio modelo. São **doze comparações**, em duas
   famílias declaradas antes da medição: a **primária** é `+ texto` contra o
   ensemble sem texto de cada modelo, nos três modelos (três comparações); a **secundária**
   são os três ganhos entre conjuntos consecutivos, em cada modelo (nove). A
   correção é aplicada dentro de cada família. O que o artigo reporta é o ganho
   medido, com a incerteza, e a discussão do que ele indica — não um conjunto
   declarado vencedor.
8. **A ablação sem texto é o conjunto `+ busca`**, não o `histórico`.
9. **Uma ou duas codificadoras de embedding na grade**; as outras variam como
   robustez declarada.
10. **Os baselines têm citação** e ficam fora dos quatro conjuntos: persistência,
    naive sazonal, SARIMA, SARIMAX com busca, um modelo só com busca, InfoDengue
    e o ensemble. Os DOIs estão em [06](06-desenho-do-experimento.md).

**Recorte do calendário.** A série de busca congelada vai de 2020-01-26 a
2024-12-29 e o alvo vai até 2026. Com 104 semanas mínimas de treino, a grade só é
avaliável onde as fontes coexistem: de **2022-01-02 a 2024-12-29**, 157 semanas
pontuadas, e **153** nos conjuntos que usam busca, de 2022-01-30 a 2024-12-29.
Como a comparação exige todos os conjuntos nas mesmas semanas, a janela curta da
busca vale para os outros também, e a grade inteira sai sobre 153 semanas.

**Correção em 2026-11-30, sobre a janela da busca.** Esta seção dizia 154. O
número vinha de contar 104 semanas de *série de busca*, que existem a partir de
2022-01-23, sem descontar a defasagem de uma semana da covariável. O avaliador
exige 104 **pares** (caso da semana t, busca da semana t−1): o 104º par cai em
2022-01-23, mas ali é a última semana de *treino*, e a primeira semana com
previsão é 2022-01-30. Medido nos parquets: 157 semanas nos três baselines sem
busca e 153 nos dois com busca. O protocolo 00 foi corrigido junto, em 2026-11-30.

## Fora de escopo, declarado como trabalho futuro

| Dentro | Fora |
|---|---|
| Brasil, horizonte de 1 semana | UF como número principal; horizontes de 8 a 12 semanas |
| UF e horizonte de 4 semanas, como robustez declarada | — |
| 2 tipos de modelo × 4 conjuntos; 4 representações de texto | cada representação de texto como conjunto próprio |
| uma ou duas codificadoras de embedding | as outras variantes de embedding |
| métricas pontuais e probabilísticas | o caminho 05, LLM como previstor |
| notícia da EBC como corpus de texto | boletins do Ministério da Saúde — decisão no passo 11 |

## Pontos de corte

Cada um decide de antemão o que sai do escopo, na data em que a decisão importa.

| No passo | Se | Então |
|---|---|---|
| 3 | o InfoDengue não converge | sai do experimento e vira citação do sistema original, com o desvio registrado |
| 4 | o conjunto `histórico` não fecha nos três modelos | o modelo que não fechar sai, e o desenho perde uma família — registrado, não escondido |
| 5 | clima e busca não fecham até aqui | corta as células do LightGBM e do LASSO nesses dois conjuntos; mantém os três modelos no `+ texto`, que é onde a pergunta é respondida |
| 6 | a anotação não terminou | a extração por LLM sai do paper; a amostra parcial vira evidência para trabalho futuro |
| 8 | a grade de texto não fecha com duas codificadoras | fica uma, a que já estiver pronta |
| 11 | a leitura por UF não fecha | Brasil é o número principal e o descompasso espacial vira limitação declarada |
| 11 | o horizonte de 4 semanas não fecha | cai para o LightGBM apenas, e a queda fica declarada |
| 11 | boletins do Ministério da Saúde | fora por padrão; só entram se a grade fechou antes do prazo |
| 12 | o texto não está em uma peça | corta a robustez, não o fechamento |

## Riscos

- **A grade é o que mais consome tempo.** São 18 modelos treinados — 12 células
  (3 modelos × 4 conjuntos) mais 6 baselines — cada um rodando rolling-origin em
  dois horizontes: **36 medições**, mais três ensembles sem texto, um por modelo, e um global descritivo; todos são médias e não treinam.
- **Vazamento de dados.** A data de corte de treino dos codificadores de texto é
  desconhecida e o corpus vai até 2026; 2024 foi o ano recorde de dengue e está em
  toda parte.
- **Descompasso espacial.** O corpus é de uma fonte nacional e as tabelas de
  features têm 28 localidades. As linhas de UF são menção no texto, não contagem
  por estado: um artigo que cita três estados conta nos três, então elas não somam
  a linha do Brasil.
- **Contagem acumulada.** Só 24% dos artigos declaram número de casos, e é número
  acumulado, não semanal.
- **Poder estatístico.** A grade inteira é pontuada em 153 semanas, a janela dos
  conjuntos com busca, para doze comparações pareadas com correção. A família
  primária pré-declarada (três comparações) protege a pergunta do artigo; na
  secundária (nove), um ganho pequeno pode não ser detectável. Isso é limitação
  declarada, não desculpa depois do resultado.
- **Nenhum checkpoint externo.** O acompanhamento é de pouca interação; o que
  substitui é a revisão adversarial do passo 12.

## Perguntas em aberto

Duas que esta lista não decide sozinha, registradas para não serem resolvidas por
omissão:

- **O prazo é imposto pelo programa ou autoimposto?** Se for negociável, os passos
  11 e 12 são o que ganharia prazo. Se for imposto, os pontos de corte são a única
  margem de manobra.
- **O orientador e a banca precisam concordar com o redesenho?** A pergunta do
  paper mudou de "qual representação de notícia" para "quais features valem a pena
  incluir", e o desenho passou de três braços para 12 células em dois horizontes.

## Como esta lista se mantém

À mão. Você percorre os passos, marca o que fechou e ajusta prazos quando eles
mudarem. A skill `plano-entrega` pode rascunhar uma proposta de reorganização
quando você pedir — ela não marca nada. As configurações da revisão de literatura
moram em [.claude/workflows/familias/](../.claude/workflows/familias/README.md).
