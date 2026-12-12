# Desenho da grade — quais dois modelos concretos rodam nas 8 células

**Estado:** desenhado — 2026-12-11. O par de modelos está escolhido por você; o
recipe de features do modelo simples ainda não, e está listado abaixo como aberto.
O piloto de arquitetura foi implementado em `src/forecast/` na mesma data.
**Fecha:** o primeiro item do passo 4 do [plano de entrega](plano.md), até
2026-12-18.
**Ver também:** [piloto de arquitetura](piloto-arquitetura.md) — qual modelo
sequencial concreto, decidido por medição em origens anteriores à janela.

## O que é

O [protocolo 00](00-protocolo-comparacao.md) fixou que o modelo **não varia entre
os conjuntos**: o mesmo modelo *simples* e o mesmo *sequencial* rodam nas quatro
feature sets, e o que muda de uma célula para a outra é só o bloco de feature.
Faltava dizer quais dois modelos concretos são esses. A decisão é esta:

| Tipo | Modelo | Onde roda | Citação |
|---|---|---|---|
| simples | **LightGBM** (gradient boosting sobre tabela) | Python, CPU | o tipo da linha em [06](06-desenho-do-experimento.md) §Chen & Moraga 2025 |
| sequencial | **TFT**, *Temporal Fusion Transformer* | torch | Lim et al. 2021, a citação de fusão que o [protocolo 00](00-protocolo-comparacao.md) já nomeia |

As duas bibliotecas entram num extra novo do `pyproject.toml`, chamado
`forecast`, com `lightgbm` e `torch`. Sem scikit-learn: o que ele faria aqui
(escala, split, métrica) ou já existe no repositório ou é uma função de uma
linha. `torch` já está pinado sob o extra `embeddings`, para o braço 02.

## Por que importa

Sem essa escolha o passo 4 não tem o que rodar, e as oito células ficam
indefinidas. O motivo de o par ser *um* simples e *um* sequencial, e não dois de
qualquer tipo, é o desenho: com um tipo só, um ganho do sequencial não distingue
*a feature ajudou* de *a arquitetura é melhor*. Os dois têm que aparecer em cada
ganho reportado.

## O que o código já tem, medido em 2026-12-11

Medição, não memória: `ls` em `data/forecast/` e em `src/forecast/`, e
`importlib.util.find_spec` para as bibliotecas.

- **Existe e está pronto:** o avaliador inteiro, e ele é genérico. Painel do alvo,
  rolling origin, grade de quantis, WIS e cobertura, erro pontual, registro de
  execução. Cinco baselines medidos: persistência, naive sazonal, SARIMA, SARIMAX
  com busca e só-busca.
- **Não existe:** nenhuma camada de feature set, nenhum código de treino,
  nenhum diretório `data/forecast/grid/`.
- **Não instalado:** `lightgbm`, `torch` e `sklearn` estão ausentes do ambiente.
  `torch` está declarado no `pyproject.toml`, mas só sob o extra `embeddings`, que
  não está instalado.

## O contrato que a grade tem de estender

Hoje o avaliador chama um modelo por um `BaselineSpec`, que declara **ou** uma
função de previsão pontual **ou** uma função de quantis. A função de quantis
recebe três coisas: a série do alvo até a semana de treino, o horizonte, e os
níveis de quantil pedidos. Além disso só existe hoje um bloco exógeno: a busca,
entrando por uma flag `uses_trends` que passa a série de busca vista até a mesma
semana. Um modelo que só sabe emitir ponto ganha a distribuição sintetizada a
partir dos erros passados, e o registro de execução diz qual dos dois caminhos
cada linha usou.

Duas extensões são necessárias antes do passo 5:

1. **Calendário.** Nem o LightGBM nem o TFT têm como saber a semana do ano que
   estão prevendo. Dengue é sazonal, então a semana do ano é feature, não enfeite.
   Ela tem de chegar ao modelo pelo mesmo caminho por onde a busca chega hoje.
2. **Blocos exógenos nomeados.** Clima e texto entram nos passos 5 e 7, e cada
   conjunto tem de declarar quais blocos lê. A flag única de busca não comporta
   três blocos, e a grade precisa que o conjunto declarado seja o conjunto
   medido, senão a comparação entre conjuntos mede outra coisa.

## As duas células do `historico`

Com o alvo e o calendário apenas, sem clima, busca nem texto:

- **`historico__gb`**, LightGBM. Emite ponto; a distribuição vem do histórico de
  erros passados, como o avaliador já faz para os modelos que só emitem ponto.
- **`historico__nn`**, TFT mínimo em torch. Emite quantis nativos, no mesmo grid
  de sete níveis que os outros modelos usam.

Saídas, em `data/forecast/grid/`, no mesmo formato que os baselines já usam:
`historico__gb_metrics.parquet` e `historico__nn_metrics.parquet`, cada uma com
as previsões, os quantis e o `_run.json` ao lado. O stem é o nome do conjunto mais
o tipo de modelo, então as células dos passos 5 a 7 seguem a mesma forma:
`clima__gb`, `clima__nn`, e assim por diante.

## O que fica aberto

Um ponto que esta nota **não** fecha:

- **O recipe de features do LightGBM.** Defasagens 1 a 4 e 52 a 53, mais a semana
  do ano, é o ponto de partida óbvio e não o único. Como `historico__gb` é a
  célula contra a qual os três ganhos são medidos, um recipe fraco derruba os
  ganhos por motivo errado.

## O que o piloto passou a decidir

O modelo sequencial concreto das 8 células deixou de ser escolha de argumento: o
[piloto de arquitetura](piloto-arquitetura.md) mede quatro candidatos na célula
`histórico`, em origens anteriores à janela pontuada, e escolhe por uma regra
escrita antes da primeira rodada. O piloto também fechou a distribuição do
LightGBM — um modelo por quantil, nos 7 níveis que o avaliador já usa — e decidiu
que o treino passa a ser agrupado sobre as 28 séries, com o Brasil reportado.

## Próximo passo

O piloto está implementado em `src/forecast/`: `pool.py` monta o painel
agrupado, `candidates.py` traz os quatro candidatos e `pilot.py` roda as 78
origens e aplica a regra de decisão. A leitura do resultado está em
`notebooks/architecture_pilot.ipynb`. O que falta antes de o passo 4 fechar é a
sua decisão sobre adotar o treino agrupado, que é o que destrava a revisão do
protocolo 00 e o recipe do LightGBM.
