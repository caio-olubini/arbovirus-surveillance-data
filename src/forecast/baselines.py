"""The naive baselines: the number every model has to beat.

These are deliberately dumb, and that is the point. Protocol 00 puts them first
in the order of work because a representation that cannot clear a straight line
through last year's data is not a finding about the representation. Dengue is
seasonal and strongly autocorrelated week to week, so both of these are
genuinely hard to beat — a model that loses to them has learned nothing, and a
model that barely wins has to be read with the season in mind.

Both are functions of the history alone. Neither is fitted, so both are exactly
reproducible and neither can leak: there is nothing to train on the future.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Callable, Sequence

import polars as pl

from .spec import (
    BASELINES,
    ORDER_GRID,
    SARIMA_MAXITER,
    SARIMA_ORDER,
    SARIMA_SEASONAL_ORDER,
    SEASONAL_LAG,
    STATISTICAL_BASELINES,
    TRENDS_MIN_TRAIN,
    TRENDS_ONLY_ORDER,
    TRENDS_ONLY_SEASONAL_ORDER,
)

log = logging.getLogger("forecast")

# Uma previsão pontual: um valor por passo do horizonte.
PointForecast = Callable[..., list[float]]


@dataclass(frozen=True)
class QuantileForecast:
    """Uma previsão por quantis, e o que se sabe sobre o ajuste que a produziu.

    Os quantis são um valor por passo, para cada nível pedido. A marca de
    convergência viaja junto porque é a única coisa que distingue um ajuste que
    o otimizador deu por terminado de um que parou no teto de iterações: os dois
    devolvem parâmetros finitos, um AIC e um intervalo, e os dois são usáveis.
    O segundo não é o mesmo que o primeiro, e sem a marca a diferença viraria
    um número um pouco pior sem que nada dissesse isso.
    """

    quantiles: dict[float, list[float]]
    converged: bool = True


# Uma função que emite os próprios quantis.
QuantileSource = Callable[..., QuantileForecast]


def persistence(history: Sequence[float], horizon: int) -> list[float]:
    """Every future week is the last observed week.

    The strongest of the two on a series with high week-to-week inertia, which
    dengue has: an epidemic week is the best single guess for the next one.
    """
    if not history:
        raise ValueError("persistence needs at least one observed week.")
    if horizon < 1:
        raise ValueError(f"horizon must be at least 1 week, got {horizon}.")
    return [float(history[-1])] * horizon


def seasonal_naive(
    history: Sequence[float],
    horizon: int,
    lag: int = SEASONAL_LAG,
) -> list[float]:
    """Every future week is the same week of the previous season.

    Multi-step is handled by walking forward from the lag rather than by
    repeating one value: at every step the answer sits exactly `lag` weeks
    before the week being predicted, so a 4-week forecast reads four
    consecutive weeks of last season instead of the same one four times.
    Repeating would make the far steps a copy of the near step and would flatter
    the baseline at long horizons.

    Two conditions bound this. The history must be at least `lag` weeks long, or
    there is no previous season to read. And the horizon may not exceed the lag,
    because past that point the "season" being copied has run into the weeks
    already observed — the baseline would be reading its own present and calling
    it a forecast.

    `lag=52` is the weekly convention, not an identity — a year is 52.18 weeks,
    so the reference week drifts about a day per cycle. The panel is gapless, so
    the drift is the calendar's and not a missing week's.
    """
    if horizon < 1:
        raise ValueError(f"horizon must be at least 1 week, got {horizon}.")
    if lag < 1:
        raise ValueError(f"lag must be at least 1 week, got {lag}.")

    if len(history) < lag:
        raise ValueError(
            f"seasonal_naive needs at least {lag} weeks of history to look back "
            f"one season, got {len(history)}."
        )
    if horizon > lag:
        raise ValueError(
            f"horizon {horizon} exceeds lag {lag}: past {lag} steps the previous "
            f"season runs into the observed weeks, and the baseline would be "
            f"copying the present instead of forecasting."
        )

    n = len(history)
    return [float(history[n - lag + (step - 1)]) for step in range(1, horizon + 1)]


class BaselineDeclined(Exception):
    """A baseline sem o que ajustar nesta origem.

    Não é falha: é a resposta certa quando a origem ainda não tem a série que o
    modelo lê. O SARIMAX com busca só existe a partir da semana em que a busca
    tem histórico suficiente atrás, e as primeiras origens do painel ficam antes
    disso. Levantar é o que impede o modelo de ajustar em cima de um pedaço
    silenciosamente mais curto do que o que a tabela declara.
    """


class BaselineFitError(Exception):
    """O ajuste não convergiu ou devolveu algo que não é número.

    Separado de `BaselineDeclined` porque as duas coisas se leem de forma
    diferente no registro da rodada: uma diz "este modelo não se aplica aqui",
    a outra diz "este modelo se aplica e não funcionou". Somadas na mesma
    coluna, a segunda desapareceria dentro da primeira.
    """


def _normal_quantiles(
    mean: Sequence[float], se: Sequence[float], levels: Sequence[float]
) -> dict[float, list[float]]:
    """Os quantis de uma normal com média e desvio por passo.

    A distribuição preditiva dos dois modelos estatísticos é normal, e isso é
    uma escolha declarada e não uma propriedade do dado: casos são contagens,
    uma normal não respeita o piso em zero e num surto subestima a cauda de
    cima. A alternativa — reamostrar os erros históricos, como as naives fazem —
    não está disponível para um modelo ajustado em cada origem, porque os erros
    que ele teria cometido no passado não existem antes de a origem acontecer.
    """
    from statistics import NormalDist

    normal = NormalDist()
    z = {level: normal.inv_cdf(level) for level in levels}
    return {
        level: [float(m) + z[level] * float(s) for m, s in zip(mean, se)]
        for level in levels
    }


def _fit_sarimax(
    values: Sequence[float],
    order: tuple[int, int, int],
    seasonal_order: tuple[int, int, int, int],
    exog: Sequence[Sequence[float]] | None = None,
):
    """Ajusta um SARIMAX e traduz a falha numérica numa exceção nossa.

    `maxiter` é declarado e não o padrão da biblioteca. Ver `SARIMA_MAXITER` em
    `spec.py`: o padrão de 50 iterações deixa ajustes por convergir sem levantar
    nada, e o resultado disso é um número um pouco pior em vez de um erro.
    """
    import numpy as np
    from statsmodels.tsa.statespace.sarimax import SARIMAX

    # A construção entra no `try` junto com o ajuste. Uma ordem inválida ou um
    # `exog` com forma que não casa levantam aqui, e não lá: fora do `try`, elas
    # escapariam como `ValueError` cru, que `choose_order` não captura — o
    # candidato derrubaria a grade inteira em vez de virar uma linha reprovada.
    try:
        model = SARIMAX(
            np.asarray(values, dtype=float),
            exog=None if exog is None else np.asarray(exog, dtype=float),
            order=order,
            seasonal_order=seasonal_order,
            trend="c",
        )
        fit = model.fit(disp=False, maxiter=SARIMA_MAXITER)
    except Exception as failure:
        raise BaselineFitError(
            f"the SARIMAX fit failed: {type(failure).__name__}: {failure}"
        ) from failure

    if not np.isfinite(fit.aic) or not np.all(np.isfinite(fit.params)):
        raise BaselineFitError("the SARIMAX fit returned non-finite parameters.")
    # O ajuste que parou no teto devolve número e por isso não é falha, mas
    # também não é o mesmo que um ajuste que convergiu. A marca viaja no objeto
    # para que quem chamou possa contar em vez de supor.
    fit.forecast_converged = bool(fit.mle_retvals.get("converged", False))
    return fit


def _lagged_design(
    history: Sequence[float], trends: Sequence[float | None]
) -> tuple[list[float], list[list[float]], float]:
    """O alvo, a covariável deslocada e o valor conhecido que segue no lugar dela.

    A linha ajustada é `casos[t] = f(busca[t-1])`. O deslocamento é o ponto
    inteiro da função: a busca da mesma semana em que os casos são notificados
    não está disponível no momento em que a previsão é feita — o número de casos
    de hoje também não está — então o modelo só pode ler a busca da semana
    anterior. Um erro de uma casa aqui não levanta nada: só devolve um número um
    pouco melhor, e ninguém saberia por quê.

    Devolve também o valor de busca da última semana observada. Para uma semana
    à frente ele é a covariável da semana prevista, e é o único valor
    que existe sem inventar: a busca da semana que ainda não aconteceu não está
    em lugar nenhum. Para horizontes maiores o mesmo valor é repetido, e isso é
    um transporte declarado — está escrito no notebook — e não uma previsão da
    própria busca.
    """
    endog: list[float] = []
    exog: list[list[float]] = []
    for t in range(1, len(history)):
        predictor = trends[t - 1]
        if predictor is None:
            continue
        endog.append(float(history[t]))
        exog.append([float(predictor)])

    if len(endog) < 2:
        raise BaselineDeclined(
            "fewer than two weeks pair a case count with the previous week's "
            "search value, so there is no line to fit."
        )
    if len(endog) < TRENDS_MIN_TRAIN:
        raise BaselineDeclined(
            f"only {len(endog)} weeks pair a case count with the previous "
            f"week's search value, and this baseline needs {TRENDS_MIN_TRAIN}. "
            f"The search series starts in 2020, so the origin is before there is "
            f"a season of paired history to fit against."
        )
    if trends[-1] is None:
        raise BaselineDeclined(
            "the search series has no value for the last observed week, so the "
            "first forecast week has no known covariate."
        )
    return endog, exog, float(trends[-1])


def _quantile_forecast(
    fit,
    horizon: int,
    levels: Sequence[float],
    exog: Sequence[Sequence[float]] | None = None,
) -> QuantileForecast:
    """Os quantis de um ajuste já feito, na distribuição normal declarada.

    Existe para que os três baselines ajustados emitam a distribuição pela mesma
    linha. Antes cada um repetia a chamada, e uma mudança na regra — trocar o
    erro-padrão, aparar o piso em zero — teria de ser feita em três lugares; a
    que ficasse de fora emitiria quantis sob outra regra sem nada acusar.
    """
    forecast = fit.get_forecast(steps=horizon, exog=exog)
    return QuantileForecast(
        _normal_quantiles(forecast.predicted_mean, forecast.se_mean, levels),
        fit.forecast_converged,
    )


def sarima(
    history: Sequence[float],
    horizon: int,
    levels: Sequence[float],
    trends: Sequence[float | None] | None = None,
) -> QuantileForecast:
    """O caso autorregressivo com sazonalidade, sem nenhuma covariável.

    É o baseline que a linha de previsão de dengue reporta como referência
    séria: o mesmo modelo do SARIMAX abaixo, menos a busca. A diferença entre os
    dois é a resposta à pergunta "a busca acrescenta alguma coisa à história dos
    casos?", e é por isso que os dois compartilham a ordem congelada — comparar
    modelos com especificações diferentes mediria a diferença entre as
    especificações.
    """
    fit = _fit_sarimax(history, SARIMA_ORDER, SARIMA_SEASONAL_ORDER)
    return _quantile_forecast(fit, horizon, levels)


def sarimax_trends(
    history: Sequence[float],
    horizon: int,
    levels: Sequence[float],
    trends: Sequence[float | None] | None = None,
) -> QuantileForecast:
    """O mesmo modelo, mais a busca da semana anterior como covariável."""
    if trends is None:
        raise ValueError("sarimax_trends needs the search series.")
    endog, exog, last_known = _lagged_design(history, trends)
    fit = _fit_sarimax(endog, SARIMA_ORDER, SARIMA_SEASONAL_ORDER, exog=exog)
    return _quantile_forecast(fit, horizon, levels, exog=[[last_known]] * horizon)


def trends_only(
    history: Sequence[float],
    horizon: int,
    levels: Sequence[float],
    trends: Sequence[float | None] | None = None,
) -> QuantileForecast:
    """A busca sozinha, sem nenhum termo de autocorrelação.

    A linha ajustada é `casos[t] = a + b · busca[t-1]`, sem AR nem MA. É o piso
    da comparação: mede o que a busca carrega sozinha, sem a história dos casos
    ajudando. Se o SARIMAX não ficar à frente disto, a covariável não acrescentou
    nada que a autocorrelação já não soubesse — e essa é uma leitura que uma
    tabela só com o SARIMAX e as naives não permitiria fazer.
    """
    if trends is None:
        raise ValueError("trends_only needs the search series.")
    endog, exog, last_known = _lagged_design(history, trends)
    fit = _fit_sarimax(
        endog, TRENDS_ONLY_ORDER, TRENDS_ONLY_SEASONAL_ORDER, exog=exog
    )
    return _quantile_forecast(fit, horizon, levels, exog=[[last_known]] * horizon)


def choose_order(
    values: Sequence[float],
    grid: Sequence[tuple[tuple[int, int, int], tuple[int, int, int]]] = ORDER_GRID,
    seasonal_lag: int = SEASONAL_LAG,
) -> pl.DataFrame:
    """Roda a grade de ordens no histórico do piloto e ordena por AICc.

    O piloto existe porque a linha chama o `auto.arima()` do R, que não tem
    equivalente em Python, e porque uma busca a cada origem faria a
    especificação do modelo andar dentro da janela de avaliação — aí uma semana
    ruim poderia vir de uma ordem ruim e nada no resultado diria qual. Aqui a
    ordem é escolhida uma vez, sobre semanas anteriores à primeira semana
    pontuada, e congelada.

    A grade escreve a parte sazonal com três elementos, como o R a escreve, e o
    período entra aqui: ele é o mesmo em todos os candidatos, então repeti-lo
    vinte vezes na lista convidaria a um erro de digitação que só apareceria como
    um ajuste um pouco pior. A biblioteca exige os quatro, e é esta função que
    costura.

    O AICc é o AIC com a correção de amostra pequena. A contagem de parâmetros
    inclui a variância, que é a convenção do statsmodels e é a mesma para todos
    os candidatos — o que decide a escolha é a comparação entre eles, não o
    valor absoluto.

    Duas colunas dizem se o candidato vale. `ok` diz que o ajuste devolveu
    números finitos; `converged` diz que o otimizador declarou ter chegado lá. As
    duas não são a mesma coisa e a diferença importa: um ajuste que parou no
    limite de iterações devolve parâmetros, um AIC e um intervalo, e nada disso
    levanta — a ordem escolhida seria a de um modelo que a biblioteca não
    conseguiu ajustar. Por isso as duas ficam na tabela, e quem escolhe olha as
    duas.
    """
    rows = []
    for order, seasonal in grid:
        full_seasonal = (*seasonal, seasonal_lag)
        try:
            fit = _fit_sarimax(values, order, full_seasonal)
            k, n = len(fit.params), fit.nobs
            aicc = fit.aic + 2 * k * (k + 1) / (n - k - 1)
            rows.append(
                {
                    "order": str(order),
                    "seasonal": str(full_seasonal),
                    "aicc": float(aicc),
                    "params": int(k),
                    "ok": True,
                    "converged": bool(fit.mle_retvals.get("converged", False)),
                    "note": "",
                }
            )
        except BaselineFitError as failure:
            rows.append(
                {
                    "order": str(order),
                    "seasonal": str(full_seasonal),
                    "aicc": float("nan"),
                    "params": 0,
                    "ok": False,
                    "converged": False,
                    "note": str(failure)[:120],
                }
            )
    table = pl.DataFrame(rows).sort("aicc", nulls_last=True)
    # Quantas semanas o piloto leu, gravado na tabela e não só sabido pelo
    # código: é o que diz se a escolha foi feita sobre dois anos ou sobre cinco,
    # e é a coluna que o notebook imprime. Sem ela, a tabela de AICc viajaria sem
    # a janela que a produziu.
    return table.with_columns(
        pl.lit(len(values), dtype=pl.Int32).alias("pilot_weeks")
    )



# O registro que o laço de avaliação percorre. Acrescentar um baseline é isto: o
# laço lê o nome, chama, e escreve o nome no resultado.
#
# Cada entrada diz de onde sai a distribuição preditiva, e é a única diferença
# de contrato entre as duas famílias:
#
#   - `quantiles is None` — as duas naives. O laço reconstrói a distribuição a
#     partir dos erros que aquele baseline já cometeu nas origens anteriores, o
#     que só é possível porque ele não é ajustado: o erro de duas semanas atrás
#     é o que ele erraria hoje.
#   - `quantiles` preenchido — os três estatísticos. O modelo ajusta em cada
#     origem e emite os próprios quantis. A previsão pontual que entra nas
#     métricas de erro é o quantil 0,5 da mesma chamada, e não uma segunda
#     passada, para que a tabela de erro e a de cobertura venham do mesmo
#     ajuste.
#
# `uses_trends` diz se a série de busca é passada para a função. As naives não a
# recebem: uma função que aceita um argumento que ignora convida a supor que ele
# faz alguma coisa.
@dataclass(frozen=True)
class BaselineSpec:
    name: str
    point: PointForecast | None = None
    quantiles: QuantileSource | None = None
    uses_trends: bool = False


BASELINE_SPECS = {
    "persistence": BaselineSpec(name="persistence", point=persistence),
    "seasonal_naive": BaselineSpec(name="seasonal_naive", point=seasonal_naive),
    "sarima": BaselineSpec(name="sarima", quantiles=sarima),
    "sarimax_trends": BaselineSpec(
        name="sarimax_trends", quantiles=sarimax_trends, uses_trends=True
    ),
    "trends_only": BaselineSpec(
        name="trends_only", quantiles=trends_only, uses_trends=True
    ),
}

# As duas listas de `spec.py` mais a ordem em que a tabela as reporta. As naives
# vêm primeiro porque são o piso: um leitor que só olhar a primeira linha da
# tabela tem de ver contra o que os outros estão sendo medidos.
ALL_BASELINES = BASELINES + STATISTICAL_BASELINES


def _check_registry() -> None:
    """O registro, as listas declaradas e os contratos não podem divergir."""
    missing = [name for name in ALL_BASELINES if name not in BASELINE_SPECS]
    if missing:
        raise RuntimeError(f"the declared baselines name no spec for: {missing}")

    for name, spec in BASELINE_SPECS.items():
        has_point = spec.point is not None
        has_quantiles = spec.quantiles is not None
        if has_point == has_quantiles:
            raise RuntimeError(
                f"baseline {name!r} must declare exactly one of a point "
                f"forecast and a quantile forecast, and it declares "
                f"{'both' if has_point else 'neither'}."
            )
        if spec.uses_trends and not has_quantiles:
            raise RuntimeError(
                f"baseline {name!r} reads the search series but emits only a "
                f"point forecast. The two differ in whether the distribution "
                f"comes from the model or from the error history."
            )


_check_registry()


__all__ = [
    "ALL_BASELINES",
    "BASELINE_SPECS",
    "BaselineDeclined",
    "BaselineFitError",
    "BaselineSpec",
    "QuantileForecast",
    "choose_order",
    "persistence",
    "sarima",
    "sarimax_trends",
    "seasonal_naive",
    "trends_only",
]
