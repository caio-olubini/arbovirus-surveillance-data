"""O que o desenho consegue ver, medido por simulação: poder, cobertura e tamanho.

Três perguntas que a rodada não responde sozinha, e que decidem como ler o
resultado dela.

- **Poder.** A rodada não separou nenhum par em h=1 e separou seis comparações em
  h=4. Não achar diferença só é evidência de empate se o desenho fosse capaz de
  achar uma diferença do tamanho das que estão em jogo.
- **Cobertura.** O comprimento do bloco da reamostragem foi fixado por uma
  medição de cobertura, e essa medição não tinha artefato no repositório: os
  números viviam só na prosa de [`notes/piloto-arquitetura.md`][nota]. Aqui eles
  são reproduzíveis.
- **Tamanho.** O teste de Diebold–Mariano entra como conferência independente, e
  a conferência só vale se o tamanho dele sob a hipótese nula for conhecido.

Poder e cobertura usam o mesmo caminho da decisão: a série de diferenças pareadas
por origem de um par dentro de uma condição, reamostrada em blocos móveis, com o
valor de p contado dos dois lados. Para o poder, a série é centrada no zero e
deslocada por um efeito conhecido, e a fração de rodadas em que o teste separa é
o poder para aquele efeito; o efeito em que a fração chega a 80% é o menor efeito
detectável. Para a cobertura, séries sintéticas com a autocorrelação que as
diferenças reais mostram entram no lugar das reais, o efeito verdadeiro é zero, e
a fração de intervalos que contêm o zero é a cobertura.

Dois limiares entram no poder, porque a decisão usa os dois. O nominal é o de um
teste isolado; o da família é o de Holm–Bonferroni sobre as 36 comparações, que é
o que o teste mais extremo da família precisa vencer para sobreviver à correção.

[nota]: ../../notes/piloto-arquitetura.md
"""

from __future__ import annotations

import numpy as np
import polars as pl

from .robustness import (
    ALPHA,
    BOOTSTRAP_DRAWS,
    _resampled_means,
    block_length,
    conditions,
    diebold_mariano,
    newey_west_lags,
)

# A família que a correção de Holm enxerga: seis condições vezes seis pares.
FAMILY = 36
ALPHA_FAMILY = ALPHA / FAMILY
TARGET_POWER = 0.80


def _p_value(difference: np.ndarray, length: int, draws: int, generator) -> float:
    """O valor de p da reamostragem, pela mesma conta que `compare` usa."""
    resampled = _resampled_means(difference, length, draws, generator)
    return min(
        1.0,
        2.0
        * min(float((resampled <= 0.0).mean()), float((resampled >= 0.0).mean())),
    )


def power(
    difference: np.ndarray,
    delta: float,
    alpha: float = ALPHA,
    draws: int = BOOTSTRAP_DRAWS,
    replications: int = 200,
    seed: int = 20261211,
) -> float:
    """A fração de rodadas em que um efeito `delta` é declarado separação.

    A série observada é centrada no zero, para o efeito entrar sozinho, e
    deslocada por `delta` em cada réplica. Centrar importa: sem isso o efeito
    medido seria o da diferença que a rodada já tem, e não o de um efeito
    escolhido.
    """
    centered = difference - difference.mean()
    length = block_length(centered.shape[0])
    generator = np.random.default_rng(seed)
    rejects = 0
    for _ in range(replications):
        if _p_value(centered + delta, length, draws, generator) < alpha:
            rejects += 1
    return rejects / replications


def minimum_detectable(
    difference: np.ndarray,
    alpha: float = ALPHA,
    target: float = TARGET_POWER,
    draws: int = BOOTSTRAP_DRAWS,
    replications: int = 200,
    seed: int = 20261211,
    ceiling: float = 4000.0,
    tolerance: float = 1.0,
) -> float:
    """O menor `delta` que o teste separa com probabilidade `target`.

    Busca binária: o poder cresce com o tamanho do efeito, então metade do
    intervalo é descartada a cada passo. A tolerância é de um caso de WIS, que é
    a unidade em que o número vai ser lido.
    """
    low, high = 0.0, ceiling
    if power(difference, high, alpha, draws, replications, seed) < target:
        return float("inf")
    while high - low > tolerance:
        middle = (low + high) / 2.0
        if power(difference, middle, alpha, draws, replications, seed) >= target:
            high = middle
        else:
            low = middle
    return high


