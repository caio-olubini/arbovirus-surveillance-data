"""Roda os baselines ingênuos e imprime o número que todo modelo tem que bater.

    python -m src.forecast

O ponto deste ponto de entrada é tornar o primeiro resultado do projeto
alcançável em um comando. Todo o resto do repositório até aqui produz um
*produto* — arquivos que estão certos ou não. Isto produz uma *medição*, e uma
medição que não se re-executa numa linha é uma que ninguém vai reconferir.

Os padrões são os que o protocolo 00 fixa para a primeira passada: o Brasil
inteiro, uma semana à frente, dois anos de histórico antes da primeira previsão.
Cada um deles é uma flag, e cada flag muda os números, então o que for citado numa
tabela tem que dizer quais flags o produziram — e é por isso que `--out` escreve o
registro da execução ao lado dos resultados, em vez de gravar só os resultados.

`--baselines` escolhe o conjunto. O padrão são as duas naives, que rodam em
segundos e não leem nada além da série de casos; `--baselines all` acrescenta os
três estatísticos, que ajustam um modelo por origem e levam horas. Os dois
conjuntos não são a mesma medição e a tabela tem que dizer de qual deles veio.
"""

from __future__ import annotations

import argparse
import logging
import shlex
import sys
from datetime import date
from pathlib import Path

import polars as pl

from ..config import load_config
from .baselines import ALL_BASELINES, BASELINE_SPECS, choose_order
from .evaluate import evaluate, format_metrics
from .panel import TargetGapError, load_target
from .record import setup_record, write_record
from .spec import (
    BASELINES,
    CASES,
    DEFAULT_HORIZON,
    DEFAULT_MIN_TRAIN,
    EW,
    FIRST_COMPLETE_YEAR,
    GEOGRAPHY,
    MIN_ERROR_SAMPLE,
    ORDER_GRID,
    ORDER_PILOT_LAST_WEEK,
    TRENDS_GEOGRAPHY,
    TRENDS_TOPIC,
)
from .trends import align_to_panel, load_trends

log = logging.getLogger("forecast")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m src.forecast",
        description="Score the naive baselines on the shared dengue target series.",
    )
    parser.add_argument(
        "--cases",
        type=Path,
        default=None,
        help="Case-level SINAN parquet written by `arboili transform sinan`. "
        "Defaults to the path in config.yml.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Directory for the result files (predictions, metrics, and the "
        "record of the setup that produced them). Omit to print only.",
    )
    parser.add_argument("--horizon", type=int, default=DEFAULT_HORIZON, help="Weeks ahead.")
    parser.add_argument(
        "--min-train",
        type=int,
        default=DEFAULT_MIN_TRAIN,
        help="Weeks of history before the first forecast.",
    )
    parser.add_argument(
        "--step",
        type=int,
        default=1,
        help="Walk origins forward by this many weeks instead of every week.",
    )
    parser.add_argument(
        "--from-year",
        type=int,
        default=FIRST_COMPLETE_YEAR,
        help="First year of the panel. The default skips 2013, which is incomplete.",
    )
    parser.add_argument("--to-year", type=int, default=None, help="Last year of the panel.")
    parser.add_argument(
        "--score-from",
        type=int,
        default=None,
        help="First year whose weeks are scored. The panel — and so the history "
        "the first forecast may read — still starts at --from-year; only the "
        "grading moves. Omit to score every week the panel reaches.",
    )
    parser.add_argument(
        "--min-error-sample",
        type=int,
        default=MIN_ERROR_SAMPLE,
        help="Observed errors a baseline needs before its distribution is scored. "
        "Below this the week is skipped in the probabilistic tables only.",
    )
    parser.add_argument(
        "--baselines",
        nargs="+",
        default=None,
        metavar="NAME",
        help="Which baselines to score: any of "
        f"{', '.join(ALL_BASELINES)}, or `all` for every one. Defaults to the "
        f"two naives ({', '.join(BASELINES)}), which need nothing but the case "
        f"series and finish in seconds. The statistical set fits a model at "
        f"every origin and takes hours.",
    )
    parser.add_argument(
        "--trends",
        type=Path,
        default=None,
        help="Google Trends weekly parquet. Only read when a chosen baseline "
        "uses it. Defaults to the path in config.yml.",
    )
    parser.add_argument(
        "--order-pilot",
        action="store_true",
        help="Run the SARIMA order search once, over the weeks up to "
        f"{ORDER_PILOT_LAST_WEEK}, and write the AICc table. This is what froze "
        f"SARIMA_ORDER; it scores nothing and takes about 20 minutes. Run it "
        f"instead of a scoring run, not beside one.",
    )
    parser.add_argument(
        "--config", type=Path, default=None, help="Path to config.yml."
    )
    parser.add_argument("-v", "--verbose", action="store_true")
    return parser


