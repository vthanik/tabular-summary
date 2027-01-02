{{signature}}

## See also

| | |
|---|---|
| [`plot.shift`](shift.md) | Laboratory values after baseline against baseline |
| [`plot.profile`](profile.md) | Values, doses and events of one subject |
| [`Table.add_count`](../table/add_count.md) | Number of subjects with an event |
| [Change a figure](../figure.md) | Legend, axes, colors, texts and size: a method for each part |
| [Laboratory values](../../guide/figures/laboratory.md) | User guide |

## Parts

{{parts}}

## Parameters

`data`
:   Data frame with one row for each subject, test and visit. It may contain other tests. Exclude
    visits before treatment with `where`, for example `where={"AVISITN": ">1"}` if visit number 1 is the
    baseline.

`y`
:   Variable with the measured values: `y="AVAL"`. The highest value of each subject is
    used.

`parameter`
:   Variable with the name of the test: `parameter="PARAMCD"`. `liver` and `bilirubin` refer to its values.

`liver`
:   Liver enzyme, as named in the variable of `parameter`.

    - A single test, for example `liver="ALT"`.
    - A list of tests, for example `liver=["ALT", "AST"]`. The highest value of all of them is used,
      as in the usual definition.
    - Alkaline phosphatase, for an injury of the bile ducts, for example `liver="ALP"`. Hy's law does not
      apply to it, so the upper right quadrant is then called `Both high`.

`bilirubin`
:   Name of total bilirubin in the variable of `parameter`, for example `bilirubin="BILI"`. Do not use direct
    bilirubin.

`uln`
:   Upper limit of normal, by which all values are divided.

    - `uln=1`: if the values are multiples of the limit already.
    - A variable with the limit of each row, for example `uln="ANRHI"`.

`time`
:   Numeric variable with the day: `time="ADY"`. The two elevations must then occur within
    `within_days`. A subject with both, but further apart, is marked with a cross and counted in
    parentheses, such as `(+1)`. Default: at any time.

`within_days`
:   Maximum number of days between the two elevations. Requires `time`. Default: 30. A note
    gives the number.

`limits`
:   Thresholds as multiples of the upper limit of normal, for the liver enzyme (greater than or
    equal) and for bilirubin (greater than). The default, `(3, 2)`, is the usual definition of Hy's
    law.

