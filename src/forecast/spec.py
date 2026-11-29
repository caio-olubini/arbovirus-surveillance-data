"""Names and defaults shared by the forecast evaluation.

Everything a later stage might want to vary lives here as data, so that a reader
comparing two result tables can see which knob moved. The values below are the
ones protocol 00 fixed for the first pass — one week ahead, raw counts, Brazil —
and each of them is a flag on `python -m src.forecast`, because every one of them
changes the number.
"""

from __future__ import annotations

# --- column names -----------------------------------------------------------

EW = "ew"
CASES = "case_count"
BASELINE = "baseline"
HORIZON = "horizon"

# --- evaluation defaults ----------------------------------------------------

# One week ahead. Protocol 00 leaves the horizon open between 1 and 4 weeks;
# 1 is the shortest path to a first number and the one where the naive baseline
# is hardest to beat, so it is the honest place to start. A later run raises it.
DEFAULT_HORIZON = 1

# Two years of history before the first forecast. The seasonal baseline needs a
# full year to look back on, and one year is a single sample of a season: two
# means the first forecast is made with a year of context behind the one it
# copies. 104 weeks is also the point where the case series has been through at
# least one full inter-epidemic trough.
DEFAULT_MIN_TRAIN = 104

# 52 weeks, the conventional seasonal lag on weekly data. It is a convention and
# not an identity: a year is 52.18 weeks, so a lag of 52 walks backwards through
# the calendar by about a day each cycle. On a series with dengue's seasonality
# that is small enough to accept and large enough to state.
SEASONAL_LAG = 52

# The two baselines every later model has to beat, in the order they are
# reported. Deliberately dumb: if a text representation cannot clear these, the
# representation is not the finding, the baseline is.
BASELINES = ("persistence", "seasonal_naive")

# The statistical baselines protocol 00 adds on top of the two naives, in the
# order they are reported. Kept apart from BASELINES so that the naive-only run
# stays the default: it needs nothing but the case series and finishes in
# seconds, while this set fits a SARIMA at every origin and takes about two
# hours. A table that mixes the two has to say which run it came from.
STATISTICAL_BASELINES = ("sarima", "sarimax_trends", "trends_only")

# The search series the SARIMAX baseline reads, and the only one it reads. One
# topic at the national level rather than an aggregate over topics, because the
# baseline's question is what a search signal adds to the history, and a single
# named series answers it without a second design choice riding along. The `+ busca`
# feature set of protocol 00 is a different construction and is built in a later
# step; until it exists, this baseline's exogenous is this series and the
# notebook says so.
TRENDS_TOPIC = "Dengue"
TRENDS_GEOGRAPHY = "BR"

# How many paired weeks a search-bearing baseline needs before it will fit.
#
# The search series starts in 2020-01-26 and the case series in 2014-01-05, so
# these baselines cannot be trained on the same window as the others: there are
# only 104 paired weeks by the start of 2022 and no more exist before then. This
# floor is two full seasons, the same floor `DEFAULT_MIN_TRAIN` uses on the case
# series, and it is what puts the first search-bearing forecast in early 2022.
#
# The floor is not cosmetic. Fitting a 52-week seasonal term on a stub of paired
# weeks would produce a number that looks like a result and rests on a season and
# a half of differencing. Below the floor the baseline declines the origin, the
# origin is counted in `outcomes`, and the tables say how many weeks each row was
# measured on — because "SARIMAX with search data" and "SARIMA" are then not
# measured on the same number of weeks, and that has to be visible rather than
# averaged away.
TRENDS_MIN_TRAIN = 104

# --- the SARIMA order --------------------------------------------------------
#
# The line picks the order automatically: Xiao (2025) and Chen & Moraga (2025)
# both call R's `auto.arima()` with its default maximal orders. Python has no
# auto.arima, so the search is written out here as a grid that a reader can see,
# and it is run **once** rather than at every origin. Two reasons, and the second
# is the one that decides:
#
#   - Cost. One fit of a seasonal SARIMA on this series takes about 11 seconds.
#     A search at each of the ~470 origins would take hours per model.
#   - Meaning. A per-origin search lets the model's specification drift over the
#     evaluation window, which makes the baseline a moving target: a bad week
#     could come from a bad order rather than from the model, and nothing in the
#     result would say which.
#
# The pilot reads only weeks up to ORDER_PILOT_LAST_WEEK, which is before the
# first scored week of the paper window, so the order is chosen without the
# evaluation data in view. `choose_order` in `baselines.py` is the search; its
# result is frozen into ORDER below and the notebook prints the AICc table so the
# choice can be checked rather than trusted.
ORDER_PILOT_LAST_WEEK = "2021-12-26"

