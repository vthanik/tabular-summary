{{signature}}

## See also

| | |
|---|---|
| [`plot.venn`](venn.md) | Overlap of two or three sets |
| [`plot.heatmap`](heatmap.md) | Percents, means or correlations as colors |
| [`plot.missing`](missing.md) | Pattern of the missing values |
| [Change a figure](../figure.md) | Legend, colors, texts and size: a method for each part |
| [Patient flow, overlap and missing data](../../guide/figures/flow.md) | User guide |

## Parts

{{parts}}

## Parameters

`data`
:   Data frame with one row for each subject, or several, such as one for each adverse event. With
    several rows, `id` is required. Without it, each row counts as one subject, and sets from
    different rows never overlap.

`sets`
:   The sets, from 2 to 40.

    - A variable whose values are the sets, for example `sets="AEDECOD"`, the name of the adverse event.
      Each value of a subject has its own row. Requires `id`. The largest set comes first. Select
      values with `levels`.
    - A list of variables, for example `sets=["smokes", "low_weight"]`. They contain yes and no, Y and N,
      True and False, or 1 and 0. An empty cell counts as no, and a note says so.
    - A dictionary with a name and a condition for each set, for example `sets={"Itching": {"AEDECOD":
      "Pruritus"}, "Rash": {"AEDECOD": "Rash"}}`. A subject belongs to the set if at least one row
      meets the condition.

    Conditions are written as in `where`, for example `{"AEDECOD": ["Rash", "Pruritus"]}` or
    `{"AGE": ">=80"}`. They can also refer to another data frame, for example the one with the
    medications: `{"data": adcm, "where": {"CMDECOD": "Acetylsalicylic acid"}}`. Add `"id"` if its
    subject variable has another name. With a list, a dictionary or `levels`, the sets keep your
    order.

`top`
:   Number of combinations to show, from 1 to 60, the largest first: `top=6`. Default: 20. A
    note counts the others and their subjects.

`sort`
:   Order of the combinations, from left to right. It does not change which ones are shown: `top` always
    chooses the largest.

    - `"subjects"`: most subjects first. This is the default.
    - `"sets"`: by the number of sets in the combination, subjects in a single set first.
    - A list, for example `sort=["sets", "subjects"]`: by the first one, and then by the next.

`ascending`
:   Direction of `sort`. `True`: the smallest number first. `False`: the largest. With a list in `sort`, one
    for each. Default: `False` for `"subjects"` and `True` for `"sets"`.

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
everybody = ts.subject_data(adsl, id="USUBJID", where={"SAFFL": "Y"})
```

### `sets=`: a variable whose values are the sets

A subject has one row for each adverse event. `levels` selects some of the events. Each column
of the figure is a combination, with a dot for each event in it. The bar above is the number of
subjects with exactly this combination.

```python
events = ["Pruritus", "Erythema", "Rash", "Dizziness"]
everybody.plot.upset(
    adae,
    sets="AEDECOD",
    where={"TRTEMFL": "Y"},
    levels={"AEDECOD": events},
    labels={"AEDECOD": "Adverse event"},
)
```

### `sets=`: a condition for each set

The key is the name of the set, and the value its condition. A list selects any of its values:

```python
symptoms = {
    "Itching": {"AEDECOD": ["Pruritus", "Application site pruritus"]},
    "Redness": {"AEDECOD": ["Erythema", "Application site erythema"]},
    "Rash": {"AEDECOD": "Rash"},
    "Dizziness": {"AEDECOD": "Dizziness"},
    "Nausea": {"AEDECOD": "Nausea"},
}
everybody.plot.upset(adae, sets=symptoms, where={"TRTEMFL": "Y"})
```

A condition can also apply to the subjects or to another data frame. `"data"` is the data frame,
and `"where"` selects its rows:

```python
everybody.plot.upset(
    adae,
    sets={
        "Itching": {"AEDECOD": ["Pruritus", "Application site pruritus"]},
        "Dizziness": {"AEDECOD": "Dizziness"},
        "80 years or older": {"AGE": ">=80"},
        "Took aspirin": {"data": adcm, "where": {"CMDECOD": "Acetylsalicylic acid"}},
    },
    where={"TRTEMFL": "Y"},
)
```

### `sets=`: conditions on one row for each subject

The same conditions work in a data frame with one row for each subject. Without `by`, all bars have
one color:

```python
risks = {
    "Smokes": {"smokes": "yes"},
    "Below 20 years": {"age": "<20"},
    "Below 50 kg": {"mother_weight": "<110"},
    "Baby below 2.5 kg": {"low_weight": "yes"},
}
ts.plot.upset(births, sets=risks, id="mother")
```

### `sets=`: yes/no variables

Variables with true and false work too. `sets` is the second parameter, so its name can be left out, as in the next
examples:

```python
births["young"] = births["age"] < 20
births["light"] = births["mother_weight"] < 110
ts.plot.upset(
    births,
    sets=["smokes", "young", "light", "low_weight"],
    id="mother",
    labels={
        "smokes": "Smokes",
        "young": "Below 20 years",
        "light": "Below 50 kg",
        "low_weight": "Baby below 2.5 kg",
    },
)
```

### `top=`: the largest combinations

By default, at most 20 combinations are shown. A note counts the others:

```python
everybody.plot.upset(adae, symptoms, where={"TRTEMFL": "Y"}, top=6)
```

### `sort=`: the order of the combinations

First the subjects in a single set, then those in two sets, and so on:

```python
everybody.plot.upset(adae, symptoms, where={"TRTEMFL": "Y"}, sort="sets")
```

### `ascending=`: turn the order around

`ascending=True` puts the smallest first:

```python
everybody.plot.upset(adae, symptoms, where={"TRTEMFL": "Y"}, ascending=True)
```

### `by=`: split the bars by group

The groups have different sizes, which are shown in the legend. `.group()` changes the color of one:

```python
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
)
groups = safety.plot.upset(adae, symptoms, where={"TRTEMFL": "Y"}, top=10)
groups.group("Placebo", color="#c9ced6").legend("top")
```

### Change the texts and the look

`.replace_text()` replaces the words above the bars. The bars, dots and stripes have a method each:

```python
(
    ts.plot.upset(births, risks, id="mother")
    .replace_text({
            "Subjects in exactly these sets": "Mothers with exactly these risks",
            "Subjects in the set": "Mothers with it",
        })
    .bars(color="#a3123a")
    .points(color="#5a5f66")
    .stripes(visible=False)
)
```

### `.data_labels("n (%)")`: numbers and percents

The percent is of all subjects, and a note says how many they are:

```python
ts.plot.upset(births, risks, id="mother").data_labels("n (%)")
```

### Change the size

Width and height are in inches. In a narrow figure, the numbers above the bars are turned:

```python
ts.plot.upset(births, risks, id="mother").layout(width=3.5, height=3)
```

### Get the numbers

The row `Only Smokes` is the number of mothers with this risk and no other:

```python
plot = ts.plot.upset(births, risks, id="mother")
plot.numbers.head(5)
```

### Errors

The figure requires at least two sets:

```{.python .error}
ts.plot.upset(births, {"Smokes": {"smokes": "yes"}}, id="mother")
```

A word that `sort` does not have:

```{.python .error}
ts.plot.upset(births, risks, id="mother", sort="size")
```

With one row for each mother, the values of a single variable cannot overlap:

```{.python .error}
ts.plot.upset(births, "race")
```