def detectable_by_comparison(
    metrics: pl.DataFrame,
    draws: int = 1000,
    replications: int = 150,
    seed: int = 20261211,
) -> pl.DataFrame:
    """O menor efeito detectável de cada uma das 36 comparações.

    São dois números por comparação, porque a decisão usa dois limiares: o
    nominal, de um teste isolado, e o da família corrigida por Holm, que é o que
    um par precisa vencer para sobreviver à correção.
    """
    rows = []
    for condition in conditions(metrics):
        names = condition.candidates
        for i, left in enumerate(names):
            for right in names[i + 1 :]:
                difference = (condition.frame[left] - condition.frame[right]).to_numpy()
                rows.append(
                    {
                        "condição": condition.key,
                        "horizonte": condition.horizon,
                        "par": f"{left}>{right}",
                        "origens": difference.shape[0],
                        "diferença observada": float(difference.mean()),
                        "mde nominal": minimum_detectable(
                            difference, ALPHA, draws=draws,
                            replications=replications, seed=seed,
                        ),
                        "mde corrigido": minimum_detectable(
                            difference, ALPHA_FAMILY, draws=draws,
                            replications=replications, seed=seed,
                        ),
                    }
                )
    return pl.DataFrame(rows)


def lag1_autocorrelation(values: np.ndarray) -> float:
    """A autocorrelação de ordem 1 de uma série."""
    centre = values - values.mean()
    denominator = float(centre @ centre)
    if denominator <= 0.0:
        return 0.0
    return float(centre[:-1] @ centre[1:]) / denominator


def observed_autocorrelation(metrics: pl.DataFrame) -> pl.DataFrame:
    """A autocorrelação de ordem 1 das diferenças reais, uma linha por par.

    É o número que a simulação de cobertura precisa copiar: séries sintéticas só
    dizem algo sobre a rodada se tiverem a dependência que a rodada tem.
    """
    rows = []
    for condition in conditions(metrics):
        names = condition.candidates
        for i, left in enumerate(names):
            for right in names[i + 1 :]:
                difference = (condition.frame[left] - condition.frame[right]).to_numpy()
                rows.append(
                    {
                        "condição": condition.key,
                        "horizonte": condition.horizon,
                        "par": f"{left}>{right}",
                        "autocorrelação": lag1_autocorrelation(difference),
                    }
                )
    return pl.DataFrame(rows)


def _ar1(origins: int, rho: float, generator) -> np.ndarray:
    """Uma série com a autocorrelação de ordem 1 pedida e variância unitária."""
    innovation = generator.standard_normal(origins) * np.sqrt(max(1.0 - rho * rho, 0.0))
    values = np.empty(origins)
    values[0] = generator.standard_normal()
    for t in range(1, origins):
        values[t] = rho * values[t - 1] + innovation[t]
    return values


def block_coverage(
    rho: float,
    origins: int = 26,
    length: int = 8,
    alpha: float = ALPHA,
    draws: int = BOOTSTRAP_DRAWS,
    replications: int = 500,
    seed: int = 20261211,
) -> float:
    """A fração de intervalos nominais que contêm o zero quando o efeito é zero.

    Gera séries com a dependência de `rho`, monta o intervalo pela reamostragem
    em blocos de `length` origens e conta quantos contêm o zero. Com dependência e
    bloco curto, o intervalo erra por estreito e a cobertura cai abaixo do
    nominal; é essa queda que fixou o comprimento do bloco.
    """
    generator = np.random.default_rng(seed)
    covered = 0
    for _ in range(replications):
        values = _ar1(origins, rho, generator)
        resampled = _resampled_means(values, length, draws, generator)
        low, high = np.quantile(resampled, [alpha / 2.0, 1.0 - alpha / 2.0])
        if low <= 0.0 <= high:
            covered += 1
    return covered / replications


def dm_size(
    rho: float,
    origins: int = 26,
    lags: int | None = None,
    alpha: float = ALPHA,
    replications: int = 500,
    seed: int = 20261211,
) -> float:
    """A fração de vezes que o Diebold–Mariano rejeita quando não há efeito.

    O teste entra como conferência independente da reamostragem, e conferência
    com tamanho inflado acusa diferença onde não há. Aqui ele roda sobre séries
    com a dependência observada e efeito zero.
    """
    generator = np.random.default_rng(seed)
    window = newey_west_lags(origins) if lags is None else lags
    rejects = 0
    for _ in range(replications):
        _, p_value = diebold_mariano(_ar1(origins, rho, generator), window)
        if p_value < alpha:
            rejects += 1
    return rejects / replications
