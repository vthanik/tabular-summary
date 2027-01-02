# Several blocks in one table, several tables in one file

Three needs look alike and have different answers:

| You want | Use |
|---|---|
| One table with several blocks, for example baseline data and adverse events under the same columns | Several steps in one table, or `ts.concat({...})` |
| One file with several tables, each on its own page | `tr.Report([...])` |
| Several tables or figures together on one page | `tr.one_page([...])` |

Three words are used on this page:

| Word | Meaning |
|---|---|
| Step | A call that adds rows, such as `.add_count("SEX")` |
| Label | A line of text above the rows. It has no numbers |
| Block | The rows below one label |

```python
import pandas as pd
import tabreport as tr
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
advs = pd.read_csv("data/advs.csv")

safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={
        "TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"],
        "SEX": {"Women": "F", "Men": "M"},
    },
    labels={
        "AGE": "Age (years)",
        "WEIGHTBL": "Weight (kg)",
        "SEX": "Sex",
        "AVAL": "Value",
        "AEDECOD": "Preferred term",
    },
)
```

## Write your own rows: `rows=`

A row in `rows` always has numbers. Write the text of the row, and behind it who is counted. `{}` counts everybody with
a record:

```python
events = safety.table(adae, where={"TRTEMFL": "Y"})
events.add_count(
    rows={
        "Any adverse event": {},
        "Serious": {"AESER": "Y"},
        "Related to the treatment": {"AEREL": ["POSSIBLE", "PROBABLE"]},
    }
)
```

For one row, the text alone is enough: `rows="Any adverse event"`. The condition chooses who is counted in the row.
100 % is still N, the number of subjects above the column.

## Name the rows of a step: `label=`

Each step can have a line above its rows. Two steps of the same data, each with its own line:

```python
(
    safety.table()
    .add_count("EOSSTT", label="Study status")
    .add_count("DCSREAS", label="Reason for leaving", where={"EOSSTT": "DISCONTINUED"})
)
```

`label=False` prints no line.

The same text can stand in more than one place. The first place in this list that has a text wins:

1. `label=` of the step
2. `labels={...}` of the table, or of `ts.subject_data`
3. The labels of a SAS file
4. The name of the variable

If you have many variables, write `labels={...}` once. If one table needs another text, write `label=` in its step.

## Use only some records in one step: `where=`

`where` in a step holds for this step only. The next step uses all records of the table again:

```python
(
    events
    .add_count(rows="Any severe event", where={"AESEV": "SEVERE"})
    .add_count(rows="Any event")
)
```

100 % is N in both rows. It changes only if the table says so, with `denominator="with_record"`. Then 100 % is the
subjects with a record that meets `where`. A row that you write with `rows=` would then always be 100 %, so the table
stops. To count a share of all subjects with a record, write the condition in `rows`.

`where` always comes before `per_subject`, which chooses one value for each subject. A condition in `rows` on the
chosen variable, here `AESEV`, comes after it:

```python
worst = {"AESEV": ["MILD", "MODERATE", "SEVERE"]}
(
    safety.table(adae, where={"TRTEMFL": "Y"}, per_subject=worst)
    .add_count(rows={"The worst event is mild": {"AESEV": "MILD"}})
    .add_count(rows="Has a mild event", where={"AESEV": "MILD"})
)
```

The second row also counts subjects who had a severe event besides the mild one, so its numbers are higher.

## Add rows from other data: `data=`

A step can take its rows from another data frame. N and the treatments stay the same, because both come from `safety`:

```python
(
    safety.table()
    .add_summary("AGE", stats="mean (sd)")
    .add_summary(
        "AVAL",
        data=advs,
        where={"PARAMCD": "SYSBP", "AVISIT": "Week 24"},
        label="Systolic blood pressure at week 24",
        stats=["n", "mean (sd)"],
    )
)
```

A step with `data` starts without the `where` of the table, so write its condition in the step. If the table has a
filter and the new data have this variable too, the step needs a `where`, or the table stops. `where={}` counts all
records.

`row_groups` and `per_subject` can stand in a step too. Here only the vital signs have a name for each test:

```python
(
    safety.table()
    .add_summary("AGE", stats="mean (sd)")
    .add_summary(
        "AVAL",
        data=advs,
        where={"AVISIT": "Week 24"},
        row_groups="PARAM",
        label="Vital signs at week 24",
        stats=["n", "mean (sd)"],
    )
)
```

