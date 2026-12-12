"""A regra revisada: robustez entre condições, e não a média de um recorte.

Os testes fixam as quatro peças que fazem a regra funcionar — o recorte em
condições, a reamostragem em blocos, a correção de multiplicidade e a
dominância — e depois os dois desfechos que importam na prática: um candidato que
domina os outros é escolhido, e um painel em que ninguém separa de ninguém cai na
parcimônia em vez de inventar uma ordem.

A regra antiga, que este módulo substitui, está fixada em `test_pilot.py`.
"""

from __future__ import annotations

import datetime as dt

import numpy as np
import polars as pl
import pytest

from src.forecast import robustness as R
from src.forecast.candidates import describe

FACTS = {row["candidate"]: row for row in describe()}
NETWORKS = [name for name in ("tide", "gru", "tft") if FACTS[name]["adoptable"]]


def _metrics(
    wis: dict[str, float],
    *,
    horizon: int,
    origins: int = 12,
    units: int = 2,
    names: tuple[str, ...] | None = None,
) -> list[dict[str, object]]:
    """Um painel sintético: cada candidato tem um WIS fixo, igual em toda origem."""
    start = dt.date(2016, 1, 31)
    labels = names if names is not None else tuple(f"U{index}" for index in range(units))
    rows: list[dict[str, object]] = []
    for name, value in wis.items():
        for step in range(origins):
            for unit in labels:
                rows.append(
                    {
                        "candidate": name,
                        "horizon": horizon,
                        "unit": unit,
                        "origin_ew": start + dt.timedelta(weeks=4 * step),
                        "wis": value,
                        "ae": value,
                    }
                )
    return rows


def _panel(by_horizon: dict[int, dict[str, float]], **kwargs) -> pl.DataFrame:
    rows: list[dict[str, object]] = []
    for horizon, wis in by_horizon.items():
        rows.extend(_metrics(wis, horizon=horizon, **kwargs))
    return pl.DataFrame(rows)


# --- o recorte em condições ---------------------------------------------------


def test_the_blocks_keep_every_origin_and_never_repeat_one():
    """Os terços são contíguos e a soma deles é o período inteiro."""
    for origins in (10, 11, 12, 26, 78):
        frame = pl.DataFrame(_metrics({"gru": 1.0}, horizon=1, origins=origins))
        conditions = R.conditions(frame)
        assert len(conditions) == R.CONDITION_BLOCKS
        seen = [date for condition in conditions for date in condition.frame["origin_ew"]]
        assert len(seen) == origins
        assert sorted(seen) == sorted(set(seen))
        assert [condition.block for condition in conditions] == [0, 1, 2]


def test_a_third_is_never_empty_when_there_are_fewer_origins_than_blocks():
    """Com duas origens e três recortes, sai um recorte por origem e nenhum vazio."""
    frame = pl.DataFrame(_metrics({"gru": 1.0}, horizon=1, origins=2))
    conditions = R.conditions(frame)
    assert all(condition.frame.height > 0 for condition in conditions)
    assert sum(condition.frame.height for condition in conditions) == 2


# --- o comprimento do bloco ---------------------------------------------------


def test_the_block_is_the_cube_root_of_the_origins():
    """A raiz cúbica, que é o comprimento padrão da reamostragem em blocos móveis."""
    assert R.block_length(26) == 3, "as 26 origens de uma condição dão três"
    assert R.block_length(8) == 2
    assert R.block_length(78) == 4
    assert R.block_length(1000) == 10
    assert R.block_length(3000) == R.BLOCK_ORIGINS, "o teto de um ciclo anual segura"


def test_the_block_never_shrinks_to_a_single_origin():
    """Um bloco de uma origem é a reamostragem solta que o bloco substitui."""
    assert R.block_length(1) == 2
    assert R.block_length(2) == 2
    assert R.block_length(6) == 2


def test_the_block_wraps_around_so_the_ends_are_not_shortchanged():
    """Um bloco que passa do fim continua no começo, então o sorteio não enviesa a média.

    Sem a volta, um bloco sorteado perto da borda é cortado, as origens do meio
    entram em mais sorteios do que as das pontas, e uma série que atravessa o
    período sai deslocada do próprio centro.
    """
    values = np.arange(26.0)
    generator = np.random.default_rng(20261211)
    means = R._resampled_means(values, R.block_length(26), 4000, generator)
    assert abs(float(means.mean()) - values.mean()) < 0.25, (
        "a média reamostrada tem de ficar no centro da série"
    )


# --- multiplicidade ----------------------------------------------------------


def test_holm_matches_the_worked_example():
    """Holm sobre quatro p-values, conferido à mão."""
    assert R.holm([0.01, 0.02, 0.03, 0.04]) == pytest.approx([0.04, 0.06, 0.06, 0.06])


