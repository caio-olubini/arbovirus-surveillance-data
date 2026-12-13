"""A escolha do modelo sequencial por robustez entre condições, e não por média.

A regra do desenho perguntava qual dos quatro
candidatos tem o menor WIS médio em uma semana à frente, sobre o Brasil. A rodada
mostrou que a pergunta não tem resposta naquele recorte: os seis intervalos
pareados cruzam o zero, a ordem se inverte quando as 78 origens são partidas ao
meio, e a regra degenera em "o menor modelo adotável", com o desempate por
parâmetros fazendo todo o trabalho. A margem de materialidade que o código
aplicou por conta própria, para o empate não generalizar, era pior que o defeito:
uma margem escolhida depois de ver o número é a escolha do modelo disfarçada.

Este módulo implementa a regra que a substitui, escrita em 2026-12-12 depois de a
rodada existir e registrada em
[`notes/piloto-arquitetura.md`](../../notes/piloto-arquitetura.md). O que a
distingue de uma regra escolhida pelo resultado é a varredura do comprimento do
bloco devolvê-la igual nos 12 comprimentos. A pergunta
muda: não é qual candidato é o melhor, é qual candidato **não perde**.

Três peças fazem o trabalho, e cada uma responde a um defeito medido da regra
antiga:

- **Condições declaradas por horizonte e terço.** Dois horizontes cruzados com três
  terços das origens dão seis recortes, e uma vantagem só conta se aparecer na
  maioria deles. Uma média única sobre uma série é decidida por poucas semanas de
  epidemia; seis condições não são.
- **Incerteza que respeita a dependência.** Origens a quatro semanas de distância
  compartilham a fase da epidemia, então a reamostragem sorteia trechos de origens
  seguidas em vez de origens soltas. O comprimento do bloco não é escolha livre: a
  cobertura de um intervalo nominal de 95% foi medida sobre séries sintéticas com a
  dependência que as diferenças reais mostram (autocorrelação de ordem 1 de média
  0,136, sobre as 36 séries de diferenças da rodada), e é ela que fixa a regra da
  raiz cúbica em [`block_length`] — medida em [`forecast.power`](./power.py). Um bloco de
  um terço das origens, que era a regra anterior, produzia intervalos de 0,82 onde o
  rótulo dizia 0,95, e a correção de multiplicidade não conserta um teste cuja taxa
  de falso positivo é mais de três vezes a nominal.
- **Correção de multiplicidade.** Seis condições vezes seis pares são 36
  comparações. Sem correção, varrer condições até achar uma onde o candidato
  preferido ganha é a fábrica do campeão de recorte, que é justamente o resultado
  que o desenho existe para impedir.
"""

from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass

import numpy as np
import polars as pl

from .candidates import CANDIDATE_NAMES, describe
from .pool import NATIONAL

CONDITION_HORIZONS = (1, 4)
CONDITION_BLOCKS = 3
DECISION_HORIZON = 1
BOOTSTRAP_DRAWS = 2000
BOOTSTRAP_SEED = 20261211
ALPHA = 0.05
DOMINANCE_MAJORITY = 4

# O teto do bloco. Treze origens são 52 semanas, um ciclo anual completo: é a escala
# em que a dependência entre origens vizinhas vive. O piso é duas origens, porque um
# bloco de uma origem é a reamostragem solta que o bloco existe para substituir.
BLOCK_ORIGINS = 13


def block_length(n: int) -> int:
    """O comprimento do bloco para uma série de `n` origens.

    A regra é a raiz cúbica de `n`, que é o comprimento padrão da reamostragem em
    blocos móveis, limitada pelo teto de um ciclo anual. Nas 26 origens de cada
    condição ela dá três origens, doze semanas.

    A regra anterior era um terço das origens — oito nesta rodada. A medição de
    cobertura mostrou que ela produzia intervalos de 80% onde o rótulo dizia 95%;
    com três ou quatro origens a cobertura medida sobe para cerca de 90%. O
    resultado da rodada não depende da escolha: com três, quatro ou oito origens as
    mesmas separações aparecem, e nenhum candidato domina ninguém em nenhuma delas.
    """
    return max(2, min(BLOCK_ORIGINS, round(n ** (1.0 / 3.0))))


# As defasagens da variância robusta do teste de Diebold–Mariano. Doze origens são
# 48 semanas, quase um ciclo anual, que é a escala em que a dependência entre
# origens vizinhas vive. Dentro de uma condição, que tem 26 origens, doze
# autocovariâncias não se estimam de 26 pontos, então a defasagem cai para um
# quarto do que houver.
NEWEY_WEST_LAGS = 12


