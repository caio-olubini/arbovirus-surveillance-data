"""O alcance do desenho: poder, cobertura e tamanho, medidos por simulação.

Estes testes fixam o que a leitura do resultado depende: que o poder cresce com o
efeito, que o menor efeito detectável é o ponto em que ele chega a 80%, que a
cobertura do intervalo cai quando o bloco é longo demais para a dependência, e
que o Diebold–Mariano tem tamanho inflado sob a nula quando há autocorrelação.

As réplicas são poucas de propósito. Os números que a nota cita estão na saída do
notebook; aqui o que se prende é a direção de cada efeito.
"""

from __future__ import annotations

import numpy as np
import pytest

from src.forecast import power as P

RHO = 0.20
ORIGINS = 26


def _difference(n: int = ORIGINS, seed: int = 7) -> np.ndarray:
    return np.random.default_rng(seed).standard_normal(n) * 50.0


def test_ar1_reproduces_the_asked_autocorrelation():
    """A série sintética tem a dependência que ela promete, senão mede outra coisa."""
    generator = np.random.default_rng(0)
    valores = np.concatenate([P._ar1(400, RHO, generator) for _ in range(50)])
    assert float(np.corrcoef(valores[:-1], valores[1:])[0, 1]) == pytest.approx(RHO, abs=0.05)


def test_power_grows_with_the_effect():
    difference = _difference()
    pequeno = P.power(difference, 5.0, draws=200, replications=60, seed=1)
    grande = P.power(difference, 400.0, draws=200, replications=60, seed=1)
    assert pequeno < grande
    assert grande > 0.9


def test_minimum_detectable_is_where_power_reaches_the_target():
    difference = _difference()
    mde = P.minimum_detectable(
        difference, draws=200, replications=60, seed=1, ceiling=600.0, tolerance=2.0
    )
    assert 0.0 < mde < 600.0
    abaixo = P.power(difference, mde * 0.7, draws=200, replications=60, seed=1)
    assert abaixo < P.TARGET_POWER


def test_minimum_detectable_is_infinite_when_the_ceiling_is_too_small():
    """Sem efeito alcançável, a resposta é que não há, e não um número inventado."""
    difference = _difference()
    assert P.minimum_detectable(
        difference, draws=200, replications=40, seed=1, ceiling=1e-9
    ) == float("inf")


def test_coverage_falls_when_the_block_outruns_the_dependence():
    curto = P.block_coverage(RHO, origins=ORIGINS, length=2, draws=400, replications=200, seed=1)
    longo = P.block_coverage(RHO, origins=ORIGINS, length=13, draws=400, replications=200, seed=1)
    assert longo < curto


def test_coverage_is_nominal_when_there_is_no_dependence():
    """Sem autocorrelação o bloco não tem o que corrigir, e a cobertura fica no rótulo."""
    cobertura = P.block_coverage(0.0, origins=400, length=3, draws=400, replications=300, seed=1)
    assert cobertura == pytest.approx(0.95, abs=0.05)


def test_dm_size_is_inflated_by_the_lag_window():
    """O teste entra como conferência independente, e o tamanho dele precisa ser conhecido.

    Sem dependência nenhuma ele já rejeita bem acima do nominal: seis defasagens de
    Newey–West em 26 origens custam caro. A autocorrelação acrescenta pouco em cima
    disso, e é por isso que o tamanho medido na nota é o da janela, não o da
    dependência.
    """
    nulo = P.dm_size(0.0, origins=ORIGINS, replications=600, seed=1)
    curto = P.dm_size(0.0, origins=ORIGINS, lags=1, replications=600, seed=1)
    assert nulo > curto
    assert nulo > 0.10


def test_dm_size_grows_with_the_dependence():
    nulo = P.dm_size(0.0, origins=ORIGINS, replications=600, seed=1)
    dependente = P.dm_size(0.30, origins=ORIGINS, replications=600, seed=1)
    assert dependente > nulo
