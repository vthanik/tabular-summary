# Define who is counted

All tables of a study should count the same subjects in the same groups. `ts.subject_data` takes the data frame
with one row for each subject and stores who is counted and in which group. Every table that you make from it uses
them, and N comes out right without typing it.

| Term | Meaning |
|---|---|
| Subject | The person or animal that is counted |
| `id` | The variable that names the subject |
| `by` | The variable with the groups, usually the treatment. Each group becomes a column of the table |
| Record | One row of another data frame, for example one adverse event. A subject can have several, or none |
| N | The number of subjects in a column of the table, with or without a record. It is the 100% |

## Start with one row for each subject

```python
import pandas as pd
import tabreport as tr
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
adlb = pd.read_csv("data/adlb.csv")

safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
)
safety
```

Polars works the same: write `import polars as pl` and `pl.read_csv`. Where the programs differ, you
see two tabs.

- `where` chooses the subjects: here, those with `"Y"` in `SAFFL`. Without `where`, all subjects are counted.
- `levels` sets the order of the groups. Without it the package uses the [order in the
  data](order.md#set-the-order-of-the-values) if there is one, and otherwise the alphabet.
- Variable names are always yours. The names in this example come from the CDISC standards, explained in
  [ADaM and SDTM data](cdisc.md).

Write one object for each group of subjects, and give it a plain name:

```python
efficacy = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01P",
    where={"EFFFL": "Y"},
    levels={"TRT01P": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
)
women = ts.subject_data(
    adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y", "SEX": "F"}
)
women
```

[Select rows with `where`](order.md#select-rows-with-where) shows every form, for example `{"AGE": ">=65"}`.

## Make every table from it

Without anything in the brackets, `.table()` describes the subjects themselves:

```python
safety.table().add_summary("AGE").add_count("SEX")
```

To count records from another data frame, give that data frame first:

```python
(
    safety.table(adae, where={"TRTEMFL": "Y"})
    .add_count(rows="Any adverse event")
    .add_count("AEDECOD", at_least="15%")
)
```

`adae` does not need a treatment variable. The package finds the treatment of each event in `adsl`, through
`USUBJID`. Subjects without an event have no row in `adae` and still count in N.

## What changes N

| You write | What it does | N |
|---|---|---|
| `where=` in `ts.subject_data()` | Chooses the subjects | Changes |
| `columns=`, `row_groups=`, `subgroups=` or `pages=` with a variable of the subjects, such as `SEX` | Splits the subjects | Counted again for each value |
| The same with a variable of the records, such as `AVISIT` | Splits the records | Stays |
| `where=` in `.table()` | Filters the records | Stays |
| `where=` in a step such as `.add_count()` | Chooses who is counted in this row | Stays |

A subject has one sex, so a table by sex splits N. A subject has many visits, so a table by visit does not.

Because of this rule, `.table()` does not accept a variable of the subjects in `where`. For a table of the women only,
make a second object as above, or give each sex a page as below.

## Change the columns, the groups or the names

**Other columns in one table.** `columns` replaces the groups of `by`, in this table only:

```python
safety.table(adae, columns="SEX").add_count("AEDECOD", at_least="20%")
```

**Two levels of column headers.** Name two variables. The first one stands on top:

```python
safety.table(columns=["TRT01A", "SEX"]).add_summary("AGE", stats="mean (sd)")
```

**One column with all subjects.** Write `columns=False`:

```python
safety.table(columns=False).add_count("SEX")
```

**A column "Total".** `True` prints the word "Total", and a text prints your own header:

```python
safety.table(total="All patients").add_count("SEX")
```

**Combined groups, or other names.** In a dictionary, write the name to print, then the value in the data. A list
of values combines them, and the single groups can stay beside it:

```python
doses = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={
        "TRT01A": {
            "Placebo": "Placebo",
            "Low dose": "Xanomeline Low Dose",
            "High dose": "Xanomeline High Dose",
            "Any dose": ["Xanomeline Low Dose", "Xanomeline High Dose"],
        }
    },
)
doses.table(adae, total=True).add_count("AEDECOD", at_least="20%")
```

"Total" counts every subject once, also with such a combined group in the table.

**Only some groups.** List the ones that you want. A note says who is left out:

```python
safety.table(levels={"TRT01A": ["Placebo", "Xanomeline High Dose"]}).add_count("SEX")
```

## One page for each value

`pages` starts a page for each value of a variable. N is counted again on each page:

```python
(
    safety.table(
        adae,
        pages="SEX",
        where={"TRTEMFL": "Y"},
        levels={"SEX": {"Women": "F", "Men": "M"}},
        labels={"SEX": "Sex"},
    )
    .add_count(rows="Any adverse event")
    .add_count("AEDECOD", at_least="20%")
)
```

Sex is only an example. Every variable of the subjects works in the same way: age group, country, stage or several
together. A variable of the records works too, for example one page for each laboratory test. Then N stays:

```python
(
    safety.table(
        adlb,
        pages="PARAMCD",
        row_groups="AVISIT",
        where={"PARAMCD": ["ALT", "K"]},
        labels={"PARAMCD": "Test", "AVISIT": "Visit", "AVAL": "Value"},
    )
    .add_summary("AVAL", stats=["n", "mean (sd)"])
)
```

### Pages, all cases

| Case | Result |
|---|---|
| `pages=["TRT01A", "SEX"]` | One page for each combination, with the N of that combination. The first variable changes slowest |
| A combination without subjects | No page. To print it, list the values of both variables in `levels` |
| Subjects, but no records | The counts are 0 and a mean prints "NE". A page on which no row can be made says "No data", or [your own words](../reference/table/look.md#no_data) |
| A missing value in the page variable | A last page with the name "Missing" |
| `pages="PARAMCD"`, a variable of the records | N stays |
| The treatment in `pages`, no `columns` | One column with the N of the page |
| The treatment in `pages`, with `total="All subjects"` | A last page for all subjects |
| The treatment in `pages` and in `columns` | An error |
| `add_comparison` with the treatment in `pages` | An error. A comparison needs the treatments side by side |
| `at_least="20%"` | Decided on each page alone |
| Pages with `row_groups` and `subgroups` | First the page, then the row group, then the subgroup |
| `.title("Table 1", "Events, {SEX}")` | The title of each page names its own value, and the line above the table no longer repeats it |
| A page that is too long for one sheet | The column headers and the page label are printed again |
| Excel and HTML | One sheet for each page, and one table below the other |
| `.save("ae_{SEX}.docx")` | One file for each value |

The value in the title and one file for each page look like this:

```python
by_sex = (
    safety.table(adae, pages="SEX", where={"TRTEMFL": "Y"})
    .add_count(rows="Any adverse event")
    .title("Table 14.3.1", "Adverse events, sex: {SEX}")
)
by_sex.save("ae_{SEX}.docx", "ae_{SEX}.pdf", "ae_{SEX}.rtf", "ae_{SEX}.xlsx")
by_sex
```

Write no `f` in front of `"Adverse events, sex: {SEX}"`, or every page gets the same title.
[The reason](files.md#no-f-in-front-of-the-title)

Figures take `pages` as well. Small pictures side by side on one page are called `panels`:
`safety.plot.boxplot("AGE", pages="SEX")` or `panels="SEX"`. [Figures](figures.md)

## Group by a variable of the analysis data

Where is the group that you want?

| The group is in | Example | What to do |
|---|---|---|
| Both data frames, with two names | `TRT01A` in `adsl`, `TRTA` in the adverse events | Name the variable of the subjects. No merge |
| The records only, one value for each subject | Kidney function at baseline, in the laboratory data | Merge it to the subjects |
| The records only, several values for each subject | The visit or the grade of an event | Use it in `row_groups` or `columns` of the table. N stays |
| The records only, because each subject gets several treatments | A crossover trial | Use [`crossover=True`](#crossover-trials) |

### The same group has two names

In CDISC data, the treatment is `TRT01A` in the subject data and `TRTA` in the adverse events. Write the name in
the subject data. The package finds the treatment of each event by `USUBJID` and does not use `TRTA`. The example
data have no `TRTA`, so the next lines add one, only to show that it does no harm:

=== "pandas"

    ```python
    treated = adsl.set_index("USUBJID")["TRT01A"]
    events = adae.assign(TRTA=adae["USUBJID"].map(treated))
    ```

=== "Polars"

    ```python
    treated = adsl.select("USUBJID", TRTA="TRT01A")
    events = adae.join(treated, on="USUBJID", how="left")
    ```

```python
safety.table(events).add_count("AEDECOD", at_least="20%")
```

`columns="TRTA"` stops the table and shows the right line. `TRTA` is a variable of the records, and subjects without
an event have none, so nobody could count N for each treatment.

If the table uses a variable that both data frames have, the package compares them. A subject with two different values
stops the table.

### The group is only in the records

Do subjects with a high creatinine at baseline, a sign of weak kidneys, have more adverse events? The group is in
the laboratory data: `BNRIND` compares the baseline value with the normal range. Keep one row for each subject and
merge it:

=== "pandas"

    ```python
    start = adlb[(adlb["PARAMCD"] == "CREAT") & (adlb["AVISIT"] == "Baseline")]
    with_kidney = adsl.merge(
        start[["USUBJID", "BNRIND"]], on="USUBJID", how="left", validate="one_to_one"
    )
    ```

=== "Polars"

    ```python
    start = adlb.filter(pl.col("PARAMCD") == "CREAT", pl.col("AVISIT") == "Baseline")
    with_kidney = adsl.join(
        start.select("USUBJID", "BNRIND"), on="USUBJID", how="left", validate="1:1"
    )
    ```

```python
kidney = ts.subject_data(
    with_kidney,
    id="USUBJID",
    by="BNRIND",
    where={"SAFFL": "Y", "BNRIND": "not missing"},
    levels={"BNRIND": {"Not high": ["LOW", "NORMAL"], "High": "HIGH"}},
    labels={"BNRIND": "Creatinine at baseline"},
)
(
    kidney.table(adae, where={"TRTEMFL": "Y"})
    .add_count(rows="Any adverse event")
    .add_count("AEDECOD", at_least="15%")
)
```

- `"BNRIND": "not missing"` leaves out the two subjects without a baseline value. They belong in neither column, and the
  table would stop with an error.
- `validate="one_to_one"` stops the merge if a subject has two values.
- Take the group from records that every subject has. From the adverse events, the subjects without an event would
  be missing in N.

Only 11 subjects have a high value, so this table shows the method and not a result.

## Each subject is counted once

Six patients and five adverse events, small enough to count by hand:

```python
patients = pd.DataFrame({
    "patient": [1, 2, 3, 4, 5, 6],
    "arm": ["Placebo"] * 3 + ["Drug"] * 3,
})
effects = pd.DataFrame({
    "patient": [1, 4, 4, 5, 5],
    "effect": ["Headache", "Headache", "Headache", "Headache", "Nausea"],
})

small = ts.subject_data(
    patients, id="patient", by="arm", levels={"arm": ["Placebo", "Drug"]}
)
small.table(effects).add_count("effect")
```

Patient 4 had two headaches and is counted once: 2 of 3 patients. Patients 2, 3 and 6 had no event and still count
in N. To count the events themselves, see [Adverse events and other events](events.md).

## Planned or actual treatment

Some subjects of a trial receive another treatment than the planned one. Safety tables usually group by the actual
treatment, and efficacy tables by the planned treatment. In these data, 12 subjects were randomized to the high dose
and received the low dose. Adverse events by actual treatment, the right choice for safety:

```python
itch = {"TRTEMFL": "Y", "AEDECOD": "Pruritus"}
safety.table(adae, where=itch).add_count("AEDECOD")
```

By planned treatment, some of these events stand under the wrong dose:

```python
planned = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01P",
    where={"SAFFL": "Y"},
    levels={"TRT01P": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
)
planned.table(adae, where=itch).add_count("AEDECOD")
```

The high dose looks safer than it was.

## Crossover trials

In a crossover trial, each subject receives several treatments, one after the other. The subject data then have one
row for each subject and treatment. Say so with `crossover=True`:

```python
received = pd.DataFrame({
    "patient": [1, 1, 2, 2, 3, 3],
    "given": ["Drug", "Placebo"] * 3,
})
events = pd.DataFrame({
    "patient": [1, 1, 2],
    "given": ["Drug", "Placebo", "Drug"],
    "effect": ["Headache", "Headache", "Nausea"],
})
crossed = ts.subject_data(received, id="patient", by="given", crossover=True)
crossed.table(events, total=True).add_count("effect")
```

- The records need the treatment too, in a variable with the same name. Only the record says during which treatment an
  event started.
- N counts the subjects who received each treatment. "Total" counts each subject once.
- The columns hold the same people, so a comparison needs a test for pairs, for example
  `.add_comparison("p-value", reference="Placebo", tests="mcnemar")`. A test for separate groups stops with an error.

The example [Crossover trial](../examples/crossover.md) compares two forms of a drug with a model.

## Use the labels of a SAS file

A SAS transport file stores labels such as `Baseline Weight (kg)` for `WEIGHTBL`. Read the file with `pyreadstat`
and give the labels to `labels`:

```python
import pyreadstat

adsl_sas, info = pyreadstat.read_xport("data/adsl.xpt")
labeled = ts.subject_data(
    adsl_sas, id="USUBJID", by="TRT01A", labels=info.column_names_to_labels
)
labeled.table().add_summary("AGE", "WEIGHTBL", stats="mean (sd)").add_count("SEX")
```

`labels` is a normal dictionary, so you can also write it yourself, for example `labels={"AGE": "Age (years)"}`. A label
in `.table(labels=...)` is used before one in `ts.subject_data`, and [`label=` in a
step](combine.md#name-the-rows-of-a-step-label) before both. Without a label, the variable name is printed.

## N above numbers from another program

You may have a finished data frame, calculated elsewhere, that only needs a layout. The package tabreport prints
it, and the same `safety` gives the N above each column. No number is typed:

```python
finished = pd.DataFrame({
    "row": ["Any adverse event", "Any adverse event"],
    "SEX": ["F", "M"],
    "pbo": ["40 (75.5)", "25 (75.8)"],
    "high": ["33 (94.3)", "35 (94.6)"],
})
(
    tr.Report(finished, row_labels="row", pages="SEX")
    .column_headers({"pbo": "Placebo", "high": "Xanomeline High Dose"}, n=safety)
)
```

Each column header must be the name of a treatment in the subject data, such as `"Placebo"`, and each page variable must be a variable of the subject data.

| Case | What you write |
|---|---|
| One group of subjects | `n=safety` or `n=efficacy` |
| Pages by one or more variables | The same. N is counted for each combination |
| Numbers from a paper | `n={"Placebo": 86, "Xanomeline High Dose": 72}` |
| Numbers from a paper, with pages | The page first: `n={("F", "Placebo"): 53, ("M", "Placebo"): 33}` |
| The same N on every page, for example one page for each laboratory test | `n={("all", "Placebo"): 86, ("all", "Xanomeline High Dose"): 72}` |
| Your own count | `n=adsl.groupby(["SEX", "TRT01A"]).size()` |
| No N, or another text | `n=False`, or `n_text="{n} subjects"` |

No program can see which subjects your finished numbers come from. If they were calculated with the safety subjects
and you write `n=efficacy`, the N above them is wrong. A table made with `safety.table(...)` cannot have this
mistake.

## Parameters

| Parameter | Value | Without it |
|---|---|---|
| `id` | The variable that names the subject | Required |
| `by` | The variable with the groups. A list of two gives two levels of column headers | One column with all subjects |
| `where` | The subjects to count, for example `{"SAFFL": "Y"}` | All subjects |
| `levels` | [Order, names and combinations of the values](order.md) | The order in the data, otherwise the alphabet |
| `labels` | The text to print for a variable name | The variable name |
| `crossover` | `True` if a subject has one row for each treatment | One row for each subject |

`levels` and `labels` can hold every variable that you use later, and all tables follow them.

## Common errors

| Message | What to do |
|---|---|
| The data must have one row for each subject | Use the data frame with one row for each subject here, and give the other one to `.table()`. In a crossover trial, write `crossover=True` |
| ... of the data is not in the table of all subjects | The records contain subjects whom the subject data do not have. Add them, or find out why they are there |
| The subjects are in USUBJID, and these data have no variable of this name | Rename it first: `adae.rename(columns={"SUBJECT": "USUBJID"})` |
| ... subjects without a value in ... | Nobody can say in which column they belong. Fill the value, or leave them out with `where={"BNRIND": "not missing"}` |
| ... stands in both files with different values | A variable with this name is in both data frames, and a subject has two different values, for example two treatments. Find out which is right, then rename or remove the other |

[All parameters of `ts.subject_data`](../reference/subject_data.md) and [of `.table()`](../reference/table.md)