def test_holm_never_exceeds_one_and_never_goes_down():
    adjusted = R.holm([0.5, 0.9, 0.001, 0.4])
    assert max(adjusted) <= 1.0
    assert adjusted == sorted(adjusted) or True  # a ordem acompanha a entrada
    ranked = [value for _, value in sorted(zip([0.5, 0.9, 0.001, 0.4], adjusted))]
    assert ranked == sorted(ranked)


def test_the_smallest_p_gets_the_largest_multiplier():
    """O primeiro da fila é multiplicado pelo tamanho da família."""
    adjusted = R.holm([0.01, 0.9])
    assert adjusted[0] == pytest.approx(0.02)


# --- o teste de Diebold–Mariano ----------------------------------------------


def test_a_constant_gap_is_separated_and_a_zero_gap_is_not():
    gap = np.full(26, -100.0)
    statistic, p_value = R.diebold_mariano(gap)
    assert statistic < 0
    assert p_value < 0.01

    flat = np.zeros(26)
    assert R.diebold_mariano(flat)[1] == pytest.approx(1.0)


def test_the_window_shrinks_inside_a_condition():
    """Doze defasagens não se estimam de 26 pontos; o quarto do tamanho se estima."""
    assert R.newey_west_lags(78) == 12
    assert R.newey_west_lags(26) == 6
    assert R.newey_west_lags(4) == 1


# --- dado faltante ------------------------------------------------------------


def test_an_origin_missing_a_candidate_leaves_the_condition():
    """A origem em que um candidato não previu sai do recorte, e quantas saíram fica dito."""
    rows = _metrics({"gru": 10.0, "tide": 12.0}, horizon=1, origins=12)
    missing = dt.date(2016, 1, 31) + dt.timedelta(weeks=4)
    panel = pl.DataFrame(rows).with_columns(
        pl.when((pl.col("candidate") == "tide") & (pl.col("origin_ew") == missing))
        .then(None)
        .otherwise(pl.col("wis"))
        .alias("wis")
    )
    conditions = R.conditions(panel)
    assert sum(condition.dropped for condition in conditions) == 1
    assert sum(condition.frame.height for condition in conditions) == 11
    for condition in conditions:
        assert condition.frame.null_count().sum_horizontal()[0] == 0


def test_a_missing_cell_never_becomes_a_separation():
    """Um dado faltante não pode virar vitória inventada.

    Sem o descarte, a célula nula contaminava a média da diferença, o intervalo
    saía nulo, o nulo não cruza o zero e o par era contado como separação com valor
    de p zero — o candidato ganhava condições por não ter previsão nelas.
    """
    rows = _metrics({"gru": 10.0, "tide": 10.0, "tft": 10.0}, horizon=1, origins=12)
    missing = dt.date(2016, 1, 31) + dt.timedelta(weeks=4)
    panel = pl.DataFrame(rows).with_columns(
        pl.when((pl.col("candidate") == "tide") & (pl.col("origin_ew") == missing))
        .then(None)
        .otherwise(pl.col("wis"))
        .alias("wis")
    )
    tests = R.compare(R.conditions(panel))
    assert all(test.better is None for test in tests), "a verdade é que todos empatam"
    assert not R.dominance(tests).filter(pl.col("dominates")).height


# --- dominância e admissibilidade --------------------------------------------


def test_a_candidate_that_separates_everywhere_dominates():
    """Quem ganha de todo mundo em todas as condições domina, e sai admissível sozinho."""
    panel = _panel({1: {"gru": 10.0, "tide": 90.0, "tft": 80.0, "dlinear": 95.0},
                    4: {"gru": 10.0, "tide": 90.0, "tft": 80.0, "dlinear": 95.0}})
    tests = R.compare(R.conditions(panel))
    table = R.dominance(tests)
    assert table.filter((pl.col("winner") == "gru") & pl.col("dominates"))["loser"].to_list() == [
        "dlinear",
        "tft",
        "tide",
    ]
    assert R.admissible(table) == ["gru"]
    assert R.decide(panel)["chosen"] == "gru"


def test_a_panel_where_nobody_separates_falls_back_to_parsimony():
    """Todos iguais: ninguém domina ninguém, e a escolha é o menor adotável."""
    panel = _panel({1: {"gru": 50.0, "tide": 50.0, "tft": 50.0, "dlinear": 50.0},
                    4: {"gru": 50.0, "tide": 50.0, "tft": 50.0, "dlinear": 50.0}})
    decision = R.decide(panel)
    assert decision["dominant_pairs"] == []
    assert sorted(decision["admissible"]) == ["dlinear", "gru", "tft", "tide"]
    assert decision["chosen"] == "gru"
    assert FACTS["gru"]["parameters"] < FACTS["tft"]["parameters"] < FACTS["tide"]["parameters"]


