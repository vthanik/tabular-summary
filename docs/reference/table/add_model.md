{{signature}}

All predictors of one step enter the model together, so each effect is adjusted for the others. To compare the
treatments of a table with means and percentages, [`.add_comparison()`](add_comparison.md) is shorter.

| `kind` | Outcome | Needs | Effect |
|---|---|---|---|
| `"linear"` | A number | `value` | Difference in means |
| `"logistic"` | Yes or no | `event` | Odds ratio |
| `"cox"` | Time to an event, with censoring | `time`, `event` | Hazard ratio |
| `"mmrm"` | A number at several visits | `value`, `time` | Difference at each visit |
| `"ordinal"` | Ordered classes, such as mild, moderate, severe | `value` | Odds ratio of a higher class |
| `"poisson"` | A count | `value`, often the exposure | Rate ratio |
| `"negative binomial"` | A count that varies more than a Poisson model allows, such as relapses | `value`, often the exposure | Rate ratio |

## See also

| | |
|---|---|
| [`Table.add_comparison`](add_comparison.md) | Compare the treatments of a table, also with covariates |
| [`Table.add_numbers`](add_numbers.md) | Estimates of another model |
| [`concat`](../concat.md) | One line above several steps |
| [`plot.forest`](../plot/forest.md) | Draw estimates with their intervals |
| [Regression models](../../guide/models.md) | User guide |

## Parameters

`kind`
:   Type of model, one of the names in the table below the parameters. Needed.

`value`
:   Variable with the outcome, for example `value="CHG"`. For all kinds except `"logistic"` and `"cox"`. A list, such as
    `value=["AUC", "CMAX"]`, prints one model for each outcome: its name, and below it the predictors.

    - `"poisson"` and `"negative binomial"`: a count for each subject, 0 if there was no event.
    - `"ordinal"`: the classes. Numbers go from low to high. For a text, write the order in `levels` of the
      [table](../table.md), the lowest first.

`time`
:   For `"cox"`, the variable with the time to the event or to the last contact. For `"mmrm"`, the variable with the
    visit, for example `time="AVISIT"`.

`event`
:   What means that it happened, for `"logistic"` and `"cox"`: `{"died": 1}`, or in ADaM data `{"CNSR": 0}`. A list
    means "one of these values", for example `{"outcome": ["died", "transplant"]}`.
    With several variables, all conditions must be true, and a note says so.

    For `"logistic"`, the name of a variable of yes and no is enough, for example `event="RESP24"`: `Y` and `N`, `yes`
    and `no`, 1 and 0, or `True` and `False`. A list, such as `event=["RESP24", "REMIT24"]`, prints one model for each
    outcome. A variable with other values needs the dictionary, also in the list: `[{"STATUS": "Dead"}, "RESP24"]`.

    A subject with an empty cell in this variable is left out of the model, and a note gives the number.

`predictors`
:   Variables that explain the outcome, for example `["smokes", "race", "age"]`. Needed.

    - Text is used as categories, with one effect for each category against the reference.
    - A number has one effect, for an increase of 1. `per` sets another increase.
    - A dictionary, such as `{"Model 1": ["smokes"], "Model 2": ["smokes", "age"]}`, puts several models beside each
      other, each below its name. A cell is empty if the model does not have the predictor.
    - `"smokes*race"` adds both variables and their interaction. The rows of one variable then hold for the reference of
      the other, and the last rows show how much the effect differs in the other classes.

`estimates`
:   `["crude", "adjusted"]` puts two results beside each other, in this order. One of the words alone works too. Default:
    one model with all predictors, without a label above the columns.

    - `"crude"`: each predictor in a model of its own, for results without adjustment. The `options`, such as strata, stay
      in each model.
    - `"adjusted"`: one model with all predictors.

    If the models do not have the same subjects, a note gives the numbers of both.

