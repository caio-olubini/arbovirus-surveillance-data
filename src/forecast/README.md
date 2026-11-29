# Forecast evaluation

The **ruler**. Everything the article claims is a difference between two numbers
produced here, so the harness is written before any model exists: protocol 00
puts the naive baselines first precisely because the number a text
representation has to beat is the one *without* any news in it, and that number
has to exist before a representation can be compared against it.

This package is the third sibling of `collection/` (which fetches) and
`pipeline/` (which transforms). It downloads nothing and reshapes nothing; it
consumes the case table those two build.

| Stage | Entry point | Status |
|---|---|---|
| Target panel | `load_target` | **complete** |
| Target panel per state | `load_target(by_state=True)` | **complete** |
| Rolling origin | `rolling_origin` | **complete** |
| Naive baselines | `python -m src.forecast` | **complete** |
| Point metrics | `mae`, `rmse`, `mape` | **complete** |
| Quantile grid | `spec.QUANTILE_LEVELS` | **complete** |
| Distributional metrics | `wis`, `coverage`, `interval_width` | **complete** |
| Naive distributions | `predictive_quantiles` | **complete** |
| Score window | `evaluate(score_from=…)` | **complete** |
| Run record | `setup_record`, `write_record` | **complete** |
| Order pilot | `choose_order` | **implemented** |
| `sarima` | `--baselines sarima` | **implemented** |
| `sarimax_trends` | `--baselines sarimax_trends` | **implemented** |
| `trends_only` | `--baselines trends_only` | **implemented** |
| "No text" model (SINAN + GT + ERA5) | — | next |

```bash
uv run python -m src.forecast --out data/forecast
```

The command prints both tables and writes five files into `--out`:
`dengue_br_h1_predictions.parquet` (one row per scored week),
`..._metrics.parquet` (the summary), `..._quantiles.parquet` (one row per scored
week *per quantile level*), `..._intervals.parquet` (one row per central band)
and `..._run.json` (the setup). The record exists because the summary does not
defend itself: read it six months later and it cannot say whether the history
was 104 weeks or 200, and the difference between those two is not small. It
carries no date or time, so two runs of the same command write the same bytes —
a record that differs means a flag differed.

The command has since grown a sixth file and two flags. `..._outcomes.parquet`
holds one row per baseline with four counts — origins attempted, declined,
failed, and fits that stopped without converging (§4). It is not a per-origin
log: the row says how many origins a baseline *did not* score, and it is what
makes a metrics row readable, because each metrics row is a mean over however
many weeks survived those counts, and a mean over an unknown count is not a
number.

| Flag | What it does |
|---|---|
| `--baselines NAME…` | Which models to score. Any of `persistence`, `seasonal_naive`, `sarima`, `sarimax_trends`, `trends_only`, or `all`. Default: the two naives, which read nothing but the case series and finish in seconds. |
| `--trends PATH` | The weekly Google Trends parquet. Read only when a chosen baseline uses it, so a naive-only run never depends on a file it does not touch. Default: the path in `config.yml`. |
| `--order-pilot` | A mode of its own, not a step of a run: it fits the twenty candidate orders once, over the weeks up to `ORDER_PILOT_LAST_WEEK`, prints the AICc table and writes `dengue_br_h1_order_pilot.parquet`. It scores nothing, reads no search series, and takes about twenty minutes. This is the run that froze `SARIMA_ORDER` (§4). |

The two runs are not the same measurement and their tables are not comparable
line to line: `--baselines all` fits a SARIMA at every origin and takes hours,
and the search-bearing models are measured on fewer weeks than the others
because search history starts in 2020.

The pilot writes its own file, so a directory that has been through both commands
holds seven: the six above plus `dengue_br_h1_order_pilot.parquet`. The ceiling
is not a flag, so only one pilot table exists at a time — the numbers from the
run at the library's default ceiling are quoted in §4, which is where they matter.

---

## 1. The first number

Brazil, all ages, suspected dengue, **1 week ahead**, first forecast after 104
weeks (two years) of history. 661 weeks from 2014-01-05 to 2026-08-30,
19,039,254 cases; 557 scored week-forecasts per baseline.

| Baseline | MAE (cases/week) | RMSE | MAPE |
|---|---|---|---|
| persistence (last observed week) | **4,047** | 9,716 | 13.3% |
| seasonal naive (same week last year) | 30,714 | 70,080 | 119.8% |

