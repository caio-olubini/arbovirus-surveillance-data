# Desenho da grade — quais três modelos concretos rodam nas 12 células

**Estado:** desenhado — 2026-12-11, revisado em 2026-12-16 (de dois modelos para
três). Os três modelos estão escolhidos por você; os recipes de features ainda não,
e estão listados abaixo como abertos.
**Fecha:** o primeiro item do passo 4 do [plano de entrega](plano.md), até
2026-12-18.

## O que é

O [protocolo 00](00-protocolo-comparacao.md) fixou que o modelo **não varia entre
os conjuntos**: o mesmo modelo de cada família roda nos quatro conjuntos de
feature, e o que muda de uma célula para a outra é só o bloco de feature. A escolha
é fixa, três modelos de três famílias, um representante por família:

| Família | Modelo | Onde roda | Por que está aqui |
|---|---|---|---|
| árvore de gradient boosting | **LightGBM** | Python, CPU | já era o modelo simples; o tipo da linha em [06](06-desenho-do-experimento.md) §Chen & Moraga 2025 |
| linear penalizado | **LASSO** (regressão linear com penalização L1) | Python, CPU | o piso interpretável, o mais próximo do que Koplewitz et al. 2022 (PLoS NTD) usaram |
| recorrente | **LSTM** (rede recorrente de memória de longo prazo) | torch | Chen & Moraga 2025 deram ao LSTM com covariáveis de clima o melhor resultado de aprendizado de máquina no Rio, exceto em horizonte de 12 semanas |

O TFT (Lim et al. 2021) saiu do desenho; fica só como citação de contexto.

Quatro conjuntos × três modelos = **12 células**. As bibliotecas (`lightgbm`, e
`torch` para o LSTM) são dependências a declarar no `pyproject.toml`; `torch` já
está pinado sob o extra `embeddings`, para o braço 02, e o arquivo não foi mexido
por esta revisão. Se o LASSO usar scikit-learn, ele entra como dependência nova, e
isso é decisão aberta.

## Por que importa

Sem essa escolha o passo 4 não tem o que rodar, e as doze células ficam
indefinidas. O motivo de serem três famílias, e não uma só, é o desenho: com uma
família só, um ganho não distingue *a feature ajudou* de *a arquitetura é melhor*.
Os três têm que aparecer em cada ganho reportado.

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

1. **Calendário.** Nenhum dos três modelos tem como saber a semana do ano que
   estão prevendo. Dengue é sazonal, então a semana do ano é feature, não enfeite.
   Ela tem de chegar ao modelo pelo mesmo caminho por onde a busca chega hoje.
2. **Blocos exógenos nomeados.** Clima e texto entram nos passos 5 e 7, e cada
   conjunto tem de declarar quais blocos lê. A flag única de busca não comporta
   três blocos, e a grade precisa que o conjunto declarado seja o conjunto
   medido, senão a comparação entre conjuntos mede outra coisa.

## As três células do `historico`

Com o alvo e o calendário apenas, sem clima, busca nem texto:

- **`historico__gb`**, LightGBM. Emite ponto; a distribuição vem do histórico de
  erros passados, como o avaliador já faz para os modelos que só emitem ponto.
- **`historico__lasso`**, LASSO. Emite ponto; a distribuição vem do histórico de
  erros passados, como no LightGBM.
- **`historico__lstm`**, LSTM em torch. Se emitir quantis nativos, usa o mesmo grid
  de sete níveis dos outros modelos; senão cai no caminho do histórico de erros.
  A forma de emitir a distribuição é decisão aberta do recipe.

Saídas, em `data/forecast/grid/`, no mesmo formato que os baselines já usam:
`historico__gb_metrics.parquet`, `historico__lasso_metrics.parquet` e
`historico__lstm_metrics.parquet`, cada uma com as previsões, os quantis e o
`_run.json` ao lado. O stem é o nome do conjunto mais o modelo, então as células
dos passos 5 a 7 seguem a mesma forma: `clima__gb`, `clima__lasso`, `clima__lstm`,
e assim por diante.

## O que fica aberto

Dois pontos que esta nota **não** fecha:

- **O recipe de features do LightGBM.** Defasagens 1 a 4 e 52 a 53, mais a semana
  do ano, é o ponto de partida óbvio e não o único. Como `historico__gb` é a
  célula contra a qual os três ganhos são medidos, um recipe fraco derruba os
  ganhos por motivo errado.
- **O recipe de LASSO e LSTM.** Escala das entradas, defasagens, o valor da
  penalização do LASSO e o tamanho da janela de entrada do LSTM. Os dois precisam
  de entradas em escala comparável, ao contrário da árvore.

## Próximo passo

O desenho do modelo sequencial foi substituído por esta escolha fixa: LightGBM,
LASSO e LSTM. Faltam só dois itens antes de o passo 4 fechar: o recipe de features
do LightGBM, que a célula `historico__gb` precisa para rodar, e o recipe de
LASSO e LSTM, que as células `historico__lasso` e `historico__lstm` precisam.