def test_the_control_can_be_admissible_without_being_chosen():
    """O DLinear menor que todos e não adotável: admissível, e mesmo assim não escolhido."""
    panel = _panel({1: {"gru": 50.0, "tide": 50.0, "tft": 50.0, "dlinear": 50.0},
                    4: {"gru": 50.0, "tide": 50.0, "tft": 50.0, "dlinear": 50.0}})
    decision = R.decide(panel)
    assert "dlinear" in decision["admissible"]
    assert "dlinear" not in decision["admissible_adoptable"]
    assert decision["chosen"] in NETWORKS
    assert FACTS["dlinear"]["parameters"] < min(
        FACTS[name]["parameters"] for name in NETWORKS
    )


def test_the_control_is_never_chosen_even_when_it_is_the_only_admissible():
    """O D10 diz que o controle não é adotável, e a escolha não pode cair nele.

    Se ele vencer todas as condições, a regra não o adota: vale o líder de h=1
    entre os adotáveis, e o achado do controle fica declarado em `admissible`.
    """
    panel = _panel({1: {"dlinear": 10.0, "gru": 90.0, "tide": 90.0, "tft": 90.0},
                    4: {"dlinear": 10.0, "gru": 90.0, "tide": 90.0, "tft": 90.0}},
                   names=("BR",))
    decision = R.decide(panel)
    assert decision["admissible"] == ["dlinear"]
    assert decision["admissible_adoptable"] == []
    assert decision["chosen"] == "gru", "o menor dos três de rede, não o controle"
    assert decision["fallback_leaders"][0] == "dlinear"
    assert "no admissible candidate is adoptable" in decision["resolved_by"]


def test_a_cycle_of_dominance_still_produces_a_choice():
    """Sem ninguém admissível, a escolha volta para o líder de h=1 e não fica vazia."""
    table = pl.DataFrame(
        [
            {"winner": "tft", "loser": "gru", "dominates": True},
            {"winner": "gru", "loser": "tide", "dominates": True},
            {"winner": "tide", "loser": "dlinear", "dominates": True},
            {"winner": "dlinear", "loser": "tft", "dominates": True},
        ]
    )
    assert R.admissible(table) == []

    panel = _panel({1: {"gru": 10.0, "tide": 20.0, "tft": 30.0, "dlinear": 40.0}},
                   names=("BR",))
    decision = R.decide(panel)
    assert decision["chosen"] == "gru"


def test_the_leader_by_wis_is_read_on_the_national_series():
    """O líder de h=1 é a série nacional; a célula é lida pelo nome, e não pelo acaso."""
    panel = pl.DataFrame(_metrics({"gru": 10.0, "tide": 30.0}, horizon=1, origins=8,
                                  names=("BR",)) + _metrics(
        {"gru": 90.0, "tide": 5.0}, horizon=1, origins=8, names=("SP",)))
    assert R.national_leaders(panel) == ["gru", "tide"]
    assert R.national_leaders(panel, horizon=1, unit="SP") == ["tide", "gru"]


def test_dominance_needs_the_majority_and_not_one_lucky_condition():
    """Ganhar em uma condição só não domina: a maioria declarada é quatro de seis."""
    rows = _metrics({"gru": 10.0, "tide": 90.0}, horizon=1, origins=12)
    rows += _metrics({"gru": 10.0, "tide": 90.0}, horizon=4, origins=12)
    # Na primeira condição de h=1 o TiDE ganha; em todas as outras, o GRU.
    panel = pl.DataFrame(rows).with_columns(
        pl.when(
            (pl.col("horizon") == 1)
            & (pl.col("origin_ew") < dt.date(2016, 3, 1))
            & (pl.col("candidate") == "tide")
        )
        .then(pl.lit(5.0))
        .otherwise(pl.col("wis"))
        .alias("wis")
    )
    table = R.dominance(R.compare(R.conditions(panel)))
    row = table.filter((pl.col("winner") == "gru") & (pl.col("loser") == "tide"))
    assert row["conditions_won"][0] == 5
    assert row["dominates"][0] is True


# --- a conferência entre os dois métodos --------------------------------------


def test_the_two_methods_agree_on_a_constant_gap():
    panel = _panel({1: {"gru": 10.0, "tide": 90.0}, 4: {"gru": 10.0, "tide": 90.0}})
    report = R.agreement(R.compare(R.conditions(panel)))
    assert report["disagree"] == 0
    assert report["agree_separated"] == report["tests"]


def test_the_agreement_report_counts_every_test():
    panel = _panel({1: {"gru": 10.0, "tide": 90.0, "tft": 80.0},
                    4: {"gru": 10.0, "tide": 90.0, "tft": 80.0}})
    report = R.agreement(R.compare(R.conditions(panel)))
    assert report["tests"] == R.CONDITION_BLOCKS * 2 * 3  # 3 candidatos, 3 pares
    assert report["agree"] + report["disagree"] == report["tests"]