**Two windows, and the paper scores 157 weeks of them.** Google Trends is frozen
through 2024-12-29 and starts 2020-01-26, so the feature sets that use search only
exist where the four sources overlap: 2022-01-02 to 2024-12-29, **157 scored
weeks** — and 154 for the search-bearing sets, which need 104 weeks of search
history behind them. On that window the bar is a different number, and it is the
one the paper reports:

| Baseline | MAE (cases/week) | RMSE | MAPE |
|---|---|---|---|
| persistence (last observed week) | **9,022** | 17,257 | 16.3% |
| seasonal naive (same week last year) | 39,552 | 88,857 | 42.1% |

Persistence is 2.1× worse on the paper window than on the 2016–2024 window and
2.2× worse than on the default panel, because 2024 — the record year — is inside
it. Both long windows are declared robustness: quoting 4,047 as "the bar" makes
the problem look easier than it is.

There are three windows, and they are told apart by two flags, never by eye:

| Window | Command | Scored weeks | Persistence MAE | Seasonal naive MAE |
|---|---|---|---|---|
| Panel to 2026 (default) | — | 557 | 4,047 | 30,714 |
| Long, 2016–2024 | `--to-year 2024` | 470 | 4,358 | 23,618 |
| Paper, 2022-01-02 to 2024-12-29 | `--to-year 2024 --score-from 2022` | 157 | **9,022** | 39,552 |

The 557-week row is the default because it uses every week the case table holds;
protocol 00 calls the 470-week row "the long window" and quotes it beside the
paper window. `--score-from` alone does not give the paper window — the panel
still runs to 2026 and the scored weeks come out at 244. Both flags are needed,
and the record file captures them.

**Persistence is the real bar, not the seasonal naive.** Copying last year is
7.6× worse than copying last week on the default panel, 5.4× on the 2016–2024
window and 4.4× on the paper window, because dengue in Brazil moves by multiples
between years — 2024 averaged 125,779 cases/week against 32,001 in 2023. The
seasonal naive predicts the previous season's level into a year that has nothing
to do with it. Any later claim of the form "our model beats the naive baseline"
has to say *which* naive *and on which window*, and the honest answer is
persistence on the paper window.

The number is robust to the two things that could have manufactured it:

- Dropping the 2024 epidemic year: persistence 2,614, seasonal 24,105 — the gap
  survives, it is not one year's artefact.
- Dropping the final, incomplete week: 4,046 against 4,047 — no effect.

Where persistence actually hurts is the epidemic take-off, which is the whole
point of the exercise: its five worst weeks of the year are weeks 20, 21, 11, 16
and 19 — May, late May, March — the weeks the curve is climbing.

## 2. The shared contract

**Target.** `pipeline.sinan.cases.weekly_cases` — every notification minus the
ones ruled out after investigation, summed to the epi week of **symptom onset**.
One function, called here, so no braço can quietly predict a different curve.
The docstring in that module records what happened when three notebooks each had
their own definition: series differing by up to 42% of their total.

**Gap-free calendar.** `load_target` rebuilds the calendar as a continuous
weekly range and **raises** if any week between the first and the last is
missing. This is not defensiveness. The evaluation indexes the series by
position, so a missing week shifts every later position by one and the seasonal
lag silently reads 51 or 53 weeks back. A loud failure is the only safe
behaviour. 2013 in the SINAN file is exactly this case — present, with three
weeks missing — so the panel starts in 2014.

**Rolling origin.** `rolling_origin` yields each origin in turn; at origin *i* a
model may read the series up to position *i* and nothing after it. A single
holdout at the end would let a model be tuned on the period it is scored on, and
would hide instability — a method that works in 2021 and fails in 2024 would get
one averaged number and no warning. Origins whose horizon would run past the end
of the panel are dropped, not scored short.

## 3. The distribution behind the number

The naive baselines report one number per week. To score them on a distributional
metric they need a spread, and the spread is not invented: each baseline has made
its own h-step-ahead errors before, and the empirical distribution of those errors
is the uncertainty it has shown. Every quantile comes from that sample and from
nothing else.

**Only the past.** At origin *i* the sample holds the errors whose target week had
already happened by *i* — the error made at position *t* for step *s* is known at
that origin only when `t + s <= i`. An error the baseline could not have observed
is not in the sample that scores it.

**One history per step.** A forecast is wrong by more at step 4 than at step 1, so
each step carries its own error sample; a single spread for the whole horizon
would report the easier step's uncertainty at the harder one.

