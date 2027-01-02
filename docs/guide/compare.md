# Compare groups

`.add_comparison()` compares the columns of a table, usually the treatments. It adds the size of a difference with
its confidence interval, a p-value, or both. You give the names of the results that you want, for example
`"difference (ci)"` and `"p-value"`.

| Term | Meaning |
|---|---|
| Difference | The result in one group minus the result in the other |
| Ratio | The result in one group divided by the result in the other. 1 means no difference |
| 95% confidence interval (CI) | The range of values that are compatible with the data. If the interval of a difference includes 0, the data are also compatible with no difference |
| p-value | The probability of a difference at least this large if the groups did not really differ |

This page uses two tables. `events` counts subjects with adverse events, and `baseline` describes the subjects:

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
    labels={"AGE": "Age (years)", "AGEGR1": "Age group", "SEX": "Sex", "WEIGHTBL": "Weight (kg)"},
)
events = safety.table(adae, where={"TRTEMFL": "Y"}).add_count(
    rows={"Any adverse event": {}, "Severe": {"AESEV": "SEVERE"}}
)
baseline = (
    safety.table()
    .add_summary("AGE", "WEIGHTBL", stats="mean (sd)")
    .add_count("SEX")
)
```

Polars works the same: write `import polars as pl` and `pl.read_csv`. Where the programs differ, you
see two tabs.

## Show the difference

Name what you want to see, and in `reference` the group to compare with:

```python
events.add_comparison("difference (ci)", reference="Placebo")
```

**The group in `reference` is always subtracted.** A difference of 11.9 for the low dose means that its percentage is 11.9
percentage points higher than with placebo.

To compare only some of the treatments, name them in `groups`. Several results stand beside each other:

```python
events.add_comparison("difference (ci)", "risk ratio (ci)", reference="Placebo", groups="Xanomeline High Dose")
```

One step holds for all rows of the table, also for rows that you add later. The note below the table names each method.
A column with the total takes no part.

## Choose the result

Write one of these words. `(ci)` adds the confidence interval, and `(se)` behind a difference its standard error.

| Word | Result | For |
|---|---|---|
| `"difference (ci)"` | The difference, in the way that the row needs | Percentages, means, medians, rates |
| `"risk ratio (ci)"` | The ratio of two percentages | Percentages |
| `"odds ratio (ci)"` | The ratio of two odds | Percentages |
| `"mean ratio (ci)"` | The ratio of two geometric means, usual for drug concentrations | Rows that show a geometric mean |
| `"median difference (ci)"` | The difference of two medians (Hodges-Lehmann) | Rows that show a median |
| `"rate ratio (ci)"`, `"rate difference (ci)"` | The comparison of two rates | [Rates per time](../reference/table/add_rate.md) |
| `"standardized difference"` | The difference in units of the SD | Baseline tables |
| `"hazard ratio (ci)"`, `"difference at 12 (ci)"` | The comparison of two survival curves | [Time to event](survival.md#compare-the-groups) |
| `"adjusted mean (se)"` | The mean of each treatment in a model, in a row of its own | [Means with covariates](#adjust-for-other-variables) |
| `"p-value"` | A test | Every row |
| `"interaction p-value"` | Does the effect differ between the subgroups? | [Subgroups](#compare-within-subgroups) |

Many journals ask for the standardized difference in the baseline table of a trial. It has no p-value. Values above 0.1
are often taken as a sign of imbalance:

```python
baseline.add_comparison("standardized difference", reference="Placebo")
```

Each word fills the rows that it fits, so `"difference (ci)"` and `"odds ratio (ci)"` can stand in one step. A word that
fits no row of the table stops with a message. A result that cannot be calculated prints `NE`, "not estimable": a ratio
when the group in `reference` has no events, or a page, row group or subgroup with too few subjects. The other pages are still
compared.

## Choose the interval

Write the level and the method inside the word, before `ci`:

```python
events.add_comparison("difference (90% miettinen-nurminen ci)", reference="Placebo")
```

All methods give the same difference. Only the interval changes, here for `Any adverse event` with the high dose:

| Write | Result | Typical use |
|---|---|---|
| `"difference (ci)"` | 18.9 (7.7, 29.5) | The default, Newcombe. Accurate, also in small groups |
| `"difference (miettinen-nurminen ci)"` | 18.9 (8.1, 29.8) | Common in clinical trials, especially for non-inferiority |
| `"difference (wald ci)"` | 18.9 (8.4, 29.4) | The simple normal approximation. Inaccurate for small groups and rare events |
| `"difference (wald corrected ci)"` | 18.9 (7.1, 30.6) | The same with a continuity correction |
| `"difference (agresti-caffo ci)"` | 18.9 (7.5, 28.9) | A simple correction for small groups |
| `"difference (exact ci)"` | 18.9 (5.8, 30.1) | Very small groups. Wider than the others |

These are the methods for each result. The first one is the default:

| Result | Methods |
|---|---|
| Difference of percentages | `newcombe`, `newcombe corrected`, `miettinen-nurminen`, `mee`, `wald`, `wald corrected`, `agresti-caffo`, `hauck-anderson`, `exact`, `exact plain` |
| Risk ratio | `log` (normal approximation on the log scale), `miettinen-nurminen`, `koopman` |
| Odds ratio | `log`, `exact`, `mid-p`, `miettinen-nurminen` |
| Difference of means | `welch` (t distribution, unequal variances), `pooled` (equal variances) |
| Ratio of geometric means | `welch` on the log scale, `pooled` |
| Median difference | `asymptotic`, `exact` |
| Rate ratio | `log`, `exact`, `exact by likelihood`, `mid-p` |
| Rate difference | `miettinen-nurminen`, `normal` |
| Difference of percentages of [the same subjects](#compare-treatments-of-the-same-subjects) | `newcombe`, `tango`, `wald` |

Two levels of one result can stand in one step: `"difference (90% ci)", "difference (95% ci)"`. Two methods with the
same level would have the same label, so they stop with a message.

The method changes only the interval. The p-value comes from its own test, see [Choose the test](#choose-the-test). So
an interval can include 0 while the p-value is below 0.05.

## Add p-values

Without `reference`, there is one p-value for all treatments together:

```python
baseline.add_comparison("p-value")
```

With `reference`, each treatment is tested against that group:

```python
events.add_comparison("difference (ci)", "p-value", reference="Placebo")
```

The default test depends on what the row shows:

| The row shows | Two groups | Three groups or more |
|---|---|---|
| Mean | Welch t test | Analysis of variance |
| Median only | Wilcoxon rank sum test | Kruskal-Wallis test |
| Geometric mean without a mean, or `"mean ratio (ci)"` | Welch t test on the logarithms | Analysis of variance on the logarithms |
| Percentage | Chi-square test | Chi-square test |
| Time to an event | Log-rank test | Log-rank test |
| Rate | Exact test of two Poisson rates, twice the smaller tail | needs `reference` |

A subject whose value is missing takes no part in the test of that variable.

The package never chooses a test from the data by itself, for example after a test for normality, because this can
distort the p-values. If the expected counts are too small for the chi-square test, a note says so. If your analysis plan
says "Fisher where an expected count is below 5", write `tests="chi-square or fisher"`, and a note names the rows of each
test.

A difference needs the group to compare with. Without it, the table stops and says what to write:

```{.python .error}
events.add_comparison("difference (ci)", "p-value")
```

## Choose the test

Give `tests` one name for all rows:

```python
events.add_comparison("difference (ci)", "p-value", reference="Placebo", tests="fisher")
```

Or give a dictionary with the variable, or the text of the row. `False` leaves the p-value out:

```python
baseline.add_comparison("p-value", tests={"WEIGHTBL": "kruskal-wallis", "SEX": "fisher"})
```

| Test | Typical use |
|---|---|
| `"t test"` | Means of two groups |
| `"anova"` | Means of three groups or more. It is always the analysis of variance, also for two groups, where it gives the p-value of the t test with equal variances |
| `"wilcoxon"`, `"kruskal-wallis"` | Skewed numbers, or ordered categories, two groups or more. [One p-value for the whole variable](#compare-ordered-categories) |
| `"chi-square"` | Percentages in large groups |
| `"fisher"` | Percentages with small expected counts, below 5 |
| `"chi-square or fisher"` | Each row by its counts: Fisher if an expected count is below 5, else chi-square |
| `"trend"` | A yes-or-no result in ordered groups, such as increasing doses (Cochran-Armitage) |
| `"row means"` | Ordered categories, such as mild, moderate and severe (Cochran-Mantel-Haenszel, mean scores). [One p-value for the whole variable](#compare-ordered-categories) |
| `"log-rank"`, `"wilcoxon"`, `"tarone-ware"`, `"peto"`, `"wald"` | Time to an event |
| `"paired t test"`, `"signed rank"`, `"mcnemar"` | [Each subject in every group](#compare-treatments-of-the-same-subjects) |

### Compare ordered categories

`"row means"`, `"wilcoxon"` and `"kruskal-wallis"` compare all categories of a variable in their order. So the variable
gets one p-value, beside its name:

```python
worst = safety.table(
    adae,
    where={"TRTEMFL": "Y"},
    per_subject={"AESEV": ["MILD", "MODERATE", "SEVERE"]},
    levels={"AESEV": ["MILD", "MODERATE", "SEVERE"]},
    labels={"AESEV": "Worst severity"},
).add_count("AESEV")
worst.add_comparison("p-value", tests="row means")
```

Numbers are in their order already. For text, `levels` of the table names the categories from the lowest to the highest.
A single category has no order, so `each="row"` stops with these tests. If the table also has rows of numbers, such as
the median age, `"wilcoxon"` is their test. Then name the variable: `tests={"AESEV": "wilcoxon"}`.

### Use a test of your own

`tests` also takes a function. It gets a list with the values of each treatment, and returns the p-value. For example,
a t test on the ranks:

```python
from scipy.stats import rankdata, ttest_ind


