"""O painel agrupado, e a única coisa que ele tem de garantir.

O teste que importa aqui é o do vazamento. A padronização por série precisa usar
só as semanas que a origem podia ver, e o modo de falhar é silencioso: com a
média e o desvio do período inteiro, toda origem enxerga o futuro, a grade
inteira infla e o resultado não mostra nada de errado — o número só fica melhor.
Uma propriedade que não aparece na saída tem de ser um teste, e não disciplina de
quem lê o código.

Os outros testes deste arquivo cercam a mesma coisa por outros lados: que a linha
de treino não aponta para uma semana que ainda não aconteceu, que a janela de
previsão termina na origem, e que o passo das origens termina no corte congelado.
"""

from __future__ import annotations

import datetime as dt

import numpy as np
import pytest

from src.forecast.pool import (
    LOOKBACK,
    NATIONAL,
    Pool,
    load_pool,
    scales_at,
    target_windows,
    training_windows,
)
from src.forecast.pilot import ORIGIN_LAST, ORIGIN_STEP, origin_indices

pytestmark = pytest.mark.filterwarnings("ignore::UserWarning")


@pytest.fixture(scope="module")
def pool(real_cases_path, fu_path) -> Pool:
    """O painel agrupado real, montado uma vez para o módulo inteiro."""
    return load_pool(real_cases_path, fu_path=fu_path)


def test_the_pool_holds_the_country_and_every_state(pool: Pool):
    assert pool.n_units == 28
    assert pool.units[0] == NATIONAL
    assert len(set(pool.units)) == 28
    assert pool.cases.shape == (28, pool.n_weeks)


def test_the_states_sum_to_the_country(pool: Pool):
    """O painel estadual é uma decomposição do alvo, e não uma fonte à parte.

    Se esta igualdade não valesse, treinar sobre as 28 séries estaria treinando
    sobre dois objetos diferentes: a série que o paper reporta e outra que se
    parece com ela.
    """
    difference = np.abs(pool.cases[1:].sum(axis=0) - pool.cases[0]).max()
    assert difference == 0.0


def test_scales_at_never_reads_a_week_after_the_origin(pool: Pool):
    """A armadilha declarada na nota de projeto, virada em teste.

    A prova é por adulteração: a cauda posterior à origem é substituída por
    valores absurdos e a escala tem de sair idêntica. Se ela mudar, a origem
    estava lendo o futuro.
    """
    origin = 200
    mean_before, sd_before = scales_at(pool, origin)

    poisoned = pool.cases.copy()
    poisoned[:, origin + 1 :] = 10_000_000.0
    tampered = Pool(
        weeks=pool.weeks,
        units=pool.units,
        region_of=pool.region_of,
        cases=poisoned,
        log_cases=np.log1p(poisoned),
    )
    mean_after, sd_after = scales_at(tampered, origin)

    np.testing.assert_array_equal(mean_before, mean_after)
    np.testing.assert_array_equal(sd_before, sd_after)


def test_the_scale_does_move_when_the_origin_moves(pool: Pool):
    """O contrário do teste anterior, para que ele não passe por acidente.

    Uma função que ignorasse o painel e devolvesse constantes passaria no teste
    de vazamento. Esta é a metade que impede isso.
    """
    mean_early, _ = scales_at(pool, 200)
    mean_late, _ = scales_at(pool, 400)
    assert not np.allclose(mean_early, mean_late)


def test_a_training_row_never_targets_a_week_after_the_origin(pool: Pool):
    """O alvo do treino pode chegar à semana da origem, e não além dela.

    A origem já observou a própria semana, então uma linha de treino cujo alvo é
    ela está usando informação que existe. A linha que passaria do limite seria a
    que previsse a semana seguinte, e essa é a que a previsão vai ter de acertar.
    """
    origin = 300
    for horizon in (1, 2, 4):
        train = training_windows(pool, origin, horizon)
        assert max(train.weeks) == pool.weeks[origin]
        assert max(train.weeks) <= pool.weeks[origin]


def test_a_preview_row_reads_only_up_to_the_origin(pool: Pool):
    """A janela de leitura termina na origem e tem o comprimento declarado."""
    origin = 300
    test = target_windows(pool, origin, 1)
    assert test.height == pool.n_units
    assert test.seq.shape == (pool.n_units, LOOKBACK, 3)

    mean, sd = scales_at(pool, origin)
    z = (pool.log_cases - mean[:, None]) / sd[:, None]
    for row in range(pool.n_units):
        expected = z[row, origin - LOOKBACK + 1 : origin + 1]
        np.testing.assert_allclose(test.seq[row, :, 0], expected, rtol=1e-6)


def test_the_calendar_channels_are_a_circle(pool: Pool):
    """Seno e cosseno, e não o número da semana.

    A semana 52 e a semana 1 são vizinhas, e um modelo que lê o número bruto vê
    nelas os dois extremos da reta. A prova de que a codificação é um círculo é
    que a soma dos quadrados é um.
    """
    test = target_windows(pool, 300, 1)
    np.testing.assert_allclose(
        test.nums[:, 0] ** 2 + test.nums[:, 1] ** 2, 1.0, rtol=1e-5
    )
    np.testing.assert_allclose(
        test.seq[:, :, 1] ** 2 + test.seq[:, :, 2] ** 2, 1.0, rtol=1e-5
    )


def test_the_origin_step_ends_on_the_frozen_cutoff(pool: Pool):
    """A ponta que manda é o corte congelado, não a data de começo."""
    indices = origin_indices(pool)
    assert pool.weeks[indices[-1]] == ORIGIN_LAST
    assert len(indices) == 78
    assert all(
        (right - left) == ORIGIN_STEP for left, right in zip(indices, indices[1:])
    )


def test_no_origin_reaches_the_window_the_paper_reports(pool: Pool):
    """O piloto escolhe o modelo sem gastar o período em que ele vai ser medido.

    A janela que o paper reporta começa em 2022-01-30. Se uma origem do piloto
    chegasse lá no seu horizonte mais longo, a escolha da arquitetura teria sido
    feita olhando o mesmo período que depois a julga.
    """
    first_scored = dt.date(2022, 1, 30)
    for index in origin_indices(pool):
        for horizon in (1, 4):
            target = pool.weeks[index] + dt.timedelta(weeks=horizon)
            assert target < first_scored


def test_a_short_history_refuses_rather_than_guessing(pool: Pool):
    with pytest.raises(ValueError):
        target_windows(pool, LOOKBACK - 2, 1)
    with pytest.raises(ValueError):
        training_windows(pool, LOOKBACK, 4)
    with pytest.raises(IndexError):
        scales_at(pool, pool.n_weeks)
