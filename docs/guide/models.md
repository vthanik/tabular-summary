# Regression models

A regression model relates an outcome to **several variables at the same time**, for example a low birth weight to age,
smoking and race. `.add_model()` adds a model to a table. The rows are the predictors, and the columns are the estimates.

| Term | Meaning |
|---|---|
| Outcome | The result to explain, for example a low birth weight |
| Predictor | A variable that may be associated with the outcome, for example smoking |
| Class | A predictor with categories, such as race. All other predictors are numbers |
| Reference | The category that the other categories are compared with |
| Odds ratio | The factor by which the odds of the outcome change with the predictor. 1 means no association |

To compare the treatments of a table, with or without covariates, you need no model of your own:
[`.add_comparison()`](compare.md#adjust-for-other-variables) does that.

## Binary outcome: logistic regression

Say in this order:

1. The kind of model, `"logistic"`.
2. The outcome. `event={"low_weight": "yes"}` names the variable and the value that means "it happened".
3. The `predictors`, all of them.
4. In `reference`, the category to compare with, for each predictor with categories.

Text, such as the race, is used as categories by itself.

```python
import pandas as pd
import tabsummary as ts

births = pd.read_csv("data/births.csv")
mothers = ts.table(
    births,
    id="mother",
    labels={"age": "Age (years)", "smokes": "Smokes", "race": "Race"},
)
mothers.add_model(
    "logistic",
    event={"low_weight": "yes"},
    predictors=["age", "smokes", "race"],
    reference={"smokes": "no", "race": "White"},
    per={"age": 5},
)
```

Polars works the same: write `import polars as pl` and `pl.read_csv`. Where the programs differ, you
see two tabs.

The odds ratio of a number belongs to an increase of 1. The effect of a single year is small, so `per={"age": 5}` asks
for the odds ratio of 5 years, and the row says "per 5".

A table with a model holds models only, because its columns are estimates and not treatments.

## Each predictor alone, and all together

Many articles show two results beside each other. A crude estimate comes from a model with this predictor only, and an
adjusted one from the model with all predictors:

```python
mothers.add_model(
    "logistic",
    event={"low_weight": "yes"},
    predictors=["age", "smokes", "race"],
    reference={"smokes": "no", "race": "White"},
    per={"age": 5},
    estimates=["crude", "adjusted"],
    stats=["estimate (ci)", "p-value"],
)
```

A subject with a missing value is left out only of the models that need this value. If the models then have different
subjects, their results do not compare directly, and a note gives the numbers.

`predictors` also takes a dictionary with your own models, `{"Model 1": ["smokes"], "Model 2": ["smokes", "age"]}`. They
stand beside each other too, each below its name.

## Several outcomes

`event` also takes a list of variables with yes and no, and `value` a list of variables with numbers. Each outcome has
its own model and its own label:

=== "pandas"

    ```python
    births["light"] = births["birth_weight"] < 3000
    ```

=== "Polars"

    ```python
    births = births.with_columns(light=pl.col("birth_weight") < 3000)
    ```

```python
outcomes = ts.table(
    births,
    id="mother",
    labels={"low_weight": "Below 2,500 g", "light": "Below 3,000 g", "smokes": "Smokes"},
)
outcomes.add_model(
    "logistic",
    event=["low_weight", "light"],
    predictors=["smokes", "age"],
    reference={"smokes": "no"},
    show=["smokes"],
)
```

## Time to event: Cox model

`"cox"` needs the time and the event:

```python
lung = pd.read_csv("data/lung.csv")
patients = ts.table(
    lung, id="patient", labels={"age": "Age (years)", "sex": "Sex", "ecog": "ECOG score"}
)
patients.add_model(
    "cox",
    time="days",
    event={"died": 1},
    predictors=["age", "sex", "ecog"],
    classes=[],
    reference={"sex": "Men"},
    per={"age": 10},
)
```

One subject has no ECOG score. The model leaves this subject out, and a note gives the number.

The ECOG score has only four different values, so you have to say what it is. `classes=[]` says that it is a number, and
its hazard ratio belongs to one step on the scale. To get a hazard ratio for each score, write `classes=["ecog"]`, with a
`reference`.

## Continuous outcome: linear model

`"linear"` needs the variable with the outcome in `value`. `show` names the predictors that print. The others stay in
the model, and a note names them:

```python
mothers.add_model(
    "linear",
    value="birth_weight",
    predictors=["smokes", "race", "age"],
    reference={"smokes": "no"},
    show=["smokes"],
    stats=["n", "mean (ci)", "estimate (ci)", "p-value"],
)
```

`stats` chooses the columns. `"mean (ci)"` is the adjusted mean of each category.

## A ratio of geometric means

Drug concentrations are analyzed on the log scale. `log=True` takes the logarithm of `value`, and the table shows the
ratio of the geometric means. In this crossover trial, each subject has two records, so the subject is a predictor:

```python
crossover = pd.read_csv("data/crossover.csv")
ts.table(
    crossover,
    id="SUBJECT",
    labels={"SUBJECT": "subject", "PERIOD": "period", "TREATMENT": "Treatment"},
).add_model(
    "linear",
    value="AUC",
    predictors=["SUBJECT", "PERIOD", "TREATMENT"],
    classes=["PERIOD"],
    reference={"TREATMENT": "Reference"},
    show=["TREATMENT"],
    log=True,
    stats=["mean (90% ci)", "estimate (90% ci)"],
)
```

## All visits in one model: MMRM

A mixed model for repeated measures uses all visits of a subject. It needs `value`, the variable with the visit in
`time`, and an `id` in the table. `"TRT01P*AVISIT"` adds the treatment, the visit and their interaction, so each visit
has its own difference. Use the visits after baseline only:

```python
adsl = pd.read_csv("data/adsl.csv")
adqs = pd.read_csv("data/adqs.csv")
visits = ["Week 8", "Week 16", "Week 24"]
efficacy = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01P",
    where={"EFFFL": "Y"},
    levels={"TRT01P": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
)
efficacy.table(
    adqs,
    where={"AVISIT": visits},
    levels={"AVISIT": visits},
    labels={"AVISIT": "visit", "BASE": "baseline score"},
).add_model(
    "mmrm",
    value="CHG",
    time="AVISIT",
    predictors=["TRT01P*AVISIT", "BASE*AVISIT"],
    reference={"TRT01P": "Placebo"},
    show=["TRT01P"],
    stats=["n", "mean (se)", "estimate (ci)", "p-value"],
)
```

## All kinds of models

| Kind | Outcome | Estimate |
|---|---|---|
| `"linear"` | `value`: a number | Mean difference, or with `log=True` the ratio of geometric means |
| `"logistic"` | `event`: yes or no | Odds ratio |
| `"ordinal"` | `value`: ordered categories. `levels` of the table gives their order | Odds ratio of a higher category |
| `"poisson"`, `"negative binomial"` | `value`: a count | Rate ratio |
| `"cox"` | `time` and `event` | Hazard ratio |
| `"mmrm"` | `value`, with the visit in `time` | Mean difference at each visit |

An asterisk between two predictors tests whether the effect of one depends on the other, for example
`predictors=["treatment*sex"]`.

## Choose the method

`options` holds the settings that an analysis plan fixes. Example: `options={"ci": "profile", "test": "likelihood ratio"}`.

| Kind | Setting | Values, the default first |
|---|---|---|
| logistic | `method` | `"maximum likelihood"`, `"firth"` for rare events |
| logistic, ordinal, cox | `ci` | `"wald"`, `"profile"` |
| all except linear and mmrm | `test` | `"wald"`, `"likelihood ratio"` |
| cox | `ties` | `"efron"`, `"breslow"`, `"exact"`, `"discrete"` |
| cox | `strata` | A list of variables, `["hospital"]` |
| cox | `robust` | `False`, `True` for robust standard errors |
| poisson, negative binomial | `exposure` | The variable with the time at risk |
| poisson | `scale` | None, `"pearson"`, `"deviance"` for counts that vary more than a Poisson model expects |
| mmrm | `covariance` | `"unstructured"`, `"toeplitz"`, `"ar(1)"`, `"compound symmetry"`, and the last three with `heterogeneous` in front |
| mmrm | `df` | `"kenward-roger"`, `"satterthwaite"`, `"between-within"` |
| all except ordinal and cox | `weights` | `"equal"`, `"observed"`: how the adjusted means weigh the categories of the other classes |

## Take the numbers out

`numbers` is a data frame with every estimate, not rounded:

```python
table = patients.add_model(
    "cox",
    time="days",
    event={"died": 1},
    predictors=["age", "sex"],
    reference={"sex": "Men"},
)
table.numbers[["column", "level", "versus", "statistic", "value"]]
```

`.explain()` says how one cell was calculated:

```python
table.explain("Women", "Hazard ratio (95% CI)")
```

## Checks

| Problem | Result |
|---|---|
| A predictor with categories has no `reference` | An error that says what to write |
| A text variable holds nearly only numbers, and for example `12,5` or `<0.5` | An error that names these values |
| A variable has only a few different whole numbers, and `classes` is missing | An error: say whether it is a class. `classes=[]` means that it is a number |
| The reference category is not in the data | An error that lists the valid categories |
| The event variable contains only one value, for example `yes`, and empty cells | An error. If empty means "no event", fill the variable first |
| A subject has several records | An error, except for `"mmrm"`, or if the subject is a predictor |
| A predictor is missing for some subjects | These subjects are excluded, and a note gives their number |
| No subject in a category had the event | The row shows `NE`, "not estimable", with a warning. `options={"method": "firth"}` gives an estimate |

For example, `race` holds text, and the call does not say which race the others are compared with:

```{.python .error}
mothers.add_model("logistic", event={"low_weight": "yes"}, predictors=["age", "race"])
```

## Parameters

All parameters: [`add_model`](../reference/table/add_model.md).
