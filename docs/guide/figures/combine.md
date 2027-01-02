# Several figures in one

An article often shows related figures as one, with the letters A, B and C. `ts.plot.combine` puts figures together
that you have already made. The data of the first example are simulated.

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/cancer_adsl.csv")
adtte = pd.read_csv("data/cancer_adtte.csv")
patients = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01P",
    levels={"TRT01P": ["Chemotherapy", "New drug"]},
    labels={"SEX": "Sex", "STAGE": "Stage"},
)
death = {"time": "AVAL", "time_unit": "months", "event": {"CNSR": 0}}
```

## Beside and below each other

First make each figure, with all its changes. Then put them in rows. Here, the curves and the best change in tumor
size stand beside each other, and the subgroups below them:

```python
curves = (
    patients.plot.survival(adtte, where={"PARAMCD": "OS"}, **death)
    .add_comparison("hazard ratio (ci)", reference="Chemotherapy")
    .x_axis(label="Months", ticks="every 6")
    .y_axis(label="Alive (%)")
)
change = patients.plot.waterfall("BESTCHG").y_axis(label="Best change (%)")
subgroups = (
    patients.table(adtte, where={"PARAMCD": "OS"}, subgroups=["SEX", "STAGE"])
    .add_survival(**death)
    .add_comparison("hazard ratio (ci)", reference="Chemotherapy")
)
effects = ts.plot.forest(subgroups)

ts.plot.combine([[curves, change], [effects]], letters=True)
```

- Each inner list is one row: `[[curves, change], [effects]]`.
- The axes of a row stand at the same height.
- The notes stand together below. A note that belongs to one figure begins with its letter.

## One legend for all

If all figures would show the same legend, there is only one, at the bottom. With `.legend("lines")` in every
figure, the names stand at the lines and there is no legend.

```python
adpc = pd.read_csv("data/adpc.csv")
treated = ts.subject_data(
    pd.read_csv("data/adsl.csv"),
    id="USUBJID",
    by="TRT01A",
    where={"TRT01A": ["Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={"AVAL": "Concentration (ug/mL)", "HOUR": "Hours"},
)
linear = treated.plot.concentration(adpc, "AVAL", x="HOUR")
ts.plot.combine([linear, linear.y_axis(scale="log")])
```

These are the same concentrations twice, first on a linear and then on a logarithmic axis.

## Set the title and the look

`.title()`, `.theme()` and `.font()` of the combined figure are for the whole. With `"journal"`, the title stands below:

```python
both = ts.plot.combine([[curves, change]], letters=True)
both.title("Figure 1", "Survival and change in tumor size").theme("journal")
```

A figure that has its own `.theme()` or `.font()` keeps it. Change anything else, such as an axis, in the single figure
before you combine them.

## Set the size

`.layout()` sets the size of the whole figure. The letters keep their size. A journal page is often 183 mm wide:

```{.python .skip}
both = ts.plot.combine([[curves, change]], letters=True, width_ratios=[3, 2])
both.layout(width="183mm").save("figure-1.pdf")
```

`width_ratios=[3, 2]` makes the first figure wider than the second, 3 to 2. `height_ratios=[2, 1]` does the same for the rows. If
the figures have no room, the message says which width is enough.

## Put it in a report

`tabreport` places the combined figure on a page, with the titles above and the notes below:

```{.python .skip}
import tabreport as tr

(
    tr.Report(both)
    .title("Figure 1", "Overall survival and tumor size")
    .save("figure-1.pdf", "figure-1.docx", "figure-1.rtf", "figure-1.xlsx")
)
```

## Which way to choose

| You want | You write |
|---|---|
| The same figure for each sex, visit or test | [`panels="SEX"`](../../reference/plot/index.md#panels-one-panel-for-each-value) in the function |
| Different figures in one picture | `ts.plot.combine([[a, b]])` |
| Different figures, each on its own page | [`tr.Report([a, b]).save("figures.pdf")`](../files.md#figures) |

All parameters: [`plot.combine`](../../reference/plot/combine.md).