def resolve_cases(path: Path | None, config_path: Path | None) -> Path:
    """O parquet em nível de caso: a flag se dada, senão o out_dir do sinan no config."""
    if path is not None:
        return path
    config = load_config(config_path)
    stage = config.pipeline("sinan")
    out_dir = config.resolve(stage.get("out_dir", "data/epidemiological/SINAN"))
    disease = stage.get("disease", "dengue")
    return out_dir / f"SINAN_{disease}_cases.parquet"


def resolve_trends(path: Path | None, config_path: Path | None) -> Path:
    """O parquet semanal de busca: a flag se dada, senão o out_dir do gtrends.

    O estágio é `gtrends`, o transformador, e não `gt_search`: aquele é o nome da
    *coleta* em `sources`, e pedir uma pipeline com ele devolve um dicionário
    vazio. O `out_dir` configurado era então ignorado em silêncio e o caminho
    padrão entrava no lugar — quem tivesse movido o diretório continuaria lendo o
    antigo, ou não acharia arquivo nenhum e veria isso como falta de dados.
    """
    if path is not None:
        return path
    config = load_config(config_path)
    stage = config.pipeline("gtrends")
    out_dir = config.resolve(stage.get("out_dir", "data/google_trends"))
    return out_dir / "GoogleTrends_search_EW.parquet"


def run_order_pilot(panel: pl.DataFrame, args: argparse.Namespace) -> int:
    """A busca de ordem, uma vez, e a tabela de AICc gravada ao lado dos resultados.

    Roda sobre as semanas **anteriores** à primeira semana pontuada, que é o que
    faz a ordem escolhida não ter visto dados de avaliação. É um modo próprio e
    não um passo da rodada: são vinte ajustes sazonais, cerca de vinte minutos, e
    quem já tem a ordem congelada em `spec.py` não paga por eles.
    """
    cutoff = date.fromisoformat(ORDER_PILOT_LAST_WEEK)
    pilot = panel.filter(pl.col(EW) <= cutoff)
    if pilot.height == 0:
        log.error(
            "The panel has no week up to %s, so there is nothing to run the "
            "order pilot on. Lower --from-year.",
            ORDER_PILOT_LAST_WEEK,
        )
        return 1

    print(
        f"Order pilot: {pilot.height} weeks "
        f"({pilot[EW].min()} → {pilot[EW].max()}), {len(ORDER_GRID)} candidates. "
        f"This takes about 20 minutes."
    )
    table = choose_order(pilot[CASES].to_list())
    print()
    print(table.drop("note", "pilot_weeks"))
    failed = table.filter(~pl.col("ok"))
    if failed.height:
        print()
        print("Candidates the fit could not return numbers for:")
        print(failed.select(["order", "seasonal", "note"]))

    if args.out:
        out_dir = (
            load_config(args.config).resolve(args.out)
            if not args.out.is_absolute()
            else args.out
        )
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"dengue_{GEOGRAPHY.lower()}_h{args.horizon}_order_pilot.parquet"
        table.write_parquet(path)
        print(f"\nWrote {path}")

    converged = table.filter(pl.col("converged")).height
    print(
        f"\n{converged} of {table.height} candidates converged. `choose_order` "
        f"orders by AICc, but a candidate that stopped at the iteration ceiling "
        f"has an AICc the converged ones cannot be ranked against."
    )
    return 0