**104 errors before scoring, and below that the week is skipped.** Two seasons,
which is what `MIN_ERROR_SAMPLE` fixes. Persistence reaches 103 errors by its first
origin, so its distributions begin one week later; the seasonal naive has 52 there
and begins later still. Inside the paper's window both are far above the sample
floor and it changes nothing — on the default panel to 2026 it trims the first
weeks, and `n_quantile` carries the count so the trimming is visible. A week that
does not reach the sample floor leaves the probabilistic tables and stays in the
point ones; it does not receive a quantile read off five observations.

**The point forecast is the centre of the distribution.** The errors are centred on
their own median before being added back, so the MAE and the WIS on the same line
score the same forecast. The baseline's bias stays where it is measured, in the
MAE.

### The quantile grid

Seven levels, 0.025 to 0.975 — three central intervals: 50%, 80% and 95%. The
subset comes from the COVID-19 Forecast Hub, which asks for it on incident cases.
The most extreme level is the second of eighty ordered observations and the error
samples run in the hundreds, so a wider grid would put weight on tails the sample
cannot support.

Quantiles are Hyndman & Fan's type 7, by linear interpolation — the definition
numpy, R and pandas call the default, so a reader recomputing one gets the number
printed here. Polars is the exception worth naming: `pl.Series.quantile` without an
argument interpolates to the nearest order statistic and returns a different value.

**One probabilistic number, not two.** On this symmetric grid the weighted interval
score is twice the mean pinball loss over the grid, which is the discretised CRPS
(Bracher et al. 2021). The paper therefore reports WIS, with the coverage and the
width of each central band beside it.

**The WIS is in cases and it is not on the MAE's scale.** The sum is divided by
`K + 1/2` before it is reported, where K is the number of intervals, so a WIS below
the MAE printed on the same line is not a gain. Read a WIS against another WIS.

### What the two baselines scored on the paper window

157 weeks, h=1, Brazil:

| Baseline | MAE | WIS | 50% band | 80% band | 95% band |
|---|---|---|---|---|---|
| persistence | 9,022 | 7,224 | 0.32 / 1,736 | 0.60 / 9,280 | 0.78 / 25,209 |
| seasonal naive | 39,552 | 31,890 | 0.50 / 11,139 | 0.77 / 59,940 | 0.87 / 169,523 |

Each band is written as coverage / width, in cases.

Both baselines' bands are narrower than they claim: the 95% band covers 0.78 of the
weeks for persistence and 0.87 for the seasonal naive. The sample behind each
origin holds errors made in quieter weeks, and the scored window contains 2024,
whose errors are larger than most of them. The gap between the coverage a band
claims and the coverage it reaches is read beside the width, and it is part of what
the paper reports.

## 4. The statistical baselines

The two naives are the bar to beat: a model that cannot beat a straight line
through last year is not a finding about the representation. But beating them proves
nothing on its own, because they are easy — the interesting comparison is
between *representations*, and that needs models that read more than the case
series. Three of them exist, and they come as a set rather than as three
separate models:

| Baseline | Reads | What it is for |
|---|---|---|
| `sarima` | cases | The case history alone, with a seasonal autoregressive structure. |
| `sarimax_trends` | cases + search | The same model plus last week's search value. |
| `trends_only` | search | The search alone, with no autoregressive term at all. |

The set answers one question in three parts. `sarimax_trends` minus `sarima` is
what search adds to a history that already knows its own seasonality — and both
use the **same frozen order**, so the difference measures the covariate and not
a specification that moved with it. `trends_only` is the lower end of the
comparison: what search carries by itself, with no help from the past case
counts. A comparison that held only `sarima` and `sarimax_trends` could say
search helped; it could not say whether it helped by carrying information or by
giving the regression a second thing to fit.

**They come from one paper, and one adaptation has to be declared with them.**
They are Xiao et al. 2025's DC, DCGT and GT. That paper scores a **nowcast**: the
target is the current week, reconstructed, with the four most recent weeks
withheld from the training set. Carried to a one-week-ahead target the
specifications survive unchanged and the horizon does not, so what is compared
here is a nowcast family read at a one-week lead. No one-week-ahead number of
that paper is being reproduced. The ablation itself is Koplewitz et al. 2022 and
Wu et al. 2025, both at city scale, from which the two naives of §3 also come.
`sarima` carries a second warrant: Johansson et al. 2019's CDC dengue challenge
required a statistical time-series baseline, and this is that model. That
challenge scored a whole season with a log score and the Brazilian state-level
sprint (Araujo et al. 2026) scores CRPS and the interval score, so the WIS here
follows the forecast-hub convention (Bracher et al. 2021) rather than either. No
published WIS exists for one-week-ahead dengue in Brazil; this run is where that
number starts.

