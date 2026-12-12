# Forecast evaluation

The forecasts are scored against suspected dengue cases for Brazil, one week ahead,
from a sequence of weekly origins. The target and its calendar, the layout of the
origins, the weeks that are scored and the metrics are fixed before any model
exists, because every result the study reports is a difference between two numbers
this measurement produced.

## Target and calendar

The target is suspected dengue cases, summed to the epidemiological week of
**symptom onset**. A case is a notification that has not been ruled out after
investigation: the probable, plausible and confirmed classifications under the PAHO
clinical case definition, with discarded cases excluded (Borges et al., 2026;
doi:10.1038/s41597-025-06155-6). Symptom onset rather than notification date is the
choice that matters, because notification lags onset by a variable delay and the lag
is itself epidemic-dependent (Bastos et al., 2019; doi:10.1002/sim.8303); counting by
onset puts each case in the week it happened, not the week it was filed.

The weekly calendar is Sunday-anchored, and the series is read by position. It is
rebuilt as a continuous weekly range, and a missing week between the first and the
last raises an error rather than passing quietly. A gap would shift every later
position by one and make a 52-week lag read the wrong week of the previous year. The
series that survives this check begins on 2014-01-05.

| Field | Value |
|---|---|
| Target | suspected dengue cases, Brazil, weekly totals |
| Case included | probable, plausible or confirmed, under the PAHO clinical definition |
| Case excluded | notifications discarded after investigation |
| Week of record | epidemiological week of symptom onset, Sunday-anchored |
| Series start | 2014-01-05 |
| Gap rule | a missing week between the first and the last stops the run |

## Rolling origin

Evaluation is by rolling origin: the forecast is repeated from each successive week,
and at each origin the model is refitted or re-read using only the data available up
to that week (Tashman, 2000; doi:10.1016/s0169-2070(00)00065-0). At origin *i* a
model may read the series up to position *i* and nothing after it. The horizon runs
forward from each origin, and an origin whose horizon would reach past the end of the
panel is dropped rather than scored on a shorter horizon.

The headline horizon is one week. That is the step at which the series is still
almost entirely explained by its own recent past, so it is the step where a new
feature has the least room to move the number. Four weeks is measured and reported
as declared robustness, because studies of dengue forecasting run from one week to
four and beyond, and a design reporting only the first step would be the narrowest
in that literature (Chen and Moraga, 2025; doi:10.1186/s41182-025-00723-7).

A single holdout at the end of the series would be cheaper, and it would let a model
be configured on the period it is scored on. Rolling origin gives one forecast error
per week, in time order, which is the form a comparison between two feature sets
needs. Cross-validation is not used in its place: the study needs the errors in the
order they were made, and whether cross-validation applies to a time series at all
depends on its dependence structure — a question examined in its own right (Bergmeir
and Benítez, 2012; doi:10.1016/j.ins.2011.12.028) rather than a property to be
assumed.

The first forecast is made only after 104 weeks of history, two full years. The
seasonal reference copies a week from a year earlier, so it needs a year of context
behind the week it copies, and the case series has by then been through at least one
complete inter-epidemic trough.

| Setting | Value |
|---|---|
| Origins | one per week, each producing one forecast |
| History read at an origin | the series up to that origin, nothing after it |
| First forecast | after 104 weeks of history |
| Headline horizon | 1 week |
| Reported as robustness | 4 weeks |
| Origin dropped | when its horizon reaches past the end of the panel |

## Which weeks are scored

The scored window is the period over which all four sources coexist. The search index
is frozen and bounded at both ends, so the feature sets that use it exist only where
the case series, the search series, the climate series and the news corpus overlap.
The comparison requires every set to be scored on the same weeks, so that window
applies to the sets that do not use search as well. Three windows are computed, and
each is named wherever its number appears:

| Window | Scored weeks | First scored week | Last scored week |
|---|---|---|---|
| Full panel | 557 | 2016-01-03 | 2026-08-30 |
| Long | 470 | 2016-01-03 | 2024-12-29 |
| Sets without search, on their own | 157 | 2022-01-02 | 2024-12-29 |
| **Reported in the paper** | **153** | **2022-01-30** | **2024-12-29** |

