# Piloto de arquitetura — qual modelo sequencial roda nas 8 células

**Estado:** desenhado e congelado — 2026-12-11. As quinze decisões abaixo foram
escolhidas por você nesta data e valem como especificação da implementação. O
código que as implementa existe em `src/forecast/` desde a mesma data — ver
"o que foi implementado". A rodada das 78 origens terminou em 2026-12-12 e o
resultado está lido — ver "o resultado da rodada". Quem fecha o passo 4 é você.
**Fecha:** o primeiro item do passo 4 do [plano de entrega](plano.md), até
2026-12-18.
**Substitui:** o item "o modelo sequencial" que estava aberto em
[desenho da grade](desenho-da-grade.md). Os outros dois itens daquela nota
seguem abertos e um deles é fechado aqui (D11).

## O que é

O [protocolo 00](00-protocolo-comparacao.md) fixou que o modelo **não varia**
entre os quatro conjuntos de features: o mesmo modelo simples e o mesmo modelo
sequencial rodam em todos, e o que muda de uma célula para a outra é só o bloco
de feature. Faltava escolher qual modelo sequencial concreto é esse, e o motivo
de a escolha não ser por argumento é que ela não tem resposta estável: quem
ganha uma competição de previsão é escolhido pelo conjunto de dados, não pela
arquitetura. O M4 foi ganho por uma híbrida de suavização exponencial com rede
recorrente, o M5 por um gradient boosting tabular, e as arquiteturas de atenção
que dominaram a literatura entre 2021 e 2022 perderam para uma camada linear
quando alguém refez a comparação sem o vazamento da janela de avaliação.

Este piloto troca a pergunta. Ele **não** procura a melhor arquitetura de série
temporal em geral. Ele mede quatro candidatos no nosso problema, no nosso
conjunto mais simples, em origens anteriores à janela pontuada, e escolhe por
uma regra escrita antes do primeiro número sair.

## Por que o treino agrupado

O número principal do paper prevê o Brasil uma semana à frente, e o Brasil é uma
série só. Medido: a primeira origem (2021-12-26) tem 416 semanas de treino
atrás dela e a última (2024-12-22) tem 572. Isso é pouco para ajustar um modelo
com muitos parâmetros, e vira pouco demais quando o conjunto `+ texto`
acrescenta 1.024 colunas de embedding por semana.

O treino agrupado resolve o tamanho do treino sem tocar no que o paper afirma.
Em vez de uma linha de treino por semana, cada linha é um par (unidade, semana),
e as 28 séries treinam juntas. Na primeira origem isso leva o treino de 417
semanas de uma série para cerca de 11.300 pares.

Três fatos medidos que restringem o desenho:

- **A soma das 27 unidades reconstrói a série nacional, com diferença máxima
  zero.** Medido no painel, na janela pontuada. O painel estadual é uma
  decomposição do alvo: ele não traz informação nova sobre o total, traz
  informação sobre em que ponto do ciclo o país está.
- **A concentração é alta.** São Paulo, Minas Gerais, Paraná, Goiás e Santa
  Catarina somam 75% dos casos nacionais. Na prática o conjunto agrupado são
  cinco séries informativas e vinte e três de apoio.
- **A esparsidade é leve.** No treino (2014–2021, 417 semanas), 4 das 27
  unidades têm metade das semanas abaixo de 10 casos. Na janela pontuada,
  só Roraima. A cauda existe — RR sempre, e AC/AP/RO nos anos fracos — e a
  covariável de região dá a essas unidades séries vizinhas para aprender junto.

## As quinze decisões

### Forma do treino agrupado

| # | Decisão | Escolha |
|---|---|---|
| D1 | Séries no treino agrupado | 28: o Brasil e as 27 unidades federativas. O Brasil é redundante como informação, porque é a soma das outras, e entra porque é a série que o paper reporta |
| D2 | Escala comparável entre séries | Log dos casos, depois padronização por série com média e desvio calculados **só com as semanas de treino daquela origem**, recalculados a cada origem |
| D3 | Quais braços treinam agrupados | Os dois. Se só a rede treinasse agrupada, os braços passariam a diferir em duas coisas ao mesmo tempo — tipo de modelo e conjunto de treino — e o paper perderia a capacidade de atribuir um ganho à feature |

A razão média do maior para o menor estado é **3.151×** (São Paulo com 18.825
casos por semana contra Roraima com 6, na janela pontuada), e é isso que a
padronização da D2 resolve.

**A armadilha da D2, declarada porque não aparece na saída.** Se a média e o
desvio de cada série forem calculados sobre o período inteiro em vez de só sobre
as semanas de treino daquela origem, toda origem passa a ver o futuro e a grade
inteira infla sem nenhum sinal visível no resultado. Isso tem de ser uma
propriedade testada, não disciplina de quem escreve o código.