**The covariate is last week's search, never this week's.** The fitted line is
`cases[t] = f(search[t−1])`. The search value of the same week the cases are
notified for is not available at the moment the forecast is made — neither is
that week's case count — so the model reads the week before. This is the single
place where an off-by-one would do no visible harm: nothing raises, the fit just
returns a slightly better number and no one can say why. The test suite pins the
alignment index by index on a series whose search values are all distinct.

For one week ahead, last week's search value is exactly the covariate of the
forecast week, so no future value has to be invented. For longer horizons the
same value is repeated across steps — a declared transport, not a prediction of
the search series, and the baseline is declined rather than run if the last
observed week has no search value at all. Inventing one would be worse than
declining.

**The order is chosen once, before the scored window, and frozen.** R's
`auto.arima()`, which the published dengue-forecasting line calls, has no Python
equivalent, and a search repeated at every origin would let the model's
specification drift inside the window being scored: a bad week could come from a
bad order and nothing in the result would say which. So a grid of twenty
candidate orders is fitted once on the 417 weeks up to 2021-12-26 — before the
first scored week of the paper window — and the winner is written into `spec.py`.
`choose_order` prints the AICc table, so the choice can be checked rather than
trusted, and it reports convergence beside the AICc: a fit that stopped at the
iteration ceiling still returns parameters and an AICc, and that number is not
one the converged candidates can be ranked against.

**The order was not obvious, and the table depends on the ceiling it ran
under.** The order was frozen from a run at statsmodels' default of 50
iterations, where the AICc minimum *is* the frozen `(1,1,0)(1,1,1,52)` at 6912.2
and the runner-up `(1,1,1)(1,1,1,52)` stops at the ceiling 0.8 above it — so its
AICc was not a number the leader could be ranked against. At `SARIMA_MAXITER =
200`, the ceiling the scoring run uses, the eight candidates that had stopped
converge and improve by 0.01 to 20.5 of AICc, and the runner-up converges to
6911.9 — **0.3 below** the frozen order. The frozen order's own AICc does not
move between the two ceilings, because it had already converged at 50.

So the order frozen in `spec.py` is not the AICc minimum of the table the
scoring run produces, and the reason on record — convergence — no longer
separates the two candidates. What the freeze rests on at that ceiling: 0.3 AICc
over 417 weeks is below the resolution at which AICc distinguishes two
specifications, and `(1,1,0)` carries one parameter fewer. A reader citing these
numbers should state the order: a different pilot window could move the choice
and the result would move a little with it.

**These three carry their own distribution.** The naive baselines reconstruct
theirs from the errors they have already made (§3), which works only because
they are not fitted — the error a naive would have made three weeks ago is
exactly what it would err today. A model fitted at each origin has no such
history: the errors it *would* have made in the past do not exist before the
origin happens. So these three emit their own predictive quantiles, a normal
centred on the forecast with the fit's standard error as its spread, and the
point forecast that enters MAE and RMSE is the median of that same call, so the
error table and the coverage table come from one fit and not two.

The normal is a declared choice and not a property of the data: cases are
counts, a normal does not respect the lower bound at zero, and in an outbreak it
understates the upper tail. It is declared here rather than discovered later
because the alternative was unavailable, not because it is right.

**Why the search-bearing models are measured on fewer weeks.** Google Trends
starts 2020-01-26 and the case series starts 2014-01-05, so there are only 104
paired weeks by the start of 2022 and no more exist before then. Both
search-bearing baselines require those 104 paired weeks before they will fit —
two full seasons, the same history minimum the case series uses — which puts
their first forecast in early 2022. `sarima` and the two naives can start
earlier. The
per-baseline week counts are in `outcomes`, and the notebook puts every model on
the common window before comparing them, because a mean over 157 weeks and a
mean over 180 are not two numbers that can be subtracted.

### What the five scored on the paper window

Common window: the 153 weeks from 2022-01-30 to 2024-12-29 in which every one
of the five has a forecast, h=1, Brazil. The mean week in that window holds
62,683 cases.

| Baseline | MAE | RMSE | WIS | 95% band |
|---|---|---|---|---|
| `sarima` | 6,199 | 13,842 | 4,880 | 0.80 / 18,182 |
| `sarimax_trends` | 6,891 | 14,893 | 5,477 | 0.84 / 24,741 |
| `persistence` | 9,201 | 17,472 | 7,377 | 0.78 / 25,334 |
| `trends_only` | 14,618 | 22,791 | 9,894 | 0.78 / 49,047 |
| `seasonal naive` | 40,432 | 90,006 | 32,601 | 0.86 / 170,340 |

