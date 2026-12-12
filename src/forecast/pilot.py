"""A rodada do piloto: quatro candidatos, setenta e oito origens, uma escolha.

O [piloto de arquitetura](../../notes/piloto-arquitetura.md) existe porque a
escolha do modelo sequencial das oito células da grade não tem resposta por
argumento: quem ganha uma competição de previsão é escolhido pelo conjunto de
dados. Então ele é escolhido por medição — quatro candidatos, no conjunto de
features mais simples do protocolo, em origens anteriores à janela pontuada, e
uma regra escrita antes do primeiro número sair.

**A regra, e ela é esta.** Menor WIS médio em uma semana à frente, sobre o
Brasil, nas origens do piloto. Um empate dentro da incerteza pareada por origem é
resolvido a favor do candidato com menos parâmetros, e o empate é declarado. O
DLinear não é adotável: se ele empatar com as três redes, adota-se a melhor delas
e o empate do controle é reportado como achado.

**Por que as origens param onde param.** A última origem é 2021-12-26, o mesmo
corte que o avaliador já usa para congelar a ordem do SARIMA. Nenhuma origem do
piloto, em nenhum dos dois horizontes, alcança a janela que o paper reporta, que
começa em 2022-01-30: a última previsão de quatro semanas sai em 2022-01-23. Isso
não é elegância, é a condição que faz o piloto poder escolher o modelo sem
gastar o período em que ele vai ser medido.

**Por que a primeira origem é 2016-01-31 e não 2016-01-10.** As duas datas que a
decisão nomeia distam 311 semanas, e 311 não é múltiplo de quatro, então o passo
não pode começar numa e terminar na outra. A que manda é a de 2021-12-26, porque
ela é o corte congelado; o passo anda para trás a partir dela e para três semanas
depois do começo declarado. São 78 origens, o número que a decisão previu, e
nenhuma delas perde o que a decisão queria do recorte: o período coberto começa em
2016 e a última origem é o corte.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import logging
import os
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import polars as pl
import torch

from .candidates import (
    CANDIDATES,
    CANDIDATE_NAMES,
    build,
    describe,
    level_tensor,
    n_parameters,
    pinball_loss,
)
from .metrics import coverage, interval_width, wis
from . import robustness
from .pool import (
    NATIONAL,
    Batch,
    Pool,
    load_pool,
    scales_at,
    target_windows,
    training_windows,
)
from .spec import CENTRAL_INTERVALS, DEFAULT_MIN_TRAIN, QUANTILE_LEVELS

log = logging.getLogger("forecast")

# O recorte das origens. Ver o docstring do módulo para a diferença de uma semana
# entre a data declarada e a primeira origem que o passo produz.
ORIGIN_LAST = dt.date(2021, 12, 26)
ORIGIN_NOT_BEFORE = dt.date(2016, 1, 10)
ORIGIN_STEP = 4

# O ajuste. É o mesmo nos quatro candidatos e em todas as origens, porque a
# comparação é entre arquiteturas e não entre orçamentos de treino.
EPOCHS = 30
BATCH_SIZE = 256
LEARNING_RATE = 3e-3
BASE_SEED = 20261211

DEFAULT_HORIZONS = (1, 4)
DECISION_HORIZON = 1
BOOTSTRAP_DRAWS = 2000
BOOTSTRAP_SEED = 20261211

# A margem que a D8 lia nas entrelinhas, mantida só para a leitura histórica de
# `legacy_readings`. A D8 não fala de margem, e com 78 origens de epidemia todos os
# intervalos cruzam o zero: sem margem todo candidato empata com todo candidato e a
# regra degenera em "o menor modelo adotável" (o GRU); com a margem o escolhido é o
# TiDE. A margem foi o remédio que o código aplicou por conta própria e é pior que o
# defeito, porque uma margem escolhida depois de ver o número é a escolha do modelo
# disfarçada de desempate. A regra que governa desde 2026-12-12 é `robustness.decide`.
TIE_MATERIALITY = 1.05


@dataclass(frozen=True)
class Forecast:
    """Uma previsão: os sete quantis de uma unidade numa origem, em casos."""

    candidate: str
    horizon: int
    origin_ew: dt.date
    target_ew: dt.date
    unit: str
    y_true: float
    quantiles: dict[float, float]

    @property
    def median(self) -> float:
        return self.quantiles[0.5]


def origin_indices(pool: Pool, step: int = ORIGIN_STEP) -> list[int]:
    """As origens do piloto, em posição no painel.

    O passo é contado para trás a partir da última, e não para frente a partir da
    primeira, para que a última seja exatamente o corte congelado. Contar para
    frente deixaria a última origem quatro semanas antes do corte, e a diferença
    apareceria só no registro de execução.
    """
    end = pool.weeks.index(ORIGIN_LAST)
    start = pool.weeks.index(ORIGIN_NOT_BEFORE)
    indices = list(range(end, start - 1, -step))[::-1]
    first = indices[0]
    if first < DEFAULT_MIN_TRAIN - 1 or first < 0:
        raise ValueError(
            f"the first origin ({pool.weeks[first]}) leaves {first + 1} weeks of "
            f"history, below the {DEFAULT_MIN_TRAIN}-week floor."
        )
    return indices


def _to_cases(quantiles_z: np.ndarray, mean: np.ndarray, sd: np.ndarray,
              unit: np.ndarray) -> np.ndarray:
    """Volta da escala padronizada para casos, unidade a unidade.

    O piso em zero não é cosmético: a cauda inferior de uma série pequena pode
    cruzar o zero na volta, e uma previsão de casos negativa entraria na métrica
    como se fosse uma previsão, aumentando a largura da faixa e piorando o WIS de
    quem foi ousado. Zero é o menor número de casos que existe.
    """
    return np.clip(np.expm1(quantiles_z * sd[unit, None] + mean[unit, None]), 0.0, None)


def _fit(
    candidate: str, train: Batch, origin_index: int, epochs: int, seed_offset: int = 0
) -> torch.nn.Module:
    """Ajusta um candidato numa origem.

    A semente é a mesma para os quatro candidatos dentro de uma origem e muda
    entre origens. Sementes diferentes por candidato transformariam a diferença
    entre dois deles em diferença entre duas inicializações; a mesma semente em
    todas as origens faria o resultado ser o de uma inicialização que por acaso
    ajudou.

    `seed_offset` desloca a semente da rodada inteira, e existe para medir o que
    uma semente só não separa: quanto da diferença entre dois candidatos é
    arquitetura, e quanto é a inicialização que calhou de sair. Com o deslocamento
    em zero esta função reproduz a rodada publicada.
    """
    seed = BASE_SEED + origin_index + seed_offset
    torch.manual_seed(seed)
    model = build(candidate)
    model.train()
    optimizer = torch.optim.Adam(model.parameters(), lr=LEARNING_RATE)
    levels = level_tensor()

    seq = torch.from_numpy(train.seq)
    cats = torch.from_numpy(train.cats)
    nums = torch.from_numpy(train.nums)
    target = torch.from_numpy(train.target_z)

    generator = torch.Generator().manual_seed(seed)
    n = seq.shape[0]
    first_loss = last_loss = float("nan")
    for epoch in range(epochs):
        running = 0.0
        batches = 0
        order = torch.randperm(n, generator=generator)
        for start in range(0, n, BATCH_SIZE):
            rows = order[start : start + BATCH_SIZE]
            optimizer.zero_grad()
            loss = pinball_loss(model(seq[rows], cats[rows], nums[rows]), target[rows], levels)
            loss.backward()
            optimizer.step()
            running += float(loss)
            batches += 1
        if epoch == 0:
            first_loss = running / max(batches, 1)
        last_loss = running / max(batches, 1)

    # A perda de treino não é resultado, é o termômetro do orçamento de ajuste:
    # se ela parar de cair, mais épocas não mudam a comparação entre candidatos.
    log.info(
        "  %s: %d rows, pinball %.4f -> %.4f over %d epochs",
        candidate, n, first_loss, last_loss, epochs,
    )
    model.eval()
    return model


@torch.no_grad()
def _quantiles(model: torch.nn.Module, batch: Batch) -> np.ndarray:
    return model(
        torch.from_numpy(batch.seq), torch.from_numpy(batch.cats), torch.from_numpy(batch.nums)
    ).numpy()


def run(
    cases_path: str,
    horizons: tuple[int, ...] = DEFAULT_HORIZONS,
    epochs: int = EPOCHS,
    limit: int | None = None,
    candidates: tuple[str, ...] = CANDIDATE_NAMES,
    fu_path: str | None = None,
    seed_offset: int = 0,
    stride: int = 1,
    threads: int | None = None,
) -> tuple[list[Forecast], Pool, list[int]]:
    """Roda o piloto inteiro e devolve as previsões em casos.

    `limit` corta o número de origens e existe para o ensaio: uma rodada de duas
    origens diz se o encanamento funciona em dois minutos, e a de setenta e oito
    diz qual arquitetura vence em uma hora. As duas leem o mesmo caminho de
    código, que é o ponto de o corte ser um argumento e não um segundo script.

    `stride` afina as origens por igual em vez de cortar o começo: com passo
    quatro sobram vinte origens espalhadas de 2016 a 2021, que é o subconjunto
    usado para medir a variação entre sementes. `limit` sozinho pegaria as vinte
    últimas, todas dentro de 2021, e um regime só não estima variação.
    """
    torch.set_num_threads(threads if threads is not None else max(1, (os.cpu_count() or 2) - 1))
    pool = load_pool(cases_path, fu_path=fu_path)
    indices = origin_indices(pool)[::stride]
    if limit is not None:
        indices = indices[-limit:]

    forecasts: list[Forecast] = []
    started = time.time()
    for position, origin_index in enumerate(indices, start=1):
        origin_ew = pool.weeks[origin_index]
        mean, sd = scales_at(pool, origin_index)
        for horizon in horizons:
            train = training_windows(pool, origin_index, horizon)
            test = target_windows(pool, origin_index, horizon)
            truth_cases = test.target_cases
            for candidate in candidates:
                model = _fit(candidate, train, origin_index, epochs, seed_offset)
                predicted = _to_cases(_quantiles(model, test), mean, sd, test.unit)
                for row in range(test.height):
                    forecasts.append(
                        Forecast(
                            candidate=candidate,
                            horizon=horizon,
                            origin_ew=origin_ew,
                            target_ew=test.weeks[row],
                            unit=pool.units[int(test.unit[row])],
                            y_true=float(truth_cases[row]),
                            quantiles={
                                level: float(predicted[row, column])
                                for column, level in enumerate(QUANTILE_LEVELS)
                            },
                        )
                    )
        elapsed = time.time() - started
        log.info(
            "origin %d/%d %s — %d forecast rows, %.0fs elapsed, %.1fs each",
            position, len(indices), origin_ew, len(forecasts), elapsed, elapsed / position,
        )
    return forecasts, pool, indices


def frames(forecasts: list[Forecast]) -> dict[str, pl.DataFrame]:
    """As previsões viram as tabelas que o notebook lê.

    Os quantis vão em formato longo, uma linha por nível, e não uma coluna por
    nível: é o formato que o avaliador já usa, e ele não precisa mudar de forma
    quando a grade mudar de tamanho.
    """
    quantile_rows: list[dict[str, object]] = []
    metric_rows: list[dict[str, object]] = []

    for forecast in forecasts:
        for level in QUANTILE_LEVELS:
            quantile_rows.append(
                {
                    "candidate": forecast.candidate,
                    "horizon": forecast.horizon,
                    "unit": forecast.unit,
                    "origin_ew": forecast.origin_ew,
                    "target_ew": forecast.target_ew,
                    "level": level,
                    "y_true": forecast.y_true,
                    "y_pred": forecast.quantiles[level],
                }
            )

        row: dict[str, object] = {
            "candidate": forecast.candidate,
            "horizon": forecast.horizon,
            "unit": forecast.unit,
            "origin_ew": forecast.origin_ew,
            "target_ew": forecast.target_ew,
            "y_true": forecast.y_true,
            "y_pred": forecast.median,
            "ae": abs(forecast.y_true - forecast.median),
            "wis": wis(
                [forecast.y_true],
                {level: [forecast.quantiles[level]] for level in QUANTILE_LEVELS},
                list(QUANTILE_LEVELS),
            ),
        }
        for lower, upper, claimed in CENTRAL_INTERVALS:
            tag = f"{round(claimed * 100)}"
            row[f"coverage_{tag}"] = coverage(
                [forecast.y_true], [forecast.quantiles[lower]], [forecast.quantiles[upper]]
            )
            row[f"width_{tag}"] = interval_width(
                [forecast.quantiles[lower]], [forecast.quantiles[upper]]
            )
        metric_rows.append(row)

    return {
        "quantiles": pl.DataFrame(quantile_rows),
        "metrics": pl.DataFrame(metric_rows),
    }


def summarise(metrics: pl.DataFrame, horizon: int = DECISION_HORIZON,
              unit: str = NATIONAL) -> pl.DataFrame:
    """A tabela da decisão: WIS médio por candidato, na unidade e no horizonte."""
    parameters = {row["candidate"]: row["parameters"] for row in describe()}
    adoptable = {row["candidate"]: row["adoptable"] for row in describe()}
    rows = []
    for candidate in sorted(metrics["candidate"].unique().to_list()):
        block = metrics.filter(
            (pl.col("candidate") == candidate)
            & (pl.col("horizon") == horizon)
            & (pl.col("unit") == unit)
        )
        rows.append(
            {
                "candidate": candidate,
                "origins": block.height,
                "wis": block["wis"].mean(),
                "mae": block["ae"].mean(),
                "parameters": parameters[candidate],
                "adoptable": adoptable[candidate],
            }
        )
    table = pl.DataFrame(rows).sort("wis")
    best = table["wis"][0]
    return table.with_columns(
        (pl.col("wis") - best).alias("wis_over_best"),
        (pl.col("wis") / best).alias("wis_ratio"),
    )


def paired(
    metrics: pl.DataFrame,
    horizon: int = DECISION_HORIZON,
    unit: str = NATIONAL,
    draws: int = BOOTSTRAP_DRAWS,
) -> pl.DataFrame:
    """A diferença entre cada par de candidatos, com a incerteza pareada.

    O pareamento é por origem: as duas previsões que se comparam são da mesma
    semana, então a diferença de cada origem é a diferença entre dois modelos
    olhando a mesma epidemia. Comparar duas médias soltas mediria, em boa parte,
    a sazonalidade que as duas compartilham.

    A incerteza sai de reamostrar as origens, e não de uma fórmula: o WIS por
    origem não tem distribuição conhecida, e setenta e oito origens é pouco para
    invocar uma. O intervalo é o que decide o empate, então ele tem de ser uma
    propriedade dos dados e não de uma suposição.
    """
    wide = (
        metrics.filter((pl.col("horizon") == horizon) & (pl.col("unit") == unit))
        .pivot(on="candidate", index="origin_ew", values="wis")
        .sort("origin_ew")
    )
    names = [name for name in CANDIDATE_NAMES if name in wide.columns]
    generator = np.random.default_rng(BOOTSTRAP_SEED)
    n = wide.height
    rows = []
    for i, left in enumerate(names):
        for right in names[i + 1 :]:
            difference = (wide[left] - wide[right]).to_numpy()
            resampled = difference[generator.integers(0, n, size=(draws, n))].mean(axis=1)
            lo, hi = np.percentile(resampled, [2.5, 97.5])
            rows.append(
                {
                    "left": left,
                    "right": right,
                    "difference": float(difference.mean()),
                    "lo": float(lo),
                    "hi": float(hi),
                    "tie": bool(lo <= 0.0 <= hi),
                    "origins": n,
                }
            )
    return pl.DataFrame(rows)


def _tied_with_leader(
    leader: str,
    pairs: pl.DataFrame,
    summary: pl.DataFrame,
    materiality: float | None,
) -> list[str]:
    """Os candidatos cujo par com o líder empata, sob uma dada margem de materialidade.

    `materiality=None` é a leitura literal da D8: empate é o intervalo cruzando o
    zero, e nada mais. Um número é a leitura do código, que só chama de empate o
    que além de cruzar o zero também está dentro da margem de WIS do líder.
    """
    leader_wis = float(summary.filter(pl.col("candidate") == leader)["wis"][0])
    tied = [leader]
    for row in pairs.iter_rows(named=True):
        if not row["tie"]:
            continue
        if row["left"] == leader:
            other = row["right"]
        elif row["right"] == leader:
            other = row["left"]
        else:
            continue
        if materiality is None:
            tied.append(other)
            continue
        wis_other = float(summary.filter(pl.col("candidate") == other)["wis"][0])
        if wis_other <= leader_wis * materiality:
            tied.append(other)
    return sorted(set(tied))


def legacy_readings(summary: pl.DataFrame, pairs: pl.DataFrame) -> dict[str, object]:
    """As duas leituras da D8, que governava a escolha até 2026-12-12.

    A regra que decide hoje é `robustness.decide`. Esta função fica porque o
    argumento para substituí-la é que ela era defeituosa, e o defeito precisa
    poder ser conferido: ela pede uma ordem estrita entre quatro candidatos no
    horizonte em que a medição não produz ordem nenhuma, e sem a margem de
    materialidade degenera em "o menor modelo adotável". As duas leituras saem
    lado a lado para que a diferença entre elas — e entre elas e a regra nova —
    não dependa da memória de quem leu.

    O empate é lido do intervalo do par e não da diferença das médias: dois
    candidatos separados por 0,4% do WIS com intervalo cruzando o zero estão
    empatados, e escolher o de cima seria escolher ruído.
    """
    ranked = summary.filter(pl.col("adoptable")).sort("wis")
    leader = ranked["candidate"][0]
    adoptable_names = set(ranked["candidate"].to_list())
    parameters = {row["candidate"]: row["parameters"] for row in describe()}

    def choose(tied: list[str]) -> str:
        adoptable_tied = [name for name in tied if name in adoptable_names]
        return min(adoptable_tied or [leader], key=lambda name: (parameters[name], name))

    def why(tied: list[str]) -> str:
        adoptable_tied = [name for name in tied if name in adoptable_names]
        if len(adoptable_tied) > 1:
            return "parameter count"
        if len(tied) > len(adoptable_tied):
            return "control not adoptable"
        return "no tie"

    tied = _tied_with_leader(leader, pairs, summary, TIE_MATERIALITY)
    tied_literal = _tied_with_leader(leader, pairs, summary, None)
    chosen = choose(tied)
    chosen_literal = choose(tied_literal)

    controls = set(summary.filter(~pl.col("adoptable"))["candidate"].to_list())
    control_tied = any(
        row["tie"] and ({row["left"], row["right"]} & controls)
        for row in pairs.iter_rows(named=True)
    )

    return {
        "chosen": chosen,
        "chosen_without_the_materiality_margin": chosen_literal,
        "leader_by_wis": leader,
        "tied_with_leader": tied,
        "tied_with_leader_without_the_margin": tied_literal,
        "tie_materiality": TIE_MATERIALITY,
        "tie_resolved_by": why(tied),
        "tie_resolved_by_without_the_margin": why(tied_literal),
        "control_tied_with_a_network": control_tied,
        "rule": (
            "lowest mean WIS over Brazil at horizon 1; a tie inside the paired "
            "per-origin interval goes to the candidate with fewer parameters, and "
            "the control is not adoptable"
        ),
    }


def write(out_dir: str | Path, forecasts: list[Forecast], pool: Pool,
          indices: list[int], horizons: tuple[int, ...], epochs: int,
          seed_offset: int = 0, stride: int = 1) -> dict[str, Path]:
    """Grava a rodada: as previsões, a decisão e o registro do que foi rodado.

    O registro não leva data nem hora, pela mesma razão que o do avaliador não
    leva: duas rodadas com os mesmos ajustes têm de produzir os mesmos bytes, e
    um registro que difere passa a significar que um ajuste diferiu.
    """
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    tables = frames(forecasts)

    written: dict[str, Path] = {}
    for name, frame in tables.items():
        path = out / f"pilot_{name}.parquet"
        frame.write_parquet(path)
        written[name] = path

    summary = summarise(tables["metrics"])
    pairs = paired(tables["metrics"])
    decision = robustness.decide(tables["metrics"])
    tests = robustness.compare(robustness.conditions(tables["metrics"]))
    dominance = robustness.dominance(tests)

    record = {
        "schema": "forecast.pilot/1",
        "purpose": (
            "choose the sequential model of the four feature-set cells by "
            "measurement, on origins before the scored window"
        ),
        "candidates": describe(),
        "training": {
            "pooled_series": list(pool.units),
            "pooled_rows_first_origin": training_windows(
                pool, indices[0], max(horizons)
            ).height,
            "pooled_rows_last_origin": training_windows(
                pool, indices[-1], max(horizons)
            ).height,
            "lookback_weeks": 52,
            "epochs": epochs,
            "batch_size": BATCH_SIZE,
            "learning_rate": LEARNING_RATE,
            "seed": BASE_SEED,
            "seed_offset": seed_offset,
            "loss": "pinball over the seven quantile levels",
            "scale": "log1p then per-series standardisation, training weeks only",
            "prediction_clipped_at_zero": True,
        },
        "origins": {
            "count": len(indices),
            "first": str(pool.weeks[indices[0]]),
            "last": str(pool.weeks[indices[-1]]),
            "step_weeks": ORIGIN_STEP,
            "stride": stride,
            "declared_last": str(ORIGIN_LAST),
            "declared_not_before": str(ORIGIN_NOT_BEFORE),
        },
        "horizons": list(horizons),
        "decision_horizon": DECISION_HORIZON,
        "quantile_levels": list(QUANTILE_LEVELS),
        "summary": summary.to_dicts(),
        "paired": pairs.to_dicts(),
        "decision": decision,
        "dominance": dominance.to_dicts(),
        "pair_tests": robustness.table_frame(tests).to_dicts(),
        "decision_superseded_d8": legacy_readings(summary, pairs),
    }
    record_path = out / "pilot_run.json"
    record_path.write_text(json.dumps(record, indent=2, default=str) + "\n")
    written["run"] = record_path
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m src.forecast.pilot",
        description="Run the architecture pilot for the feature-set grid.",
    )
    parser.add_argument("--cases", required=True, help="case-level SINAN parquet")
    parser.add_argument("--out", default="data/forecast/pilot", help="output directory")
    parser.add_argument("--horizons", type=int, nargs="+", default=list(DEFAULT_HORIZONS))
    parser.add_argument("--epochs", type=int, default=EPOCHS)
    parser.add_argument("--candidates", nargs="+", default=list(CANDIDATE_NAMES))
    parser.add_argument(
        "--limit", type=int, default=None,
        help="run only the last N origins, for a rehearsal",
    )
    parser.add_argument(
        "--stride", type=int, default=1,
        help="keep every Nth origin, spread evenly over the pilot period",
    )
    parser.add_argument(
        "--seed-offset", type=int, default=0,
        help="shift the run's seed; 0 reproduces the published run",
    )
    parser.add_argument(
        "--threads", type=int, default=None,
        help="torch threads; lower it to run several seeds side by side",
    )
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    forecasts, pool, indices = run(
        args.cases,
        horizons=tuple(args.horizons),
        epochs=args.epochs,
        limit=args.limit,
        candidates=tuple(args.candidates),
        seed_offset=args.seed_offset,
        stride=args.stride,
        threads=args.threads,
    )
    written = write(
        args.out, forecasts, pool, indices, tuple(args.horizons), args.epochs,
        seed_offset=args.seed_offset, stride=args.stride,
    )

    summary = summarise(frames(forecasts)["metrics"])
    print(summary)
    decision = robustness.decide(frames(forecasts)["metrics"])
    print(f"\nescolhido: {decision['chosen']}")
    print(f"admissiveis: {decision['admissible']}")
    print(f"adotaveis admissiveis: {decision['admissible_adoptable']}")
    for name, path in written.items():
        print(f"{name}: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
