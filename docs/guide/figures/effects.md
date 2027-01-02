# Size of an effect

Each point is an estimate, and the line through it is the 95% confidence interval. If the line crosses the
value for no effect, the data are also compatible with no effect.

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/cancer_adsl.csv")
patients = ts.subject_data(
    adsl, id="USUBJID", by="TRT01P", levels={"TRT01P": ["Chemotherapy", "New drug"]},
    labels={"SEX": "Sex", "STAGE": "Stage", "ECOG": "ECOG score"},
)
```

## Forest plots

Make a table with subgroups and a comparison, and give it to `ts.plot.forest`. These are hazard ratios of death:

```python
adtte = pd.read_csv("data/cancer_adtte.csv")
table = (
    patients.table(
        adtte, where={"PARAMCD": "OS"}, subgroups=["SEX", "STAGE", "ECOG"]
    )
    .add_survival(time="AVAL", time_unit="months", event={"CNSR": 0})
    .add_comparison("hazard ratio (ci)", reference="Chemotherapy")
)
ts.plot.forest(table, favors=("New drug better", "Chemotherapy better"))
```

Each square is a hazard ratio, and a value below 1 is better for the new drug. The diamond is the result of all
subjects.

The results of a [regression model](../models.md) become a figure the same way:

```python
births = pd.read_csv("data/births.csv")
risks = ts.table(
    births,
    id="mother",
    labels={"age": "Age (years)", "smokes": "Smokes", "race": "Race"},
).add_model(
    "logistic",
    event={"low_weight": "yes"},
    predictors=["age", "smokes", "race"],
    reference={"smokes": "no", "race": "White"},
    per={"age": 5},  # the odds ratio for 5 years
)
ts.plot.forest(risks)
```

`ts.plot.forest` draws existing results from a data frame. Name the variables with the row name, the
estimate and the two limits. `columns` prints more of your data beside the names:

```python
results = pd.DataFrame({
    "trial": ["Trial 1", "Trial 2", "Trial 3", "All trials"],
    "patients": [212, 98, 341, 651],
    "ratio": [0.74, 0.91, 0.68, 0.73],
    "from": [0.55, 0.58, 0.53, 0.61],
    "to": [0.99, 1.43, 0.87, 0.87],
})
trials = ts.plot.forest(
    results,
    label="trial",
    estimate="ratio",
    conf_low="from",
    conf_high="to",
    overall="All trials",
    columns={"patients": "Patients"},
    measure="Hazard ratio",
)
trials
```

A method changes the part with its name. Here, the estimates move beside the names, and the axis gets
other limits:

```python
trials.text_columns({"estimate": "HR (95% CI)"}, loc="left").x_axis(
    limits=(0.5, 2), ticks=[0.5, 1, 2]
)
```

## Adverse events compared with placebo

The left panel shows the percentage of subjects in each group, and the right panel the difference from
placebo. The largest difference is at the top:

```python
adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    labels={"TRT01A": "Treatment"},
)

safety.plot.dots(
    adae,
    "AEDECOD",
    where={"TRTEMFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline High Dose"]},
    at_least="8%",
    labels={"AEDECOD": "Adverse event"},
).add_comparison("difference (ci)", reference="Placebo")
```

`"risk ratio (ci)"` shows the ratio instead of the difference. `row_groups` groups the events by a
variable, for example the preferred terms by system organ class with `row_groups="AEBODSYS"`.

## Volcano plot of all adverse events

Each point is an adverse event. Events that are more frequent with the high dose are on the right, and
those that are more frequent with placebo on the left. A higher point means a smaller p-value:

```python
two_groups = {"TRT01A": ["Placebo", "Xanomeline High Dose"]}
safety.plot.volcano(
    adae,
    "AEDECOD",
    where={"TRTEMFL": "Y"},
    levels=two_groups,
    reference="Placebo",
    label_points=6,
    labels={"AEDECOD": "Adverse event"},
)
```

The dashed line marks p = 0.05. `p_line=0.01` moves it. With this many tests, some small p-values occur by
chance. The figure helps to find events for closer review, and it does not prove a difference.

## Butterfly plot of two groups

Both sides have the same scale. Each subject is counted once per event, at the maximum severity:

```python
safety.plot.butterfly(
    adae,
    "AEDECOD",
    where={"TRTEMFL": "Y"},
    levels={**two_groups, "AESEV": ["MILD", "MODERATE", "SEVERE"]},
    stack="AESEV",
    at_least="8%",
    labels={"AEDECOD": "Adverse event", "AESEV": "Severity"},
)
```

Without `stack`, each bar has a single color.

## Parameters

All parameters: [`ts.plot.forest`](../../reference/plot/forest.md), [`ts.plot.dots`](../../reference/plot/dots.md),
[`ts.plot.volcano`](../../reference/plot/volcano.md), [`ts.plot.butterfly`](../../reference/plot/butterfly.md). For colors, axes
and reference lines, see [Change the appearance](../figures.md#change-the-appearance). For the parts of a
forest plot, see [Change a figure](../../reference/figure.md).
