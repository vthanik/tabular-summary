{{signature}}

A rate is a fair comparison if the treatments were observed for different lengths of time.

| `count=` | What it counts | The time |
|---|---|---|
| `"subjects"` | Subjects with at least one event. Also called exposure-adjusted incidence rate | The full time of each subject. With `until`, the time to the first event |
| `"events"` | All events, also repeated ones. Also called exposure-adjusted event rate | The full time of each subject |

## See also

| | |
|---|---|
| [`Table.add_count`](add_count.md) | Percentages instead of rates |
| [`concat`](../concat.md) | One line above several steps |
| [`Table.add_comparison`](add_comparison.md) | Rate ratio and rate difference |
| [`Table.add_survival`](add_survival.md) | Time to an event with Kaplan-Meier |
| [Adverse events and other events](../../guide/events.md) | User guide |

## Parameters

`variables`
:   Variable to count, with a row for each value, for example `add_rate("AEDECOD", ...)`. Several stand below each
    other. Without a variable, write `rows`: one row for each text that you write.

`inside`
:   The variable in which this one stands, for example `inside="AEBODSYS"`. A list has the outermost one first.

`rows`
:   Rows with numbers that you write yourself. A text has no influence on the numbers: it is only what prints.

    - One text, for example `rows="Any adverse event"`: one row for all records.
    - A dictionary, for example `rows={"Any event": {}, "Serious": {"AESER": "Y"}}`: one row for each text. Behind the
      text stands its condition, written as in `where`. `{}` is no condition.

    With a variable, one such row stands above the values, and with `inside` above the first class. Its rate is
    calculated from all these events, so it is not the sum of the rows below. `at_least` and `sort` never change it.
    Without a variable, they choose and sort the rows of the dictionary. A row with `{}` always prints, in its place.

`label`
:   The line without numbers above the rows of this step.

    - A text, for example `label="Rate of each term"`. It prints in place of the name of the variable.
    - `False` prints no line.

    Without `label`, the text comes from `labels` of the [table](../table.md), then from the labels of a SAS file, and
    last it is the name of the variable. Use `labels` if you have many variables. A call with two variables takes no
    text in `label`, because one text cannot name both. With `inside`, the line stands above the classes, and by default
    there is none.

`count`
:   What is counted: `"subjects"` or `"events"`. Needed, because both are common and the numbers differ. The table
    below the parameters says what each of them means, and a note below your table names it.

`time`
:   Variable of the subjects with the time under observation, for example `time="TRTDURD"`, the days on treatment.
    Needed. Subjects without an event count with their time too, so the variable must stand in the data of
    `ts.subject_data`.

    Subjects without a time are left out of the rates, and a note counts them. A time of 0 is possible, a negative
    one raises an error.

    With `inside="SEX"`, the rows of the women have the time of the women only.

`time_unit`
:   Unit of `time` and `until`: `"hours"`, `"days"`, `"weeks"`, `"months"` or `"years"`. Needed. A year has 365.25
    days or 12 months.

`until`
:   Variable of the events with the day of the event, counted from the start of the observation, for example
    `until="ASTDY"`. The time of a subject then ends at the first event of the row. Only with
    `count="subjects"`, and in the same unit as `time`.

    An event after the end uses the full time, and a note counts these events. An event without a day, or before
    the first dose, raises an error: choose the events with `where`. Default: the full time always counts.

`per`
:   What the rate refers to: a number and a unit, for example `per="100 years"`, `per="1000 days"` or `per="24 hours"`.
    A larger number avoids rates such as 0.02 for rare events.

