{{signature}}

## See also

| | |
|---|---|
| [`Table.add_count`](../table/add_count.md) | Number of subjects with an event |
| [`plot.bars`](bars.md) | Percent of subjects in each category, as bars |
| [Change a figure](../figure.md) | Legend, colors, texts and size: a method for each part |
| [Patient flow, overlap and missing data](../../guide/figures/flow.md) | User guide |

## Parts

{{parts}}

## Parameters

`data`
:   Data frame to divide. **Every row counts once**, so a subject with several rows counts several
    times. Select rows with `where`.

`rings`
:   Two or three variables, from the innermost to the outermost ring, for example `rings=["AEBODSYS",
    "AEDECOD"]`. The first is the broadest category. The inner ring shows up to 8 categories; the
    others are combined into `Other`, or `All others` if your data have a category `Other`. Empty
    cells are shown as `Not recorded`.

`combine_below`
:   Proportion of the whole below which segments are combined, from 0 to 0.5: `combine_below=0.02` is 2%. Default: 1% for two rings, 2% for three. `0` combines nothing in the
    outer rings, but the inner ring still shows at most 8 categories and `Other`. A note gives the
    number of combined segments.

`unit`
:   What a row represents, as a word of your own, for example `unit="events"`. The word is shown in
    the center and in the notes. Default: `subjects` if each subject has one row, otherwise `rows`.

## Examples

The data come from a public CDISC study. `adae` has one row for each adverse event, with its
system organ class (`AEBODSYS`) and its name (`AEDECOD`). `cancer` is a simulated cancer trial
with one row for each subject.

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
cancer = pd.read_csv("data/cancer_adsl.csv")
```

### `rings=`: two rings

The outer ring divides each part of the inner ring. With one row for each subject, the parts are
numbers of subjects. `rings` is the second parameter, so its name can be left out, as in the next examples:

```python
ts.plot.sunburst(
    cancer,
    rings=["STAGE", "BOR"],
    id="USUBJID",
    levels={"STAGE": {"Stage III": "III", "Stage IV": "IV"}},
)
```

### `unit=`: the unit of analysis

In `adae`, a subject can have several rows. Every row is counted, so the numbers are events, not
subjects. `unit` sets the text in the center accordingly:

```python
skin = {
    "AEBODSYS": ["Skin and subcutaneous tissue disorders", "Eye disorders"],
    "TRTEMFL": "Y",
}
ts.plot.sunburst(adae, ["AEBODSYS", "AEDECOD"], where=skin, unit="events")
```

### `rings=`: three rings

In a figure with three rings, the names of the outer ring are outside, and those of the second
ring inside:

```python
ts.plot.sunburst(
    cancer,
    rings=["TRT01P", "STAGE", "BOR"],
    id="USUBJID",
    levels={"STAGE": {"Stage III": "III", "Stage IV": "IV"}},
)
```

### `combine_below=`: combine small parts

Smaller parts are combined as `Other`. `0.02` is 2%. The default is 1% with two rings and 2%
with three:

```python
ts.plot.sunburst(
    adae,
    ["AEBODSYS", "AEDECOD"],
    where={"TRTEMFL": "Y"},
    unit="events",
    combine_below=0.02,
)
```

`combine_below=0` shows all parts, here for the adverse events of the skin and the eyes. The first
part starts at the top unless many names overlap there:

```python
ts.plot.sunburst(adae, ["AEBODSYS", "AEDECOD"], where=skin, unit="events", combine_below=0)
```

### `by=`: a picture for each group

The colors are the same in all pictures:

```python
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
)
pictures = safety.plot.sunburst(
    adae,
    ["AEBODSYS", "AEDECOD"],
    where={"TRTEMFL": "Y"},
    unit="events",
    combine_below=0.03,
)
pictures
```

One PDF holds all pictures, `pictures.save("events.pdf")`. For a file each, write `{TRT01A}`, the group of the
picture:

```python
pictures.save("events-{TRT01A}.png")
```

### `levels=`: order and names

By default, the largest part comes first. `levels` sets another order and combines categories:

```python
order = {
    "TRT01P": ["New drug", "Chemotherapy"],
    "BOR": {
        "Response": ["CR", "PR"],
        "Stable": "SD",
        "Growing": "PD",
        "Not known": "NE",
    },
}
ts.plot.sunburst(cancer, ["TRT01P", "BOR"], id="USUBJID", levels=order)
```

### `labels=`: label the variables

The label of the inner variable is the title of the legend:

```python
trial = ts.plot.sunburst(
    cancer,
    ["TRT01P", "BOR"],
    id="USUBJID",
    levels=order,
    labels={"TRT01P": "Treatment"},
)
trial
```

### `.data_labels("n (%)")`: numbers and percents

```python
trial.data_labels("n (%)")
```

### Colors

[`group`](../figure/legend-and-texts.md#group) sets the color of a category of the inner ring. The outer
rings use lighter ones:

```python
trial.group("New drug", color="#1b7f5a").group("Chemotherapy", color="#8a8f99")
```

### Legend at the side

[`legend`](../figure/legend-and-texts.md#legend) moves the names of the inner ring:

```python
trial.legend("right")
```

### A small figure for a journal

The rings become smaller with the page, and long names get more lines:

```python
trial.layout(width="89mm").font(fontsize=7)
```

### Get the numbers

The column `percent` is the percent of the whole:

```python
figure = ts.plot.sunburst(cancer, ["STAGE", "BOR"], id="USUBJID")
figure.numbers.head(5)
```

### Errors

The figure requires at least two variables:

```{.python .error}
ts.plot.sunburst(adae, "AEBODSYS")
```

`combine_below` is a proportion, not a percent:

```{.python .error}
ts.plot.sunburst(adae, ["AEBODSYS", "AEDECOD"], combine_below=2)
```
