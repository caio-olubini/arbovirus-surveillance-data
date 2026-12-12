"""As 28 séries que treinam juntas, na escala comum que as torna comparáveis.

O [piloto de arquitetura](../../notes/piloto-arquitetura.md) decidiu que o modelo
sequencial das oito células da grade é escolhido por medição, e que essa medição
treina sobre o painel agrupado: o Brasil e as 27 unidades federativas numa matriz
só. O motivo é tamanho de treino. O número principal do paper prevê o Brasil uma
semana à frente, e no fim de 2021 essa série tem 417 semanas atrás de si, o que é
pouco para ajustar uma rede. Agrupadas, as 28 séries dão cerca de dez mil linhas
de treino na mesma origem.

**A agregação é de treino, não de feature.** Cada linha continua descrevendo uma
unidade e a sua própria história; o que o agrupamento muda é quantas linhas o
modelo vê antes de ajustar os pesos. A unidade entra como identificador, para que
o modelo possa aprender uma escala própria para cada uma, e a região entra como
segundo identificador, para que as unidades esparsas tenham de onde emprestar.

**O que este módulo garante, e por que ele existe em vez de um `numpy` solto no
runner.** A padronização por série tem de usar só as semanas que a origem podia
ver. Se a média e o desvio de cada série saírem do período inteiro em vez das
semanas de treino daquela origem, toda origem passa a enxergar o futuro, a grade
inteira infla e não aparece nenhum sinal no resultado — o número só fica melhor.
Isso é vazamento silencioso, então é `scales_at`, uma função do índice da origem,
e não uma linha de código dentro de um laço.

Duas coisas moram aqui e não no runner: o painel empilhado, e a conversão de
(origem, horizonte) nos tensores que os candidatos leem. O runner fica com o
ajuste, a previsão e a métrica.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

import numpy as np
import polars as pl

from ..pipeline.sinan.spec import STATE_ABBREV
from .panel import load_target
from .spec import CASES, EW, FIRST_COMPLETE_YEAR, SEASONAL_LAG

# O nível nacional. Ele é redundante como informação — é a soma das 27 unidades —
# e entra assim mesmo, porque é a série que o paper reporta: um modelo que nunca
# viu o Brasil no treino é um modelo prestando exame numa série que não treinou.
NATIONAL = "BR"

# Os cinco níveis de região são os códigos da nossa tabela de unidades
# federativas — Norte, Nordeste, Centro-Oeste, Sudeste e Sul —, e o Brasil ganha
# um sexto em vez de ser atribuído a um deles. Atribuir seria falso: a série
# nacional não está em nenhuma das cinco. `_region_table` confere que a tabela
# traz exatamente estes códigos, para que uma mudança lá não vire um remapeamento
# silencioso aqui.
REGION_LEVELS = ("NO", "NE", "CO", "SE", "SU", NATIONAL)

# A janela que cada candidato lê, em semanas. É a defasagem sazonal do pacote: a
# mesma unidade de tempo que o naive sazonal usa para copiar a semana do ano
# passado, para que os quatro candidatos e os baselines leiam a mesma extensão de
# história.
LOOKBACK = SEASONAL_LAG

# As três faixas que entram na sequência, na ordem em que entram. A primeira é a
# série padronizada; as duas seguintes são o calendário, que a rede não tem como
# deduzir da série.
SEQUENCE_CHANNELS = ("z_cases", "sin_week", "cos_week")

# Piso do desvio. Uma unidade sem nenhum caso nas semanas de treino tem desvio
# zero, e dividir por ele produz infinito em vez de erro. O piso mantém a série
# constante em zero na escala padronizada, que é o que ela é.
MIN_SCALE_SD = 1e-3


class PoolShapeError(ValueError):
    """O painel empilhado não tem as semanas que prometeu."""


@dataclass(frozen=True)
class Pool:
    """O painel agrupado, já na forma que todo candidato lê.

    `cases` guarda os casos brutos, que é o que a métrica pontua. `log_cases` é
    o log de um mais os casos, e existe porque a escala entre a maior e a menor
    unidade passa de três mil vezes: sem o log, a padronização de Roraima seria
    dominada por São Paulo.
    """

    weeks: tuple[dt.date, ...]
    units: tuple[str, ...]
    region_of: tuple[int, ...]
    cases: np.ndarray  # (n_units, n_weeks) casos brutos
    log_cases: np.ndarray  # (n_units, n_weeks) log1p dos casos

    @property
    def n_units(self) -> int:
        return len(self.units)

    @property
    def n_weeks(self) -> int:
        return len(self.weeks)

    def unit_index(self, unit: str) -> int:
        try:
            return self.units.index(unit)
        except ValueError:
            raise KeyError(
                f"unit {unit!r} is not in the pool; it holds {list(self.units)}."
            ) from None


@dataclass(frozen=True)
class Batch:
    """Um conjunto de linhas na forma que os candidatos consomem.

    `seq` é a janela de leitura, `cats` os dois identificadores e `nums` o
    calendário da semana-alvo. `target_z` está na escala padronizada, que é a
    escala em que o ajuste acontece; `target_cases` é o mesmo alvo em casos, que
    é onde a métrica é lida.
    """

    seq: np.ndarray  # (n, LOOKBACK, 3) float32
    cats: np.ndarray  # (n, 2) int64: unidade, região
    nums: np.ndarray  # (n, 2) float32: seno e cosseno da semana-alvo
    target_z: np.ndarray  # (n,) float32
    target_cases: np.ndarray  # (n,) float64
    unit: np.ndarray  # (n,) int64: índice da unidade de cada linha
    weeks: tuple[dt.date, ...]  # (n,) a semana-alvo de cada linha

    @property
    def height(self) -> int:
        return int(self.seq.shape[0])


def load_pool(
    cases_path: str,
    from_year: int | None = FIRST_COMPLETE_YEAR,
    to_year: int | None = None,
    fu_path: str | None = None,
) -> Pool:
    """O Brasil e as 27 unidades federativas numa matriz só.

    O painel nacional e o painel por estado saem da mesma função que o resto do
    pacote usa, e as duas semanas têm de coincidir. Elas coincidem porque as duas
    são construídas sobre o mesmo calendário contínuo, mas coincidir por
    construção não é o mesmo que ser conferido, e uma divergência aqui deslocaria
    toda posição depois dela em silêncio.
    """
    national = load_target(cases_path, from_year, to_year)
    states = load_target(cases_path, from_year, to_year, by_state=True, fu_path=fu_path)

    weeks = tuple(national[EW].to_list())
    if tuple(states[EW].unique().sort().to_list()) != weeks:
        raise PoolShapeError(
            "The national and by-state panels do not cover the same weeks, so "
            "stacking them would misalign every series after the first gap."
        )

    regions = _region_table(fu_path)
    lookup = pl.DataFrame(
        {STATE_ABBREV: list(regions), "region": list(regions.values())}
    )
    states = states.join(lookup, on=STATE_ABBREV, how="left")
    unknown = states.filter(pl.col("region").is_null())[STATE_ABBREV].unique().to_list()
    if unknown:
        raise PoolShapeError(
            f"{len(unknown)} federative unit(s) have no region in the reference "
            f"table: {', '.join(sorted(unknown))}."
        )

    units = (NATIONAL, *sorted(regions))
    cases = np.empty((len(units), len(weeks)), dtype=np.float64)
    cases[0] = national.sort(EW)[CASES].to_numpy()
    for position, unit in enumerate(units[1:], start=1):
        rows = states.filter(pl.col(STATE_ABBREV) == unit).sort(EW)
        if rows.height != len(weeks):
            raise PoolShapeError(
                f"{unit} has {rows.height} weeks against {len(weeks)} in the "
                "national panel."
            )
        cases[position] = rows[CASES].to_numpy()

    region_of = (REGION_LEVELS.index(NATIONAL),) + tuple(
        REGION_LEVELS.index(regions[unit]) for unit in units[1:]
    )

    return Pool(
        weeks=weeks,
        units=units,
        region_of=region_of,
        cases=cases,
        log_cases=np.log1p(cases),
    )


def _region_table(fu_path: str | None) -> dict[str, str]:
    """Abreviatura da unidade para região, da tabela de referência comum."""
    if fu_path is None:
        from ..config import load_config

        fu_path = load_config().reference("federative_units")
    table = pl.read_csv(fu_path)
    found = set(table["REGION"].to_list())
    declared = set(REGION_LEVELS) - {NATIONAL}
    if found != declared:
        raise PoolShapeError(
            f"The reference table carries regions {sorted(found)} against the "
            f"{sorted(declared)} this module declares. The region codes are read "
            "from the table and mapped here by hand, so a change in one without "
            "the other would renumber the series silently."
        )
    return dict(zip(table["ABBREVIATION"].to_list(), table["REGION"].to_list()))


def scales_at(pool: Pool, origin_index: int) -> tuple[np.ndarray, np.ndarray]:
    """Média e desvio por série, calculados só com o que a origem podia ver.

    A origem `i` lê as semanas de posição `0..i`, inclusive. Nada depois disso
    entra na conta, e é essa restrição que o teste de vazamento verifica: mudar
    qualquer semana posterior a `i` não pode mudar o que esta função devolve.

    O desvio é o populacional, não o amostral. A escolha não muda nada de
    substancial em 400 semanas, e a razão de estar declarada é que as duas
    convenções existem lado a lado em bibliotecas diferentes e um leitor que
    recompute deve chegar ao mesmo número.
    """
    if not 0 <= origin_index < pool.n_weeks:
        raise IndexError(
            f"origin index {origin_index} is outside the pool, which holds "
            f"{pool.n_weeks} weeks."
        )
    window = pool.log_cases[:, : origin_index + 1]
    mean = window.mean(axis=1)
    sd = np.maximum(window.std(axis=1), MIN_SCALE_SD)
    return mean, sd


def target_windows(pool: Pool, origin_index: int, horizon: int) -> Batch:
    """As 28 linhas que a origem prevê: uma por série, todas para a mesma semana.

    Cada linha lê a janela que termina na própria origem, então nenhuma delas
    toca uma semana que a origem ainda não viu.
    """
    first_week = origin_index - LOOKBACK + 1
    if first_week < 0:
        raise ValueError(
            f"origin index {origin_index} leaves {origin_index + 1} weeks of "
            f"history, fewer than the {LOOKBACK}-week window every candidate reads."
        )
    target_week = origin_index + horizon
    if target_week >= pool.n_weeks:
        raise ValueError(
            f"origin index {origin_index} at horizon {horizon} reaches week "
            f"{target_week}, past the {pool.n_weeks - 1} the pool holds."
        )
    return _assemble(
        pool, origin_index, [origin_index], horizon, fixed_target_week=target_week
    )


def training_windows(pool: Pool, origin_index: int, horizon: int) -> Batch:
    """As linhas de treino da origem: um par (unidade, semana) por linha.

    A semana de origem `j` de uma linha vai da primeira janela completa até
    `origin_index - horizon`, para que o alvo `j + horizon` já tenha acontecido
    quando a origem chega. Um alvo que ainda não ocorreu não pode estar no treino
    que decide a previsão daquela origem.
    """
    first = LOOKBACK - 1
    last = origin_index - horizon
    if last < first:
        raise ValueError(
            f"origin index {origin_index} at horizon {horizon} leaves "
            f"{max(last - first + 1, 0)} weeks to train on, and a candidate needs "
            f"at least one window behind the {LOOKBACK}-week lookback."
        )
    return _assemble(pool, origin_index, list(range(first, last + 1)), horizon)


def _assemble(
    pool: Pool,
    origin_index: int,
    origin_weeks: list[int],
    horizon: int,
    fixed_target_week: int | None = None,
) -> Batch:
    """Monta o lote de uma origem, com a escala daquela origem.

    `origin_weeks` são as semanas em que a janela de leitura fecha. Com
    `fixed_target_week`, todas as linhas preveem aquela semana, uma por unidade —
    é o caso da previsão. Sem ele, a semana-alvo de uma linha é `j + horizon`,
    que é o caso do treino.

    A ordem das linhas é unidade maior, semana menor, e as três grandezas que
    saem daqui (sequência, identificadores e alvo) são montadas nessa mesma
    ordem para que a linha `k` de uma seja a linha `k` das outras.
    """
    mean, sd = scales_at(pool, origin_index)
    z = (pool.log_cases - mean[:, None]) / sd[:, None]

    jw = np.asarray(origin_weeks, dtype=np.int64)
    offsets = np.arange(-(LOOKBACK - 1), 1, dtype=np.int64)
    window_index = jw[:, None] + offsets[None, :]  # (n_j, LOOKBACK)

    n_j = jw.size
    n_units = pool.n_units
    sin_all, cos_all = _calendar(pool.weeks)

    seq_z = z[:, window_index]  # (n_units, n_j, LOOKBACK)
    channels = np.stack(
        [
            seq_z,
            np.tile(sin_all[window_index], (n_units, 1, 1)),
            np.tile(cos_all[window_index], (n_units, 1, 1)),
        ],
        axis=-1,
    )
    seq = np.ascontiguousarray(
        channels.reshape(n_units * n_j, LOOKBACK, len(SEQUENCE_CHANNELS)),
        dtype=np.float32,
    )

    if fixed_target_week is None:
        target = jw + horizon
    else:
        target = np.full(n_j, fixed_target_week, dtype=np.int64)
    target_of_row = np.tile(target, n_units)

    unit_of_row = np.repeat(np.arange(n_units, dtype=np.int64), n_j)
    cats = np.stack(
        [unit_of_row, np.asarray(pool.region_of, dtype=np.int64)[unit_of_row]], axis=1
    )

    return Batch(
        seq=seq,
        cats=cats,
        nums=np.stack(
            [sin_all[target_of_row], cos_all[target_of_row]], axis=1
        ).astype(np.float32),
        target_z=z[unit_of_row, target_of_row].astype(np.float32),
        target_cases=pool.cases[unit_of_row, target_of_row],
        unit=unit_of_row,
        weeks=tuple(pool.weeks[i] for i in target_of_row),
    )


def _calendar(weeks: tuple[dt.date, ...]) -> tuple[np.ndarray, np.ndarray]:
    """A semana do ano em seno e cosseno.

    O dia do ano é dividido pelo comprimento tropical do ano e não por 52, para
    que a codificação não acumule erro ao longo das séries longas. Seno e cosseno
    juntos, e não o número da semana, porque a semana 52 e a semana 1 são
    vizinhas e um modelo que lê o número bruto vê nelas os dois extremos da reta.
    """
    ordinal = np.array([week.timetuple().tm_yday for week in weeks], dtype=np.float64)
    theta = 2.0 * np.pi * (ordinal - 1.0) / 365.25
    return np.sin(theta), np.cos(theta)
