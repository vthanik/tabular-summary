{{signature}}

## See also

| | |
|---|---|
| [`plot.upset`](upset.md) | Overlap of many sets |
| [Cross tables and shift tables](../../guide/shift.md) | Two categories as a table, such as a laboratory shift |
| [Change a figure](../figure.md) | Colors, texts and size: a method for each part |
| [Patient flow, overlap and missing data](../../guide/figures/flow.md) | User guide |

## Parts

{{parts}}

## Parameters

`data`
:   Data frame with one row for each subject, or several, such as one for each adverse event. With
    several rows, `id` is required. Without it, each row counts as one subject, and sets from
    different rows never overlap. Subjects in none of the sets are counted too, if the data or
    [`ts.subject_data`](../subject_data.md) contain them.

`sets`
:   Two or three sets. For more, use [`ts.plot.upset`](upset.md). The first is at the left, the second at the right
    and the third below.

    - A variable whose values are the sets, for example `sets="AEDECOD"`, the name of the adverse event.
      Each value of a subject has its own row. Requires `id`. Select two or three values with
      `levels`.
    - A list of variables, for example `sets=["smokes", "low_weight"]`. They contain yes and no, Y and N,
      True and False, or 1 and 0. An empty cell counts as no, and a note says so.
    - A dictionary with a name and a condition for each set, for example `sets={"Itching": {"AEDECOD":
      "Pruritus"}, "Rash": {"AEDECOD": "Rash"}}`. A subject belongs to the set if at least one row
      meets the condition.

    Conditions are written as in `where`, for example `{"AEDECOD": ["Rash", "Pruritus"]}` or
    `{"AGE": ">=80"}`. They can also refer to another data frame, for example the one with the
    medications: `{"data": adcm, "where": {"CMDECOD": "Acetylsalicylic acid"}}`. Add `"id"` if its
    subject variable has another name.

## Examples

A set is a group of subjects with a common property, such as an adverse event. `adsl`, `adae`
and `adcm` contain the subjects, adverse events and medications of a public CDISC study. `births`
has one row for each of 189 mothers.

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
adcm = pd.read_csv("data/adcm.csv")
births = pd.read_csv("data/births.csv")
```

### `sets=`: yes/no variables

One row for each subject, and one variable for each set:

```python
ts.plot.venn(
    births,
    sets=["smokes", "low_weight"],
    id="mother",
    labels={"smokes": "Mother smokes", "low_weight": "Baby below 2.5 kg"},
)
```

### `sets=`: a variable whose values are the sets

A subject has one row for each adverse event. `levels` selects two or three of the events:

```python
ts.plot.venn(
    adae,
    sets="AEDECOD",
    id="USUBJID",
    where={"TRTEMFL": "Y"},
    levels={"AEDECOD": ["Pruritus", "Erythema"]},
    labels={"AEDECOD": "Adverse event"},
)
```

`adae` contains only subjects with an adverse event. `ts.subject_data` contains all subjects, so
those without one are counted below the circles:

```python
everybody = ts.subject_data(adsl, id="USUBJID", where={"SAFFL": "Y"})
everybody.plot.venn(
    adae,
    sets="AEDECOD",
    where={"TRTEMFL": "Y"},
    levels={"AEDECOD": ["Pruritus", "Erythema", "Rash"]},
    labels={"AEDECOD": "Adverse event"},
)
```

### `sets=`: a condition for each set

The key is the name of the set, and the value its condition. A list selects any of its values:

```python
itching = {"AEDECOD": ["Pruritus", "Application site pruritus"]}
redness = {"AEDECOD": ["Erythema", "Application site erythema"]}
everybody.plot.venn(
    adae, sets={"Itching": itching, "Redness": redness}, where={"TRTEMFL": "Y"}
)
```

A condition can also apply to the subjects themselves, such as their age:

```python
everybody.plot.venn(
    adae,
    sets={
        "Itching": itching,
        "Redness": redness,
        "80 years or older": {"AGE": ">=80"},
    },
    where={"TRTEMFL": "Y"},
)
```

### `sets=`: sets from another data frame

`"data"` is the data frame, and `"where"` selects its rows. This figure shows how many subjects
with dizziness took aspirin. `sets` is the second parameter, so its name can be left out, as in the next
examples:

```python
everybody.plot.venn(
    adae,
    sets={
        "Dizziness": {"AEDECOD": "Dizziness"},
        "Took aspirin": {"data": adcm, "where": {"CMDECOD": "Acetylsalicylic acid"}},
    },
    where={"TRTEMFL": "Y"},
)
```

### `by=`: circles for each group

Set the groups once in `ts.subject_data`:

```python
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
)
safety.plot.venn(adae, {"Itching": itching, "Redness": redness}, where={"TRTEMFL": "Y"})
```

### `levels=`: combine groups

A group of `levels` that contains others has its own circles, beside theirs:

```python
safety.plot.venn(
    adae,
    {"Itching": itching, "Redness": redness},
    where={"TRTEMFL": "Y"},
    levels={
        "TRT01A": {
            "Placebo": "Placebo",
            "Xanomeline Low Dose": "Xanomeline Low Dose",
            "Xanomeline High Dose": "Xanomeline High Dose",
            "Any dose": ["Xanomeline Low Dose", "Xanomeline High Dose"],
        }
    },
)
```

Four or more groups are in two or three columns. [`layout`](../figure/the-whole-figure.md#layout) changes the
number of columns.

### Colors

[`group`](../figure/legend-and-texts.md#group) changes the color of one set, and
[`areas`](../figure/lines-symbols-and-areas.md#areas) all circles:

```python
plot = everybody.plot.venn(
    adae, {"Itching": itching, "Redness": redness}, where={"TRTEMFL": "Y"}
)
plot.group("Itching", color="#e08a00").group("Redness", color="#a3123a").areas(alpha=0.3)
```

### `.data_labels("n (%)")`: numbers and percents

```python
plot.data_labels("n (%)")
```

### Your own words

[`replace_text`](../figure/legend-and-texts.md#replace_text) replaces a text of the figure:

```python
plot.replace_text({"None of them": "Neither itching nor redness"})
```

### A small figure for a journal

The circles become smaller with the page, but never too small for their numbers:

```python
plot.layout(width="89mm").font(fontsize=7)
```

### Get the numbers

Each row is one combination. The column `of` is the number of subjects in the group:

```python
figure = safety.plot.venn(
    adae, {"Itching": itching, "Redness": redness}, where={"TRTEMFL": "Y"}
)
figure.numbers.head(4)
```

### Errors

Four sets are too many for this figure:

```{.python .error}
everybody.plot.venn(
    adae,
    "AEDECOD",
    levels={"AEDECOD": ["Pruritus", "Erythema", "Rash", "Dizziness"]},
)
```

A list requires variables with yes and no:

```{.python .error}
ts.plot.venn(births, ["smokes", "race"], id="mother")
```
