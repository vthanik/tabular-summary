{{signature}}

Each result is one treatment minus the reference, or divided by it: a difference of -5 means that the treatment is 5
lower than the reference in `reference`. A note below the table names every method.

| The row shows | What you can compare |
|---|---|
| A percentage | `"difference (ci)"` in percentage points, `"risk ratio (ci)"`, `"odds ratio (ci)"`, `"standardized difference"` |
| A mean | `"difference (ci)"`, `"standardized difference"`, `"adjusted mean (se)"` with `covariates` or `strata` |
| A median | `"difference (ci)"` or `"median difference (ci)"`: the Hodges-Lehmann estimate |
| A geometric mean | `"mean ratio (ci)"` |
| A rate | `"rate ratio (ci)"`, `"rate difference (ci)"` or `"difference (ci)"` |
| Time to an event | `"hazard ratio (ci)"`, `"difference at 12 (ci)"`, `"median difference (ci)"`, `"q1 difference (ci)"`, `"q3 difference (ci)"`, `"mean time difference to 24 (ci)"`, `"mean time ratio to 24 (ci)"` |
| Every one of them | `"p-value"`, and with subgroups `"interaction p-value"` |

## See also

| | |
|---|---|
| [`Table.add_model`](add_model.md) | Table of a regression model with all its effects |
| [`ts.stat`](../stat.md) | One comparison or test that returns numbers |
| [`plot.forest`](../plot/forest.md) | Draw estimates with their intervals |
| [Compare groups](../../guide/compare.md) | User guide |

## Parameters