def resolve_baselines(names: list[str] | None) -> tuple[str, ...]:
    """Os nomes pedidos, na ordem declarada em `spec.py`.

    A ordem é a declarada e não a digitada: uma tabela cuja ordem das linhas
    depende de como a flag foi escrita não é comparável consigo mesma.
    """
    if names is None:
        return BASELINES
    chosen = set(ALL_BASELINES) if "all" in names else set(names)
    unknown = sorted(chosen - set(ALL_BASELINES))
    if unknown:
        raise ValueError(
            f"unknown baseline(s): {unknown}. Known: {list(ALL_BASELINES)}, or `all`."
        )
    ordered = tuple(name for name in ALL_BASELINES if name in chosen)
    if not ordered:
        raise ValueError("no baselines selected.")
    return ordered


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(levelname)s %(name)s: %(message)s",
    )

    cases_path = resolve_cases(args.cases, args.config)
    if not cases_path.exists():
        log.error(
            "Case table not found: %s\n"
            "Run `arboili transform sinan` first, or pass --cases.",
            cases_path,
        )
        return 1

    try:
        panel = load_target(
            str(cases_path), from_year=args.from_year, to_year=args.to_year
        )
    except TargetGapError as exc:
        log.error("%s", exc)
        return 1

    # O piloto é um modo, não um passo: ele não pontua nada e não precisa da
    # série de busca, então sai antes de qualquer coisa que dependa dos baselines.
    if args.order_pilot:
        return run_order_pilot(panel, args)

    try:
        baselines = resolve_baselines(args.baselines)
    except ValueError as exc:
        log.error("%s", exc)
        return 1

    # A série de busca só é lida quando algum baseline escolhido a lê. Carregá-la
    # sempre faria a execução das naives depender de um arquivo que elas não
    # tocam, e um erro ali apareceria como falha de uma medição que não usa busca.
    search = None
    aligned = None
    if any(BASELINE_SPECS[name].uses_trends for name in baselines):
        trends_path = resolve_trends(args.trends, args.config)
        if not trends_path.exists():
            log.error(
                "Search table not found: %s\n"
                "Run the `gt_search` collection first, or pass --trends.",
                trends_path,
            )
            return 1
        search = load_trends(trends_path)
        aligned = align_to_panel(panel, search)

    run = evaluate(
        panel,
        baselines=baselines,
        horizon=args.horizon,
        min_train=args.min_train,
        step=args.step,
        score_from=args.score_from,
        min_error_sample=args.min_error_sample,
        trends=aligned,
    )

    first, last = panel[EW].min(), panel[EW].max()
    print(
        f"Target: suspected dengue cases, Brazil, {panel.height} weeks "
        f"({first} → {last}), {panel[CASES].sum():,} cases total."
    )
    scoring = (
        "every week the panel reaches"
        if run.score_from is None
        else f"weeks from {run.score_from} onward"
    )
    print(
        f"Setup: horizon {run.horizon} week(s), first forecast after "
        f"{run.min_train} weeks of history, scoring {scoring}, "
        f"{run.predictions.height:,} scored week-forecasts."
    )
    if search is not None:
        observed = sum(1 for value in aligned if value is not None)
        print(
            f"Search: {TRENDS_TOPIC} at {TRENDS_GEOGRAPHY}, "
            f"{search[EW].min()} → {search[EW].max()} ({observed} weeks observed, "
            f"entering each model lagged one week)."
        )
    print(f"Baselines: {', '.join(run.baselines)}.")
    print()
    print(run.summary())
    print()
    print(run.distribution_summary())
    outcomes = run.outcomes_summary()
    if outcomes is not None:
        print()
        print("Origins by outcome:")
        print(outcomes)
    print()

    if args.out:
        out_dir = load_config(args.config).resolve(args.out) if not args.out.is_absolute() else args.out
        out_dir.mkdir(parents=True, exist_ok=True)
        stem = f"dengue_{GEOGRAPHY.lower()}_h{run.horizon}"
        pred_path = out_dir / f"{stem}_predictions.parquet"
        metrics_path = out_dir / f"{stem}_metrics.parquet"
        quantile_path = out_dir / f"{stem}_quantiles.parquet"
        interval_path = out_dir / f"{stem}_intervals.parquet"
        # As origens deixadas de fora vão para o disco e não só para o terminal: é
        # a única parte do resultado que diz sobre quantas semanas cada linha da
        # tabela de métricas foi medida, e quem lê o parquet seis meses depois não
        # tem o terminal.
        outcomes_path = out_dir / f"{stem}_outcomes.parquet"
        record_path = out_dir / f"{stem}_run.json"
        run.predictions.write_parquet(pred_path)
        run.metrics.write_parquet(metrics_path)
        run.quantile_predictions.write_parquet(quantile_path)
        run.intervals.write_parquet(interval_path)
        run.outcomes.write_parquet(outcomes_path)
        # Os parquets carregam o resultado; o registro carrega a montagem que o
        # produziu, que é a metade que uma tabela não reconstrói depois.
        write_record(
            setup_record(panel, run, cases_path),
            record_path,
            command=shlex.join(
                ["python", "-m", "src.forecast", *(argv if argv is not None else sys.argv[1:])]
            ),
        )
        print(f"Wrote {pred_path}")
        print(f"Wrote {metrics_path}")
        print(f"Wrote {quantile_path}")
        print(f"Wrote {interval_path}")
        print(f"Wrote {outcomes_path}")
        print(f"Wrote {record_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