`label_points`
:   Subjects to name in the plot, for example `label_points=["01-705-1310"]`. Default: the possible cases. A list
    replaces them, and `label_points=[]` names nobody.

    A name stands beside its point, or farther away with a line to it. A note counts the names that do not
    fit. [`.data_labels()`](../figure/legend-and-texts.md#data_labels) changes their look.

## Examples

The data come from a public CDISC study. `adsl` has one row for each subject, and `adlb` one row
for each subject, laboratory test and visit. ALT and AST are liver enzymes, and `ANRHI` is the
upper limit of normal.

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adlb = pd.read_csv("data/adlb.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={"TRT01A": "Treatment"},
)
after = {"AVISITN": ">1"}
```

### `y=`, `parameter=` and `bilirubin=`: the values and the tests

`y` is the variable with the values, and `parameter` the variable with the name of the test. `liver` and `bilirubin` are
its values for the liver enzyme and total bilirubin, and `uln` is the variable with the upper limit of normal.
`where` excludes the visit before treatment. Nobody is in the upper right quadrant here. A subject there has its
name beside the point, as in the next example:

```python
safety.plot.hys_law(
    adlb,
    y="AVAL",
    parameter="PARAMCD",
    liver="ALT",
    bilirubin="BILI",
    uln="ANRHI",
    where=after,
)
```

### Without `ts.subject_data`

This small simulated data frame has four subjects. Subjects 1 and 2 are in the upper right
quadrant and require a closer review:

```python
labs = pd.DataFrame({
    "patient": [1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4],
    "test": ["ALT", "AST", "BILI"] * 4,
    "day": [29, 29, 36, 29, 29, 120, 15, 15, 15, 57, 57, 57],
    "value": [210, 150, 52, 190, 100, 48, 40, 150, 14, 25, 22, 11],
    "limit": [40, 35, 21] * 4,
})
ts.plot.hys_law(
    labs,
    "value",
    id="patient",
    parameter="test",
    liver="ALT",
    bilirubin="BILI",
    uln="limit",
)
```

### `liver=`: ALT, AST or both

With a list, the higher value of the two is used. Subject 3 has a normal ALT but a high AST, and
moves to the right:

```python
ts.plot.hys_law(
    labs,
    "value",
    id="patient",
    parameter="test",
    liver=["ALT", "AST"],
    bilirubin="BILI",
    uln="limit",
)
```

### `time=`: elevations close in time

Set the variable with the day. Both values must then be high within 30 days. Subject 2 had the
high bilirubin three months after the high ALT and is drawn as a cross:

```python
ts.plot.hys_law(
    labs,
    "value",
    id="patient",
    parameter="test",
    liver="ALT",
    bilirubin="BILI",
    uln="limit",
    time="day",
)
```

### `within_days=`: the time window

With 100 days, both subjects are possible cases:

```python
ts.plot.hys_law(
    labs,
    "value",
    id="patient",
    parameter="test",
    liver="ALT",
    bilirubin="BILI",
    uln="limit",
    time="day",
    within_days=100,
)
```

How subjects are classified:

| Subject | Result |
|---|---|
| Liver enzyme is exactly 3 times the limit | Elevated |
| Bilirubin is exactly 2 times the limit | Not elevated, it must be above |
| Both are elevated within the time window | Possible case |
| Both are elevated, but further apart | Cross, counted as `(+1)`. Not a possible case |
| Both are elevated, but a day is missing | Not a possible case, with a note |
| One of the two tests is missing | Not shown, with a note |

### `uln=`: the upper limit of normal

If your variable contains multiples of the upper limit, use `uln=1`:

```python
labs["times"] = labs["value"] / labs["limit"]
ts.plot.hys_law(
    labs,
    "times",
    id="patient",
    parameter="test",
    liver="ALT",
    bilirubin="BILI",
    uln=1,
)
```

### `limits=`: change the thresholds

The first number applies to the liver test, the second to bilirubin. The defaults are 3 and 2.
Lower limits detect more subjects:

```python
safety.plot.hys_law(
    adlb,
    "AVAL",
    parameter="PARAMCD",
    liver="ALT",
    bilirubin="BILI",
    uln="ANRHI",
    time="ADY",
    where=after,
    limits=(1.5, 1),
)
```

### `label_points=`: name some subjects

By default, only the possible cases have their names. A list names the subjects that you want to see:

```python
safety.plot.hys_law(
    adlb,
    "AVAL",
    parameter="PARAMCD",
    liver="ALT",
    bilirubin="BILI",
    uln="ANRHI",
    where=after,
    label_points=["01-705-1310", "01-708-1286", "01-701-1239"],
)
```

### `.data_labels("n (%)")`: percent in the quadrants

The percent is calculated from all subjects with both tests in the plot:

```python
safety.plot.hys_law(
    adlb,
    "AVAL",
    parameter="PARAMCD",
    liver="ALT",
    bilirubin="BILI",
    uln="ANRHI",
    where=after,
).data_labels("n (%)")
```

### `panels=`: one panel for each value of a variable

The numbers in the quadrants then have no text, and a note explains them:

```python
safety.plot.hys_law(
    adlb,
    "AVAL",
    parameter="PARAMCD",
    liver="ALT",
    bilirubin="BILI",
    uln="ANRHI",
    where=after,
    panels="SEX",
    levels={"SEX": {"Women": "F", "Men": "M"}},
)
```

### `.data_labels()`: the texts in the plot

`.data_labels()` changes the names of the subjects and the numbers in the corners.
`.add_stats(visible=False)` leaves out the numbers in the legend:

```python
ts.plot.hys_law(
    labs,
    "value",
    id="patient",
    parameter="test",
    liver="ALT",
    bilirubin="BILI",
    uln="limit",
).data_labels(color="gray", fontsize=7).add_stats(visible=False)
```

`plot.numbers` has a row for each subject with both values, and the column `possible`. `plot.results`
has the number of subjects of each group in each quadrant.

### Errors

A name that is not in the variable of `parameter`:

```{.python .error}
ts.plot.hys_law(
    labs,
    "value",
    id="patient",
    parameter="test",
    liver="ALAT",
    bilirubin="BILI",
    uln="limit",
)
```

A subject that does not exist. The message suggests the closest ids:

```{.python .error}
ts.plot.hys_law(
    labs,
    "value",
    id="patient",
    parameter="test",
    liver="ALT",
    bilirubin="BILI",
    uln="limit",
    label_points=["12"],
)
```
