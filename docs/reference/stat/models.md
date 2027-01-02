# Models

These functions fit one model and give the result as a `Fit`, with all its numbers.
[`.add_model()`](../table/add_model.md) fits the same models from a data frame and shows a table.

The examples on this page use these data:

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adqs = pd.read_csv("data/adqs.csv").merge(adsl[["USUBJID", "TRT01P"]])
week_24 = adqs.query("AVISIT == 'Week 24'")
first = {"TRT01P": "Placebo"}
```

A `Fit` has these parts. A part that does not apply is `None` or empty:

| Part | Meaning |
|---|---|
| `estimates` | The coefficients: slopes, differences or logarithms of ratios |
| `ratios` | Odds, rate or hazard ratios, or ratios of geometric means |
| `means`, `differences` | Adjusted means and their differences, if you write `means` |
| `tests`, `overall_test` | One test for each predictor, and one for all together |
| `fit` | Rows that were read and used, subjects, log-likelihood, AIC and BIC |
| `levels` | The levels of each category, and which one is the reference |
| `covariance` | The covariance and correlation of the visits of an MMRM |
| `notes`, `more` | Messages, and other numbers of the method |

Each row has its numbers by name, such as `fit.differences[0].p_value`. After the fit you can ask for more:

| Method | Result |
|---|---|
| `adjusted_means("TRT01P")` | The adjusted mean of each level, or of each combination: `"TRT01P*SEX"` |
| `compare_means("TRT01P", reference="Placebo")` | The difference of each level and the reference |
| `contrast({...}, of="TRT01P")` | Your own sum of adjusted means |
| `predict(rows)` | The expected outcome for new rows, with its interval. `rows` holds every predictor |

What the options change:

| Option | Models | What changes |
|---|---|---|
| `ci="profile"` | `logistic`, `ordinal`, `cox` | The limits of the ratios |
| `test="likelihood ratio"` | these, `poisson` and `negative_binomial` | The tests in `tests`. The p-value of each ratio stays the same |
| `method="firth"` | `logistic` | All numbers |
| `scale` | `poisson` | Limits and p-values, not the ratios |
| `robust=True` | `cox` | Limits and p-values, not the ratios |
| `weights="observed"` | `linear`, `logistic`, `poisson`, `negative_binomial`, `mmrm` | The adjusted means |

How well the model fits stands in `more`, by name:

| Name in `more` | Models | Meaning |
|---|---|---|
| `r_squared` | `linear`, `logistic` | R squared. Of a logistic model the one of Cox and Snell |
| `adjusted_r_squared` | `linear` | R squared, corrected for the number of predictors, `Adj R-Sq` in SAS |
| `residual_sd` | `linear` | The residual standard deviation, `Root MSE` in SAS |
| `sums_of_squares` | `linear` | The type 3 sum of squares of each predictor |
| `variance_inflation` | `linear` | The variance inflation factor (VIF) of each predictor. A category has one for all its levels |
| `roc_area` | `logistic` | The area under the ROC curve, `c` in SAS |
| `hosmer_lemeshow` | `logistic` | The goodness-of-fit test of Hosmer and Lemeshow |
| `hosmer_lemeshow_groups` | `logistic` | The groups of this test, with the observed and expected events |
| `proportional_odds` | `ordinal` | The test that one odds ratio is enough for all cuts |

`fit.more.keys()` lists all names. A number that cannot be calculated is `nan`.

## `linear`

{{stat linear}}

**Examples**

Analysis of covariance: the change of the ADAS-Cog score at Week 24, adjusted for baseline.

```python
fit = ts.stat.linear(
    week_24["CHG"], week_24, ["TRT01P", "BASE"], means="TRT01P", reference=first
)
fit.differences
```

The adjusted means:

```python
fit.means
```

Both doses together against placebo, as `ESTIMATE` in SAS:

```python
fit.contrast(
    {"Xanomeline High Dose": 0.5, "Xanomeline Low Dose": 0.5, "Placebo": -1},
    of="TRT01P",
    label="Both doses minus placebo",
)
```

`levels` gives the order. The first level is then the reference, if you do not write `reference`:

```python
order = {"TRT01P": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]}
ts.stat.linear(week_24["CHG"], week_24, ["TRT01P", "BASE"], levels=order).estimates
```

`weights="observed"` changes the adjusted means if there is another category:

```python
both = week_24.merge(adsl[["USUBJID", "SEX"]])
weights = ["equal", "observed"]
fits = [
    ts.stat.linear(
        both["CHG"], both, ["TRT01P", "SEX"], means="TRT01P", reference=first, weights=name
    )
    for name in weights
]
pd.DataFrame(
    [[row.estimate for row in fit.means] for fit in fits],
    index=weights,
    columns=[row.levels[0] for row in fits[0].means],
)
```

The sum of squares and the variance inflation factor of each predictor. A factor near 1 means that the other predictors
say little about this one:

```python
pd.DataFrame({name: fit.more[name] for name in ["sums_of_squares", "variance_inflation"]})
```

`log=True` gives ratios of geometric means:

```python
cmax = pd.read_csv("data/adpp.csv").query("PARAMCD == 'CMAX'").merge(adsl)
ts.stat.linear(
    cmax["AVAL"], cmax, ["TRT01A", "SEX"], means="TRT01A", log=True
).differences
```

## `logistic`

{{stat logistic}}

**Examples**

```python
stopped = adsl["EOSSTT"] != "COMPLETED"
fit = ts.stat.logistic(
    stopped, adsl, ["TRT01P", "AGE"], reference=first, per={"AGE": 10}
)
fit.ratios
```

Each option, for the ratio of the high dose and placebo:

```python
options = {
    "default": {},
    "profile": {"ci": "profile"},
    "likelihood ratio": {"test": "likelihood ratio"},
    "firth": {"method": "firth"},
}
fits = [
    ts.stat.logistic(stopped, adsl, ["TRT01P", "AGE"], reference=first, **some)
    for some in options.values()
]
pd.DataFrame([fit.ratios[0] for fit in fits], index=options)[
    ["estimate", "conf_low", "conf_high", "p_value"]
]
```

The tests of the predictors:

```python
fits[0].tests
```

```python
fits[2].tests
```

Does the model describe the data? The test of Hosmer and Lemeshow puts subjects with a similar probability in groups.
A small p-value says that the events in these groups are not as the model expects:

```python
fits[0].more["hosmer_lemeshow"]
```

```python
fits[0].more["hosmer_lemeshow_groups"]
```

The area under the ROC curve is 1 if the model separates the subjects with and without the event, and 0.5 if it says
nothing about them:

```python
fits[0].more["roc_area"]
```

## `ordinal`

{{stat ordinal}}

**Examples**

The best response of a tumor, from progressive disease to complete response:

```python
cancer = pd.read_csv("data/cancer_adsl.csv").query("BOR != 'NE'")
fit = ts.stat.ordinal(
    cancer["BOR"],
    cancer,
    ["TRT01P", "STAGE"],
    order=["PD", "SD", "PR", "CR"],
    reference={"TRT01P": "Chemotherapy"},
)
fit.ratios
```

The test of the assumption that one odds ratio is enough for all cuts:

```python
fit.more["proportional_odds"]
```

## `poisson`

{{stat poisson}}

**Examples**

The number of injuries of each player, with the hours of play as exposure:

```python
players = pd.read_csv("data/players.csv")
injuries = pd.read_csv("data/injuries.csv").groupby("player").size()
players["injuries"] = players["player"].map(injuries).fillna(0)
fit = ts.stat.poisson(
    players["injuries"], players, ["sport", "sex"], exposure=players["hours"]
)
fit.ratios
```

The ratio of the first row with each `scale`:

```python
scales = [None, "pearson", "deviance"]
fits = [
    ts.stat.poisson(
        players["injuries"],
        players,
        ["sport", "sex"],
        exposure=players["hours"],
        scale=name,
    )
    for name in scales
]
pd.DataFrame([fit.ratios[0] for fit in fits], index=scales)[
    ["estimate", "conf_low", "conf_high", "p_value"]
]
```

## `negative_binomial`

{{stat negative_binomial}}

**Example**

```python
fit = ts.stat.negative_binomial(
    players["injuries"], players, ["sport", "sex"], exposure=players["hours"]
)
fit.ratios
```

## `cox`

{{stat cox}}

**Examples**

```python
adtte = pd.read_csv("data/cancer_adtte.csv").query("PARAMCD == 'OS'")
os = adtte.merge(pd.read_csv("data/cancer_adsl.csv"), on="USUBJID")
fit = ts.stat.cox(
    os["AVAL"],
    os["CNSR"] == 0,
    os,
    ["TRT01P", "AGE", "STAGE"],
    reference={"TRT01P": "Chemotherapy"},
)
fit.ratios
```

With standard errors that allow for several rows of one subject. Here each subject has one row, so little changes:

```python
ts.stat.cox(
    os["AVAL"],
    os["CNSR"] == 0,
    os,
    ["TRT01P", "AGE", "STAGE"],
    reference={"TRT01P": "Chemotherapy"},
    robust=True,
    id="USUBJID",
).ratios
```

## `mmrm`

{{stat mmrm}}

**Examples**

The change at all visits together. The result holds the differences at each visit and over all visits.

```python
visits = adqs.query("AVISIT != 'Baseline'")
fit = ts.stat.mmrm(
    visits["CHG"],
    visits,
    ["TRT01P*AVISIT", "BASE*AVISIT"],
    id="USUBJID",
    time="AVISIT",
    means="TRT01P",
    reference=first,
    levels={"AVISIT": ["Week 8", "Week 16", "Week 24"]},
)
fit.differences
```

Each covariance structure, with its AIC and the difference between the high dose and placebo at Week 24. A smaller AIC
is a better fit for the number of parameters:

```python
def fitted(covariance="unstructured", df="kenward-roger"):
    return ts.stat.mmrm(
        visits["CHG"],
        visits,
        ["TRT01P*AVISIT", "BASE*AVISIT"],
        id="USUBJID",
        time="AVISIT",
        means="TRT01P",
        reference=first,
        levels={"AVISIT": ["Week 8", "Week 16", "Week 24"]},
        covariance=covariance,
        df=df,
    )