### O que a célula `histórico` lê

| # | Decisão | Escolha |
|---|---|---|
| D4 | Features da célula mais simples | Só as defasagens da própria unidade mais o calendário. O agrupamento é artifício de **treino** (mais linhas), não de feature (mais colunas) |
| D5 | Informação acessória | Identificador da série (28 níveis), região (5 níveis, os códigos da nossa tabela: NO, NE, CO, SE, SU) e semana do ano em seno e cosseno |
| D6 | Horizontes | Decide em h=1 e reporta os quatro candidatos em h=4 ao lado |

A D4 é o que mantém `histórico` sendo o conjunto mais simples do protocolo. Se as
defasagens das outras unidades entrassem como coluna, `histórico` viraria um
painel completo e os três ganhos passariam a ser medidos contra outra linha de
base.

A região da D5 sai da nossa própria tabela de unidades federativas
(`data/epidemiological/br_federative_units.csv`), sem fonte externa e sem
vazamento. Ela existe para dar às unidades esparsas de onde emprestar: RR tem
cerca de 417 linhas quase todas minúsculas, e compartilhar com AM, AC, AP e RO
multiplica por cinco os exemplos que ela oferece.

### Quem compete, e com que regra

| # | Decisão | Escolha |
|---|---|---|
| D7 | Candidatos | TFT, GRU pequeno e TiDE, mais DLinear como controle |
| D8 | Regra de decisão | Menor WIS médio em h=1. Empate dentro da incerteza pareada por semana é resolvido a favor do modelo com **menos parâmetros**, e o empate é declarado |
| D9 | Origens do piloto | Passo de 4 semanas terminando em 2021-12-26, 78 origens. A primeira sai em 2016-01-31 — ver "o que a implementação fixou" |
| D10 | Se o controle vencer | O DLinear não é adotável. Adota-se o melhor dos três de rede pela D8, e o empate do controle é reportado como achado |

O **DLinear** é uma camada linear sobre as defasagens. Ele está no shortlist
como controle e não como candidato: se ele empatar com as três arquiteturas de
rede, isso é um resultado sobre o que o braço sequencial demonstra, e o braço
deixa de ser caixa preta. A D10 diz o que fazer quando isso acontece, para que a
resposta não seja decidida depois de ver o número.

O **GRU** entra no lugar do LSTM por ter dois portões em vez de três, o que
importa em 78 origens e quatro candidatos. O **TiDE** é um codificador-decodificador
de perceptrons, sem atenção, proposto pelos autores como simples e rápido; ele
existe no shortlist para responder à crítica de que Transformer perde para uma
camada linear. O **TFT** é a citação de fusão que o protocolo já nomeia.

A data de corte da D9 é a mesma que o avaliador já usa para congelar a ordem do
SARIMA (`ORDER_PILOT_LAST_WEEK`), então o piloto não introduz um recorte novo.

**Nenhum candidato do shortlist está na tabela verificada de referências.** TiDE
e DLinear não estão em `articles/references.csv`. Se algum for adotado e virar
texto de manuscrito, precisa ser verificado e adicionado antes, como qualquer
outra citação.

### Consequências e escopo

| # | Decisão | Escolha |
|---|---|---|
| D11 | Distribuição do LightGBM | Um modelo por quantil, nos 7 níveis que o avaliador já usa (0,025 / 0,1 / 0,25 / 0,5 / 0,75 / 0,9 / 0,975) |
| D12 | Artefato do piloto | Escreve em `data/forecast/pilot/`, com nome que diz que é piloto. A célula da grade é rodada depois, com a arquitetura congelada, nas 153 semanas |
| D13 | Protocolo 00 | A revisão fica redigida e **não aplicada**. Ela entra no dia em que o treino agrupado for adotado, depois de você ver o número |
| D14 | Prazo | Nada muda. O piloto entra no passo 4 e o passo 4 fecha em 2026-12-18 |
| D15 | Registro | Esta nota. O [desenho da grade](desenho-da-grade.md) passa a apontar para cá |

A D11 fecha um dos dois itens que o desenho da grade deixou aberto, e tem um
efeito colateral bom: como o LightGBM passa a emitir os 7 quantis direto, o
`interval.py` não precisa mudar. O caminho de sintetizar erro a partir dos
resíduos que o avaliador já tem só serve para modelo não ajustado, e o LightGBM
é ajustado.

A D12 importa porque o piloto roda em outras origens e em outro período. Se ele
escrevesse no caminho da grade, as 78 origens pré-2022 e as 153 semanas da
janela virariam o mesmo arquivo e a diferença de janela sumiria do registro.