def newey_west_lags(n: int) -> int:
    """As defasagens da janela robusta para uma série de `n` origens."""
    return max(1, min(NEWEY_WEST_LAGS, n // 4))


def diebold_mariano(
    difference: np.ndarray, lags: int | None = None
) -> tuple[float, float]:
    """O teste padrão de comparação de previsão, com variância robusta a autocorrelação.

    Ele responde à mesma pergunta que a reamostragem em blocos e por um caminho
    independente: a reamostragem estima a variância da média por simulação, e este
    teste a estima por uma fórmula, com a janela de Bartlett de Newey–West para que
    a autocorrelação entre origens vizinhas não estreite o erro padrão. Os dois
    saem no registro e devem concordar; divergindo, o intervalo não vale e quem lê
    precisa saber disso antes de usar a separação.

    A hipótese nula é de erro de previsão igual nas duas séries. O WIS de uma
    origem não tem distribuição conhecida e o teste é assintótico, então ele é
    conferência e não o critério — com 26 origens numa condição, quem governa é a
    reamostragem.
    """
    values = np.asarray(difference, dtype=float)
    n = values.shape[0]
    if n < 3:
        return 0.0, 1.0
    window = newey_west_lags(n) if lags is None else max(1, lags)
    centre = values - values.mean()
    variance = float(centre @ centre) / n
    for k in range(1, window + 1):
        weight = 1.0 - k / (window + 1.0)
        variance += 2.0 * weight * float(centre[k:] @ centre[:-k]) / n
    variance = max(variance, 1e-12)
    statistic = float(values.mean()) / math.sqrt(variance / n)
    return statistic, math.erfc(abs(statistic) / math.sqrt(2.0))


@dataclass(frozen=True)
class Condition:
    """Um recorte: um horizonte, um terço das origens, e o WIS por candidato.

    `frame` tem uma linha por origem e uma coluna por candidato, e cada célula é
    o WIS médio sobre as 28 séries naquela origem. A média sobre as séries é o que
    troca "o Brasil" por "o painel" como unidade de avaliação: a série nacional é
    a soma das outras 27, então o painel não acrescenta informação sobre o total,
    mas acrescenta 27 vezes mais observações sobre em que ponto do ciclo o país
    está — que é onde os candidatos diferem.
    """

    horizon: int
    block: int
    first: dt.date
    last: dt.date
    frame: pl.DataFrame
    dropped: int = 0

    @property
    def key(self) -> str:
        return f"h{self.horizon}·t{self.block + 1}"

    @property
    def candidates(self) -> list[str]:
        return [name for name in CANDIDATE_NAMES if name in self.frame.columns]


def conditions(
    metrics: pl.DataFrame,
    horizons: tuple[int, ...] = CONDITION_HORIZONS,
    blocks: int = CONDITION_BLOCKS,
) -> list[Condition]:
    """Os seis recortes que a regra revisada declarou antes de rodar.

    O terço é contíguo e não sorteado: origens vizinhas são a mesma epidemia em
    pontos diferentes, e um terço sorteado misturaria 2016 com 2021 dentro da
    mesma condição, dissolvendo justamente a variação entre regimes que a
    condição existe para medir.
    """
    out: list[Condition] = []
    for horizon in horizons:
        at_horizon = metrics.filter(pl.col("horizon") == horizon)
        origins = sorted(at_horizon["origin_ew"].unique().to_list())
        edges = np.linspace(0, len(origins), blocks + 1).astype(int)
        for index in range(blocks):
            group = origins[edges[index] : edges[index + 1]]
            if not group:
                # Menos origens do que recortes pedidos: o terço vazio sai em vez
                # de virar uma condição sem dado, que faria a regra contar um
                # recorte que não existe.
                continue
            frame = (
                at_horizon.filter(pl.col("origin_ew").is_in(group))
                .group_by("origin_ew", "candidate")
                .agg(pl.col("wis").mean())
                .pivot(on="candidate", index="origin_ew", values="wis")
                .sort("origin_ew")
            )
            # Uma origem em que um candidato não produziu previsão vira uma célula
            # nula, e uma célula nula não pode entrar na conta: a média de uma
            # diferença que contém nulo é nulo, o intervalo sai nulo, o nulo não
            # cruza o zero, e o par é contado como separação com valor de p zero.
            # Um dado faltante viraria uma vitória inventada. A origem incompleta
            # sai da condição, e quantas saíram fica no registro.
            complete = frame.drop_nulls()
            if complete.height == 0:
                # Toda origem do recorte tinha dado faltante: o recorte sai em vez
                # de virar uma condição sem série. Não acontece no painel real, onde
                # nenhuma origem ficou sem previsão de nenhum candidato.
                continue
            out.append(
                Condition(
                    horizon=horizon,
                    block=index,
                    first=group[0],
                    last=group[-1],
                    frame=complete,
                    dropped=frame.height - complete.height,
                )
            )
    return out


def _resampled_means(
    values: np.ndarray, length: int, draws: int, generator: np.random.Generator
) -> np.ndarray:
    """As médias de `draws` reamostragens em blocos móveis de `values`.

    O bloco é uma janela de origens seguidas, sorteada com reposição, e a
    reamostragem é a concatenação de blocos até cobrir o tamanho original. É o que
    preserva a dependência de curto prazo: uma origem e a seguinte entram juntas
    ou não entram, e a variância deixa de supor que elas são independentes.

    O bloco que chega ao fim da série continua do começo. Sem isso, um bloco
    sorteado perto da borda é cortado, as origens do meio aparecem em mais sorteios
    do que as das pontas, e uma diferença que atravessa o período sai deslocada do
    próprio centro.
    """
    n = values.shape[0]
    length = max(1, min(length, n))
    per_draw = int(np.ceil(n / length))
    starts = generator.integers(0, n, size=(draws, per_draw))
    index = (
        (starts[:, :, None] + np.arange(length)[None, None, :]) % n
    ).reshape(draws, -1)
    return values[index[:, :n]].mean(axis=1)


@dataclass(frozen=True)
class PairTest:
    """Um par de candidatos dentro de uma condição, e o que a reamostragem diz."""

    condition: str
    horizon: int
    block: int
    left: str
    right: str
    origins: int
    difference: float
    lo: float
    hi: float
    p_value: float
    dm_statistic: float
    dm_p_value: float

    @property
    def tie(self) -> bool:
        return self.lo <= 0.0 <= self.hi

    @property
    def better(self) -> str | None:
        """Quem ganha a condição, ou `None` quando o intervalo cruza o zero."""
        if self.tie:
            return None
        return self.left if self.difference < 0 else self.right


def compare(
    conditions_: list[Condition],
    draws: int = BOOTSTRAP_DRAWS,
    seed: int = BOOTSTRAP_SEED,
) -> list[PairTest]:
    """Compara cada par de candidatos dentro de cada condição.

    A diferença é `esquerda menos direita`, e o intervalo sai da reamostragem em
    blocos da série de diferenças pareadas por origem. O valor de p é o da própria
    reamostragem, contado dos dois lados, e não uma fórmula: o WIS por origem não
    tem distribuição conhecida e 26 origens não sustentam invocar uma. Intervalo e
    valor de p vêm então da mesma conta, e não podem discordar sobre o que é
    empate.
    """
    generator = np.random.default_rng(seed)
    tests: list[PairTest] = []
    for condition in conditions_:
        names = condition.candidates
        length = block_length(condition.frame.height)
        for i, left in enumerate(names):
            for right in names[i + 1 :]:
                difference = (
                    condition.frame[left] - condition.frame[right]
                ).to_numpy()
                if not np.isfinite(difference).all():
                    raise ValueError(
                        f"{condition.key}: a diferença entre {left} e {right} tem "
                        "célula nula — `conditions` deveria ter descartado a origem"
                    )
                resampled = _resampled_means(difference, length, draws, generator)
                lo, hi = np.percentile(resampled, [2.5, 97.5])
                p_value = min(
                    1.0,
                    2.0
                    * min(
                        float((resampled <= 0.0).mean()),
                        float((resampled >= 0.0).mean()),
                    ),
                )
                statistic, dm_p_value = diebold_mariano(difference)
                tests.append(
                    PairTest(
                        condition=condition.key,
                        horizon=condition.horizon,
                        block=condition.block,
                        left=left,
                        right=right,
                        origins=condition.frame.height,
                        difference=float(difference.mean()),
                        lo=float(lo),
                        hi=float(hi),
                        p_value=p_value,
                        dm_statistic=statistic,
                        dm_p_value=dm_p_value,
                    )
                )
    return tests


def holm(p_values: list[float]) -> list[float]:
    """Holm–Bonferroni: o p de cada teste contra a família inteira.

    A correção é sobre a família declarada — seis condições vezes seis pares — e
    não sobre os testes que deram interessante. Corrigir depois de escolher quais
    contar é a mesma liberdade que a correção existe para tirar.
    """
    total = len(p_values)
    if total == 0:
        return []
    order = np.argsort(p_values)
    adjusted = np.empty(total, dtype=float)
    running = 0.0
    for rank, index in enumerate(order):
        running = max(running, min(1.0, (total - rank) * p_values[int(index)]))
        adjusted[int(index)] = running
    return adjusted.tolist()


def dominance(
    tests: list[PairTest], alpha: float = ALPHA, majority: int = DOMINANCE_MAJORITY
) -> pl.DataFrame:
    """Quantas condições cada candidato ganha de cada outro, corrigido e sem corrigir.

    As duas contagens saem lado a lado porque a corrigida governa e a outra
    informa: quando a correção apaga tudo, a coluna sem correção ainda diz em que
    direção a evidência apontava, e isso é resultado, não desempate.
    """
    adjusted = holm([test.p_value for test in tests])
    names = sorted({name for test in tests for name in (test.left, test.right)})
    counts: dict[tuple[str, str], list[int]] = {(a, b): [0, 0] for a in names for b in names}
    for test, q_value in zip(tests, adjusted):
        if test.better is None:
            continue
        loser = test.right if test.better == test.left else test.left
        counts[(test.better, loser)][1] += 1
        if q_value < alpha:
            counts[(test.better, loser)][0] += 1

    per_condition = max(1, len({test.condition for test in tests}))
    rows = []
    for winner in names:
        for loser in names:
            if winner == loser:
                continue
            corrected, uncorrected = counts[(winner, loser)]
            rows.append(
                {
                    "winner": winner,
                    "loser": loser,
                    "conditions_won": corrected,
                    "conditions_won_uncorrected": uncorrected,
                    "conditions": per_condition,
                    "dominates": bool(corrected >= majority),
                }
            )
    return pl.DataFrame(rows).sort(["winner", "loser"])


def admissible(table: pl.DataFrame) -> list[str]:
    """Os candidatos que ninguém domina.

    Admissível não é o mesmo que vencedor: um candidato que ninguém bate fica de
    pé mesmo sem bater ninguém. Com 78 origens de epidemia esse é o caso provável,
    e a regra prefere dizê-lo a inventar uma ordem.
    """
    everyone = sorted(set(table["winner"].to_list()) | set(table["loser"].to_list()))
    dominated = set(table.filter(pl.col("dominates"))["loser"].to_list())
    return [name for name in everyone if name not in dominated]


def national_leaders(
    metrics: pl.DataFrame, horizon: int = DECISION_HORIZON, unit: str = NATIONAL
) -> list[str]:
    """Os candidatos ordenados pelo WIS médio nacional em h=1, do melhor ao pior.

    É o critério da regra aposentada, guardado porque a regra revisada ainda o
    invoca num caso: quando nenhum adotável é admissível, a escolha volta para o
    líder de h=1 no período inteiro, com o empate declarado.

    O desempate é o mesmo da D8 — menos parâmetros — e não a ordem em que as
    linhas chegaram. Sem ele, dois candidatos com o mesmo WIS médio sairiam na
    ordem que o agrupamento devolveu, que é arbitrária, e a escolha mudaria de
    uma execução para a outra sem nenhum número ter mudado.
    """
    facts = {row["candidate"]: row for row in describe()}
    ranked = (
        metrics.filter((pl.col("horizon") == horizon) & (pl.col("unit") == unit))
        .group_by("candidate")
        .agg(pl.col("wis").mean())
        .with_columns(
            pl.col("candidate").replace_strict(
                {name: row["parameters"] for name, row in facts.items()}
            ).alias("parameters")
        )
        .sort(["wis", "parameters", "candidate"])
    )
    return ranked["candidate"].to_list()


def decide(
    metrics: pl.DataFrame,
    draws: int = BOOTSTRAP_DRAWS,
    seed: int = BOOTSTRAP_SEED,
    alpha: float = ALPHA,
    majority: int = DOMINANCE_MAJORITY,
) -> dict[str, object]:
    """Aplica a regra revisada e devolve a escolha, o motivo e a evidência.

    Entre os admissíveis e adotáveis a escolha é a de menos parâmetros, e não a de
    menor WIS: quando a medição não separa os candidatos, a arquitetura menor é a
    que custa menos e erra menos fora da amostra por construção, e escolher pelo
    WIS seria escolher a diferença que a própria medição declarou indistinguível.

    Quando nenhum admissível é adotável, a regra declara o que fazer em vez de
    deixar o código decidir: vale o líder de h=1 sobre o Brasil, entre os
    candidatos adotáveis. O controle linear não é adotável em nenhuma hipótese, e
    um admissível que seja o controle é reportado como achado.
    """
    facts = {row["candidate"]: row for row in describe()}
    conditions_ = conditions(metrics)
    tests = compare(conditions_, draws=draws, seed=seed)
    table = dominance(tests, alpha=alpha, majority=majority)
    standing = admissible(table)

    adoptable = [name for name in standing if facts[name]["adoptable"]]
    if adoptable:
        chosen = min(adoptable, key=lambda name: (facts[name]["parameters"], name))
        resolved_by = "fewest parameters among the admissible and adoptable"
        fallback: list[str] = []
    else:
        fallback = national_leaders(metrics)
        pool = [name for name in fallback if facts[name]["adoptable"]]
        if not pool:
            raise ValueError(
                "nenhum candidato é adotável e nenhum é admissível: "
                "a regra não tem escolha a fazer"
            )
        chosen = pool[0]
        resolved_by = "the h=1 national mean, since no admissible candidate is adoptable"

    dropped = sum(condition.dropped for condition in conditions_)

    return {
        "chosen": chosen,
        "resolved_by": resolved_by,
        "admissible": standing,
        "admissible_adoptable": adoptable,
        "fallback_leaders": fallback,
        "dominant_pairs": table.filter(pl.col("dominates")).to_dicts(),
        "method_agreement": agreement(tests),
        "conditions": [
            {
                "condition": condition.key,
                "horizon": condition.horizon,
                "first": str(condition.first),
                "last": str(condition.last),
                "origins": condition.frame.height,
                "dropped": condition.dropped,
                "block_origins": block_length(condition.frame.height),
            }
            for condition in conditions_
        ],
        "dropped_origins": dropped,
        "rule": (
            "a candidate is admissible when no other dominates it, where domination "
            "means separating from it, after Holm correction over the six conditions "
            "times six pairs, in at least four of the six declared conditions; among "
            "the admissible and adoptable, the fewest parameters wins; when no "
            "admissible candidate is adoptable, the h=1 national leader among the "
            "adoptable wins"
        ),
        "alpha": alpha,
        "majority": majority,
        "bootstrap_draws": draws,
        "bootstrap_seed": seed,
        "block_origins": BLOCK_ORIGINS,
    }


def table_frame(tests: list[PairTest], alpha: float = ALPHA) -> pl.DataFrame:
    """Os testes por condição, com a correção aplicada, para leitura e para o notebook."""
    adjusted = holm([test.p_value for test in tests])
    return pl.DataFrame(
        [
            {
                "condition": test.condition,
                "horizon": test.horizon,
                "block": test.block + 1,
                "left": test.left,
                "right": test.right,
                "origins": test.origins,
                "difference": test.difference,
                "lo": test.lo,
                "hi": test.hi,
                "tie": test.tie,
                "p_value": test.p_value,
                "p_holm": q_value,
                "separates": bool(q_value < alpha),
                "better": test.better,
                "dm_statistic": test.dm_statistic,
                "dm_p_value": test.dm_p_value,
                "dm_agrees": (test.p_value < alpha) == (test.dm_p_value < alpha),
            }
            for test, q_value in zip(tests, adjusted)
        ]
    )


def agreement(tests: list[PairTest]) -> dict[str, int]:
    """Em quantos testes a reamostragem e o teste de Diebold–Mariano concordam.

    Os dois respondem à mesma pergunta por caminhos independentes, e a discordância
    é o que interessa: onde um separa e o outro não, a separação é propriedade do
    método e não dos dados. Sem correção de multiplicidade nos dois lados, porque a
    conferência é sobre os métodos e não sobre a decisão.
    """
    same_tie = 0
    same_separated = 0
    for test in tests:
        resampling = test.p_value < ALPHA
        formula = test.dm_p_value < ALPHA
        if resampling == formula:
            same_separated += int(resampling)
            same_tie += int(not resampling)
    return {
        "tests": len(tests),
        "agree": same_tie + same_separated,
        "agree_tie": same_tie,
        "agree_separated": same_separated,
        "disagree": len(tests) - same_tie - same_separated,
    }
