"""A série de busca, alinhada ao painel do alvo.

Um baseline estatístico com covariável lê duas séries que precisam andar juntas
por posição, e o alinhamento é onde esse tipo de código erra em silêncio: um
deslocamento de uma semana entre a covariável e o alvo não levanta nada, só
devolve um número um pouco pior. Então o alinhamento é feito aqui, uma vez, com
a regra escrita — e não dentro do modelo.

Duas propriedades importam:

- **A busca começa depois do alvo.** A série congelada começa em 2020-01-26 e o
  painel do alvo começa em 2014-01-05. Antes daquela data não existe busca a
  ler, e o alinhamento devolve `None` nessas posições em vez de um zero. Zero é
  um valor: significaria "ninguém pesquisou", que é uma afirmação sobre o mundo
  e não sobre a cobertura da série. Quem consome decide o que fazer com o
  `None`; aqui ele não vira número.
- **A série é lida por posição**, como o alvo. É a mesma razão de `panel.py`:
  a avaliação de origem móvel indexa por posição, então uma semana faltando
  deslocaria tudo o que vem depois.
"""

from __future__ import annotations

from pathlib import Path

import polars as pl

from .spec import EW, TRENDS_GEOGRAPHY, TRENDS_TOPIC

TRENDS = "trends"


def load_trends(
    path: str | Path,
    topic: str = TRENDS_TOPIC,
    geography: str = TRENDS_GEOGRAPHY,
) -> pl.DataFrame:
    """Uma linha por semana para um tópico e uma geografia, em calendário contínuo.

    O arquivo traz 28 geografias e 30 tópicos na forma longa. Esta função é o
    único lugar que escolhe qual deles entra na avaliação, para que a escolha
    esteja escrita uma vez em vez de repetida em cada chamada.

    Uma semana faltando dentro do intervalo levanta. A série congelada é densa
    hoje, mas a checagem fica: o modo de falha que ela pega — um deslocamento de
    uma casa — não aparece no resultado, só no número.
    """
    frame = pl.read_parquet(path)
    series = (
        frame.filter(
            (pl.col("topic") == topic) & (pl.col("state_abbrev") == geography)
        )
        .select([EW, pl.col("value").alias(TRENDS)])
        .sort(EW)
    )

    if series.height == 0:
        raise ValueError(
            f"no rows for topic {topic!r} at geography {geography!r} in {path}. "
            f"Topics present: {sorted(frame['topic'].unique().to_list())[:10]} …"
        )

    first, last = series[EW].min(), series[EW].max()
    expected = (last - first).days // 7 + 1
    if series.height != expected:
        raise ValueError(
            f"the trends series for {topic!r}/{geography!r} has {series.height} "
            f"weeks between {first} and {last}, and the calendar has {expected}. "
            "A missing week shifts every later position."
        )
    return series


def align_to_panel(panel: pl.DataFrame, series: pl.DataFrame) -> list[float | None]:
    """Um valor de busca por semana do painel, ou `None` antes da série começar.

    Devolve uma lista posicional, e não uma tabela, porque é assim que o laço de
    avaliação lê tudo: `valores[:posição]` é o que a origem pode ver. Uma tabela
    convidaria a um join por data dentro do laço, que é onde o deslocamento de
    uma semana entraria sem ninguém notar.
    """
    by_week = dict(
        zip(series[EW].to_list(), series[TRENDS].to_list())
    )
    return [by_week.get(week) for week in panel[EW].to_list()]


__all__ = [
    "TRENDS",
    "align_to_panel",
    "load_trends",
]