def ranks_t_test(groups):
    ranks = rankdata([*groups[0], *groups[1]])
    return ttest_ind(ranks[: len(groups[0])], ranks[len(groups[0]) :]).pvalue


safety.table().add_summary("AGE").add_comparison(
    "p-value", reference="Placebo", tests=ranks_t_test
)
```

The note below the table prints the name of the function, so give it a name that a reader understands.

### One p-value for each row

A variable of the subject data, such as race, gets one p-value for all its values, and so does every variable with a
[test for ordered categories](#compare-ordered-categories). An adverse event gets one in each row.
With `each="row"`, every value of a variable is tested against all its other values. In a table without rows of values,
`each` stops with a message, because it has nothing to choose:

```python
safety.table().add_count("RACE").add_comparison("p-value", tests="fisher", each="row")
```

## Correct for several treatments

Each treatment that you compare with placebo is one more chance of a small p-value. `p_adjust` corrects the p-values
of one row for the number of its treatments:

```python
events.add_comparison("difference (ci)", "p-value", reference="Placebo", p_adjust="holm")
```

The methods are `"bonferroni"`, `"holm"`, `"hochberg"`, `"hommel"`, `"sidak"`, `"fdr"` (Benjamini-Hochberg), `"by"`
(Benjamini-Yekutieli) and, for means, `"dunnett"`. The intervals are not corrected, and the note says so. The rows are
not corrected for each other: in a table with hundreds of adverse events, some p-values are small by chance. `across`
says which p-values are corrected together:

| `across` | Corrected together | For example, 20 terms and 2 doses |
|---|---|---|
| `"treatments"`, the default | The p-values of one row | 20 times 2 p-values |
| `"rows"` | The p-values of one treatment over all rows | 2 times 20 p-values |
| `"table"` | All p-values of the table | 40 p-values |

To correct for the number of terms, for each dose alone:

```python
events.add_comparison(
    "difference (ci)", "p-value", reference="Placebo", p_adjust="holm", across="rows"
)
```

## Adjust for other variables

Two words adjust a comparison:

| Word | Means | Percentages | Time to an event |
|---|---|---|---|
| `covariates` | Linear model (ANCOVA) | Logistic model, for the odds ratio | Cox model |
| `strata` | Linear model with the strata | Cochran-Mantel-Haenszel | Stratified Cox model and log-rank test |

**Covariates** are variables of a model, such as the baseline value. The efficacy analysis below uses the efficacy
population and the planned treatment. A lower score is better:

```python
adqs = pd.read_csv("data/adqs.csv")
efficacy = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01P",
    where={"EFFFL": "Y"},
    levels={"TRT01P": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
)
change = efficacy.table(
    adqs,
    where={"AVISIT": "Week 24"},
    labels={"CHG": "Change from baseline", "BASE": "baseline score"},
).add_summary("CHG", stats=["n", "mean (sd)"])
change.add_comparison(
    "adjusted mean (se)", "difference (ci)", "p-value", reference="Placebo", covariates=["BASE"]
)
```

All treatments are in one model. A text variable becomes a factor, and a variable with numbers enters the model as a
number. If its numbers are codes, such as the number of a study site, list them in `levels` of the table. They are
classes then.

To show the plain and the adjusted comparison side by side, write two steps:

```python
change.add_comparison("difference (ci)", reference="Placebo", groups="Xanomeline High Dose").add_comparison(
    "difference (ci)", reference="Placebo", groups="Xanomeline High Dose", covariates=["BASE"]
)
```

For percentages, covariates give an adjusted odds ratio. The table shows the plain percentages beside it:

```python
events.add_comparison(
    "odds ratio (ci)", "p-value", reference="Placebo", covariates=["AGE", "SEX"]
)
```

**Strata** are groups that are compared each for itself and then put together, for example the age groups or the strata
of the randomization:

```python
events.add_comparison("difference (ci)", "p-value", reference="Placebo", strata=["AGEGR1"])
```

With strata, the difference of percentages has its own methods: `mantel-haenszel` (the default, with the variance of
Sato), `miettinen-nurminen`, `miettinen-nurminen cmh weights`, `newcombe`, `minimum risk`, `minimum risk uncorrected`
and `summary score`. The odds ratio has `mantel-haenszel` and `exact`.

To see all numbers of a model, or for all visits in one model, use [`.add_model()`](models.md).

## Compare within subgroups

`subgroups` of the table repeats the rows in each subgroup, and the comparison follows. `"interaction p-value"` tests
whether the effect differs between the subgroups:

```python
(
    safety.table(adae, where={"TRTEMFL": "Y"}, subgroups=["SEX", "AGEGR1"])
    .add_count(rows="Pruritus", where={"AEDECOD": "Pruritus"})
    .add_comparison("difference (ci)", "interaction p-value", reference="Placebo", groups="Xanomeline High Dose")
)
```

A small p-value in a single subgroup is weak evidence, because with many subgroups some are small by chance.
[Subgroups](subgroups.md) has all ways to show them.

The treatments must stand in the columns. If the treatment is on the pages, in the row groups or in the subgroups, there
is nothing to compare within one part:

```{.python .error}
safety.table(adae, columns="SEX", subgroups=["TRT01A"]).add_count(
    rows="Any adverse event"
).add_comparison("difference (ci)", reference="Placebo")
```

## Compare treatments of the same subjects

In a crossover trial, each subject receives every treatment. Say so in the subject data with `crossover=True`, and choose
a paired test:

```python
crossover = pd.read_csv("data/crossover.csv")  # one row for each subject and treatment
volunteers = ts.subject_data(
    crossover, id="SUBJECT", by="TREATMENT", crossover=True, labels={"AUC": "AUC (h*ng/mL)"}
)
(
    volunteers.table()
    .add_summary("AUC", stats="mean (sd)")
    .add_comparison("difference (ci)", "p-value", reference="Reference", tests="paired t test")
)
```

For ranks use `"signed rank"`, for percentages `"mcnemar"`. McNemar tests each row. For one p-value of a variable with
more than two values, such as mild, moderate and severe, add `each="variable"`: this is the test of Bowker. A model with
subject, period and treatment is on the page [Regression models](models.md#a-ratio-of-geometric-means).

## Run a single test

Every method is also a function in `ts.stat`. It takes the values and returns the complete result:

=== "pandas"

    ```python
    high = adsl.query("TRT01A == 'Xanomeline High Dose'")["WEIGHTBL"]
    placebo = adsl.query("TRT01A == 'Placebo'")["WEIGHTBL"]
    ```

=== "Polars"

    ```python
    high = adsl.filter(TRT01A="Xanomeline High Dose")["WEIGHTBL"]
    placebo = adsl.filter(TRT01A="Placebo")["WEIGHTBL"]
    ```

```python
ts.stat.t_test(high, placebo)
```

To find a function by its name in SAS or R, see [SAS and R equivalents](names.md).

## Default methods

| Result | Default method | Another one |
|---|---|---|
| Interval of a percentage | Wilson | `stats="n (%) (exact ci)"` of `.add_count()` for Clopper-Pearson |
| Interval of a difference in percentages | Newcombe | `"difference (wald ci)"` |
| Interval of a risk ratio or odds ratio | Normal approximation on the log scale | `"odds ratio (exact ci)"` |
| Interval of a difference in means | t distribution, unequal variances | `"difference (pooled ci)"` |
| Percentiles | Empirical distribution function with averaging (SAS definition 5, R type 2) | none |

Two defaults differ from R. R applies a continuity correction to the chi-square test of a 2 by 2 table
(`correct = TRUE`), while SAS and this package do not. R also uses another definition of quartiles, so they can differ in
small groups.

## Parameters

All parameters: [`add_comparison`](../reference/table/add_comparison.md).
