"""The baselines. Small, exact, and about the arithmetic only.

The naive half is pure arithmetic and is checked to the last decimal. The
statistical half fits a model, so what it is worth checking changes: the design
that feeds the fit is checked exactly, and the fit itself is checked once per
family against a series whose relationship is known because the test wrote it.
"""

from __future__ import annotations

import math

import polars as pl
import pytest

from src.forecast.baselines import (
    ALL_BASELINES,
    BASELINE_SPECS,
    BaselineDeclined,
    BaselineFitError,
    QuantileForecast,
    _fit_sarimax,
    _lagged_design,
    _normal_quantiles,
    choose_order,
    persistence,
    sarima,
    sarimax_trends,
    seasonal_naive,
    trends_only,
)
from src.forecast.spec import BASELINES, QUANTILE_LEVELS, STATISTICAL_BASELINES, TRENDS_MIN_TRAIN


# --- the registry -----------------------------------------------------------


def test_registry_covers_every_declared_baseline():
    assert set(ALL_BASELINES) == set(BASELINE_SPECS)
    assert set(BASELINES) | set(STATISTICAL_BASELINES) == set(ALL_BASELINES)


def test_every_baseline_emits_exactly_one_kind_of_forecast():
    """A baseline has a point route or a quantile route, never both and never neither.

    Both would leave two ways to produce the same number and nothing saying which
    one ran; neither would leave a baseline in the registry that produces nothing.
    """
    for name, spec in BASELINE_SPECS.items():
        assert (spec.point is None) != (spec.quantiles is None), name


def test_a_baseline_that_reads_the_search_series_emits_quantiles():
    """Only the quantile route can carry a covariate, so the flag has to imply it."""
    for name, spec in BASELINE_SPECS.items():
        if spec.uses_trends:
            assert spec.quantiles is not None, name


def test_the_search_reading_baselines_are_the_declared_ones():
    assert {n for n, s in BASELINE_SPECS.items() if s.uses_trends} == {
        "sarimax_trends",
        "trends_only",
    }


# --- persistence ------------------------------------------------------------


def test_persistence_repeats_the_last_observed_week():
    assert persistence([10.0, 20.0, 30.0], horizon=1) == [30.0]


def test_persistence_repeats_it_for_every_step():
    assert persistence([10.0, 20.0, 30.0], horizon=3) == [30.0, 30.0, 30.0]


def test_persistence_needs_a_history():
    with pytest.raises(ValueError, match="at least one observed week"):
        persistence([], horizon=1)


@pytest.mark.parametrize("horizon", [0, -1])
def test_persistence_rejects_a_non_positive_horizon(horizon: int):
    with pytest.raises(ValueError, match="horizon"):
        persistence([1.0], horizon=horizon)


# --- seasonal naive ---------------------------------------------------------


def test_seasonal_naive_reads_one_year_back():
    history = list(range(1, 61))  # 60 weeks, values 1..60
    # Step 1 predicts position 60; its twin last season is 52 weeks earlier, at
    # position 8 (value 9) — not the last observed week.
    assert seasonal_naive(history, horizon=1) == [9.0]


def test_seasonal_naive_walks_forward_instead_of_repeating():
    """A 3-step forecast reads three consecutive weeks of last season."""
    history = list(range(1, 61))
    assert seasonal_naive(history, horizon=3) == [9.0, 10.0, 11.0]


def test_every_step_sits_exactly_the_lag_before_the_week_it_predicts():
    """The property the whole baseline rests on, checked by construction."""
    history = list(range(1, 61))
    n = len(history)
    for step, predicted in enumerate(seasonal_naive(history, horizon=5), start=1):
        assert predicted == history[n + step - 1 - 52]


def test_seasonal_naive_horizon_one_equals_a_lag_shift():
    history = [float(i % 7) for i in range(120)]
    assert seasonal_naive(history, horizon=1) == [history[120 - 52]]


def test_seasonal_naive_accepts_a_custom_lag():
    history = list(range(1, 21))
    assert seasonal_naive(history, horizon=1, lag=4) == [17.0]


def test_seasonal_naive_refuses_a_history_shorter_than_the_lag():
    with pytest.raises(ValueError, match="at least 52 weeks"):
        seasonal_naive(list(range(1, 52)), horizon=1)


def test_seasonal_naive_accepts_a_history_exactly_as_long_as_the_lag():
    """52 weeks is enough for one step: the reference week is the first one."""
    assert seasonal_naive(list(range(1, 53)), horizon=1) == [1.0]


def test_a_horizon_longer_than_the_lag_is_refused():
    """Past the lag the baseline would read the present, not last season."""
    with pytest.raises(ValueError, match="exceeds lag"):
        seasonal_naive(list(range(1, 61)), horizon=53, lag=52)


def test_a_horizon_equal_to_the_lag_is_allowed():
    """The longest legal horizon walks the whole previous season, week by week."""
    history = list(range(1, 61))
    assert seasonal_naive(history, horizon=52, lag=52) == [
        float(v) for v in history[len(history) - 52 :]
    ]