`stats`
:   What stands in the cells.

    - `"rate (ci)"`: rate with its 95% confidence interval. The level and the method stand in the word, for example
      `"rate (90% byar ci)"`. [All methods](#the-interval-of-a-rate).
    - `"n"` or `"n (%)"`: subjects with an event.
    - `"events"`: number of events.
    - `"years"`: the time at risk, so that a reader can check the rate.
    - `"at risk"`: number of subjects with a known time.
    - Your own decimals, for example `"{rate:.1f}"`.

    A list gives one row for each entry, or one column for each with `stats_in_columns=True` in the
    [table](../table.md).

`where`
:   Uses only these records in this step, for example `where={"AESER": "Y"}` for serious events. The conditions are
    written as in [`table`](../table.md), and the `where` of the table applies too. The steps before and after this one
    do not change. Default: all records of the table.

    - **The time at risk** stays that of all subjects. With `until`, it ends at the first of the events that are left.
    - **With `per_subject`**, `where` comes first. Then one value of each subject is chosen from the records that are
      left.

`at_least`
:   Prints only rows that reach this limit in at least one treatment: a percentage of the subjects such as
    `"5%"`, a number of subjects such as `10`, or a function, as in [`add_count`](add_count.md). It is a limit for
    the subjects, never for the rate. Default: all rows.

`sort`
:   Order of the rows, by a rule.

    - `"frequency"`: the row with the most subjects first, or with the most events if `count="events"`.
    - `"events"`: the row with the most events first, also with `count="subjects"`.
    - `"alphabetical"`: from A to Z.

    With `inside`, a variable with an order keeps it, such as the grades below each term. The order comes from `levels`,
    from `per_subject`, or from the data: dates, an ordered category, or a variable with the numbers of the texts, such
    as `AESEVN`. `sort` then sorts the variables without an order. If all have one, it sorts the innermost.

    Default: the order of `levels`, or the order of the data.

`sort_by`
:   The name of one treatment, for example `sort_by="Xanomeline High Dose"`: the row with the most subjects there first. Write it in
    place of `sort`, not beside it.

`data`
:   Another data frame for this step, for example `data=adae`. It is joined with the subjects, as in
    [`table`](../table.md), so N and the treatments stay the same.

    The step then starts without the `where` of the table. If the table has a filter and `data` has this variable too,
    the step stops and asks: write the condition again, or `where={}` for all records. The next step uses the data of
    the table again. Default: the data of the table.

`per_subject`
:   Chooses one value for each subject in this step, for example
    `per_subject={"AESEV": ["MILD", "MODERATE", "SEVERE"]}`. It is written as in [`table`](../table.md), and replaces
    the rule of the table for this variable. Default: as in the table.

`row_groups`
:   Variables with a name for each value inside this step, for example `row_groups="AESEV"`. `[]` is a step without the
    row groups of the table. Default: the row groups of the table.

## Examples

`adsl` has the days on treatment in `TRTDURD`, and `adae` the day on which each event started in `ASTDY`:

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
safety = ts.subject_data(
    adsl, id="USUBJID", by="TRT01A", labels={"TRTDURD": "time on treatment"}
)
events = safety.table(
    adae,
    where={"TRTEMFL": "Y"},
    labels={"AEBODSYS": "System organ class", "AEDECOD": "Preferred term"},
)
```

### `count=`: events or subjects

`"events"` counts every event, also several of one subject:

```python
events.add_rate(
    rows="Any adverse event", count="events", time="TRTDURD", time_unit="days"
)
```

`"subjects"` counts each subject with an event once, so the rate is lower:

```python
events.add_rate(
    rows="Any adverse event", count="subjects", time="TRTDURD", time_unit="days"
)
```

### `time=`: the variable with the time

`time` names the variable of the subjects with the days on treatment. For each term, the events are divided by the days
of all subjects of the treatment, also of those without an event:

```python
events.add_rate(
    "AEDECOD", count="events", time="TRTDURD", time_unit="days", at_least="20%"
)
```

### `time_unit=`: the unit of the time

`time_unit` says what the numbers in the variable are. Here the data have a variable in years:

```python
in_years = adsl.assign(years=adsl["TRTDURD"] / 365.25)
(
    ts.subject_data(in_years, id="USUBJID", by="TRT01A")
    .table(adae, where={"TRTEMFL": "Y"})
    .add_rate(rows="Any adverse event", count="events", time="years", time_unit="years")
)
```

The rate is the same as with the days. Only the note about the length of a year is not needed here.

### `rows=`: rows that you write

The text is what prints. For several rows, write a dictionary. Behind each text stands its condition, and `{}` counts
all records. `count`, `time` and `until` stand once for all rows. With `until`, the time of each row ends at the first
event of this row:

```python
events.add_rate(
    rows={
        "Any adverse event": {},
        "Any severe adverse event": {"AESEV": "SEVERE"},
        "Any possibly related adverse event": {"AEREL": ["POSSIBLE", "PROBABLE"]},
    },
    count="events",
    time="TRTDURD",
    time_unit="days",
)
```

With a variable, the row stands above the values. With `inside`, it is the first row, and the classes follow. To hide
the empty lines, write [`.blank_lines(visible=False)`](look.md#blank_lines):

```python
events.add_rate(
    "AEDECOD",
    inside="AEBODSYS",
    rows="Any adverse event",
    count="events",
    time="TRTDURD",
    time_unit="days",
    at_least="20%",
)
```

### `label=`: the line above the rows

`label` is the text above the rows of a step. This line has no numbers:

```python
days = {"time": "TRTDURD", "time_unit": "days"}
events.add_rate("AESEV", label="Severity of the events", count="events", **days)
```

`days` is a dictionary with words that many steps share. `**days` passes them on.

The text in the step wins over `labels` of the table. [Which text wins](add_count.md#label-the-line-above-the-rows)

`label=False` prints no line. Use it if the title already says what the rows are:

```python
(
    events.add_rate("AESEV", label=False, count="events", **days)
    .title("Adverse events by severity")
)
```

### `where=`: use only some records

This row counts only the severe events. The time under observation stays the same, and the next step uses all events again:

```python
events.add_rate(
    rows="Severe adverse event",
    where={"AESEV": "SEVERE"},
    count="events",
    time="TRTDURD",
    time_unit="days",
)
```

### `data=`: rows from another data frame

The table is about the subjects. The second step counts records of `adae`. The time and the treatments come from the
subjects, as always:

```python
(
    safety.table()
    .add_summary("TRTDURD", stats="sum", label="Days on treatment, all subjects")
    .add_rate(
        rows={"Any": {}, "Severe": {"AESEV": "SEVERE"}},
        data=adae,
        label="Adverse events",
        count="events",
        **days,
    )
)
```

For several steps with these data below one line, use [`ts.concat`](../concat.md#different-data).

### `per_subject=`: one value for each subject

Each subject counts once, with the most severe event:

```python
events.add_rate(
    "AESEV",
    label="Subjects by highest severity",
    per_subject={"AESEV": ["MILD", "MODERATE", "SEVERE"]},
    count="subjects",
    **days,
)
```

### `row_groups=`: a name for each value

The second step has a name for each severity:

```python
(
    events
    .add_rate(rows="Any adverse event", count="events", **days)
    .add_rate("AEDECOD", row_groups="AESEV", count="events", at_least="12%", **days)
)
```

If the table has row groups and one step needs none, write `row_groups=[]`.

### `inside=`: preferred terms within their class

`inside` names the variable of the outer rows. Each term stands below its class:

```python
events.add_rate(
    "AEDECOD",
    inside="AEBODSYS",
    count="events",
    time="TRTDURD",
    time_unit="days",
    stats="rate",
    at_least="10%",
)
```

### `at_least=`: only the frequent values

At least 12% of the subjects in one of the treatments had the term. The limit looks at the subjects, not at the rate:

```python
events.add_rate(
    "AEDECOD", count="events", time="TRTDURD", time_unit="days", at_least="12%"
)
```

### `sort=` and `sort_by=`: the order of the rows

The term with the most subjects stands first, all treatments together:

```python
events.add_rate(
    "AEDECOD", count="subjects", time="TRTDURD", time_unit="days", at_least="12%", sort="frequency"
)
```

The term with the most events on the high dose stands first:

```python
events.add_rate(
    "AEDECOD",
    count="events",
    time="TRTDURD",
    time_unit="days",
    at_least="12%",
    sort_by="Xanomeline High Dose",
)
```

### `stats=`: what stands in a cell

A list gives one row for each word. `"n"` counts the subjects with an event, `"events"` the events and `"years"` the
time at risk, so a reader can check the rate:

```python
events.add_rate(
    rows="Any adverse event",
    count="events",
    time="TRTDURD",
    time_unit="days",
    stats=["n", "events", "years", "rate (ci)"],
)
```

### `per=`: what the rate refers to

The default is 100 years. Here it is 1,000 days:

```python
events.add_rate(
    rows="Any adverse event",
    count="events",
    time="TRTDURD",
    time_unit="days",
    per="1000 days",
)
```

### `until=`: the time to the first event

`until` names the variable with the day of the event. The time of a subject then ends at the first event of the row, so
the two rows have different times at risk:

```python
first = {"count": "subjects", "time": "TRTDURD", "time_unit": "days"}
(
    events.add_rate(
        rows="Any adverse event", until="ASTDY", stats=["n", "years", "rate (ci)"], **first
    ).add_rate(
        rows="Severe",
        where={"AESEV": "SEVERE"},
        until="ASTDY",
        stats=["n", "years", "rate (ci)"],
        **first,
    )
)
```

`first` is a dictionary with the words that both steps share. `**first` passes them on.

### The interval of a rate

The default is the exact 95% interval. Another level and another method stand in `stats`:

```python
events.add_rate(
    rows="Any adverse event",
    count="events",
    time="TRTDURD",
    time_unit="days",
    stats="rate (90% byar ci)",
)
```

| Word | Method |
|---|---|
| `exact` | From the Poisson distribution, the default. Never too narrow |
| `byar` | An approximation that is close to the exact method |
| `log` | Normal approximation of the logarithm of the rate |
| `normal` | Normal approximation. Inaccurate for few events |

These intervals assume that the events of one subject are independent. If a few subjects have most of the events, the
interval of `count="events"` is too narrow.

### Errors

Nobody says what is counted:

```{.python .error}
events.add_rate("AEDECOD", time="TRTDURD", time_unit="days")
```

A label without a variable. For a row with numbers write `rows=`:

```{.python .error}
events.add_rate(label="Any adverse event", count="events", **days)
```

The time stands in the events, so the time of subjects without an event is unknown:

```{.python .error}
events.add_rate("AEDECOD", count="events", time="ASTDY", time_unit="days")
```

`until` with all events:

```{.python .error}
events.add_rate(
    "AEDECOD", count="events", time="TRTDURD", time_unit="days", until="ASTDY"
)
```
