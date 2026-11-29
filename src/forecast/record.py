"""A montagem com que uma tabela de resultado foi produzida.

O protocolo 00 assenta numa premissa: um número citado no artigo tem que dizer
quais botões o produziram, porque uma comparação só é comparação enquanto tudo
menos a representação estiver fixo. `--out` escreve as previsões e o resumo, e o
resumo carrega o horizonte e o baseline — mas não a primeira semana do painel,
nem quantas semanas de histórico a primeira previsão teve, nem o quanto as
origens andaram entre uma previsão e a seguinte. Leia aquele arquivo seis meses
depois e não há como saber se o histórico era 104 semanas ou 200, e a diferença
entre esses dois números não é pequena.

A janela de pontuação pertence aqui pelo mesmo motivo: duas execuções sobre um
painel, idênticas em toda flag menos o ano em que a pontuação começa, devolvem
médias diferentes do mesmo histórico, e só o registro diz qual delas produziu o
número no slide.

Então a metade que falta é escrita ao lado dos resultados, como JSON.

Nada aqui depende de quando a execução aconteceu. Duas execuções do mesmo comando
escrevem os mesmos bytes, e é isso que torna o arquivo digno de comparação: um
registro que difere significa que uma flag diferiu.
"""

from __future__ import annotations

import json
from pathlib import Path

import polars as pl

from .evaluate import (
    DECLINED,
    FAILED,
    NOT_CONVERGED,
    ORIGIN_EW,
    ForecastRun,
)
from .spec import (
    BASELINE,
    CASES,
    EW,
    GEOGRAPHY,
    HORIZON,
    ORDER_PILOT_LAST_WEEK,
    SARIMA_ORDER,
    SARIMA_SEASONAL_ORDER,
    STATISTICAL_BASELINES,
    TRENDS_GEOGRAPHY,
    TRENDS_ONLY_ORDER,
    TRENDS_ONLY_SEASONAL_ORDER,
    TRENDS_TOPIC,
)

# Como o SARIMAX lê a busca, numa linha, para o registro. Fica aqui e não em
# `spec.py` porque não é um número que alguém vá variar: é a descrição do que o
# código faz, escrita uma vez para que o arquivo de resultado possa dizê-la.
SEARCH_LAGGED = "the search series, lagged one week behind the target"

# Incrementado quando uma chave é renomeada ou removida, para que quem lê
# distinga uma chave faltando de uma chave que nunca existiu. A versão 2
# acrescenta a metade probabilística: sem o incremento, um leitor não saberia se
# `quantile_levels` faltou ou se a execução é anterior à grade. A versão 3
# acrescenta o bloco `statistical`, que é o que um leitor precisa para refazer um
# SARIMA — sem ele, o mesmo comando devolveria outro número e nada no arquivo
# diria por quê.
SCHEMA = "forecast.run/3"


def setup_record(
    panel: pl.DataFrame,
    run: ForecastRun,
    cases_path: str | Path,
) -> dict:
    """A montagem com que uma tabela de resultado tem que viajar.

    As flags sozinhas não bastam e a execução sozinha também não. `min_train` é
    uma contagem de semanas, então não diz nada até o painel dizer quais semanas
    foram essas; dois painéis de comprimentos diferentes podem carregar o mesmo
    `min_train` e pontuar períodos diferentes. Os dois entram.
    """
    first, last = panel[EW].min(), panel[EW].max()
    return {
        "schema": SCHEMA,
        "target": {
            "source": str(cases_path),
            "geography": GEOGRAPHY,
            "weeks": panel.height,
            "first_week": first.isoformat(),
            "last_week": last.isoformat(),
            "total_cases": int(panel[CASES].sum()),
        },
        "evaluation": {
            "horizon": run.horizon,
            "min_train": run.min_train,
            "step": run.step,
            "score_from": run.score_from,
            "baselines": list(run.baselines),
            "origins": run.predictions[ORIGIN_EW].n_unique(),
            "scored": run.predictions.height,
            # A metade probabilística, com os dois números que a explicam. Os
            # níveis porque duas grades não são comparáveis; a amostra mínima
            # porque é ela que decide desde quando existe distribuição; e as
            # semanas em contagem de semanas, não de linhas — a tabela de quantis
            # tem uma linha por nível, então contar linhas diria sete vezes o que
            # `scored` diz uma vez. O horizonte entra na chave junto com o
            # baseline, pelo mesmo motivo que entra em `scored`: com mais de um
            # passo, a mesma semana é prevista mais de uma vez.
            "quantile_levels": list(run.levels),
            "min_error_sample": run.min_error_sample,
            "scored_quantiles": run.quantile_predictions.select(
                [BASELINE, HORIZON, EW]
            )
            .unique()
            .height,
        },
        **_statistical_record(run),
    }