Each band is written as coverage / width, in cases.

Search added to a case history that already knows its seasonality makes the
forecast **worse**: 6,891 against 6,199, eleven per cent of the error without it.
Search on its own errs 2.4 times as much as `sarima`, in the direction Koplewitz
et al. report, where their search-alone model sits around 0.85 relative RMSE in
the long-delay regime, and autoregression dominates at short delays. One week
ahead is a short delay.

The seasonal naive needs saying out loud: it errs 6.5 times more than `sarima`
because 2024 held 6,540,507 cases against 1,696,058 in 2023, a factor of 3.9.
Copying the same week of the previous year meant forecasting about a quarter of
what arrived. A fixed seasonal floor does not survive a year that multiplies the
caseload by four, and this window contains one.

Every band is narrower than it claims. At 95% the best coverage is the seasonal
naive's 0.86 and `sarima` reaches 0.80. `sarimax_trends` covers better than
`sarima`, 0.84 against 0.80, on a band a third wider: that is what the covariate
buys, and it buys it in width rather than in error.

## 5. What is deliberately not here yet

- **News, and the "no text" model.** The paper's question is whether a *text*
  representation earns its place, and nothing here reads text yet. The three
  statistical baselines are the thing news has to beat, not news itself.
- **The target lag.** SINAN's most recent weeks are under-reported and get
  rewritten as notifications arrive — the last observed week here is 3,330 cases
  against ~9,000 the weeks before. It costs the headline number nothing (see
  above), but any *operational* reading has to end the panel well before the
  cliff.
- **Per-state reading.** Protocol 00 now declares UF as robustness beside the BR
  headline (2026-11-20), and the reason is measurable rather than editorial. The
  news feature tables do carry 28 locations — BR and the 27 UF, 2002-02-17 to
  2026-09-13 — but the state rows are a **locative attribution inside a single
  national outlet's corpus**. One article naming three states counts in all three,
  so the state rows hold 7,223 mentions for 4,369 national articles: they do not
  add up to the BR row, which contains every article by construction. BR stays the
  headline; UF is measured and reported beside it.
- **ERA5.** Google Trends enters with `sarimax_trends` and `trends_only` (§4);
  ERA5 does not enter at all yet, and it arrives with the "no text" model. Adding
  it to this set would make the comparison no longer be about search, which is
  the one thing the set isolates.
- **The annual MAPE denominator.** `mape` reports how many weeks it could score
  beside the value. On this series nothing is dropped — the smallest week it had
  to score held 1,341 cases — and the real cost is elsewhere: MAPE ranks weeks by
  relative error, so the
  week it calls worst erred 4,647 cases while the week MAE calls worst erred
  84,739. `evaluate` carries the denominator so a MAPE never travels without its
  base.

## 6. Open decisions this package has to absorb

Recorded in `notes/00-protocolo-comparacao.md`; the values now in force are in
`spec.py`, and every one is a flag on the command above.

| Decision | Now | Why |
|---|---|---|
| Horizon | 1 week headline; 4 weeks declared | Shortest path to a first number and where the naive is hardest to beat. Multi-step is measured as declared robustness, not promised as future work (2026-11-20). |
| Level | raw counts | Log is a modelling choice; it belongs with the model, not the ruler. |
| Geography | BR headline; UF declared | The comparison is honest where news and target share a grain — and the state rows are an attribution, not a partition (§5). |
| Score window | 2022-01-02 to 2024-12-29 | Where all four sources overlap. `--to-year 2024 --score-from 2022` cuts the scored weeks without cutting the training history, so a model still sees 2014 onward. |
| First week | 2014-01-05 | 2013 is incomplete. |
| Min train | 104 weeks | The seasonal baseline needs a full season *behind* the one it copies. |
| Seasonal lag | 52 weeks | Convention, not identity: a year is 52.18 weeks, so the reference week drifts about a day per cycle. |
| Search covariate | lagged one week | The same week's search value is not available when the forecast is made. Nothing raises if this slips (§4). |
| Min paired weeks | 104 | Two full seasons, the same history minimum as the case series. It is what puts the search-bearing models' first forecast in early 2022. |
| SARIMA order | `(1,1,0)(1,1,1,52)`, frozen | Chosen once on 417 weeks before the scored window so the specification cannot drift inside it, and so the two models that share it differ only by the covariate. |
| SARIMA iterations | 200, against statsmodels' 50 | At 50, a probe had three of eight origins stop at the ceiling without converging — and a fit that stops still returns a number, so the default shows up as a slightly worse result rather than an error. |