`classes`
:   The numbers that are used as categories, for example `classes=["ecog"]` for a score from 0 to 3. Text needs no word.

    - A predictor with few different whole numbers can be both. Without `classes` the step stops and asks.
      `classes=[]` says that they are all numbers.
    - Text stops too if three quarters or more of its different values are numbers, such as `"701"` or, with a decimal
      comma, `"12,5"`.
    - Text with a number and a limit, such as `"<0.5"` or `">100"`, stops as well: it looks like a measurement. Whole
      numbers without a gap are classes, such as `"0"`, `"1"`, `">=2"`, and so is text with a range, such as
      `"65 to 74"`.
    - `classes=["site"]` says that such a text holds categories.
    - A variable of the type `category` (Polars: `Categorical` or `Enum`) is a class and needs no word, also if its
      values are numbers.
    - If a text with some numbers, such as `"BLQ"`, `"0.5"`, `"1.0"`, is used as classes that do not print, a note
      names it.

`reference`
:   The class that the others are compared with, for example `reference={"race": "White"}`. Needed for each class
    whose estimate prints, because the numbers mean nothing without it. It always prints, and the order in `levels`
    never chooses it. A class in `levels` without subjects prints too, with 0 and `NE`. If
    `show` leaves out one side of an interaction, this side needs its reference too.

`per`
:   The increase that the estimate of a number belongs to, for example `per={"age": 10}` for the effect of 10 years.
    The row then says "per 10". The p-value stays the same. Default: 1.

`show`
:   The predictors that print, for example `show="smokes"`. The others stay in the model, and a note names them.
    Default: all.

`log`
:   `True` fits the logarithm of `value`, for example of drug concentrations. A class then prints the ratio of the
    geometric means. All values must be above 0. Only for `"linear"`.

`label`
:   The line without numbers above the rows of this step.

    - A text, for example `label="Adjusted for age"`. It stands above all rows of the step, and each predictor keeps its
      name.
    - `False` prints no name above the classes of a predictor.

    Without `label`, the text comes from `labels` of the [table](../table.md), then from the labels of a SAS file, and
    last it is the name of the variable. Use `labels` if you have many variables.

`stats`
:   The columns, as one text, a list, or a dictionary with your own labels.

    - `"n"`: subjects in the model. `"events"` and `"events (%)"`: those with the event.
    - `"estimate (ci)"`: the effect with its 95% interval. The label names it, such as "Odds ratio". Another
      level stands in the word: `"estimate (90% ci)"`.
    - `"estimate (se)"`: with the standard error, only for differences.
    - `"mean (ci)"` or `"mean (se)"`: the adjusted mean of each class (least squares mean): a mean, a percentage
      for `"logistic"`, or a rate for counts. Not for `"cox"` and `"ordinal"`.
    - `"statistic"` and `"p-value"`: the test of each estimate.

    Default: `n`, the events if there are any, the estimate with its interval, and the p-value.