shapes = ["unstructured", "heterogeneous toeplitz", "toeplitz"]
shapes += ["heterogeneous ar(1)", "ar(1)"]
shapes += ["heterogeneous compound symmetry", "compound symmetry"]
fits = [fitted(covariance=name) for name in shapes]
table = pd.DataFrame([fit.differences[6] for fit in fits], index=shapes)
table["aic"] = [fit.fit.aic for fit in fits]
table[["aic", "estimate", "std_error", "df", "p_value"]]
```

Each method for the degrees of freedom. In this study every subject has all visits, and the three agree:

```python
ways = ["kenward-roger", "satterthwaite", "between-within"]
pd.DataFrame([fitted(df=name).differences[6] for name in ways], index=ways)[
    ["estimate", "std_error", "df", "p_value"]
]
```

## `crossover`

{{stat crossover}}

**Examples**

Is the AUC of a test product equivalent to that of the reference product? The 90% interval must lie between 0.80
and 1.25.

```python
pk = pd.read_csv("data/crossover.csv")
fit = ts.stat.crossover(
    pk["AUC"], pk["TREATMENT"], id=pk["SUBJECT"], period=pk["PERIOD"], reference="Reference"
)
fit.ratios
```

The difference of the means, without logarithms:

```python
ts.stat.crossover(
    pk["AUC"],
    pk["TREATMENT"],
    id=pk["SUBJECT"],
    period=pk["PERIOD"],
    reference="Reference",
    log=False,
).differences
```

## `emax`

{{stat emax}}

**Examples**

The length of tooth cells of guinea pigs after three doses of vitamin C:

```python
teeth = pd.read_csv("data/teeth.csv")
fit = ts.stat.emax(teeth["length"], teeth["dose"])
fit.estimates
```

The expected response for other doses, with its limits:

```python
fit.predict({"dose": [0.5, 1, 1.5, 2]})
```

`hill=True` also finds the steepness. Here for the speed of an enzyme with more and more of its substance (the data
`Puromycin` of R):

```python
amount = [0.02, 0.02, 0.06, 0.06, 0.11, 0.11, 0.22, 0.22, 0.56, 0.56, 1.1, 1.1]
speed = [76, 47, 97, 107, 123, 139, 159, 152, 191, 201, 207, 200]
ts.stat.emax(speed, amount, hill=True).estimates
```

## `pool_imputations`

{{stat pool_imputations}}

**Examples**

Three imputed data sets gave these differences and standard errors:

```python
ts.stat.pool_imputations([-1.2, -0.9, -1.4], [0.5, 0.5, 0.6], complete_df=80)
```

With the results of a model. In this example, every ninth change is missing, and each data set fills the gaps with
other values that were drawn from the rest:

```python
holes = week_24["CHG"].where(week_24.index % 9 != 0)
fits = []
for seed in range(5):
    drawn = holes.dropna().sample(len(holes), replace=True, random_state=seed)
    filled = holes.fillna(drawn.set_axis(holes.index))
    fits.append(
        ts.stat.linear(
            filled, week_24, ["TRT01P", "BASE"], means="TRT01P", reference=first
        )
    )
ts.stat.pool_imputations([fit.differences[0] for fit in fits])
```

Odds ratios, as their logarithms:

```python
ts.stat.pool_imputations([0.85, 0.62, 0.71], [0.31, 0.30, 0.33], ratio=True)
```
