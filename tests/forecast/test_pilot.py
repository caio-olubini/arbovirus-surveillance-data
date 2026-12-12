"""A D8 tinha duas leituras, e elas escolhem modelos diferentes.

O arquivo existe para o defeito não sumir. A regra que a substituiu vive em
`tests/forecast/test_robustness.py`; o que se testa aqui é a que foi aposentada,
porque o argumento para aposentá-la é que ela era defeituosa e o defeito precisa
poder ser conferido.

A D8 escrita antes da rodada diz que um empate dentro da incerteza pareada vai
para o candidato com menos parâmetros, sem mencionar margem. O código aplicou uma
margem de materialidade (`TIE_MATERIALITY`) para que a regra não degenere em "o
menor modelo adotável" quando todos os intervalos cruzam o zero. As duas leituras
estão fixadas sobre a mesma entrada sintética, para que uma mudança em qualquer
das duas apareça.
"""

from __future__ import annotations

import polars as pl
import pytest

from src.forecast.candidates import describe
from src.forecast.pilot import TIE_MATERIALITY, legacy_readings, paired, summarise

PARAMETERS = {row["candidate"]: row["parameters"] for row in describe()}


def _summary(wis: dict[str, float], adoptable: dict[str, bool]) -> pl.DataFrame:
    return pl.DataFrame(
        [
            {
                "candidate": name,
                "origins": 78,
                "wis": value,
                "mae": value,
                "parameters": PARAMETERS[name],
                "adoptable": adoptable[name],
                "wis_over_best": 0.0,
                "wis_ratio": 1.0,
            }
            for name, value in wis.items()
        ]
    )


def _pairs(rows: list[tuple[str, str, float, bool]]) -> pl.DataFrame:
    return pl.DataFrame(
        [
            {
                "left": left,
                "right": right,
                "difference": difference,
                "lo": -abs(difference) - 1.0,
                "hi": abs(difference) + 1.0,
                "tie": tie,
                "origins": 78,
            }
            for left, right, difference, tie in rows
        ]
    )


ALL_ADOPTABLE = {"tide": True, "gru": True, "tft": True, "dlinear": False}
ALL_TIE = [
    ("tide", "gru", 20.0, True),
    ("tide", "tft", 30.0, True),
    ("tide", "dlinear", -10.0, True),
    ("gru", "tft", 10.0, True),
    ("gru", "dlinear", -30.0, True),
    ("tft", "dlinear", -40.0, True),
]


def test_the_leader_is_the_adoptable_one_with_the_lowest_wis():
    """O controle pode ter o menor WIS e ainda assim não lidera: ele não é adotável."""
    summary = _summary(
        {"tide": 100.0, "gru": 120.0, "tft": 130.0, "dlinear": 90.0}, ALL_ADOPTABLE
    )
    decision = legacy_readings(summary, _pairs(ALL_TIE))
    assert decision["leader_by_wis"] == "tide"
    assert decision["control_tied_with_a_network"] is True


def test_the_margin_and_the_literal_reading_choose_different_models():
    """Sem margem, todo mundo empata e o desempate por parâmetros pega o GRU."""
    summary = _summary(
        {"tide": 100.0, "gru": 120.0, "tft": 130.0, "dlinear": 90.0}, ALL_ADOPTABLE
    )
    decision = legacy_readings(summary, _pairs(ALL_TIE))

    assert decision["tie_materiality"] == TIE_MATERIALITY
    assert TIE_MATERIALITY == pytest.approx(1.05)

    # Com margem: só o que está dentro de 5% do líder conta como empatado. O
    # controle está, mas não é adotável, então a escolha é o próprio líder.
    assert decision["tied_with_leader"] == ["dlinear", "tide"]
    assert decision["chosen"] == "tide"
    assert decision["tie_resolved_by"] == "control not adoptable"

    # Sem margem: os quatro empatam, e entre os três adotáveis o GRU é o menor.
    assert decision["tied_with_leader_without_the_margin"] == [
        "dlinear",
        "gru",
        "tft",
        "tide",
    ]
    assert decision["chosen_without_the_materiality_margin"] == "gru"
    assert decision["tie_resolved_by_without_the_margin"] == "parameter count"
    assert PARAMETERS["gru"] < PARAMETERS["tft"] < PARAMETERS["tide"]