# The candidate orders. d=1 and D=1 are fixed rather than searched: the series is
# a count of cases with a yearly cycle, so one difference of each kind is the
# standard starting point, and searching d and D would mostly re-find them at the
# cost of the fits. What is searched is how many AR and MA terms the differenced
# series needs, at the year and within it.
#
# Each pair is (order, seasonal order) and the seasonal part has three elements,
# the way R's `auto.arima` writes it: the period is SEASONAL_LAG for every
# candidate, so repeating it twenty times would invite a typo that shows up only
# as a slightly worse fit. `choose_order` appends it before handing the pair to
# the library, which needs all four.
ORDER_GRID = (
    ((1, 1, 0), (0, 1, 0)),
    ((0, 1, 1), (0, 1, 0)),
    ((1, 1, 1), (0, 1, 0)),
    ((2, 1, 1), (0, 1, 0)),
    ((1, 1, 2), (0, 1, 0)),
    ((1, 1, 0), (1, 1, 0)),
    ((0, 1, 1), (1, 1, 0)),
    ((1, 1, 1), (1, 1, 0)),
    ((2, 1, 1), (1, 1, 0)),
    ((1, 1, 2), (1, 1, 0)),
    ((1, 1, 0), (0, 1, 1)),
    ((0, 1, 1), (0, 1, 1)),
    ((1, 1, 1), (0, 1, 1)),
    ((2, 1, 1), (0, 1, 1)),
    ((1, 1, 2), (0, 1, 1)),
    ((1, 1, 0), (1, 1, 1)),
    ((0, 1, 1), (1, 1, 1)),
    ((1, 1, 1), (1, 1, 1)),
    ((2, 1, 1), (1, 1, 1)),
    ((1, 1, 2), (1, 1, 1)),
)

# Frozen from the pilot. Both statistical baselines use this order: the seasonal
# and autoregressive structure is a property of the case series, and the pilot
# reads 417 weeks of it up to 2021-12-26, while the search series only begins in
# 2020 and leaves too few seasons to fit a 52-week term against.
#
# The pilot is re-runnable, and its table depends on the ceiling it runs under,
# so both ceilings are recorded here.
#
# At the library default of 50 iterations the grid's AICc minimum is
# (1,1,0)(1,1,1,52) at 6912.2; eight of the twenty candidates stop at the ceiling
# without converging, the runner-up (1,1,1)(1,1,1,52) among them at 0.8 above.
# That is the run this order was frozen from, and the reason on record was
# convergence: an AICc from a fit that stopped at the ceiling is not a number a
# finished fit can be ranked against.
#
# At SARIMA_MAXITER = 200 the same eight candidates converge and improve by 0.01
# to 20.5 AICc. The runner-up converges to 6911.9 and lands 0.3 below the order
# frozen here; the frozen order's own AICc does not move, because it had already
# converged at 50. So at the ceiling now in force the convergence rule no longer
# separates these two candidates, and the AICc minimum is the runner-up.
#
# What the freeze rests on at that ceiling: 0.3 AICc over 417 weeks does not
# distinguish two specifications, and (1,1,0) carries one parameter fewer than
# (1,1,1). A reader citing these numbers should state the order: a different
# pilot window could move the choice, and the result would move a little with it.
SARIMA_ORDER = (1, 1, 0)
SARIMA_SEASONAL_ORDER = (1, 1, 1, 52)

# The search-only baseline is the same regression with no AR and no MA term:
# order zero on both sides, so the fit is a straight line through the lagged
# covariate. Written out here rather than left as literals in the function, so
# that the run record can state the specification of every baseline that ran
# without each of them hard-coding its own description twice.
TRENDS_ONLY_ORDER = (0, 0, 0)
TRENDS_ONLY_SEASONAL_ORDER = (0, 0, 0, 0)

