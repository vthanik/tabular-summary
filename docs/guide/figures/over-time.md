# Values over time

Figures for repeated measurements, such as laboratory values, blood pressure, weight or drug
concentrations.

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
advs = pd.read_csv("data/advs.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    labels={"TRT01A": "Treatment"},
)
```

Polars works the same: write `import polars as pl` and `pl.read_csv`. Where the programs differ, you
see two tabs.

## Mean of each group

Vital signs hold several tests. `panels` names the variable with the tests, here `PARAM`, so each test gets a
panel:

```python
safety.plot.means(
    advs,
    "CHG",
    x="AVISIT",
    panels="PARAM",
    levels={"AVISIT": ["Week 8", "Week 16", "Week 24"]},
    labels={"AVISIT": "Visit", "CHG": "Change from baseline"},
)
```

The error bars are 95% confidence intervals. `stats="mean (se)"` and `stats="median (q1, q3)"` show other
statistics. `reference` shows the difference from one of the groups, for example from placebo with
`reference="Placebo"`.

For a figure of one test, select it with `where`:

```python
adlb = pd.read_csv("data/adlb.csv")
safety.plot.means(
    adlb,
    "AVAL",
    x="AVISIT",
    where={"PARAMCD": "BILI"},
    stats="median (q1, q3)",
    labels={"AVISIT": "Visit", "AVAL": "Bilirubin (umol/L)"},
)
```

`x` can be any variable, not only a time. Here: the mean age of men and women in each treatment group. The
subjects are the data, so only the variables are named:

```python
safety.plot.means("AGE", x="SEX", labels={"AGE": "Age (years)", "SEX": "Sex"})
```

## One line per subject

The weight of 50 chicks. `highlight` emphasizes two of them:

```python
chicks = pd.read_csv("data/chicks.csv")
ts.plot.lines(
    chicks,
    "weight",
    x="day",
    id="chick",
    highlight=[24, 35],
    labels={"weight": "Weight (g)", "day": "Day"},
).x_axis(ticks="every 7")
```

`by` colors the lines by the values of a variable, and `panels` draws one panel per value, for example with
`by="diet"` or `panels="diet"`. `stats="mean"` adds the mean as a thick line.

## Drug concentrations

`ts.plot.concentration` draws the mean concentration of each group with the standard deviation:

```python
adpc = pd.read_csv("data/adpc.csv")
drug = safety.plot.concentration(
    adpc,
    "AVAL",
    x="HOUR",
    levels={"TRT01A": ["Xanomeline Low Dose", "Xanomeline High Dose"]},
    lloq=0.01,
    below_lloq="half",
    below_lloq_where={"AVALC": "<BLQ"},
    labels={"HOUR": "Hours after the dose", "AVAL": "Concentration (ug/mL)"},
)
drug
```

`lloq` is the lower limit of quantification. What a lower value counts changes the mean, so `below_lloq` is
required: `"zero"`, `"half"`, `"limit"` or `"exclude"`. `below_lloq_where` finds these values in your data by
their text.

The peak is easy to read above. A log axis shows how fast the drug leaves the blood, and a line marks the
limit:

```python
drug.y_axis(scale="log").x_axis(ticks="every 4")
```

Over several days, `.add_refline()` marks each dose:
[drug concentration over two days](../../examples/figure-concentration.md).

## States over time

A subject is in one state at a time, for example in treatment or already discontinued. The data have one row
for each subject and period. Here, each subject of the safety population is followed for 26 weeks:

=== "pandas"

    ```python
    days = adsl[["USUBJID"]].assign(treated=adsl["TRTDURD"].clip(upper=182))
    stopped = days[days["treated"] < 182]
    periods = pd.concat(
        [
            days.assign(state="In treatment", start=0, end=days["treated"]),
            stopped.assign(state="Discontinued", start=stopped["treated"], end=182),
        ]
    )
    periods = periods.dropna(subset=["start", "end"])
    ```

=== "Polars"

    ```python
    days = adsl.select("USUBJID", treated=pl.col("TRTDURD").clip(upper_bound=182))
    stopped = days.filter(pl.col("treated") < 182)
    periods = pl.concat(
        [
            days.with_columns(state=pl.lit("In treatment"), start=0, end="treated"),
            stopped.with_columns(state=pl.lit("Discontinued"), start="treated", end=182),
        ],
        how="vertical_relaxed",
    )
    periods = periods.drop_nulls(["start", "end"])
    ```

```python
safety.plot.states(
    periods,
    "state",
    start="start",
    end="end",
    levels={"state": ["Discontinued", "In treatment"]},
).x_axis(ticks="every 28", label="Days")
```

The numbers below the axis are the subjects who are followed at this time. They are the 100%.

## Parameters

All parameters: [`ts.plot.means`](../../reference/plot/means.md), [`ts.plot.lines`](../../reference/plot/lines.md), [`ts.plot.concentration`](../../reference/plot/concentration.md), [`ts.plot.states`](../../reference/plot/states.md). For colors, axes
and reference lines, see [Change the appearance](../figures.md#change-the-appearance).