def _statistical_record(run: ForecastRun) -> dict:
    """O bloco que um leitor precisa para refazer um baseline ajustado.

    Só aparece quando algum baseline ajustado rodou. Numa execução só de naives
    ele seria um conjunto de chaves sobre um modelo que não foi usado, e um
    registro que descreve o que não aconteceu é pior que um registro curto.

    Três coisas entram, e cada uma é um jeito de o número mudar sem a flag mudar:
    a especificação de cada modelo, que sai de um piloto e não é dedutível do
    resultado; qual série de busca entrou e com que defasagem, porque um erro de
    uma semana ali devolve um número um pouco melhor sem levantar nada; e quantas
    origens cada baseline deixou de fora, porque um MAE medido sobre menos
    semanas que os outros se parece com um MAE medido sobre todas. Um baseline
    que não rodou não ganha linha: o registro descreve a execução, não o
    catálogo.
    """
    ran = [name for name in run.baselines if name in STATISTICAL_BASELINES]
    if not ran:
        return {}

    specifications = {}
    for name in ran:
        if name == "trends_only":
            order, seasonal = TRENDS_ONLY_ORDER, TRENDS_ONLY_SEASONAL_ORDER
        else:
            order, seasonal = SARIMA_ORDER, SARIMA_SEASONAL_ORDER
        specifications[name] = {
            "order": list(order),
            "seasonal_order": list(seasonal),
            # A covariável não é uma propriedade da ordem: é o que o baseline lê
            # além da história dos casos, e por isso sai do mesmo teste que decide
            # o resto. O `trends_only` lê a busca e nada mais — dizer `null` aqui
            # descreveria um modelo que ele não é.
            "exogenous": SEARCH_LAGGED if name in run.uses_trends else None,
        }

    statistical: dict = {
        "specifications": specifications,
        "specification_source": (
            f"the AR and MA orders were chosen once by AICc over a grid of "
            f"candidate orders, on weeks up to {ORDER_PILOT_LAST_WEEK} — before "
            f"the first scored week — and then frozen. The run record states "
            f"them so that a later reader does not have to trust the notebook. "
            f"See notebooks/baselines.ipynb for the table."
        ),
    }

    if run.uses_trends:
        statistical["search_series"] = {
            "topic": TRENDS_TOPIC,
            "geography": TRENDS_GEOGRAPHY,
            "lag_weeks": 1,
            "future_values": "the last observed week's value, carried forward",
            "used_by": list(run.uses_trends),
        }

    if run.outcomes.height:
        declined = {
            row[BASELINE]: int(row[DECLINED])
            for row in run.outcomes.iter_rows(named=True)
            if row[DECLINED]
        }
        failed = {
            row[BASELINE]: int(row[FAILED])
            for row in run.outcomes.iter_rows(named=True)
            if row[FAILED]
        }
        if declined:
            statistical["origins_declined"] = declined
        not_converged = {
            row[BASELINE]: int(row[NOT_CONVERGED])
            for row in run.outcomes.iter_rows(named=True)
            if row[NOT_CONVERGED]
        }
        if failed:
            statistical["origins_failed"] = failed
        if not_converged:
            statistical["origins_not_converged"] = not_converged
    return {"statistical": statistical}


def write_record(record: dict, path: str | Path, command: str | None = None) -> Path:
    """Escreve o registro, com o comando que o produziu quando conhecido.

    O comando entra aqui e não em `setup_record` porque ele pertence ao chamador:
    um notebook que chama `evaluate` direto não tem linha de comando, e uma vazia
    seria lida como um comando que se perdeu.
    """
    if command is not None:
        record = {**record, "command": command}
    path = Path(path)
    path.write_text(
        json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return path