def test_seasonal_naive_rejects_a_non_positive_lag():
    with pytest.raises(ValueError, match="lag"):
        seasonal_naive(list(range(60)), horizon=1, lag=0)


# --- the lagged design ------------------------------------------------------
#
# This is where an off-by-one would go unnoticed: the fit would still return a
# number, it would just be a slightly better one, and nothing would raise. So the
# alignment is pinned on a series whose search values are all distinct.


def _paired_series(weeks: int = TRENDS_MIN_TRAIN + 8) -> tuple[list[float], list[float]]:
    """A case series and a search series long enough for the design to accept."""
    cases = [100.0 + 3.0 * i for i in range(weeks)]
    search = [float(500 + i) for i in range(weeks)]  # every value different
    return cases, search


def test_the_covariate_of_pair_t_is_the_search_value_of_t_minus_one():
    """`casos[t] = f(busca[t-1])`, checked index by index on distinct values."""
    cases, search = _paired_series()
    endog, exog, ultimo = _lagged_design(cases, search)

    assert len(endog) == len(cases) - 1
    for t in range(1, len(cases)):
        assert endog[t - 1] == cases[t]
        assert exog[t - 1] == [search[t - 1]]
    assert ultimo == search[-1]


def test_a_week_without_search_drops_its_pair_and_keeps_the_rest_aligned():
    """A gap removes one row; it must not shift the rows after it."""
    cases, search = _paired_series()
    search[10] = None
    endog, exog, _ = _lagged_design(cases, search)

    assert len(endog) == len(cases) - 2  # the pair that needed search[10] is gone
    for t in range(1, len(cases)):
        if t == 11:
            continue
        posicao = t - 1 if t < 11 else t - 2
        assert endog[posicao] == cases[t]
        assert exog[posicao] == [search[t - 1]]


def test_the_last_observed_week_is_returned_as_the_known_future_value():
    """One week ahead, the covariate of the forecast week already exists."""
    cases, search = _paired_series()
    _, _, ultimo = _lagged_design(cases, search)
    assert ultimo == search[-1]


def test_a_short_paired_history_is_declined_rather_than_fitted():
    cases, search = _paired_series(TRENDS_MIN_TRAIN + 8)
    curtos = cases[: TRENDS_MIN_TRAIN - 1], search[: TRENDS_MIN_TRAIN - 1]
    with pytest.raises(BaselineDeclined, match="weeks pair a case count"):
        _lagged_design(*curtos)


def test_a_missing_value_in_the_last_observed_week_is_declined():
    """Without it the forecast week has no covariate, and inventing one is worse."""
    cases, search = _paired_series()
    search[-1] = None
    with pytest.raises(BaselineDeclined, match="no value for the last observed week"):
        _lagged_design(cases, search)


def test_the_design_reads_nothing_past_the_history_it_is_given():
    """The slice is the caller's job; the helper must not reach beyond its input."""
    cases, search = _paired_series()
    corte = len(cases) - 5
    curto, _, _ = _lagged_design(cases[:corte], search[:corte])

    completo, _, _ = _lagged_design(cases, search)
    assert completo[: len(curto)] == curto


# --- the predictive distribution --------------------------------------------


def test_normal_quantiles_are_symmetric_around_the_mean():
    levels = [0.025, 0.1, 0.25, 0.5, 0.75, 0.9, 0.975]
    quantis = _normal_quantiles([100.0], [10.0], levels)
    assert quantis[0.5] == [100.0]
    for baixo, alto in ((0.025, 0.975), (0.1, 0.9), (0.25, 0.75)):
        assert math.isclose(
            quantis[baixo][0] - 100.0, 100.0 - quantis[alto][0], rel_tol=1e-9
        )


def test_normal_quantiles_increase_with_the_level():
    levels = [0.025, 0.1, 0.25, 0.5, 0.75, 0.9, 0.975]
    quantis = _normal_quantiles([100.0, 200.0], [10.0, 20.0], levels)
    for nivel, valores in quantis.items():
        assert valores[0] < valores[1], nivel
    anteriores = [quantis[n][0] for n in levels]
    assert anteriores == sorted(anteriores)


def test_normal_quantiles_widen_with_the_standard_error():
    levels = [0.025, 0.975]
    estreito = _normal_quantiles([100.0], [5.0], levels)
    largo = _normal_quantiles([100.0], [50.0], levels)
    assert largo[0.975][0] - largo[0.025][0] > estreito[0.975][0] - estreito[0.025][0]


# --- the fitted baselines ---------------------------------------------------


def test_sarimax_trends_refuses_to_run_without_the_search_series():
    """It is the search it adds; without it the baseline is not the baseline."""
    with pytest.raises(ValueError, match="needs the search series"):
        sarimax_trends([1.0] * 60, horizon=1, levels=QUANTILE_LEVELS, trends=None)


