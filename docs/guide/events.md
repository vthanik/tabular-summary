# Adverse events and other events

A subject can have several events, and each event is one row of the data: adverse events, medications,
diagnoses, injuries. `add_count` counts the **subjects** with an event. A subject with three headaches is
counted once in the row `Headache`.

| Term | Meaning |
|---|---|
| Event | One row of the data, for example one headache of one subject |
| Preferred term | The standard name of the event, for example `Headache` |
| System organ class | The group of terms it belongs to, for example `Nervous system disorders` |
| Severity | Mild, moderate or severe |
| N | The number of subjects in a treatment, also those without an event |

You need two data sets: one row for each subject, and one row for each event. `ts.subject_data` says who
takes part and what the treatments are. `safety.table(...)` then takes the events:

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")  # one row for each subject
adae = pd.read_csv("data/adae.csv")  # one row for each adverse event

safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={
        "AEBODSYS": "System organ class",
        "AEDECOD": "Preferred term",
        "AESEV": "Severity",
    },
)
events = safety.table(adae, where={"TRTEMFL": "Y"})
```

Polars works the same: write `import polars as pl` and `pl.read_csv`. Where the programs differ, you
see two tabs.

`where={"TRTEMFL": "Y"}` keeps the events that began after the first dose. The subjects without such an
event stay in N. The treatment of an event comes from `adsl`, so `adae` does not need a treatment variable.

`events` has no rows yet. The examples below add them.

## Create an overview table

`add_count` without a variable counts the unique subjects (`id`) in the data: each subject with at least one event, and
each of them once. `rows` adds one such row for each text. Behind the text stands which events count, and `{}` counts
all of them:

```python
(
    events.add_count(
        rows={
            "Any adverse event": {},
            "Any serious adverse event": {"AESER": "Y"},
            "Any drug-related adverse event": {"AEREL": ["PROBABLE", "POSSIBLE", None]},
            "Any severe adverse event": {"AESEV": "SEVERE"},
            "Any adverse event leading to death": {"AEOUT": "FATAL"},
        }
    )
)
```

`None` stands for a missing value. Here an event with a missing relationship counts as related, which is
the conservative choice. Leave `None` out to count only the recorded values.

## List the terms

Name a variable, and each of its values gets a row:

```python
events.add_count("AEDECOD", at_least="10%", sort="frequency")
```

- `at_least="10%"` prints a term if 10% or more of the subjects have it in at least one treatment. A number
  counts subjects: `at_least=5` means five subjects. A note below the table states the limit.
- `sort="frequency"` puts the most frequent term first, over all treatments together. Without `sort`, the
  terms are in alphabetical order.

`top=10` prints the ten most frequent terms instead, over all treatments together:

```python
events.add_count("AEDECOD", top=10, sort="frequency")
```

## List the terms by class

Name the term, and the variable of its class in `inside`. The step with `rows` adds a first row that counts every
subject with an event:

```python
(
    events
    .add_count(rows="Any adverse event")
    .add_count("AEDECOD", inside="AEBODSYS", at_least="10%", sort="frequency")
)
```

`at_least` looks at the terms. The first row also counts the events of the terms that are not shown. A class is printed
if one of its terms is, and its number still counts the subjects with a term that is not shown.

## Count medications, medical history and protocol deviations

Other events work in the same way. Medications by class:

```python
adcm = pd.read_csv("data/adcm.csv")
medications = safety.table(
    adcm, labels={"CMCLAS": "Medication class", "CMDECOD": "Medication"}
)
(
    medications
    .add_count(rows="Any medication")
    .add_count("CMDECOD", inside="CMCLAS", at_least="8%", sort="frequency")
)
```

The diseases before the study:

```python
admh = pd.read_csv("data/admh.csv")
history = safety.table(admh, labels={"MHBODSYS": "System organ class", "MHDECOD": "Disease"})
(
    history
    .add_count(rows="Any disease")
    .add_count("MHDECOD", inside="MHBODSYS", at_least="15%", sort="frequency")
)
```

Protocol deviations. Here `rows` stands in the same step as the variable, and its row is the first one:

```python
addv = pd.read_csv("data/addv.csv")
deviations = safety.table(addv, labels={"DVCAT": "Category", "DVTERM": "Deviation"})
deviations.add_count("DVTERM", inside="DVCAT", rows="Any deviation")
```

## Sort the rows by descending frequency

The order has three forms:

| You write | Order |
|---|---|
| Nothing | The order of `levels`, or the alphabet if there are no `levels` |
| `sort="frequency"` | Number of subjects in all treatments together, largest first |
| `sort_by="Xanomeline High Dose"`, the name of a treatment | Number of subjects in this treatment, largest first |

With two variables, the classes are sorted first, and then the terms within each class. `total=True` in the
table shows the sum over the treatments:

```python
(
    safety.table(adae, where={"TRTEMFL": "Y"}, total=True)
    .add_count("AEDECOD", inside="AEBODSYS", at_least="10%", sort="frequency")
)
```

The most frequent terms of the high dose first:

```python
events.add_count("AEDECOD", at_least="10%", sort_by="Xanomeline High Dose")
```

If the data have a numeric variable with the order, for example `ASOCN` for the system organ classes, write
its name in `levels` and leave `sort` out: `levels={"AEBODSYS": "ASOCN"}`.

## Count subjects and events

`stats` says what stands in a cell. Subjects, percent and the number of events in one cell:

```python
events.add_count("AEDECOD", at_least="12%", sort="frequency", stats="n (%) [events]")
```

A list gives each number a row of its own. Write `stats_in_columns=True` to get columns instead:

```python
(
    safety.table(adae, where={"TRTEMFL": "Y"}, stats_in_columns=True)
    .add_count("AEDECOD", at_least="12%", sort="frequency", stats=["n (%)", "events"])
)
```

Other words for `stats` are `"n"`, `"n/N (%)"` and `"% (90% exact ci)"`, a percent with its confidence
interval.

## Show the highest grade

A subject with a mild and a severe rash belongs in one row, `Severe`. `per_subject` says which event of a
subject counts. The severities here are text, so list them. The last one in the list wins, so write
the worst last:

```python
severity = safety.table(
    adae,
    where={"TRTEMFL": "Y"},
    per_subject={"AESEV": ["MILD", "MODERATE", "SEVERE"]},
    levels={"AESEV": {"Mild": "MILD", "Moderate": "MODERATE", "Severe": "SEVERE"}},
)
(
    severity
    .add_count("AESEV", rows="Any adverse event")
    .add_count("AESEV", inside="AEDECOD", at_least="15%", sort="frequency")
)
```

`Mild` below the first row is a subject whose worst event was mild, so the three severities add up to this row. Below
a term, the worst event of this term counts, and the three severities add up to the row of the term.
`levels` gives the rows their text and their order.

With `stats_in_columns=True`, each statistic has a column. A statistic that only one step has gets a column that is
empty in the rows of the other steps. Here only the first step counts events, so `Events` is empty beside the
severities:

```python
(
    safety.table(adae, where={"TRTEMFL": "Y"}, stats_in_columns=True)
    .add_count(rows="Any adverse event", stats=["n (%)", "events"])
    .add_count(
        "AESEV",
        label="Highest severity",
        per_subject={"AESEV": ["MILD", "MODERATE", "SEVERE"]},
    )
)
```

For numeric grades, `"highest"` or `"lowest"` is enough. These data have the toxicity grades 1 to 5 of a
cancer study, and each grade gets a column:

```python
cancer_adsl = pd.read_csv("data/cancer_adsl.csv")
cancer_adae = pd.read_csv("data/cancer_adae.csv")
patients = ts.subject_data(cancer_adsl, id="USUBJID", by="TRT01P")
grades = patients.table(
    cancer_adae,
    columns=["TRT01P", "AETOXGR"],
    per_subject={"AETOXGR": "highest"},
    levels={"AETOXGR": {"Grade 1-2": [1, 2], "Grade 3-5": [3, 4, 5]}},
    labels={"AEDECOD": "Preferred term", "AETOXGR": "toxicity grade"},
)
grades.add_count("AEDECOD", at_least="20%", sort="frequency")
```

A grade in the columns needs `per_subject`. Without it, a subject could stand in two columns, and the
table stops:

```{.python .error}
patients.table(cancer_adae, columns=["TRT01P", "AETOXGR"]).add_count("AEDECOD")
```

`"each"` allows it. Use it if the columns overlap by design, as in [events by time on
treatment](../examples/adverse-events-time.md).

## Say what 100% is

By default, 100% is N: all subjects of the treatment, also those without an event. `denominator` changes
it, for the whole table or for one `add_count`:

| `denominator` | 100% is |
|---|---|
| `"column_n"` | All subjects of the column. The default |
| `"with_record"` | The subjects with at least one row in the data of the table, here at least one adverse event |
| `"with_value"` | The subjects with a value in the counted variable |
| `"row_total"` | The total of the row over all treatments. If another variable, such as the severity, stands beside the treatment: the total within each treatment |
| `denominator_by="AEBODSYS"` in its place, a variable that splits the rows or columns | The subjects with the same value of this variable |

A percent of the subjects with an adverse event, instead of all subjects:

```python
(
    safety.table(adae, where={"TRTEMFL": "Y"}, denominator="with_record")
    .add_count("AEDECOD", at_least="15%", sort="frequency")
)
```

With `"row_total"`, the columns of a treatment add up to 100% in each row. Here you see how severe a term was in
the subjects who had it:

```python
(
    safety.table(
        adae,
        where={"TRTEMFL": "Y"},
        columns=["TRT01A", "AESEV"],
        per_subject={"AESEV": ["MILD", "MODERATE", "SEVERE"]},
        levels={"AESEV": {"Mild": "MILD", "Moderate or severe": ["MODERATE", "SEVERE"]}},
        denominator="row_total",
    )
    .add_count("AEDECOD", at_least=13, sort="frequency")
)
```

`denominator_by` is used most for [shift tables](shift.md), where 100% is the number of subjects with the same
result at baseline.

If 100% is not N, a note below the table says what it is. To print the number in the cells, as in `8/65 (12.3)`,
write `stats="n/N (%)"`.

## Count results at a visit

Laboratory results have one row for each test and visit. `row_groups` makes a block for each test, and
within it for each visit. At the later visits some subjects have left the study, so 100% is the number of
subjects with a result, `"with_record"`:

```python
adlb = pd.read_csv("data/adlb.csv")
(
    safety.table(
        adlb,
        where={"PARAMCD": ["ALT", "CREAT"], "AVISITN": ">1"},
        row_groups=["PARAM", "AVISIT"],
        levels={"AVISIT": "AVISITN"},
        labels={"PARAM": "Test", "AVISIT": "Visit"},
        denominator="with_record",
    )
    .add_count(rows={"Above the normal range": {"ANRIND": "HIGH"}}, stats="n/N (%)")
)
```

The condition stands in `rows`, and not in `where`. `where` would also decide who is 100 %.
`levels={"AVISIT": "AVISITN"}` sorts the visits by their number.

## Events that nobody has yet

A value in `where` that no record holds stops the table, because it may be a typing error. If it is right and
nobody has the event yet, name the value in `levels`. Then the row prints 0:

=== "pandas"

    ```python
    early = adae[adae["AEOUT"] != "FATAL"]
    ```

=== "Polars"

    ```python
    early = adae.filter(pl.col("AEOUT") != "FATAL")
    ```

```python
(
    safety.table(early, where={"TRTEMFL": "Y"}, levels={"AEOUT": ["FATAL"]})
    .add_count(rows="Any adverse event")
    .add_count(rows="Fatal", where={"AEOUT": "FATAL"})
)
```

A list of terms without any record prints "No data", or the words of
[`.no_data()`](../reference/table/look.md#no_data).

## Events that only some subjects can have

Only men can have a prostate disorder. One of 86 subjects on placebo had one, which is 1.2%. But only 33 of
them are men, so the right percent is 1 of 33, or 3.0%. In `at_risk`, give the text of the row, and then the
condition for the subjects who can have the event:

```python
(
    safety.table(
        adae,
        where={
            "TRTEMFL": "Y",
            "AEDECOD": ["Benign prostatic hyperplasia", "Pruritus"],
        },
    )
    .add_count(
        "AEDECOD",
        stats="n/N (%)",
        at_risk={"Benign prostatic hyperplasia": {"SEX": "M"}},
    )
)
```

This row counts only men. All other rows and N in the column header stay as they are.

## Select rows with your own rule

`at_least` also takes a function, for a rule that a percent cannot express. It gets a row with `label`, `n`
and `percent`, and answers `True` for a row to print. `n` and `percent` hold one number for each treatment.
This example prints the terms that are more frequent with the high dose than with placebo, by 10 percentage
points or more:

```python
events.add_count(
    "AEDECOD",
    at_least=lambda row: (
        row.percent["Xanomeline High Dose"] - row.percent["Placebo"] >= 10
    ),
)
```

For a limit over all treatments together, add their numbers: `at_least=lambda row: sum(row.n.values()) >= 15`.

## Show subgroups

With a variable of the subjects in `row_groups`, 100% is the number of women or men in each treatment. The
label row of each row group shows this N:

```python
(
    safety.table(
        adae,
        where={"TRTEMFL": "Y"},
        row_groups="SEX",
        levels={"SEX": {"Women": "F", "Men": "M"}},
        labels={"SEX": "Sex"},
    )
    .add_count("AEDECOD", at_least="20%", sort="frequency")
)
```

To see women and men side by side, put the variable into `columns`:

```python
(
    safety.table(
        adae,
        where={"TRTEMFL": "Y"},
        columns=["TRT01A", "SEX"],
        levels={"SEX": {"Women": "F", "Men": "M"}},
    )
    .add_count("AEDECOD", at_least="20%", sort="frequency")
)
```

`pages="SEX"` starts a page for each value. More about this: [Subgroups](subgroups.md).

## Compare with placebo

```python
(
    events
    .add_count("AEDECOD", at_least="10%", sort="frequency")
    .add_comparison(
        "difference (ci)", "p-value", reference="Placebo", groups="Xanomeline High Dose", tests="fisher"
    )
)
```

[More about comparisons](compare.md). With many terms, some p-values are small by chance alone. No
correction is made for the number of terms.

## Adjust for exposure time

A subject treated for a year has more time to develop an adverse event than one who discontinues after a
week. The exposure-adjusted incidence rate accounts for this: the number of subjects with an event, divided
by the total time at risk. `add_rate` calculates it. Without a variable, `rows="Any adverse event"` gives one row for
all events:

```python
rates = safety.table(adae, where={"TRTEMFL": "Y"}, stats_in_columns=True).add_rate(
    "AEDECOD",
    count="subjects",
    time="TRTDURD",
    time_unit="days",
    until="ASTDY",
    per="100 years",
    stats=["n", "rate (ci)"],
    at_least="15%",
    sort="frequency",
)
rates
```

| Argument | Value |
|---|---|
| `count` | `"subjects"` counts each subject once, with the first event. `"events"` counts all events |
| `time` | The variable of the subject data with the time on treatment |
| `time_unit` | The unit of this variable: `"hours"`, `"days"`, `"weeks"`, `"months"` or `"years"` |
| `until` | The variable with the day of the event. A subject is no longer at risk after the first event |
| `per` | What the rate refers to. `"100 years"` is the default |

The first three are needed. Without `until`, the whole time of a subject counts, also the time after the
event, and the rate is lower.

`at_least` looks at the percent of subjects, as in `add_count`. It is no limit for the rate.

The confidence interval is the exact Poisson interval. `"rate (byar ci)"`, `"rate (log ci)"` and
`"rate (normal ci)"` give others. Write a pattern in braces to choose the decimals:
`"{rate:.0f} ({rate ci:.0f})"`.

### Compare two rates

A rate ratio of 2 means that subjects have a first event at twice the rate in the same amount of time.

```python
(
    events
    .add_rate(
        "AEDECOD",
        count="subjects",
        time="TRTDURD",
        time_unit="days",
        until="ASTDY",
        stats="{rate:.0f} ({rate ci:.0f})",
        at_least="15%",
        sort="frequency",
    )
    .add_comparison("rate ratio (ci)", reference="Placebo", groups="Xanomeline High Dose")
)
```

### Count all events

`count="events"` also counts the repeated events of a subject. It does not need `until`, because a subject
remains at risk after an event.

```python
events.add_rate(
    "AEDECOD",
    count="events",
    time="TRTDURD",
    time_unit="days",
    stats=["events", "years", "rate (ci)"],
    at_least="15%",
    sort="frequency",
)
```

The interval treats all events as independent. A few subjects with many events make it too narrow.

## Use it for an article

Any type of event works. This example has 220 injuries of 240 players:

```python
players = pd.read_csv("data/players.csv")
injuries = pd.read_csv("data/injuries.csv")

season = ts.subject_data(players, id="player", by="sport")
(
    season.table(injuries, labels={"body_part": "Injured part"})
    .add_count(rows="Any injury")
    .add_count(rows="Number of injuries", stats="events")
    .add_count("body_part", sort="frequency")
)
```

`players` is needed, because a player without an injury has no row in `injuries`. A table of the injuries
alone would take only the injured players as 100%.

## All arguments

- [`add_count`](../reference/table/add_count.md): rows with numbers of subjects or events
- [`add_rate`](../reference/table/add_rate.md): rows with rates
- [`table`](../reference/table.md): the data, the columns and what holds for all rows

Finished tables with their programs: [overview](../examples/adverse-events-overview.md), [class and
term](../examples/adverse-events-class-term.md), [severity](../examples/adverse-events-severity.md),
[exposure](../examples/adverse-events-exposure.md).