`options`
:   What the analysis plan fixes, as a dictionary, for example `options={"ties": "exact"}`. [All options with their
    values](#options-what-the-analysis-plan-fixes).

`where`
:   Uses only these records in this step, for example `where={"AVISIT": "Week 24"}`. The conditions are written as in
    [`table`](../table.md), and the `where` of the table applies too. The steps before and after this one do not change.
    Default: all records of the table.

`data`
:   Another data frame for this step, for example `data=adqs`. It is joined with the subjects, as in
    [`table`](../table.md), so N and the treatments stay the same.

    The step then starts without the `where` of the table. If the table has a filter and `data` has this variable too,
    the step stops and asks: write the condition again, or `where={}` for all records. The next step uses the data of
    the table again. Default: the data of the table.

`per_subject`
:   Chooses one value for each subject in this step, for example
    `per_subject={"AVISITN": "highest"}`. It is written as in [`table`](../table.md), and replaces
    the rule of the table for this variable. Default: as in the table.

`row_groups`
:   Variables with a name for each value inside this step, for example `row_groups="race"`. `[]` is a step without the
    row groups of the table. Default: the row groups of the table.

## Examples

`births` has one row for each of 189 births, and `lung` one for each of 228 patients with lung cancer:

```python
import pandas as pd
import tabsummary as ts

births = pd.read_csv("data/births.csv")
lung = pd.read_csv("data/lung.csv")
labels = {
    "age": "Age (years)",
    "smokes": "Smokes",
    "race": "Race",
    "mother_weight": "Weight of the mother (pounds)",
    "birth_weight": "Birth weight (g)",
    "sex": "Sex",
    "ecog": "ECOG score",
}
mothers = ts.table(births, id="mother", labels=labels)
patients = ts.table(lung, one_row_per_subject=True, labels=labels)
```

### `"logistic"`: yes or no

`event` says what is counted. An odds ratio above 1 means higher odds of the event than in the reference:

```python
mothers.add_model(
    "logistic",
    event={"low_weight": "yes"},
    predictors=["age", "smokes", "race"],
    reference={"smokes": "no", "race": "White"},
)
```

### `"cox"`: time to an event

A hazard ratio below 1 means that the event comes later than in the reference:

```python
patients.add_model(
    "cox",
    time="days",
    event={"died": 1},
    predictors=["age", "sex"],
    reference={"sex": "Men"},
)
```

### `"linear"`: a number, with adjusted means

The difference is how much the birth weight differs from the reference, here in grams. `"mean (ci)"` in `stats` adds
the adjusted means:

```python
weight = {
    "value": "birth_weight",
    "predictors": ["smokes", "race", "age"],
    "reference": {"smokes": "no", "race": "White"},
}
mothers.add_model(
    "linear", stats=["n", "mean (ci)", "estimate (ci)", "p-value"], **weight
)
```

An adjusted mean is the mean of a class with all other predictors held equal.

`weight` is a dictionary with the words that several examples share. `**weight` passes them on.

### `"mmrm"`: all visits of a subject

An MMRM is one model for all visits. The interaction with the visit allows another treatment effect at each visit. A
visit at which all values are equal, such as a baseline visit with a change of 0 for everybody, has no variance: the
model leaves it out, and a note names it.

```python
adsl = pd.read_csv("data/adsl.csv")
adqs = pd.read_csv("data/adqs.csv")
efficacy = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01P",
    where={"EFFFL": "Y"},
    levels={"TRT01P": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
)
scores = efficacy.table(
    adqs, where={"AVISIT": ["Week 16", "Week 24"]}, labels={"BASE": "Baseline score"}
)
visits = {
    "value": "CHG",
    "time": "AVISIT",
    "predictors": ["TRT01P*AVISIT", "BASE*AVISIT"],
    "reference": {"TRT01P": "Placebo"},
}
scores.add_model("mmrm", stats=["n", "mean (se)", "estimate (ci)", "p-value"], **visits)
```

### `"ordinal"`: ordered classes

The order of the classes stands in `levels`, from the worst response to the best. Other values, such as "not
evaluable", are excluded:

```python
cancer = pd.read_csv("data/cancer_adsl.csv")
(
    ts.table(
        cancer,
        id="USUBJID",
        levels={"BOR": ["PD", "SD", "PR", "CR"]},
        labels={"BOR": "best response", "TRT01P": "Treatment"},
    ).add_model(
        "ordinal",
        value="BOR",
        predictors=["TRT01P"],
        reference={"TRT01P": "Chemotherapy"},
    )
)
```

### `"poisson"` and `"negative binomial"`: counts

`players` are athletes, and `injuries` has one row for each injury. The option `exposure` is the time at risk, here in
1,000 hours of training, so the adjusted rate is the number of injuries in 1,000 hours:

```python
players = pd.read_csv("data/players.csv")
injuries = pd.read_csv("data/injuries.csv")
players["injuries"] = players["player"].map(injuries["player"].value_counts()).fillna(0)
players["thousand_hours"] = players["hours"] / 1000
(
    ts.table(players, id="player", labels={"sport": "Sport"}).add_model(
        "negative binomial",
        value="injuries",
        predictors=["sport"],
        reference={"sport": "Football"},
        stats=["n", "mean (ci)", "estimate (ci)", "p-value"],
        options={"exposure": "thousand_hours"},
    )
)
```

### `value=`: the variable with the outcome

`value` names the variable of numbers that the model explains, here the birth weight in grams:

```python
mothers.add_model(
    "linear",
    value="birth_weight",
    predictors=["smokes"],
    reference={"smokes": "no"},
)
```

A list prints one model for each outcome. The predictors stand below its name, also if there is only one. The labels
come from `labels`:

```python
trial = pd.read_csv("data/crossover.csv")
products = ts.table(
    trial,
    id="SUBJECT",
    labels={"TREATMENT": "Treatment", "AUC": "AUC (h*ng/mL)", "CMAX": "Cmax (ng/mL)"},
)
products.add_model(
    "linear",
    value=["AUC", "CMAX"],
    log=True,
    predictors=["TREATMENT", "PERIOD", "SUBJECT"],
    classes=["PERIOD"],
    reference={"TREATMENT": "Reference"},
    show="TREATMENT",
    stats=["mean", "estimate (90% ci)"],
)
```

### `event=`: what means that it happened

`event` names a variable and its value. Here the event is a birth weight that is not low. An odds ratio below 1 means
that this is less likely if the mother smokes:

```python
mothers.add_model(
    "logistic",
    event={"low_weight": "no"},
    predictors=["smokes"],
    reference={"smokes": "no"},
)
```

A list prints one model for each outcome, with the labels from `labels`. Each model has its own subjects, and a note
names the outcome if some of them are not in it:

```python
births["light"] = births["birth_weight"] < 3000
ts.table(
    births,
    id="mother",
    labels={
        "low_weight": "Below 2,500 g",
        "light": "Below 3,000 g",
        "smokes": "Smokes",
    },
).add_model(
    "logistic",
    event=["low_weight", "light"],
    predictors=["smokes", "age"],
    reference={"smokes": "no"},
    show="smokes",
)
```

### `time=`: the variable with the time

For a Cox model, `time` names the variable with the time of each patient, until death or until the last contact:

```python
patients.add_model(
    "cox", time="days", event={"died": 1}, predictors=["age"], stats="estimate (ci)"
)
```

For an MMRM, it names the column [with the visit](#mmrm-all-visits-of-a-subject).

### `predictors=`: what explains the outcome

Each predictor gets its own rows, and each effect is adjusted for the other predictors. Here both are numbers, so an
effect is that of one year and of one pound:

```python
mothers.add_model("linear", value="birth_weight", predictors=["age", "mother_weight"])
```

A dictionary puts several models beside each other, for example to show how an effect changes with more predictors. Each
name is the label of a model. If the models do not have the same subjects, a note gives the numbers:

```python
mothers.add_model(
    "linear",
    value="birth_weight",
    predictors={
        "Model 1": ["smokes"],
        "Model 2": ["smokes", "race"],
        "Model 3": ["smokes", "race", "mother_weight"],
    },
    reference={"smokes": "no", "race": "White"},
    stats="estimate (ci)",
)
```

### `classes=`: numbers that are categories

`ecog` is a score from 0 to 3. In `classes`, each score is a class of its own and gets a row:

```python
patients.add_model(
    "cox",
    time="days",
    event={"died": 1},
    predictors=["age", "ecog"],
    classes=["ecog"],
    reference={"ecog": 0},
)
```

With `classes=[]`, the score is a number, and its effect is that of one point more:

```python
patients.add_model(
    "cox", time="days", event={"died": 1}, predictors=["age", "ecog"], classes=[]
)
```

### `reference=`: the class to compare with

Here both other classes are compared with the black mothers:

```python
mothers.add_model(
    "linear",
    value="birth_weight",
    predictors=["race"],
    reference={"race": "Black"},
)
```

### `per=`: the effect of 10 years

The hazard ratio of one year is close to 1. `per` gives that of 10 years, and the name of the row says so:

```python
patients.add_model(
    "cox",
    time="days",
    event={"died": 1},
    predictors=["age", "sex"],
    reference={"sex": "Men"},
    per={"age": 10},
)
```

### `estimates=`: crude and adjusted

A crude estimate comes from a model with this predictor only, and an adjusted one from the model with all of them:

```python
mothers.add_model(
    "logistic",
    event={"low_weight": "yes"},
    predictors=["age", "smokes"],
    reference={"smokes": "no"},
    estimates=["crude", "adjusted"],
    stats=["estimate (ci)", "p-value"],
)
```

For other labels, write `.column_headers({"Crude": "Unadjusted"})` after the step.

### `show=`: print one predictor

The model is the same. Only the rows of `smokes` print, and a note names the other predictors:

```python
mothers.add_model("linear", show="smokes", **weight)
```

### `label=`: the line above the rows

`label` is the text above the rows of a step. This line has no numbers, and the predictors keep their names:

```python
mothers.add_model("linear", show="smokes", label="Adjusted for race and age", **weight)
```

For another name of a predictor, write `labels={"smokes": "Mother smokes"}` in the table.

### `where=`: use only some records

Each step has a model for the mothers of one race. `where` holds for its own step only:

```python
low = {
    "event": {"low_weight": "yes"},
    "predictors": ["age", "smokes"],
    "reference": {"smokes": "no"},
}
(
    mothers
    .add_model("logistic", label="White mothers", where={"race": "White"}, **low)
    .add_model("logistic", label="Black mothers", where={"race": "Black"}, **low)
)
```

### `row_groups=`: a name for each value

`row_groups` makes a model for each value of a variable. So you need not write a step for each race:

```python
mothers.add_model("logistic", row_groups="race", **low)
```

If the table has row groups and one step needs none, write `row_groups=[]`.

### `data=`: rows from another data frame

`efficacy` is about the subjects. The step takes the scores from `adqs`. The treatment still comes from `efficacy`:

```python
dose = {"predictors": ["TRT01P"], "classes": ["TRT01P"], "reference": {"TRT01P": "Placebo"}}
efficacy.table(labels={"TRT01P": "Treatment"}).add_model(
    "linear", value="CHG", data=adqs, where={"AVISIT": "Week 24"}, **dose
)
```

### `per_subject=`: one value for each subject

Each subject has a score at several visits. `AVISITN` is the number of the visit, and 1 is baseline. So `"lowest"`
chooses the first visit after baseline of each subject:

```python
efficacy.table(adqs, labels={"TRT01P": "Treatment"}).add_model(
    "linear",
    value="CHG",
    where={"AVISITN": ">1"},
    per_subject={"AVISITN": "lowest"},
    **dose,
)
```

### `stats=`: what stands in a cell

Each entry is a column. A dictionary has your own labels:

```python
mothers.add_model(
    "linear",
    show="smokes",
    stats={"Births": "n", "Difference (SE)": "estimate (se)", "P": "p-value"},
    **weight,
)
```

With the usual columns, [`column_headers`](look.md#column_headers) changes one label. Write the word of the column,
"estimate (ci)" or the name of the estimate:

```python
mothers.add_model("logistic", show="smokes", **low).column_headers(
    {"odds ratio (ci)": "OR (95% CI)"}
)
```

### `log=`: ratios of geometric means

With `log=True`, the area under the curve, AUC, is analyzed on the logarithmic scale. The result is a ratio, 1.07 for a
mean that is 7% higher than that of the reference:

```python
products.add_model(
    "linear",
    value="AUC",
    log=True,
    predictors=["TREATMENT", "PERIOD", "SUBJECT"],
    classes=["PERIOD"],
    reference={"TREATMENT": "Reference"},
    show="TREATMENT",
    stats=["mean", "estimate (90% ci)"],
)
```

### An interaction

`"smokes*race"` asks if the effect of smoking differs between the races. The last rows show by how much:

```python
mothers.add_model(
    "logistic",
    event={"low_weight": "yes"},
    predictors=["smokes*race"],
    reference={"smokes": "no", "race": "White"},
)
```

With a number in the interaction, the rows of the class hold for the value 0 of the number. Subtract a typical value
first, for example 25 from the age.

### `options=`: what the analysis plan fixes

| Option | For | Values, the default first |
|---|---|---|
| `method` | logistic | `"maximum likelihood"`; `"firth"`, a penalized likelihood for rare events or a class without any event |
| `ci` | logistic, ordinal, cox | `"wald"`; `"profile"`, the profile likelihood, more accurate in small samples |
| `test` | logistic, ordinal, poisson, negative binomial, cox | `"wald"`; `"likelihood ratio"` |
| `weights` | linear, logistic, poisson, negative binomial, mmrm | For adjusted means: `"equal"` gives each class of the other predictors the same weight; `"observed"` weights them as in the data |
| `exposure` | poisson, negative binomial | Variable with the time at risk, above 0 in every row. Leave it out only if everybody was observed for the same time |
| `scale` | poisson | No correction; `"pearson"` or `"deviance"` make the intervals wider if the counts vary more than the model allows |
| `strata` | cox | Variable or list of variables. Subjects are compared only within the same stratum, and no effect prints for it |
| `ties` | cox | `"efron"`, `"breslow"`, `"exact"`, `"discrete"`, see below |
| `robust` | cox | `False`; `True` for robust standard errors if a subject has several records |
| `covariance` | mmrm | `"unstructured"` and six others, see below |
| `df` | mmrm | `"kenward-roger"`, `"satterthwaite"`, `"between-within"` |

No subject on placebo had a syncope, so the usual method cannot estimate the odds ratio. The method of Firth can, with
a wide interval. The likelihood ratio test belongs to the profile interval, so the two agree:

```python
adae = pd.read_csv("data/adae.csv")
fainted = adae.loc[adae["AEDECOD"] == "Syncope", "USUBJID"]
adsl["fainted"] = adsl["USUBJID"].isin(fainted)
(
    ts.table(adsl, id="USUBJID", labels={"TRT01A": "Treatment"}).add_model(
        "logistic",
        event={"fainted": True},
        predictors=["TRT01A"],
        reference={"TRT01A": "Placebo"},
        options={"method": "firth", "ci": "profile", "test": "likelihood ratio"},
    )
)
```

A Cox model with strata, where each ECOG score has its own baseline hazard:

```python
patients.add_model(
    "cox",
    time="days",
    event={"died": 1},
    predictors=["sex"],
    reference={"sex": "Men"},
    options={"strata": ["ecog"], "ties": "exact"},
)
```

### Tied times in a Cox model

| `ties` | Tied events | The same in SAS | The same in R |
|---|---|---|---|
| `"efron"` (default) | Good approximation of `"exact"` | `TIES=EFRON` | `"efron"`, the default |
| `"breslow"` | Simple approximation, weak with many ties | `TIES=BRESLOW`, the default | `"breslow"` |
| `"exact"` | The true times differ, but their order is not known | `TIES=EXACT` | |
| `"discrete"` | The events happened at the same time | `TIES=DISCRETE` | `"exact"` |

### Covariance and degrees of freedom of an MMRM

`k` is the number of visits. A structure with fewer parameters needs fewer subjects:

| `covariance` | Variance | Correlation of two visits | Parameters |
|---|---|---|---|
| `"unstructured"` | One for each visit | One for each pair | k(k + 1)/2 |
| `"heterogeneous toeplitz"` | One for each visit | One for each distance | 2k - 1 |
| `"toeplitz"` | The same for all | One for each distance | k |
| `"heterogeneous ar(1)"` | One for each visit | Decreases by the same factor with each visit | k + 1 |
| `"ar(1)"` | The same for all | Decreases by the same factor with each visit | 2 |
| `"heterogeneous compound symmetry"` | One for each visit | The same for all pairs | k + 1 |
| `"compound symmetry"` | The same for all | The same for all pairs | 2 |

The distance is the number of visits between two visits. Use the structure that your analysis plan names. It is never
replaced by another one: if the model does not converge, the step stops, and you write the next one of the plan.

- `"kenward-roger"` also corrects the standard errors for a small number of subjects.
- `"satterthwaite"` calculates only the degrees of freedom.
- `"between-within"` counts the subjects and the visits, without an estimate.

```python
scores.add_model(
    "mmrm",
    stats=["estimate (ci)", "p-value"],
    options={"covariance": "heterogeneous toeplitz", "df": "satterthwaite"},
    **visits,
)
```

### Errors

A class without a reference:

```{.python .error}
mothers.add_model("linear", value="birth_weight", predictors=["smokes"])
```

Text that should be a number. One value has a decimal comma:

```{.python .error}
typed = births.assign(age=births["age"].astype(str).replace("19", "19,5"))
ts.table(typed, id="mother").add_model(
    "linear", value="birth_weight", predictors=["age"]
)
```

A score from 0 to 3 can be a number or a class:

```{.python .error}
patients.add_model("cox", time="days", event={"died": 1}, predictors=["ecog"])
```

Rows that count subjects belong in a table of their own:

```{.python .error}
mothers.add_count("race").add_model(
    "linear", value="birth_weight", predictors=["age"]
)
```