# How many optimiser iterations a fit gets. statsmodels defaults to 50, and on
# this series that is not enough: with s=52 the state space is large, and a probe
# over eight spread-out origins had three of them stop at exactly 50 iterations
# without converging. A fit that stops at the ceiling still returns parameters, an
# AIC and an interval, and nothing raises — so the default shows up as a slightly
# worse number rather than as an error, which is the failure mode worth spending a
# constant to avoid.
#
# 200 is roughly four times the observed need. It is not a claim that every fit
# converges below it; `choose_order` and the run record report convergence
# separately, so an origin that still hits the ceiling is visible rather than
# silently averaged in.
SARIMA_MAXITER = 200

# The first year whose case series is complete. SINAN's 2013 weeks exist only as
# the symptom-onset tail of notifications filed in 2014, so the series starts
# mid-2013 with gaps, and a gap breaks the seasonal lag silently — the 52nd
# point back stops being the same week of the previous year.
FIRST_COMPLETE_YEAR = 2014

# Where the comparison is honest. News is national and the target here is
# national, so there is no spatial mismatch to explain away; per-UF is the
# exploratory reading, and it waits until the national one works. Recorded here
# rather than only in prose so that a saved result carries the level it was
# computed at.
GEOGRAPHY = "BR"

# --- the quantile grid ------------------------------------------------------

# The levels every distributional metric is computed on: seven of them, which is
# three central intervals — 50%, 80%, 95%. The set comes from the COVID-19
# Forecast Hub, which asks for this seven-level subset on the incident-cases
# target while asking for twenty-three on deaths — so it is the field's own
# answer for a series of this kind, not a simplification of ours. The reason to
# prefer it here is the sample: the most extreme level is 0.025, the second of
# eighty ordered observations, and the error samples are in the hundreds, so a
# twenty-three-level grid would put weight on tails the data cannot support.
QUANTILE_LEVELS = (0.025, 0.1, 0.25, 0.5, 0.75, 0.9, 0.975)

# The central intervals reported beside WIS, one row each: the pair of levels
# that bound the interval and the coverage it claims. Written out rather than
# derived, so that what gets reported is readable in one place, and then checked
# against the grid below: a table typed by hand can drift from the grid it
# describes, and the check refuses the drift. Arithmetic would find these three
# pairs as well — `1 - 0.025` is the double that `0.975` is — so the check is not
# there for today's numbers; it is there for the next set somebody types.
CENTRAL_INTERVALS = ((0.025, 0.975, 0.95), (0.1, 0.9, 0.8), (0.25, 0.75, 0.5))

# How many observed h-step errors a predictive distribution needs before it is
# scored. Two full seasons: enough for the widest level on the grid to rest on
# more than a handful of order statistics. The rule bites only at the start of
# the panel — with 104 weeks of training, persistence has 103 errors by its
# first origin and the seasonal naive has 52, so its distributions begin later.
# Inside the paper's scoring window the samples are far above this floor and the
# floor changes nothing; on the default panel to 2026 it trims the first weeks,
# and the run record carries both counts so the difference is visible.
MIN_ERROR_SAMPLE = 104


def _check_grid() -> None:
    """The intervals and the grid must not drift apart."""
    for lower, upper, coverage in CENTRAL_INTERVALS:
        for level in (lower, upper):
            if level not in QUANTILE_LEVELS:
                raise RuntimeError(
                    f"the interval {lower}–{upper} names a level that is not in "
                    f"QUANTILE_LEVELS: {level}"
                )
        # As duas metades do par, e não só a de baixo: um `upper` trocado passa
        # pela checagem de cobertura sempre que o par errado tiver a mesma
        # largura, e aí a faixa pontuada não é a faixa que a tabela nomeia.
        if abs((lower + upper) - 1.0) > 1e-9:
            raise RuntimeError(
                f"the interval {lower}–{upper} is not a central pair: its levels "
                f"must add to 1, and they add to {lower + upper}."
            )
        if abs(coverage - (1.0 - 2.0 * lower)) > 1e-9:
            raise RuntimeError(
                f"the interval {lower}–{upper} claims coverage {coverage}, but its "
                f"levels say {1.0 - 2.0 * lower}."
            )


_check_grid()