def test_trends_only_refuses_to_run_without_the_search_series():
    with pytest.raises(ValueError, match="needs the search series"):
        trends_only([1.0] * 60, horizon=1, levels=QUANTILE_LEVELS, trends=None)


def test_trends_only_recovers_a_relationship_the_test_wrote():
    """`casos[t] = 1000 + 40 · busca[t-1]`, with no AR and no MA to help.

    The only thing standing between the design and this number is the regression,
    so a coefficient that comes back wrong means the design or the fit is wrong.
    """
    semanas = TRENDS_MIN_TRAIN + 20
    search = [50.0 + 20.0 * math.sin(2 * math.pi * i / 52) for i in range(semanas)]
    cases = [0.0] + [1000.0 + 40.0 * search[i - 1] for i in range(1, semanas)]

    resultado = trends_only(cases, horizon=1, levels=QUANTILE_LEVELS, trends=search)

    assert isinstance(resultado, QuantileForecast)
    assert set(resultado.quantiles) == set(QUANTILE_LEVELS)
    assert resultado.converged

    previsto = resultado.quantiles[0.5][0]
    esperado = 1000.0 + 40.0 * search[-1]
    assert math.isclose(previsto, esperado, rel_tol=0.01)


def test_a_fitted_baseline_emits_one_value_per_level_per_step():
    """The shape the evaluator reads: one series of `horizon` values per level."""
    semanas = TRENDS_MIN_TRAIN + 20
    search = [float(500 + (i % 17)) for i in range(semanas)]
    cases = [0.0] + [float(1000 + (i * 7) % 200) for i in range(1, semanas)]

    resultado = trends_only(cases, horizon=3, levels=QUANTILE_LEVELS, trends=search)

    for nivel, serie in resultado.quantiles.items():
        assert len(serie) == 3, nivel
        assert all(math.isfinite(v) for v in serie), nivel


def test_sarima_needs_no_search_series_and_fits_without_one():
    """The baseline that carries the history alone — the comparison's other half.

    Five seasons of weeks, because a 52-week seasonal term over two of them is
    not enough for the library to estimate its starting parameters, and the fit
    that comes out of that is a warning rather than a result.
    """
    casos = [
        1000.0 + 200.0 * math.sin(2 * math.pi * i / 52) + 30.0 * ((i * 37) % 11)
        for i in range(260)
    ]
    resultado = sarima(casos, horizon=1, levels=QUANTILE_LEVELS)

    assert set(resultado.quantiles) == set(QUANTILE_LEVELS)
    assert all(math.isfinite(v) for v in resultado.quantiles[0.5])
    assert resultado.converged




# --- o piloto da ordem ------------------------------------------------------
#
# O piloto é o que congela `SARIMA_ORDER`, e ele roda uma vez, fora da rodada.
# O que se checa aqui não é a ordem que ele escolhe — essa depende dos dados —
# mas o contrato da tabela que ele devolve: ela declara a janela que leu, e um
# candidato que não ajusta vira uma linha reprovada em vez de derrubar a grade.


def _pilot_series(weeks: int = 160) -> list[float]:
    return [
        1000.0 + 200.0 * math.sin(2 * math.pi * i / 52) + 30.0 * ((i * 37) % 11)
        for i in range(weeks)
    ]


def test_the_pilot_table_declares_the_window_it_read():
    """Sem esta coluna a tabela de AICc viaja sem a janela que a produziu."""
    valores = _pilot_series()
    tabela = choose_order(valores, grid=(((1, 1, 0), (0, 1, 0)),))

    assert tabela.height == 1
    assert tabela["pilot_weeks"].to_list() == [len(valores)]


def test_a_candidate_that_cannot_be_built_becomes_a_failed_row():
    """A construção do modelo entra no `try` junto com o ajuste.

    `order=(1, 1)` não é uma ordem: o statsmodels levanta `ValueError` ao
    construir o objeto, antes de qualquer otimização. Fora do `try`, esse erro
    não é um `BaselineFitError` e a grade inteira morre no primeiro candidato
    ruim, em vez de registrar a linha.
    """
    tabela = choose_order(
        _pilot_series(),
        grid=(((1, 1, 0), (0, 1, 0)), ((1, 1), (0, 1, 0))),
    )

    assert tabela.height == 2
    reprovados = tabela.filter(~pl.col("ok"))
    assert reprovados.height == 1
    assert reprovados["note"].to_list()[0] != ""


def test_a_fit_that_cannot_be_built_is_a_fit_error_not_a_bare_one():
    """O contrato de `_fit_sarimax`: qualquer falha sai como `BaselineFitError`.

    Quem chama captura essa exceção e mais nenhuma, então um `ValueError` cru
    subindo daqui atravessa o tratamento como se fosse um erro de programação.
    """
    with pytest.raises(BaselineFitError):
        _fit_sarimax(_pilot_series(), (1, 1), (0, 1, 0, 52))
