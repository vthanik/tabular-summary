# Figures

A figure is a function of `ts.plot`, or of the subjects of a study: `safety.plot.means(...)`.

| The user wants | Function |
|---|---|
| Survival curves with the numbers at risk | `.plot.survival` |
| The percent who had the event, which rises from 0 | `.plot.survival(..., curve="events")` |
| Hazard ratios in subgroups, effects with intervals | `.plot.forest`, with the numbers of a table |
| Means at each visit | `.plot.means` |
| A line for each subject | `.plot.lines` |
| Drug concentration | `.plot.concentration` |
| Best change in tumor size | `.plot.waterfall` |
| Time on treatment, a lane for each subject | `.plot.swimmer` |
| Change in tumor size over time | `.plot.spider` |
| Competing events: another event can come first, so that the first one cannot happen any more | `.plot.cumulative_incidence` |
| Hazard over time | `.plot.hazard` |
| Adverse events with the risk difference | `.plot.dots` |
| Two groups back to back, event by event | `.plot.butterfly` |
| Difference and p-value of every event | `.plot.volcano` |
| Percentages or means as colored cells, correlations | `.plot.heatmap` |
| Percent in each category, on spokes | `.plot.radar` |
| Percent in each category | `.plot.bars(data, "AESEV")` |
| The most frequent adverse events | `.plot.bars(adae, "AEDECOD", top=8)`. `top` and `at_least="5%"` also work in `dots`, `butterfly`, `heatmap`, `radar` and `volcano` |
| Distribution | `.plot.boxplot`, `.plot.histogram`, `.plot.ecdf` |
| Two numbers | `.plot.scatter`, `.plot.pairs` |
| Response at each dose, with a fitted curve | `.plot.dose_response` |
| Does a variable follow a normal distribution? | `.plot.qq` |
| Agreement of two methods | `.plot.bland_altman` |
| Diagnostic test | `.plot.roc` |
| Liver safety | `.plot.hys_law` |
| Baseline against a later value | `.plot.shift` |
| Share of the subjects in each state over time | `.plot.states` |
| Who changed from one category to another | `.plot.sankey` |
| Nested categories as rings, such as the order of the treatments | `.plot.sunburst` |
| Which conditions occur together | `.plot.venn` for 2 or 3, `.plot.upset` for more |
| Missing values | `.plot.missing` |
| Flow of the subjects (CONSORT) | `.plot.flow` |
| All data of one subject | `.plot.profile`, `.plot.timeline` |
| Several figures in one, with A, B, C | `ts.plot.combine([[a, b], [c]], letters=True)` |
| Your own numbers, already calculated | `ts.plot.Figure(data, x="week", by="arm").add_line(y="mean", low="low", high="high")` |

The page of each one has all parameters with pictures:
<https://vthanik.github.io/tabsummary/reference/plot/survival.html>, with the name in the address.

## Survival curves

```python
import pandas as pd
import tabsummary as ts

cancer = pd.read_csv("data/cancer_adsl.csv")
adtte = pd.read_csv("data/cancer_adtte.csv")
trial = ts.subject_data(
    cancer,
    id="USUBJID",
    by="TRT01P",
    levels={"TRT01P": ["Chemotherapy", "New drug"]},
    labels={"TRT01P": "Treatment", "USUBJID": "Subject", "SEX": "Sex", "STAGE": "Stage"},
)
curves = (
    trial.plot.survival(adtte, time="AVAL", event={"CNSR": 0}, where={"PARAMCD": "OS"})
    .add_comparison("hazard ratio (ci)", "p-value", reference="Chemotherapy")
    .x_axis(label="Months", ticks="every 6")
    .y_axis(label="Alive (%)")
)
```

`times=[12, 24]` in `trial.plot.survival(...)` prints the percent without the event at these
times beside the names. `.add_stats("median", "at 12")` chooses what is printed.

`curve="events"` draws the percent who had the event, which rises from 0:

```python
deaths = trial.plot.survival(
    adtte, time="AVAL", event={"CNSR": 0}, where={"PARAMCD": "OS"}, curve="events"
)
```