def test_a_separated_pair_is_a_tie_in_neither_reading():
    """Intervalo que não cruza o zero não entra em nenhuma das duas leituras."""
    summary = _summary(
        {"tide": 100.0, "gru": 160.0, "tft": 170.0, "dlinear": 90.0}, ALL_ADOPTABLE
    )
    pairs = _pairs(
        [
            ("tide", "gru", 60.0, False),
            ("tide", "tft", 70.0, False),
            ("tide", "dlinear", -10.0, False),
            ("gru", "tft", 10.0, True),
            ("gru", "dlinear", -70.0, True),
            ("tft", "dlinear", -80.0, True),
        ]
    )
    decision = legacy_readings(summary, pairs)
    assert decision["tied_with_leader"] == ["tide"]
    assert decision["tied_with_leader_without_the_margin"] == ["tide"]
    assert decision["chosen"] == "tide"
    assert decision["chosen_without_the_materiality_margin"] == "tide"


def test_the_leader_is_always_in_the_tie_set():
    """O líder não pode ficar de fora do conjunto de empatados em nenhuma leitura."""
    summary = _summary(
        {"tide": 100.0, "gru": 120.0, "tft": 130.0, "dlinear": 90.0}, ALL_ADOPTABLE
    )
    decision = legacy_readings(summary, _pairs(ALL_TIE))
    assert "tide" in decision["tied_with_leader"]
    assert "tide" in decision["tied_with_leader_without_the_margin"]


def test_summarise_and_paired_feed_decide_on_a_synthetic_panel():
    """O caminho completo, de métricas por origem a decisão, num painel de brinquedo.

    Cada candidato recebe um erro constante por origem, então a ordem do WIS é
    conhecida antes de rodar: `a` ganha de `b`, que ganha de `c`. O bootstrap é
    determinístico pela semente, e a diferença constante não cruza o zero.
    """
    names = ("tide", "gru", "tft")
    origins = pl.date_range(pl.date(2020, 1, 5), pl.date(2021, 8, 23), "4w", eager=True)
    rows = []
    for index, name in enumerate(names, start=1):
        for step, origin_ew in enumerate(origins):
            # Um degrau de epidemia compartilhado pelas três, mais o erro próprio
            # do candidato: é a parte compartilhada que o pareamento por origem
            # cancela, e o que sobra é a diferença que a decisão lê.
            wave = 1_000.0 if step % 2 == 0 else -1_000.0
            rows.append(
                {
                    "candidate": name,
                    "origin_ew": origin_ew,
                    "unit": "BR",
                    "horizon": 1,
                    "wis": wave + float(index) * 100.0,
                    "ae": wave + float(index) * 100.0,
                }
            )
    metrics = pl.DataFrame(rows)

    summary = summarise(metrics, horizon=1, unit="BR")
    assert summary["candidate"].to_list() == ["tide", "gru", "tft"]
    assert summary["wis"].to_list() == [100.0, 200.0, 300.0]

    pairs = paired(metrics, horizon=1, unit="BR", draws=200)
    assert pairs.height == 3
    assert pairs["tie"].to_list() == [False, False, False], "diferença constante não empata"
    # Os pares saem na ordem dos candidatos, não na ordem do WIS: (tft, gru),
    # (tft, tide), (gru, tide), e a diferença é sempre esquerda menos direita.
    assert pairs["difference"].to_list() == [100.0, 200.0, 100.0]
    assert pairs["left"].to_list() == ["tft", "tft", "gru"]
    assert pairs["right"].to_list() == ["gru", "tide", "tide"]

    decision = legacy_readings(summary, pairs)
    assert decision["chosen"] == "tide"
    assert decision["leader_by_wis"] == "tide"
    assert decision["tied_with_leader"] == ["tide"]
    assert decision["tied_with_leader_without_the_margin"] == ["tide"]
    # O controle não está nesta tabela, então nenhum par empata com ele.
    assert decision["control_tied_with_a_network"] is False