The paper reports the fourth. The sets that use search are bounded by their own
history: a forecast needs 104 pairs of the case and the lagged covariate behind it, and
the 104th pair falls on the last week of training, so their first scored week is
2022-01-30 and they are scored on 153 weeks. The comparison requires every set on the
same weeks, so that shorter window governs the whole grid. The windows differ only in
where the scored weeks begin and end, and the training history is not cut with them, so
a model still reads the series from 2014. That matters for the reading, because the
reported window contains the largest dengue year on record. A number quoted from one of
the two longer windows would come from an easier period, and it would make the task look
simpler than it is.

## Point metrics

Each scored week yields three point errors: mean absolute error, root mean squared
error, and mean absolute percentage error. They answer different questions and can
disagree about which week was worst, because absolute error is dominated by the
largest counts while percentage error is dominated by the smallest. Dengue
forecasting studies report this set, and read it beside the coverage of the
intervals (Chen and Moraga, 2025; doi:10.1186/s41182-025-00723-7).

The percentage error is reported with the number of weeks it could score and the
floor of its denominator. It is infinite or undefined when an observed value is zero
and strongly skewed when one is close to zero, and it penalises positive and
negative errors unequally — which is the documented reason it is read beside the
absolute measures (Hyndman and Koehler, 2006;
doi:10.1016/j.ijforecast.2006.03.001). On this series no week is dropped for a zero
denominator, and the count of scored weeks is carried with the metric.

| Metric | Question it answers | Dominated by | Read with |
|---|---|---|---|
| MAE | average error, in cases | every scored week equally | cases |
| RMSE | average error, large misses weighted more | the largest weeks | cases |
| MAPE | error as a share of the observed count | the smallest weeks | weeks it could score, and the denominator floor |

## Scoring the distribution

A point forecast cannot express how uncertain it is, and the quantity of interest in
an epidemic is the range of plausible futures. A probabilistic forecast is assessed
with a proper scoring rule, one that a forecaster maximises by reporting their true
belief; dengue forecasting studies evaluate probabilistic submissions this way, with
the continuous ranked probability score, the log score and the interval score
(Araujo et al., 2026; doi:10.1073/pnas.2508989123). The guiding principle in the
field is to maximise the sharpness of the predictive distribution subject to
calibration, where calibration is the agreement between the forecast distribution and
the values that materialise, and sharpness is the concentration of that distribution
(Gneiting and Raftery, 2007; doi:10.1198/016214506000001437). Both are read on every
result, because a narrow interval that misses its weeks and a wide one that covers
all of them are equally uninformative.

### The quantile grid

Forecasts are issued as predictive quantiles on a fixed grid of seven levels, which
define three central intervals. The grid is the one the COVID-19 Forecast Hub
collected for case forecasts, against twenty-three levels for deaths and
hospitalisations (Cramer et al., 2022; doi:10.1038/s41597-022-01517-w), so it is a
convention a reader of that literature will recognise rather than a reduction made
for this series. The upper limit is set by the sample that has to support it: the
most extreme level is 0.025, the second of eighty ordered observations, and a denser
grid would put weight on tails the data cannot resolve.

Quantiles are read by the type-7 definition, linear interpolation between order
statistics, which is the default in the numerical and statistical packages most
readers would use to recompute one (Hyndman and Fan, 1996;
doi:10.1080/00031305.1996.10473566). The definition is named because the alternatives
differ on small samples, and a reader recomputing an interval should arrive at the
number that was reported.

| Level | Interval it bounds | Coverage claimed |
|---|---|---|
| 0.025 – 0.975 | 95% central | 95% |
| 0.10 – 0.90 | 80% central | 80% |
| 0.25 – 0.75 | 50% central | 50% |
| 0.50 | the median, which is the point forecast | — |

### The weighted interval score