With `per_subject`, one step can use the lowest value of each subject and the next one the highest:
[Low and high values](shift.md#low-and-high-values).

## Write the statistics once: `count_stats=` and `summary_stats=`

If all counts of a table print the same statistics, write them in `table()`, and not in each step. `count_stats` is for
`add_count`, and `summary_stats` for `add_summary`:

```python
(
    safety.table(count_stats="n", summary_stats=["n", "mean (sd)"])
    .add_summary("AGE", "WEIGHTBL")
    .add_count("SEX")
    .add_count("EOSSTT", label="Study status", stats="n (%)")
)
```

`stats` in a step **replaces** the common statistics. They are not added together: the last step prints `n (%)` and
nothing else. There are two words because `n` means the number of subjects in a count, and the number of values in a
summary.

## Put one line above several steps

`label` names the rows of one step. If one line stands above several steps, make a small table for each block. Then
`ts.concat` puts them below each other:

```python
both = ts.concat({
    "Baseline": safety.table()
        .add_summary("AGE", stats="mean (sd)")
        .add_count("SEX"),
    "Adverse events": safety.table(adae, where={"TRTEMFL": "Y"})
        .add_count(rows="Any adverse event")
        .add_count("AEDECOD", at_least="15%", sort="frequency"),
})
both
```

The text stands first, then the table. Title, footnotes and `.save()` come after `ts.concat(...)`, once for the whole
table. All blocks need the same subjects and the same columns. If not, the program stops and names the block.

If the blocks have the same data, write the start once and give it a name:

```python
table = safety.table(total="All")
ts.concat({
    "Baseline": table.add_summary("AGE", stats="mean (sd)").add_count("SEX"),
    "End of study": table
        .add_count("EOSSTT", label="Study status")
        .add_count("DCSREAS", label="Reason for leaving", where={"EOSSTT": "DISCONTINUED"}),
})
```

**When you do not need `ts.concat`:**

- One step stands below each line. Write `label=` in each step, as in
  [the study status above](#name-the-rows-of-a-step-label).
- One step has other data. Write `data=` in this step.

[All about `ts.concat`](../reference/concat.md)

## Change all blocks or one

Steps for the look and the decimals hold for the whole table, wherever you write them. `rows` limits a step
to some rows, by their printed text. You can leave out the statistic behind it, here `, n (%)`:

```python
both.precision(percent=".0f").cells(rows="Any adverse event", bold=True)
```

## Put several tables into one file

Give a list to `tr.Report`. Each table starts on a new page, and the page numbers continue:

```{.python .pages}
people = (
    safety.table()
    .add_summary("AGE")
    .add_count("SEX")
    .title("Table 1", "Age and sex", "Safety population")
)
events = (
    safety.table(adae, where={"TRTEMFL": "Y"})
    .add_count("AEDECOD", at_least="10%", sort="frequency")
    .title("Table 2", "Frequent adverse events", "Safety population")
)

report = tr.Report([people, events]).page_header(right="Page {page} of {pages}")
report.save("tables.pdf", "tables.docx", "tables.rtf", "tables.xlsx")
report
```

Each table keeps its own title and footnotes. The steps that you write on the report, such as
`page_header`, hold for all of them. In Excel, each table has a sheet.

The list also takes figures and your own data frames. [The complete example](../examples/several-outputs.md)
has two tables and a figure.

To print the same table once for each value of a variable, for example for women and for men, you do not need a
list. Use `pages="SEX"`: [one page for each value](files.md#one-page-for-each-value-in-one-document).

## Put tables beside each other

`tr.one_page` puts everything on one page, from top to bottom. A list inside the list stands side by side:

```{.python .pages}
by_treatment = safety.table().add_summary("AGE", stats="mean (sd)").add_count("SEX")
by_sex = (
    ts.table(
        adsl,
        id="USUBJID",
        where={"SAFFL": "Y"},
        columns="SEX",
        levels={"SEX": {"Women": "F", "Men": "M"}},
        labels={"AGE": "Age (years)", "WEIGHTBL": "Weight (kg)"},
    )
    .add_summary("AGE", "WEIGHTBL", stats="mean (sd)")
)
(
    tr.one_page([[by_treatment.title("By treatment"), by_sex.title("By sex")]])
    .title("Table 3", "Two views of the same people")
)
```

More often it is used for [a figure with the table below it](../examples/figure-with-table.md). If the parts do
not fit on one page, `tr.one_page` stops with a message.

## Create a table from existing results

Results of another program can stand beside your own rows, or in a table of their own. `add_numbers` prints them and
calculates nothing: see [Numbers that you calculated elsewhere](numbers.md#print-numbers-that-you-calculated-elsewhere).

## All arguments

- [`ts.concat`](../reference/concat.md)
- [`table`](../reference/table.md)
- [`add_count`](../reference/table/add_count.md) and [`add_summary`](../reference/table/add_summary.md)
- [`add_numbers`](../reference/table/add_numbers.md)