A D13 segue a mesma regra de sempre: eu digo o que muda no protocolo e proponho,
você aplica. Revisar o protocolo antes do piloto presumiria o resultado dele.

## O que a implementação fixou

Escrito enquanto o código era escrito, em 2026-12-11. São detalhes que as quinze
decisões deixavam em aberto e que não valiam uma pergunta porque a resposta não
muda o que o paper afirma.

- **A região tem os códigos da nossa tabela, e o Brasil ganha um sexto nível.**
  A D5 dizia "N, NE, CO, SE, S"; a tabela de unidades federativas escreve `NO` e
  `SU`. O código lê os códigos da tabela e confere que são exatamente os que
  declara, para que uma mudança lá não vire um remapeamento silencioso. O Brasil
  entra como sexto nível em vez de ser atribuído a uma região: a série nacional
  não está em nenhuma das cinco, e atribuí-la seria falso.
- **A primeira origem é 2016-01-31, e não 2016-01-10.** As duas datas da D9
  distam 311 semanas, e 311 não é múltiplo de quatro, então o passo não pode
  começar numa e terminar na outra. A que manda é a de 2022-01-30 — o corte
  congelado do piloto de ordem. Contando para trás a partir dela, a primeira
  origem cai três semanas depois do começo declarado. São 78 origens, o número
  que a D9 previu, cobrindo 2016 a 2021.
- **Os sete quantis são ordenados por construção.** Uma cabeça linear sobre sete
  níveis não sabe que 0,025 fica abaixo de 0,1, e quando erra a largura de uma
  faixa sai negativa, a cobertura daquele intervalo vira lixo e o WIS soma os
  dois sem levantar. A mediana sai livre e os três níveis de cada lado saem como
  soma acumulada de valores positivos. É propriedade testada, não disciplina.
- **A previsão é truncada em zero caso.** A cauda inferior de uma série pequena
  pode cruzar o zero na volta do log, e uma contagem negativa entraria na métrica
  como se fosse previsão — aumentando a largura da faixa e punindo quem foi
  ousado. Zero é o menor número de casos que existe.
- **As versões das arquiteturas são pequenas, e a redução é a mesma nas três.**
  Cerca de dez mil linhas de treino e 78 origens não sustentam as versões dos
  artigos. As três mantêm a codificação da janela, o estado que a resume e a
  cabeça de quantis; o TFT perde a seleção de variáveis, que com três canais de
  entrada não tem entre o que escolher, e o TiDE perde a versão de vários passos
  à frente, porque o horizonte é uma semana e a saída são sete quantis.
- **O orçamento de ajuste é fixo em 30 épocas, igual nos quatro.** Não é
  ajustado por candidato, porque a comparação é entre arquiteturas e não entre
  orçamentos. A perda de treino cai de cerca de 0,20 para 0,05 em todas elas nas
  primeiras origens.

## O que foi implementado

Escrito enquanto o código era escrito, em 2026-12-11. É o mapa entre as quinze
decisões e onde cada uma virou código. O passo 4 não está fechado por isto:
arquivo existir não é o mesmo que estar validado, e quem fecha é você.

| Arquivo | O que implementa |
|---|---|
| `src/forecast/pool.py` | o painel agrupado das 28 séries (D1), a escala da D2 com a média e o desvio só das semanas de treino, e a montagem das janelas de leitura |
| `src/forecast/candidates.py` | os quatro candidatos da D7, a cabeça de quantis ordenados e a perda de treino |
| `src/forecast/pilot.py` | as origens da D9, o ajuste igual para os quatro, e a regra de decisão da D8 aplicada em código, em `decide` — com a margem de materialidade que a D8 não escreve, e com as duas leituras devolvidas no registro |
| `tests/forecast/test_pool.py` | o vazamento da D2 virado em teste, com a metade que impede o teste de passar por acidente |
| `tests/forecast/test_candidates.py` | a ordem dos quantis, os formatos e a contagem de parâmetros em cada candidato |
| `tests/forecast/test_pilot.py` | as duas leituras da regra de decisão, fixadas sobre a mesma entrada, para que a diferença entre elas não suma |
| `notebooks/architecture_pilot.ipynb` | o resultado e a leitura dele, com o número de cada afirmação medido na hora |

Os artefatos da rodada saem em `data/forecast/pilot/`, com os nomes
`pilot_quantiles.parquet`, `pilot_metrics.parquet` e `pilot_run.json`.

## O resultado da rodada