Distributional accuracy is summarised by the weighted interval score. For a central
interval at level 1 − α bounded by the predictive quantiles *l* and *u*, the interval
score is the width of the interval plus a penalty of 2/α per unit by which the
observation falls outside it:

    IS(α) = (u − l)                        if l ≤ y ≤ u
    IS(α) = (u − l) + (2/α)(l − y)         if y < l
    IS(α) = (u − l) + (2/α)(y − u)         if y > u

The weighted interval score averages that over the intervals on the grid, together
with the absolute error of the predictive median, and divides by K + ½, where K is
the number of intervals:

    WIS = [ ½·|y − m| + Σ (α_k / 2) · IS(α_k) ] / (K + ½)

The score is proper, and it separates into a term for the average interval width and
terms for over- and under-prediction. On a symmetric grid it equals twice the mean
pinball loss over the levels, and that equality is exact. Its relation to the
continuous ranked probability score is not exact: the score approaches the CRPS as
the grid grows large and evenly spaced, and this grid has three intervals at
unevenly spaced levels, so the result is read as an interval score and not as an
estimate of the CRPS (Bracher et al., 2021; doi:10.1371/journal.pcbi.1008618). The
study reports that one probabilistic number, with the coverage and the width of each
central interval beside it.

The score is in cases, on the same scale as the observations, but it is not
comparable with the mean absolute error printed beside it: it carries the interval
widths and the penalties as well as the error of the median. A weighted interval
score is read against another weighted interval score.

| Component | Weight | Contributes |
|---|---|---|
| Median absolute error | 0.50 | where the point forecast landed |
| 50% interval | 0.25 | sharpness at the centre |
| 80% interval | 0.10 | sharpness further out |
| 95% interval | 0.025 | sharpness in the tail |
| Sum of the weights | 0.875 | divided by K + ½ = 3.5 to give the score |

### Where the intervals come from

Two reference forecasts are scored: persistence, which carries the last observed week
forward, and a seasonal naive, which carries the same week of the previous year
forward. Both produce a single number per week and no distribution, so their spread
is not assumed. Each has made its own one-step errors before, and the empirical
distribution of those past errors, added back to the current point forecast, is the
uncertainty it has demonstrated. This is how the COVID-19 Forecast Hub built the
baseline it scored every team against: a point forecast at the most recent observed
value, with a distribution from differences in previous observations (Cramer et al.,
2022; doi:10.1038/s41597-022-01517-w).

Three rules govern that sample. It holds only errors the method could have observed:
an error made for a target week that had not yet happened at the origin is not in the
sample that scores it. Each horizon step carries its own error history, because a
forecast is wrong by more further out and a single spread would report the easier
step's uncertainty at the harder one. And a distribution is scored only once the
method has accumulated 104 past errors at that step; below that floor the week keeps
its point metrics and leaves the distributional tables, and the count of errors
actually used is reported so the trimming is visible.

The point forecast sits at the centre of its own distribution, so the point and
distributional metrics on one line score the same forecast. Any bias the method has
stays where it is measured, in the absolute error.

| Rule | What it fixes |
|---|---|
| Past-only sample | only errors the method could have observed at that origin |
| One history per step | each horizon step carries its own error sample |
| 104-error floor | a distribution is scored only after that many past errors at the step |
| Centred errors | the point forecast stays the median of its own distribution |

### Reading the intervals

Beside the score, each central interval is reported with its empirical coverage and
its width. Coverage is the fraction of scored weeks for which the observation fell
inside the interval, read against the coverage the interval claims; width is reported
in cases. Comparing the two is a calibration check, and a forecast whose 95% interval
covers markedly fewer than 95% of its weeks is overconfident whatever its score
(Gneiting et al., 2007; doi:10.1111/j.1467-9868.2007.00587.x; Gneiting and Katzfuss,
2014; doi:10.1146/annurev-statistics-062713-085831). Coverage and width are read as a
pair, because either one alone can be improved by sacrificing the other.

A model that emits its own predictive distribution is scored on the same grid and
with the same normalisation, so its intervals and the reconstructed ones are read on
one scale.