The number at risk is printed by default, below the ticks of the axis: `.x_axis(ticks="every 3")` prints it every 3
months. `.axis_table("at risk", "events")` prints more rows.

## Forest plot of subgroups

Calculate the hazard ratios in a table with `subgroups`, and draw the table. A subgroup is a variable of the subjects.
For "65 or older", make the variable first with pandas.

```python
table = (
    trial.table(adtte, where={"PARAMCD": "OS"}, subgroups=["SEX", "STAGE"])
    .add_survival(time="AVAL", time_unit="months", event={"CNSR": 0}, stats="events/n")
    .add_comparison("hazard ratio (ci)", reference="Chemotherapy")
)
figure = ts.plot.forest(table, favors=("New drug better", "Chemotherapy better"))
```

A table with `.add_model()` works in the same way. Estimates of another program need a data frame with one row for each
estimate, as [below](#forest-plot-with-several-results-in-a-row).

## Means at each visit

```python
adsl = pd.read_csv("data/adsl.csv")
advs = pd.read_csv("data/advs.csv")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
figure = safety.plot.means(
    advs,
    "CHG",
    x="AVISIT",
    panels="PARAM",
    levels={"AVISIT": ["Week 8", "Week 16", "Week 24"]},
    labels={"CHG": "Change from baseline"},
)
```

`.add_comparison("p-value", reference="Placebo")` prints a row of p-values for each other group below the visits, also in
`boxplot` and `bars`. `survival` takes `"hazard ratio (ci)"` too, and `dots` `"difference (ci)"`. P-values of a model: `.add_table(data, text="p")`, one row of `data` for each group and visit.

`stats` says what the points and the bars are: `"mean (ci)"`, the default, `"mean (sd)"`, `"mean (se)"` or
`"median (q1, q3)"`. The number of subjects at each visit is printed
below the axis by default.

`.bands()` draws the intervals as shaded areas instead of error bars, also in `concentration` and `hazard`;
`.bands().error_bars()` draws both.

## Drug concentration

The groups are those of the subjects. `below_lloq` says what to do with a value below the limit of the laboratory, and
`below_lloq_where` which rows these are:

```python
adpc = pd.read_csv("data/adpc.csv")
treated = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"TRT01A": ["Xanomeline Low Dose", "Xanomeline High Dose"]},
)
figure = (
    treated.plot.concentration(
        adpc,
        "AVAL",
        x="HOUR",
        stats="mean (sd)",
        below_lloq="zero",
        below_lloq_where={"AVALC": "<BLQ"},
    )
    .x_axis(label="Hours")
    .y_axis(label="Concentration (ug/mL)", scale="log")
)
```

## Forest plot of finished numbers

A data frame with one row for each estimate. `p_value` prints the p-values at the right, and `columns` more variables
beside the names. The axis is logarithmic for a ratio:

```python
numbers = pd.DataFrame(
    {
        "who": ["All", "Women", "Men"],
        "ratio": [0.71, 0.65, 0.80],
        "from": [0.52, 0.41, 0.51],
        "to": [0.97, 1.03, 1.25],
        "p": [0.031, 0.067, 0.33],
    }
)
figure = ts.plot.forest(
    numbers, label="who", estimate="ratio", conf_low="from", conf_high="to", p_value="p", measure="Hazard ratio"
).precision(estimate=".2f")
```

## Forest plot with several results in a row

A data frame with one row for each result. `by` says which result it is, and `levels` sets the order:

```python
models = pd.DataFrame(
    {
        "factor": ["Smoker", "Diabetes"] * 2,
        "model": ["Crude"] * 2 + ["Adjusted"] * 2,
        "odds": [2.10, 1.38, 1.84, 1.12],
        "from": [1.43, 0.90, 1.22, 0.71],
        "to": [3.08, 2.12, 2.77, 1.77],
    }
)
figure = ts.plot.forest(
    models, label="factor", estimate="odds", conf_low="from", conf_high="to", measure="Odds ratio",
    by="model", levels={"model": ["Crude", "Adjusted"]},
)
```

To compare two models, take `table.numbers` of both, one row for each result, and add the variable for `by`.

## Swimmer plot

`marks` are the events in the lane of a subject: a variable of the subjects, or a dictionary for another data set.
`ongoing` is a condition: an arrow stands at the end of these lanes. `columns` stand beside the lanes:

```python
adrs = pd.read_csv("data/cancer_adrs.csv")
figure = trial.plot.swimmer(
    "TRTDURM",
    color="BOR",
    marks={"Start of response": {"data": adrs, "day": "STARTM"}, "Death": "DTHMONTH"},
    ongoing={"EOTSTT": "ONGOING"},
    columns={"AGE": "Age"},
    time_unit="months",
    per_page=40,
).marks(group="Death", marker="diamond")
```

With more than 50 subjects in a picture the names have no room: they are left out, and a note says so.

The longest lane is at the top. `sort` takes variables, and `levels` with the ids shows only these subjects, in this
order. The waterfall plot has the same words:

```python
figure = trial.plot.swimmer("TRTDURM", color="BOR", sort_by=["BOR", "TRTDURM"], ascending=[True, False])
figure = trial.plot.swimmer("TRTDURM", levels={"USUBJID": ["C-028", "C-010"]})
```

Other words for `sort`: `"frequency"`, `"events"` or `"alphabetical"` in `bars`, `dots`, `butterfly`,
`heatmap` and `radar`, `"alphabetical"` in `waterfall` and `swimmer`, `"start"` or `"alphabetical"` in `timeline`.
In all of these, the name of a variable works too. `upset` has `"subjects"` and `"sets"`, and `missing` has
`"subjects"` and `"missing"`.

## Waterfall and spider plot

```python
figure = (
    trial.plot.waterfall(
        "BESTCHG",
        color="BOR",
        levels={"BOR": ["CR", "PR", "SD", "PD", "NE"]},
        marks={"Treatment ongoing": {"where": {"EOTSTT": "ONGOING"}}},
    )
    .add_refline(y=20, label="+20%")
    .add_refline(y=-30, label="-30%")
    .y_axis(label="Best change in tumor size (%)")
)
adtr = pd.read_csv("data/cancer_adtr.csv")
figure = trial.plot.spider(adtr, "PCHG", x="MONTH", color="BOR")
```

- `.data_labels()` puts the value at each bar. `pair="AVISIT"` draws two bars side by side.
- `highlight=["C-028"]` in `spider` names one line and makes the others gray.
- The bars start at 0, so `.y_axis(limits=...)` must hold 0.

## Names of subjects beside their points

`label_points` takes a list of ids in `scatter`, `shift`, `hys_law` and `boxplot`, and it needs `id` outside a study. In a box
plot, `"outliers"` names every value beyond the whiskers. In `hys_law`, the possible cases have their names without it.
In `volcano`, it takes events, or a number for the smallest p-values.

```python
adlb = pd.read_csv("data/adlb.csv")
figure = safety.plot.boxplot(
    adlb, "AVAL", where={"PARAMCD": "ALT", "AVISIT": "Week 8"}, label_points="outliers"
)
```

## Change the look

What changes a number is an argument of the function. How the figure looks is a method behind it, with the name of
the part. A method returns a new figure, so keep the result: `figure = figure.legend("upper right")`.

| Method | Example |
|---|---|
| Axis | `.x_axis(label="Weeks", limits=(0, 24), ticks="every 4", rotation=45)`, `.y_axis(scale="log")` |
| Line at a value | `.add_refline(x=12, label="Primary analysis")` |
| Text in a corner, or with an arrow | `.add_text("Safety set", loc="upper right", border=True)`, `.add_text("Dose reduced", x=12, y=50, arrow_to=(9, 48))`. For a calculated number use `.add_stats(..., loc="upper right", border=True)` |
| One group | `.group("Placebo", color="gray", linewidth=2)` |
| Numbers at bars, cells, areas: `"n"`, `"percent"`, `"n (%)"` | `.data_labels("n (%)", format=".0f")`; for values (waterfall, heat map of means) only `format=` |
| All groups, in the order of the legend | `.groups(colors=["black", "gray"], linestyles=[...], markers=[...], hatches=[...])`; for several figures, `.group("Placebo", ...)` is safer |
| Line style | `linestyle="dashed"`, `"dotted"`, `"dashdot"`, or line and gap in line widths: `(8, 2)` |
| Symbol | `marker="circle"`, `"square"`, `"triangle"`, `"triangle down"`, `"diamond"`, `"star"`, `"plus"`, `"cross"`, each also `"open ..."`; `"x"`, `"line"` |
| Pattern | `.bars(hatch="//")` |
| Outline | `.bars(edgecolor="black", linewidth=1)`, `edgecolor="none"`; a white area has a dark one by itself |
| Legend, below the plot without a setting | `.legend("upper right")`, `.legend("top", title="Treatment")`, `.legend("lines")` for the names at the lines, `.legend(visible=False)` |
| Numbers below the plot | `.axis_table("at risk", "events")` |
| Printed statistics | `.add_stats(visible=False)` |
| Decimals of the p-values | `.precision(p=".4f")`; default three |
| Texts | `.replace_text({"Number at risk": "Patients at risk"})`; an empty text removes it |
| Letters | `.font("Arial", fontsize=8)` |
| Size | `.layout(width=7, height=4.5)` in inches, or `width="89mm"` |
| Grid and border | `.grid()`, `.grid(visible=False)`, `.borders()` |
| Note below the figure | `.add_footnote("Source: ADSL.")` |

In the function: `panels="PARAM"` draws a plot for each value, `pages="SEX"` a picture and a page for each value,
`labels={"TRT01P": "Treatment"}` gives a variable its printed name. `figure.show(names=True)` shows the name of each
part of this figure. The numbers are in `figure.numbers`, the statistics in `figure.results`.

A part that belongs to the data, such as the line of a fit, needs its argument first: `fit="linear"` in the function,
then `.fit_lines(color="gray")`. The error says which one is missing.

`horizontal=True` in `.plot.boxplot` and `.plot.bars` turns the figure. `x=` and `y=` still name the same variables, but
the methods mean the axis that is drawn: the values are at `.x_axis(scale="log")` and `.add_refline(x=30)`, the names at
`.y_axis()`, a bracket at `.add_bracket("Placebo", "Drug", y="Week 8")`. `.axis_table("n")` gives columns at the right.

## One look for all figures

```python
def our_look(plot):
    return plot.font("Arial", fontsize=8).borders().group("Placebo", color="gray")


figure = safety.plot.boxplot("AGE", labels={"AGE": "Age (years)"}).pipe(our_look)
```

`.theme("journal")` gives a figure Times New Roman, and `safety.plot_theme("journal")` all figures of the study.
`safety.plot_theme(colors={"Placebo": "gray"})` gives a treatment one color in all of them. A figure without it leaves it out.

## Several figures in one

Make each figure first, with its changes, then combine them. The result has `.title()`, `.theme()`, `.font()`, `.layout()` and `.save()` for the whole:

```python
both = ts.plot.combine([[curves, trial.plot.waterfall("BESTCHG")]], letters=True)
both.layout(width="183mm").save("figure-1.pdf")
```

`width_ratios=[2, 1]` shares the room in a row and `height_ratios=[2, 1]` the room of the rows. `.layout()` of the combined figure
sets the size of the whole; a `.layout(width=, height=)` of a single figure is not used, with a warning.

## Save a figure

```python
import tabreport as tr

figure.save("means.png")  # a picture
tr.Report(figure).title("Figure 14.3.1", "Change from baseline").save("means.pdf")
```

A figure and its table in one file, each on its own page:

```python
tr.Report(
    [
        table.title("Table 14.2.1", "Overall survival"),
        tr.Report(curves).title("Figure 14.2.1", "Overall survival"),
    ]
).save("survival.pdf", "survival.docx", "survival.rtf", "survival.xlsx")
```

Look at the picture before you hand it over: does a label cover another one, is the axis named, is the order of
the groups right?