Rodada completa em 2026-12-12: 78 origens × 2 horizontes × 4 candidatos, cerca de
duas horas e meia, sem erro em nenhuma origem. A leitura está em
`notebooks/architecture_pilot.ipynb` e os artefatos em `data/forecast/pilot/`.

| Candidato | WIS h=1 | MAE h=1 | WIS h=4 | parâmetros | adotável |
|---|---|---|---|---|---|
| TiDE | 755 | 1.283 | 2.958 | 34.915 | sim |
| DLinear | 827 | 1.269 | 2.164 | 1.034 | não |
| GRU | 849 | 1.413 | 1.972 | 11.555 | sim |
| TFT | 862 | 1.465 | 2.675 | 19.907 | sim |

Cinco fatos, e nenhum deles fecha a decisão:

- **Em h=1 nenhum par se separa, e a ordem não se repete.** Os seis intervalos de
  95% cruzam o zero, e partindo as 78 origens ao meio a ordem se inverte: na
  primeira metade o controle é o primeiro e o TiDE o terceiro; na segunda, o TiDE é
  o primeiro e o controle o último. Por origem, o controle tem o menor WIS em 32
  das 78 e o TiDE em 21. A média nacional é decidida por poucas semanas de
  epidemia, e a ordem que ela produz não sobrevive ao corte.
- **A decisão foi tomada no horizonte onde a medição não distingue.** O critério da
  D8 é o WIS médio em h=1, e é exatamente ali que os quatro ficam
  indistinguíveis.
- **Em h=4 a medição distingue, e ordena ao contrário.** A ordem é a mesma nas duas
  metades, e dois pares se separam do zero: o GRU é melhor que o TiDE por 985 de
  WIS, com intervalo de −1.815 a −272, e melhor que o TFT por 703, de 170 a 1.317.
- **O controle empatou com as três redes**, que é o caso que a D10 previu antes de
  existir número. Ele também tem o menor erro pontual (1.269 casos por semana,
  contra 1.283 do TiDE) e a melhor posição média nas 27 unidades.
- **O ranking nacional não se repete nas unidades.** TiDE e DLinear ganham em 8
  das 27 cada um, GRU em 6 e TFT em 5. Nenhum dos quatro passa de um terço.

## O que fica aberto

- **A margem de materialidade do empate, que a D8 não escreve.** O código aplica
  5% (`TIE_MATERIALITY`, em `src/forecast/pilot.py`), e a D8 manda o empate para
  o candidato com menos parâmetros sem mencionar margem. Com 78 origens os
  intervalos são largos, e as duas leituras escolhem modelos diferentes: sem
  margem os quatro empatam entre si, a regra degenera em "o menor modelo
  adotável" e o escolhido é o **GRU**; com a margem o escolhido é o **TiDE**. O
  registro da rodada grava as duas leituras, e o notebook mostra as duas. Qual
  governa é decisão sua, porque muda o modelo que roda nas oito células.
- **O horizonte em que a decisão é tomada.** A D6 fixa h=1, e a rodada mostrou que
  é justamente em h=1 que a medição não distingue os quatro candidatos nem produz
  uma ordem que se repita entre metades. Em h=4 a ordem é estável e dois pares se
  separam, com o GRU na frente do TiDE. Trocar o critério depois de ver o número é
  o que a regra escrita antes existia para impedir; manter o critério é decidir
  onde não há resolução. As duas saídas custam algo, e a escolha é sua.
- **A revisão do protocolo 00**, redigida e não aplicada (D13). Três linhas
  deixam de descrever o desenho se o treino agrupado for adotado: a definição de
  `histórico` ("defasagens e sazonalidade do próprio alvo"), a linha do grão
  espacial ("UF como robustez declarada" — a UF passa a ser insumo do número
  nacional), e a ausência de uma condição fixa para a normalização por série.
- **O recipe de features do LightGBM**, o outro item aberto do
  [desenho da grade](desenho-da-grade.md). Defasagens 1 a 4 e 52 a 53 mais a
  semana do ano é o ponto de partida, e o piloto vai forçá-lo porque a célula
  `historico__gb` precisa de uma matriz de features para rodar.
- **O período do piloto não é neutro.** 2016–2021 inclui a epidemia de 2019 e a
  anomalia de COVID em 2020. Declarar no notebook.

## Próximo passo

A rodada terminou e o resultado está lido, então o que falta é decisão sua, em
três frentes: a margem do empate, que decide entre TiDE e GRU; a adoção do treino
agrupado, que destrava a revisão do protocolo 00 (D13); e o recipe de features do
LightGBM, que a célula `historico__gb` vai forçar.

O resultado do piloto e a leitura dele vivem em
`notebooks/architecture_pilot.ipynb`, que é artefato de pesquisa por si só.