`comparisons`
:   What to show, one column for each: `add_comparison("difference (ci)", "p-value", reference="Placebo")`. Times to an
    event are compared in rows below them. The table below the parameters lists the words. In brackets you choose what
    stands beside the estimate:

    - `(ci)`: the 95% confidence interval. `(90% ci)` gives another level, `(wald ci)` another method, and
      `(90% wald ci)` both. [All methods](#methods-of-the-interval).
    - `(se)`: the standard error. A ratio has none.
    - Nothing: the estimate alone.

    The times in `"difference at 12"` and `"mean time difference to 24"` are yours, in the unit of the table.

`reference`
:   The reference, as it stands in the column header, for example `reference="Placebo"`. A list names several references:
    `reference=["Placebo", "5 mg"]`. Without it, a p-value compares all treatments at once. Differences and ratios need it.

`groups`
:   Compares only these treatments with the reference, for example `groups="Xanomeline High Dose"` or a list. The others stay in
    the table without a comparison. Default: all treatments. A column that combines several treatments is compared
    only if you name it here. A total is never compared.

`tests`
:   Another test for the p-value.

    - The name of a test, for example `tests="fisher"`. [All tests](#tests-of-the-p-value).
    - A dictionary with a test for each variable or row label, for example `{"AGE": "wilcoxon", "SEX": "fisher"}`. Rows
      that you do not name keep their default. `False` gives no p-value: `{"SEX": False}`.
    - A function that gets a list with the values of each treatment, without missing values, and returns the p-value.
      For categories it gets a table of counts, with a line for each treatment.
    - Treatments that share subjects, as in a crossover trial, need a paired test: `"paired t test"`,
      `"signed rank"` or `"mcnemar"`. A list names several: `tests=["signed rank", "mcnemar"]`.

    By default, the content of the row decides: the t test for a mean, or the analysis of variance for three or more
    treatments, a rank test if there is a median and no mean, the chi-square test for percentages, an exact test for
    rates, and the log-rank test for the time to an event.

`covariates`
:   Variables to adjust for in a model, for example `covariates=["BASE"]`.

    - Means: a linear model (analysis of covariance).
    - Percentages: a logistic model. The result is an odds ratio.
    - Time to an event: a Cox model. The result is a hazard ratio.
    - Medians and rates: not possible.

    A text variable is a factor. Text that looks like numbers, such as `"701"`, or `"<0.5"` beside `"1.2"`, stops, [as
    in `add_model`](add_model.md#parameters). If it holds classes, name them in `levels` of the table, or give the
    column the type `category`.

    A numeric variable is a number with a linear effect, also if it holds codes such as the
    sites 701 and 702. Its classes come from `levels` of the table: `levels={"SITEID": [701, 702, 703]}`. `"BASE*SEX"`
    adds two variables and their interaction. Default: no covariates.

`strata`
:   Variables for a stratified analysis, for example `strata=["STAGE"]`, usually the stratification factors of the
    randomization. The treatments are compared within each stratum, and the results are combined.

    - Percentages: Mantel-Haenszel, with the Cochran-Mantel-Haenszel test.
    - Means: a linear model with the strata as factors.
    - Ranks: only the p-value, with the van Elteren test.
    - Time to an event: a stratified Cox model and the stratified log-rank test.
    - Rates: not possible.

    Every value is a stratum, so do not use a variable with many values, such as age. A stratum with subjects of one
    treatment only does not count, and a note gives the number of these strata. Default: no strata.

`p_adjust`
:   Corrects the p-values if several treatments are compared with one. It covers the treatments of one row, or all
    p-values of several rows with `across`. The intervals are not corrected. With a single treatment beside `reference` and
    without `across`, there is nothing to correct, so the table stops.

    - `"bonferroni"`, `"holm"`, `"hochberg"`, `"hommel"`, `"sidak"`: control the family-wise error rate.
    - `"fdr"` (Benjamini-Hochberg), `"by"` (Benjamini-Yekutieli): control the false discovery rate.
    - `"dunnett"`: for means, also adjusted means.

    Default: no correction.

`across`
:   Which p-values are corrected together.

    - `"treatments"`: those of one row, one for each treatment that is compared with `reference`. The default.
    - `"rows"`: those of one treatment, over all rows, row groups and subgroups. Use it to correct for the number of
      terms or variables.
    - `"table"`: all p-values of this step in the table, over all rows and all treatments.

    `"rows"` and `"table"` also work without `reference`. Each page of `pages=` is corrected alone. The note says how
    many p-values there are. `"dunnett"` is not possible with them, because it compares the means of one row.

    Interaction p-values and the p-values of another `.add_comparison()` are not part of it. A p-value that cannot be
    calculated does not count.

`each`
:   How many p-values a variable with several categories gets.

    - `"variable"`: one for all categories, beside the label of the variable.
    - `"row"`: one for each category, which is tested against all others.

    By default, a variable of the subject data gets one p-value, and each adverse event its own. The tests of ordered
    categories, `"row means"`, `"wilcoxon"` and `"kruskal-wallis"`, always give one for the whole variable. With
    `tests="mcnemar"`, each row has its own, and `"variable"` tests the whole variable: McNemar for two values, Bowker
    for more. In a table without rows of values, `each` has nothing to choose, so it stops.

## Examples

`adsl` and `adae` come from a public CDISC study with three treatments. `cancer` is a simulated trial with two.

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={"AGE": "Age (years)", "WEIGHTBL": "Weight (kg)", "SEX": "Sex"},
)
cancer = ts.subject_data(
    pd.read_csv("data/cancer_adsl.csv"),
    id="USUBJID",
    by="TRT01P",
    where={"ITTFL": "Y"},
    levels={"TRT01P": ["Chemotherapy", "New drug"]},
    labels={"AGE": "Age (years)", "SEX": "Sex", "STAGE": "Stage"},
)
table = safety.table().add_summary("AGE", stats="mean (sd)").add_count("SEX")
```

### A p-value for all treatments

Without `reference`, each p-value compares all treatments at once. The row decides the test, and the note names it:

```python
table.add_comparison("p-value")
```

### `reference=`: compare with one treatment

Each other treatment gets its own columns, here the difference from placebo and the p-value:

```python
table.add_comparison("difference (ci)", "p-value", reference="Placebo")
```

### `reference=` with a list: several references

Each pair stands once, and each column names both treatments. Here the high dose is compared with placebo and with the
low dose:

```python
table.add_comparison("difference (ci)", reference=["Placebo", "Xanomeline Low Dose"])
```

Times to an event have a block of rows for each reference, "Compared with Placebo" and "Compared with Xanomeline Low Dose". The
p-values are not corrected for the number of comparisons. `p_adjust="holm"` corrects those of each row together.
`"dunnett"` needs one reference.

### Another column header

Name a column by the text that you wrote in the step, in [`column_headers`](look.md#column_headers):

```python
table.add_comparison("difference (ci)", reference="Placebo").column_headers(
    {"difference (ci)": "Difference (95% CI)"}
)
```

### `groups=`: one treatment only

The low dose stays in the table, but only the high dose is compared with placebo:

```python
table.add_comparison("difference (ci)", "p-value", reference="Placebo", groups="Xanomeline High Dose")
```

The column of the p-value says "Xanomeline High Dose against Placebo", and so does its note, because nobody should take it for a
test of all treatments. In a table with two treatments it is only "p-value".

### Both doses together against placebo

`levels` makes the column "Any dose", and its name in `groups` compares it:

```python
doses = safety.table(
    levels={
        "TRT01A": {
            "Placebo": "Placebo",
            "Xanomeline High Dose": "Xanomeline High Dose",
            "Any dose": ["Xanomeline Low Dose", "Xanomeline High Dose"],
        }
    }
)
doses.add_summary("AGE", stats="mean (sd)").add_comparison(
    "difference (ci)", reference="Placebo", groups=["Xanomeline High Dose", "Any dose"]
)
```

With `covariates` the combined column and the reference have a model of their own, and a note says so. With several
references, the combined column is compared only with those that are not a part of it.

### Several measures for a percentage

Each measure gets a column. They stand in the order in which you write them:

```python
response = cancer.table().add_count(
    rows="Tumor response", where={"BOR": ["CR", "PR"]}
)
response.add_comparison(
    "difference (ci)", "risk ratio (ci)", "odds ratio (ci)", reference="Chemotherapy"
)
```

A risk ratio of 1.8 means that a response is 1.8 times as frequent. The odds are the subjects with a response divided
by those without. If the event is frequent, the odds ratio is further from 1 than the risk ratio, so do not read one
as the other.

Each measure fills the rows that can have it. With covariates, a mean has a difference and a percentage an odds ratio,
so one step with both words compares a table that holds both:

```python
(
    safety.table()
    .add_summary("WEIGHTBL", stats="mean (sd)")
    .add_count(rows="Completed the study", where={"EOSSTT": "COMPLETED"})
    .add_comparison(
        "difference (ci)", "odds ratio (ci)",
        reference="Placebo", groups="Xanomeline High Dose", covariates=["AGE"],
    )
)
```

### What a cell prints at its limits

| Case | The cell |
|---|---|
| A page, a row group or a subgroup with too few subjects for the method | `NE`, "not estimable". The other ones are compared |
| A ratio above 999.99 | `>999.99`. Only ratios are cut, never a difference or a mean |
| A very small p-value | `<0.001` |

### Means and medians

A table with both means and medians compares the means. Name the median difference to compare the medians too:

```python
age = cancer.table().add_summary("AGE", stats=["mean (sd)", "median"])
age.add_comparison(
    "difference (ci)", "median difference (ci)", "p-value", reference="Chemotherapy"
)
```

The p-value belongs to the means, as the note says. For a p-value of the medians, leave out the difference of the
means. The Hodges-Lehmann estimate is the median of all differences between a subject of one treatment and a subject of
the other. It can differ from the difference of the two medians in the table.

### The ratio of geometric means

Laboratory values are often skewed, so their geometric means are compared with a ratio:

```python
adlb = pd.read_csv("data/adlb.csv")
alt = safety.table(
    adlb,
    where={"PARAMCD": "ALT", "AVISIT": "Week 24"},
    labels={"AVAL": "ALT at week 24 (U/L)"},
)
(
    alt.add_summary("AVAL", stats=["n", "geometric mean (geometric cv)"])
    .add_comparison("mean ratio (ci)", "p-value", reference="Placebo")
)
```

Interval and test are calculated on the logarithms.

### The standardized difference

It has no unit, and it does not depend on the number of subjects, so it suits the comparison of baseline values. A
value above 0.1 or below -0.1 is often taken as a sign of imbalance:

```python
table.add_comparison("standardized difference", reference="Placebo")
```

### Time to an event

The comparison stands in rows of its own:

```python
adtte = pd.read_csv("data/cancer_adtte.csv")
survival = cancer.table(
    adtte, where={"PARAMCD": "OS"}, labels={"AVAL": "Survival"}
).add_survival(
    time="AVAL", time_unit="months", event={"CNSR": 0}, stats="median (ci)"
)
survival.add_comparison(
    "hazard ratio (ci)",
    "difference at 12 (ci)",
    "mean time difference to 24 (ci)",
    "p-value",
    reference="Chemotherapy",
)
```

- `"hazard ratio"`: from a Cox model. A value below 1 means that the event occurs later or less often. It assumes that
  the ratio of the hazards is the same at all times.
- `"difference at 12"`: difference between the percentages without the event at 12 months.
- `"mean time difference to 24"`: difference between the restricted mean times, the mean time without the event within
  the first 24 months. It needs no proportional hazards. Choose a time before the end of the follow-up in both
  treatments.
- `"median difference"`, `"q1 difference"`, `"q3 difference"`: differences between two curves, with the interval of
  Kosorok (1999). The interval is `NE`, not estimable, if one treatment has too few events around this time.

### Rates

Rates are compared with a ratio or a difference:

```python
rate = safety.table(adae).add_rate(
    rows="Severe adverse events",
    where={"AESEV": "SEVERE"},
    count="events",
    time="TRTDURD",
    time_unit="days",
    stats="rate",
)
rate.add_comparison(
    "rate ratio (exact ci)",
    "p-value",
    reference="Placebo",
    groups="Xanomeline High Dose",
)
```

The exact interval belongs to the exact test. With the default interval, a note says that the two may disagree.

### Adverse events

Each event gets its own comparison:

```python
common = safety.table(adae, labels={"AEDECOD": "Preferred term"}).add_count(
    "AEDECOD", at_least="20%"
)
common.add_comparison("p-value", reference="Placebo", tests="fisher")
```

### `tests=`: choose the test

Name the variable and its test:

```python
table.add_comparison("p-value", tests={"AGE": "kruskal-wallis", "SEX": "fisher"})
```

The test of Fisher only where an expected count is below 5. The note names these rows:

```python
common.add_comparison("p-value", reference="Placebo", tests="chi-square or fisher")
```

No p-value for one of the variables:

```python
table.add_comparison("p-value", tests={"SEX": False})
```

### Tests of the p-value

| The row shows | Test | What it does |
|---|---|---|
| Numbers | `"t test"` | Compares means. The variances may differ (Welch) |
| | `"anova"` | Always the analysis of variance, with one common variance. Between two treatments it gives the p-value of the classical t test |
| | `"wilcoxon"` | Wilcoxon rank-sum test, also called Mann-Whitney U test. For skewed data |
| | `"kruskal-wallis"` | The rank test for three or more treatments |
| Percentages | `"chi-square"` | Pearson chi-square test |
| | `"fisher"` | Fisher exact test. Recommended if expected counts are below 5. If the counts are too large for it, an error names the variable |
| | `"chi-square or fisher"` | The test of Fisher in each row that has an expected count below 5, else the chi-square test. A note names the rows |
| | `"trend"` | Cochran-Armitage test: does the percentage rise or fall with the dose, in the order of the columns? |
| Ordered categories | `"row means"` | Compares mean scores. The chi-square test ignores the order |
| | `"wilcoxon"`, `"kruskal-wallis"` | Compare the ranks |
| Time to an event | `"log-rank"` | All events have the same weight |
| | `"wilcoxon"`, `"tarone-ware"`, `"peto"` | More weight for early events, `"wilcoxon"` (Gehan-Breslow) the most |
| | `"wald"` | The test of the Cox model. It belongs to the interval of the hazard ratio |
| Rates | `"exact"` | Exact Poisson test: twice the smaller tail |
| Paired values | `"paired t test"`, `"signed rank"`, `"mcnemar"` | For means, ranks and percentages of the same subjects. `"mcnemar"` with `each="variable"` is the test of Bowker for a variable with more than two values |

The tests of ordered categories give one p-value for the whole variable. Numbers have their order, and `levels` must
give the order of text.

The trend over three doses:

```python
(
    safety.table(adae)
    .add_count(rows="Severe adverse event", where={"AESEV": "SEVERE"})
    .add_comparison("p-value", tests="trend")
)
```

The test does not follow the method of the interval. With `"difference (wald ci)"` the p-value is still from the
chi-square test. Near 0.05 the two can disagree.

### Your own test

A function gets the values of each treatment as a list, and returns the p-value:

```python
from scipy import stats

def levene_test(groups):
    return stats.levene(*groups).pvalue

table.add_comparison("p-value", tests={"AGE": levene_test})
```

The note shows the name of the function. [`.replace_text()`](look.md#replace_text) changes it.

### The same subjects in both treatments

In this crossover trial, every subject received both treatments:

```python
crossover = pd.read_csv("data/crossover.csv")
bioequivalence = ts.subject_data(
    crossover, id="SUBJECT", by="TREATMENT", crossover=True
)
(
    bioequivalence.table()
    .add_summary("AUC", stats="mean (sd)")
    .add_comparison(
        "difference (ci)", "p-value", reference="Reference", tests="paired t test"
    )
)
```

For percentages of the same subjects, the difference has the methods `newcombe`, `tango` and `wald`.

### `strata=`: a stratified comparison

The treatments are compared within stage III and within stage IV, and the two results are combined:

```python
response.add_comparison(
    "odds ratio (ci)", "p-value", reference="Chemotherapy", strata=["STAGE"]
)
```

With two variables, each combination of their values is a stratum:

```python
survival.add_comparison(
    "hazard ratio (ci)", "p-value", reference="Chemotherapy", strata=["STAGE", "ECOG"]
)
```

### `covariates=`: an adjusted comparison

The change of a score depends on the score at baseline, `BASE`. An analysis of covariance compares the treatments as if
all subjects had the same score at baseline:

```python
efficacy = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01P",
    where={"EFFFL": "Y"},
    levels={"TRT01P": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
)
adqs = pd.read_csv("data/adqs.csv")
change = efficacy.table(
    adqs,
    where={"AVISIT": "Week 24"},
    labels={"CHG": "Change from baseline", "BASE": "baseline score"},
).add_summary("CHG", stats=["n", "mean (sd)"])
change.add_comparison(
    "adjusted mean (se)",
    "difference (ci)",
    "p-value",
    reference="Placebo",
    covariates=["BASE"],
)
```

One model holds all treatments, also those that `groups` leaves out of the comparison. A column that combines
several treatments has a model of its own with the reference.

### Two analyses side by side

Each `.add_comparison()` adds its own columns, here a crude and an adjusted odds ratio:

```python
(
    response.add_comparison("odds ratio (ci)", reference="Chemotherapy")
    .add_comparison("odds ratio (ci)", reference="Chemotherapy", covariates=["AGE", "STAGE"])
)
```

### `p_adjust=`: several treatments against one

If you run many tests, some p-values are small by chance. The method of Holm makes the p-values of each row larger:

```python
table.add_comparison("p-value", reference="Placebo", p_adjust="holm")
```

Without the correction, the p-value of the high dose was 0.101 for the sex, and here it is 0.202.

For means, `"dunnett"` takes into account that all comparisons share the reference:

```python
change.add_comparison(
    "difference (ci)", "p-value", reference="Placebo", covariates=["BASE"], p_adjust="dunnett"
)
```

The p-value takes the correlation of the adjusted means into account exactly. PROC GLM and PROC MIXED use the
Dunnett-Hsu approximation, so the last digits can differ.

### `across=`: correct for the number of rows

In a table with many variables or terms, one p-value in twenty is below 0.05 by chance. `across="rows"` corrects the
p-values of each treatment over all rows, and `across="table"` all p-values of the table. The numbers are those of `p.adjust` in R:

```python
(
    safety.table()
    .add_summary("AGE", "HEIGHTBL", "WEIGHTBL", stats="mean (sd)")
    .add_count("SEX", "RACE")
    .add_comparison("p-value", p_adjust="holm", across="rows")
)
```

Every printed p-value counts. With `each="row"` a variable with two values, such as women and men, has the same p-value
twice, and both count. Leave `each` out in such a table, so that each variable has one. The row that `rows=` adds
above the values of a variable is no variable: its p-value is not corrected, and a note says so.

### `each=`: one p-value for each category

Each category is tested against all others together. The women are tested against the men, and the men against the
women, so both rows have the same p-value:

```python
table.add_comparison("p-value", each="row")
```

### Subgroups and the interaction

The treatments are compared within each subgroup. The interaction p-value asks if the effect differs between them:

```python
(
    cancer.table(subgroups=["SEX", "STAGE"])
    .add_count(rows="Tumor response", where={"BOR": ["CR", "PR"]})
    .add_comparison("odds ratio (ci)", "interaction p-value", reference="Chemotherapy")
)
```

A small interaction p-value indicates that the effect differs between the subgroups. A large one does not prove that
the effect is the same: subgroups are often too small to show a difference. With many subgroups, one can differ by
chance.

| Measure | Interaction test |
|---|---|
| Difference of percentages, risk ratio | Chi-square test of homogeneity, with inverse-variance weights |
| Odds ratio | Interaction in a logistic model |
| Hazard ratio | Interaction in a Cox model |
| Difference of means | Interaction in a linear model |

The same data can show an interaction for one measure and not for another, so name the measure in the analysis plan.

### Methods of the interval

Write the method before `ci`. The first of each line is the default:

| Comparison | Methods |
|---|---|
| Difference of percentages | `newcombe`, `newcombe corrected`, `miettinen-nurminen`, `mee`, `wald`, `wald corrected`, `agresti-caffo`, `hauck-anderson`, `exact`, `exact plain` |
| with `strata` | `mantel-haenszel`, `miettinen-nurminen`, `miettinen-nurminen cmh weights`, `newcombe`, `minimum risk`, `minimum risk uncorrected`, `summary score` |
| Risk ratio | `log`, `miettinen-nurminen`, `koopman`. With `strata` only Mantel-Haenszel |
| Odds ratio | `log`, `exact`, `mid-p`, `miettinen-nurminen` |
| with `strata` | `mantel-haenszel`, `exact` |
| Difference of means | `welch` for unequal variances, `pooled` for equal variances. The p-value uses the same |
| Median difference | `asymptotic`, `exact` for small groups |
| Rate difference | `miettinen-nurminen`, `normal` |
| Rate ratio | `log`, `exact`, `exact by likelihood`, `mid-p` |

One measure can have several intervals in one step if their levels differ, for example
`"difference (90% ci)", "difference (95% ci)"`. Two methods with the same level would have the same label, so the
table stops.

Use the method of your analysis plan. The exact methods are for small counts. Non-inferiority trials often name
`miettinen-nurminen`.

```python
response.add_comparison(
    "difference (90% miettinen-nurminen ci)", "difference (95% wald ci)", reference="Chemotherapy"
)
```

### Errors

A difference needs the treatment to compare with:

```{.python .error}
table.add_comparison("difference (ci)")
```

The name must be the one in the column header:

```{.python .error}
table.add_comparison("p-value", reference="placebo group")
```

A test that does not fit the row:

```{.python .error}
response.add_comparison("p-value", tests="log-rank")
```

A correction for the number of variables needs a method:

```{.python .error}
table.add_comparison("p-value", across="rows")
```

A logistic model gives no difference of percentages:

```{.python .error}
response.add_comparison("difference (ci)", reference="Chemotherapy", covariates=["AGE"])
```
