# The whole figure

Font, size and file, and the look that all figures of a study share. The examples change these curves of
228 patients with lung cancer:

```python
import pandas as pd
import tabsummary as ts

lung = pd.read_csv("data/lung.csv")
plot = ts.plot.survival(
    lung, time="days", event={"died": 1}, by="sex", time_unit="days", display_unit="months"
)
plot
```

## `font`

{{method font}}

**Example**

Arial in 10 points. Where it is not installed, Liberation Sans:

```python
plot.font("Arial", "Liberation Sans", fontsize=10)
```

## `layout`

{{method layout}}

**Examples**

One column of a journal:

```python
plot.layout(width="89mm", height="80mm")
```

Two panels beside each other:

```python
ts.plot.survival(
    lung, time="days", event={"died": 1}, by="sex", panels="ecog"
).layout(columns=2, height="auto")
```

A size without room for its parts is an error when the figure is drawn. It names the size that is needed:

```{.python .error}
plot.layout(width=1)
```

## `theme`

{{method theme}}

**Examples**

The look of an article, with the title below the figure. `"clinical"` is the default. `"fda"` prints number and title on
one line above the figure, as in the FDA safety guide:

```python
plot.theme("journal").title("Figure 1", "Survival by sex")
```

What the figure itself says lies on top, wherever `.theme()` stands:

```python
plot.theme("journal").font(fontsize=10)
```

A theme of your own comes from `tabreport`, so tables and figures of a report share it. A figure takes its
font, the look of its title and footnotes, and the words of its `.replace_text()`:

```python
import tabreport as tr

ours = tr.Theme("journal").font("Arial", fontsize=8)
plot.theme(ours)
```

For all figures of a study, give the theme once to the subjects:

```python
adsl = pd.read_csv("data/adsl.csv")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A").plot_theme("journal")
safety.plot.boxplot(y="AGE")
```

### `colors=`: one color for each treatment

`safety.theme(ours)` holds for the tables and listings too. Its footnotes stand below each figure, in a report and in a
picture, and its texts and footnotes stay if a figure has `.theme("journal")`.

Give the colors of the treatments there too, with or without a theme. Each figure of the study then uses them:

```python
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A").plot_theme(
    "journal",
    colors={
        "Placebo": "gray",
        "Xanomeline Low Dose": "#56B4E9",
        "Xanomeline High Dose": "#0072B2",
    },
)
safety.plot.boxplot(y="AGE")
```

A figure without one of the treatments leaves it out. A treatment that you do not name keeps its color. For another
color in one figure, write [`.group()`](legend-and-texts.md#group). In a flow chart, a forest plot and a plot of
missing values, the colors mean something else, so these figures keep their own.

A misspelled treatment stops:

```{.python .error}
ts.subject_data(adsl, id="USUBJID", by="TRT01A").plot_theme(colors={"Placbo": "gray"})
```

A name that is no theme:

```{.python .error}
plot.theme("medical")
```

## `precision`

{{method precision}}

**Example**

Four decimals, for a trial with a significance level of 0.025. The table beside the figure takes the same step:

```python
plot.add_comparison("p-value").precision(p=".4f")
```

`estimate` is the word for the estimates and limits of a forest plot:

```python
results = pd.DataFrame({
    "label": ["Women", "Men"],
    "estimate": [0.52, 0.66],
    "conf_low": [0.31, 0.43],
    "conf_high": [0.86, 1.02],
})
ts.plot.forest(results, measure="Hazard ratio").precision(estimate=".1f")
```

A number of decimals is no format:

```{.python .error}
plot.precision(p=4)
```

## `pipe`

{{method pipe}}

**Example**

Write the steps that all figures of your study share once, as a function:

```python
def our_look(plot):
    return (
        plot.font(fontsize=8)
        .borders(linewidth=0.7)
        .grid(visible=False)
        .group("Men", color="gray")
    )


plot.pipe(our_look)
```

## `customize`

{{method customize}}

**Examples**

A circle around the median of the women. `figure` and `axes` belong to matplotlib:

```python
from matplotlib.patches import Ellipse


def circle(figure, axes):
    axes.add_patch(Ellipse((14, 50), width=3, height=15, fill=False, edgecolor="firebrick"))


plot.customize(circle)
```

## `save`

{{method save}}

**Examples**

PDF and SVG stay sharp at every size:

```python
plot.save("curves.pdf", "curves.svg")
```

A PNG file with the resolution that a journal asks for:

```python
plot.save("curves.png", dpi=600)
```

On a page with a title, as PDF, Word, RTF and Excel. `tr.Report` takes the figure:

```python
import tabreport as tr

tr.Report(plot).title("Figure 1", "Overall survival").save(
    "figure-1.pdf", "figure-1.docx", "figure-1.rtf", "figure-1.xlsx"
)
```

An unknown format:

```{.python .error}
plot.save("curves.bmp")
```

## `show`

{{method show}}

**Examples**

Which method changes what? Point at a part:

```python
plot.show(names=True)
```
