# Do this in Python

Some tables need a line or two of Python before the first step. This page has six short recipes for this. Copy one and
change the names.

| You want | Recipe |
|---|---|
| The same order of answers for many variables | [One scale for many variables](#one-scale-for-many-variables) |
| The names Grade 1 to Grade 5 | [Names for five grades](#names-for-five-grades) |
| The same settings in two steps | [Write settings once](#write-settings-once) |
| The same table for several populations | [Repeat a table](#repeat-a-table) |
| A row for "this or that" | [A condition on two variables](#a-condition-on-two-variables) |
| Labels that are stored in the SAS file | [Labels from a SAS file](#labels-from-a-sas-file) |

Three words that the recipes use:

| Word | Meaning |
|---|---|
| List | Several values in square brackets: `["Current", "Former", "Never"]` |
| Dictionary | Pairs in braces, a name and what belongs to it: `{"Women": "F", "Men": "M"}` |
| Variable | Here always a column of your data, such as `SEX` |

All recipes use these data:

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
)
```

Polars works the same: write `import polars as pl` and `pl.read_csv`. Where the programs differ, you
see two tabs.

## One scale for many variables

Use it if many variables have the same answers, as in a questionnaire. Write the answers once, in their order:

```python
adsu = pd.read_csv("data/adsu.csv")  # one row for each subject
habits = ["TOBACCO", "ALCOHOL", "CAFFEINE"]
answers = ["Never", "Former", "Current"]

safety.table(adsu, levels={name: answers for name in habits}).add_count(*habits)
```

- `{name: answers for name in habits}` makes a dictionary: it takes one name after the other from the list and gives
  each the same answers.
- The star in `add_count(*habits)` takes the names out of the list, as if you had typed them one by one.

To see what Python made, write the line alone:

```python
{name: answers for name in habits}
```

## Names for five grades

Use it if the data have the numbers 1 to 5 and the table should say `Grade 1` to `Grade 5`:

```python
cancer_adsl = pd.read_csv("data/cancer_adsl.csv")
cancer_adae = pd.read_csv("data/cancer_adae.csv")
patients = ts.subject_data(cancer_adsl, id="USUBJID", by="TRT01P")
grades = {f"Grade {g}": g for g in range(1, 6)}
(
    patients.table(
        cancer_adae,
        per_subject={"AETOXGR": "highest"},
        levels={"AETOXGR": grades},
        labels={"AETOXGR": "Highest grade"},
    )
    .add_count("AETOXGR")
)
```

- The `f` before the quotes fills the braces: `f"Grade {g}"` is `"Grade 1"` if `g` is 1.
- `range(1, 6)` gives the numbers 1 to 5. **The last number is not included.**

```python
grades
```

## Write settings once

Use it if two steps need the same data and the same condition. Put the settings into a dictionary and give it to both
steps:

```python
adlb = pd.read_csv("data/adlb.csv")
baseline = {"data": adlb, "where": {"PARAMCD": "ALT", "AVISIT": "Baseline"}}
(
    safety.table(levels={"ANRIND": {"Low": "LOW", "Normal": "NORMAL", "High": "HIGH"}})
    .add_count("SEX", label="Sex")
    .add_summary("AVAL", label="ALT (U/L)", stats=["n", "mean (sd)"], **baseline)
    .add_count("ANRIND", label="ALT, normal range", **baseline)
)
```

The two stars in `**baseline` write out the dictionary, as if you had typed `data=adlb, where={...}` in the step.

If all steps of a table need the same setting, write it in `.table()`. Then you need no stars.

## Repeat a table

Use it for the same table in several populations, each in a file of its own:

```python
populations = {"Safety": "SAFFL", "Efficacy": "EFFFL"}
for name, flag in populations.items():
    people = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={flag: "Y"})
    table = people.table().add_count("SEX").title("Sex", f"{name} population")
    table.save(f"sex-{name}.docx", f"sex-{name}.pdf", f"sex-{name}.rtf", f"sex-{name}.xlsx")
    print(table)
```

- `for ... in ...:` runs the lines below it once for each pair of the dictionary. These lines begin with four spaces.
  Python people call this a loop.
- `items()` gives the pairs: first `"Safety"` with `"SAFFL"`, then `"Efficacy"` with `"EFFFL"`.

To get one page, or one file, for each value of a variable (such as women and men), you do not have to repeat the table.
Write [`pages=`](files.md#one-page-for-each-value-in-one-document).

## A condition on two variables

Use it for a row such as "severe or serious". Several conditions in `where` must all be true, so they mean **and**. For
**or**, add a variable to the data first:

=== "pandas"

    ```python
    adae["EITHER"] = (adae["AESEV"] == "SEVERE") | (adae["AESER"] == "Y")
    ```

=== "Polars"

    ```python
    adae = adae.with_columns(
        EITHER=(pl.col("AESEV") == "SEVERE") | (pl.col("AESER") == "Y")
    )
    ```

```python
rows = {
    "Severe": {"AESEV": "SEVERE"},
    "Serious": {"AESER": "Y"},
    "Severe or serious": {"EITHER": True},
    "Severe and serious": {"AESEV": "SEVERE", "AESER": "Y"},
}
safety.table(adae, where={"TRTEMFL": "Y"}).add_count(rows=rows)
```

- `|` means or, and `&` means and. Each condition needs its own brackets.
- `==` asks if two things are equal. A single `=` gives a name to something.

Check it by hand for the low dose: 16 subjects had a severe event, 2 a serious one and 1 had both, so 17 had at least one
of them.

The last row counts the subjects with one event that is both severe and serious. A subject with a severe headache and a
serious fall is not in it.

For several values of one variable, you need no new variable: `where={"AESEV": ["MODERATE", "SEVERE"]}`.

## Labels from a SAS file

Use it if your data are a SAS file. It holds a label for each variable, such as `Baseline Weight (kg)` for `WEIGHTBL`,
and `pd.read_sas` does not keep them. The package `pyreadstat` does. Install it once: type `pip install pyreadstat` in a
terminal.

=== "pandas"

    ```python
    import pyreadstat

    subjects, info = pyreadstat.read_xport("data/adsl.xpt")
    ```

=== "Polars"

    ```python
    import pyreadstat

    subjects, info = pyreadstat.read_xport("data/adsl.xpt", output_format="polars")
    ```

```python
labels = info.column_names_to_labels
labeled = ts.subject_data(subjects, id="USUBJID", by="TRT01A", labels=labels)
labeled.table().add_summary("AGE", "WEIGHTBL", stats="mean (sd)").add_count("SEX")
```

`subjects, info = ...` takes two results at once: the data and the facts about the file. For a data set of SAS itself,
`adsl.sas7bdat`, write `pyreadstat.read_sas7bdat`.

To change one label, write `labels={**labels, "AGE": "Age at the first dose"}`. This is the same dictionary with one new
text:

```python
changed = {**labels, "AGE": "Age at the first dose"}
labeled.table(labels=changed).add_summary("AGE", stats="mean (sd)")
```

## Next step

- [Order, names and combined groups](order.md): what you can write in `levels` and `where`.
- [Common questions and errors](questions.md)