| Quantity | Reads as | Read against |
|---|---|---|
| Coverage | the share of scored weeks the observation fell inside | the coverage the interval claims |
| Width | the interval's size, in cases | the width another model reports for the same interval |

## Comparing feature sets

The study reads four accumulated sets of features, one model at a time, and each
result it reports comes from comparing two of them. The comparison is paired by week:
at each scored week both sets are read against the same observation, and the gain is
estimated from the paired differences rather than from two separate averages. Pairing
keeps the epidemic's own rise and fall out of the comparison. The reported window
contains a year that multiplied the caseload by four, so an unpaired difference
between two averages would be mostly the season.

The sets accumulate. The first holds lags and seasonal terms of the target alone; the
second adds climate, the third adds search, and the fourth adds text. A difference
between two consecutive sets therefore measures what the added block contributes, and
nothing else varies between them: the same model, the same weeks, the same metrics.
Each set is read twice, once by a simple model and once by a sequential one. The
second model type is a replication and not a second question: it shows whether a gain
survives a different inductive bias, and the study does not compare the two types
against each other or name one of them better.

Eight comparisons are declared before any of them is measured, in two families. The
primary family holds two, the text set against the ensemble of the sets that do not
use text, one comparison per model type. That is the question the study asks, and it
is the harder of the two comparisons the text set faces, because at a one-week
horizon the average of several models is a difficult forecast to beat (Johansson et
al., 2019; doi:10.1073/pnas.1909865116; Wu et al., 2025;
doi:10.1073/pnas.2422335122). The secondary family holds the remaining six, the three
gains between consecutive sets, each read under both model types. The correction for
multiple comparisons is applied within each family, so that the two comparisons the
study is built on are not charged for the six that follow them.

A gain is reported with its uncertainty, over the weeks on which it was measured. A
gain that appears under one model type and not the other is reported as it stands:
agreement between the two types is evidence that the gain belongs to the feature and
not to the model, and it is not a condition the gain has to meet. No gain is discarded
for being small. A gain indistinguishable from zero is a result, and it is reported as
one.

## Leakage

No document published after a forecast origin enters that origin's features, and no
target week after the origin is read. Text encoders are frozen at a pinned revision
and their pretraining cutoff is recorded, because a corpus that runs into the present
can contain outcomes the encoder already saw. Reporting delay is the remaining
channel: the case series for recent weeks is incomplete and is rewritten as
notifications arrive (Bastos et al., 2019; doi:10.1002/sim.8303), so the most recent
observed week understates its own total. This study forecasts cases by symptom onset
one week ahead and does not correct for maturity; the gap between that and a nowcast
with a maturity cutoff is stated where the two are compared (Pollett et al., 2021;
doi:10.1371/journal.pmed.1003793).

| Channel | Rule |
|---|---|
| Documents | nothing published after an origin enters that origin's features |
| Target | no week after the origin is read |
| Text encoders | frozen at a pinned revision, with the pretraining cutoff recorded |
| Reporting delay | not corrected; the most recent observed week understates its own total |

## The run record

Each run writes the scored weeks, the summary metrics, the per-level quantiles, the
per-interval coverages and widths, and a record of the setup: the horizon, the
minimum training history, the seasonal lag, the scored window, the quantile grid, the
error-sample floor and the target definition.

Read months later, a table of scores cannot say whether the training history was 104
weeks or 200, and the difference between those two is not small. The record carries
that, and it carries no timestamp: two runs of the same configuration produce
identical bytes, so a record that differs means a setting differed. Making the
evaluation reproducible from its own output is what the reporting guideline asks of
the evaluation step (Pollett et al., 2021; doi:10.1371/journal.pmed.1003793).

| Written | Contents |
|---|---|
| Results | scored weeks, summary metrics, per-level quantiles, per-interval coverage and width |
| Setup | horizon, minimum training history, seasonal lag, scored window, quantile grid, error-sample floor, target definition |
| Format | identical settings produce identical bytes |
