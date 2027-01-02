---
name: tabsummary
description: >
  Make summary tables, statistics and figures for clinical trials and journal articles in Python with
  tabsummary. Use it for baseline characteristics ("Table 1"), demographics, adverse events by class,
  term, grade or severity, rates per patient-year, laboratory and vital signs by visit, shift tables,
  survival and hazard ratios, regression and MMRM tables, subgroups, p-values, and figures such as
  Kaplan-Meier, forest, waterfall and swimmer plots, from pandas or Polars data. Also use it for ADaM or
  SDTM data (adsl, adae, adlb, adtte), or when existing code imports tabsummary. It saves tables as PDF,
  Word, RTF and Excel. To lay out a data frame that needs no calculation, such as a listing, use the
  tabreport skill as well.
license: MIT
compatibility: Python 3.11 or later, with pandas or Polars
---

# tabsummary

`import tabsummary as ts`. You start a table, add its rows step by step, and save it. The package counts, runs the
tests and writes notes that name the methods. The default methods follow SAS.

Do not guess a parameter from another library: look it up in this skill, or run
`python -c "import tabsummary as ts; help(ts.Table.add_count)"`. The help has every parameter with its default. The website
has examples of each one: <https://vthanik.github.io/tabsummary/reference/table/add_count.html>, with the name of the
step in the address.

## Install

It is not on PyPI, and `pip install tabsummary` does not work. Install it from GitHub:

```bash
pip install git+https://github.com/vthanik/tabsummary pandas
```

## The three rules

Here a *variable* is a column of the data, such as `AGE`. A *column* belongs to the printed table, such as `Placebo`.

1. **`table()` says what stands where. An `add_` step adds a row, a column or a note.** All other steps change the look,
   and a second call changes only what it names.
2. **`where` in `ts.subject_data()` chooses subjects and changes N.** In `table()` it filters records, and N stays. In a
   step such as `.add_count()` it chooses the records of this step only, before `per_subject` takes one of them.
3. **N counts the subjects of each column.** A split by a variable of the subjects, such as sex, changes N. A split by a
   visit or a grade does not.

## A first program

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")  # one row for each subject
adae = pd.read_csv("data/adae.csv")  # one row for each adverse event

safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
table = safety.table().add_summary("AGE", "WEIGHTBL").add_count("SEX", "RACE")
print(table)
table.save("table.pdf", "table.docx", "table.rtf", "table.xlsx")
```

This is a complete table: N in the column headers, the treatment of `by` in the columns, and the usual statistics. Add only what
the user asks for, such as an order, printed names, other statistics, titles and footnotes:

```python
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={
        "TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"],
        "SEX": {"Women": "F", "Men": "M"},
    },
    labels={"AGE": "Age (years)", "SEX": "Sex", "WEIGHTBL": "Weight (kg)"},
)

table = (
    safety.table(total="All patients")
    .add_summary("AGE", stats=["n", "mean (sd)", "median", "min, max"])
    .add_count("SEX")
    .title("Table 14.1.1", "Demographics", "Safety population")
    .add_footnote("Age is the age at the first dose.")
)
print(table)
```

A table of adverse events starts from the same subjects. Give the events to `.table()`:

```python
events = (
    safety.table(
        adae,
        where={"TRTEMFL": "Y"},
        labels={"AEBODSYS": "System organ class", "AEDECOD": "Preferred term"},
    )
    .add_count(rows={"Any adverse event": {}, "Serious": {"AESER": "Y"}})
    .add_count("AEDECOD", inside="AEBODSYS", at_least="5%", sort="frequency")
)
print(events)
```

For one data frame without a study, write `ts.table(data, id=...)`. `id` is the variable with the subject. If each row is
another person and no variable says who, write `one_row_per_subject=True`. To count rows, such as events, write `count_rows=True`:

```python
lung = pd.read_csv("data/lung.csv")
print(ts.table(lung, id="patient", columns="sex").add_summary("age", stats="mean (sd)"))
```

## Workflow

1. **Look at the data**: `ts.describe(data)`, then read its "Look at" list. What does one row stand for, which variables
   hold the subject, the group and the values, and what is missing? For a variable that it calls skewed, use
   `stats="median (q1, q3)"`.
2. **Find the data set with one row for each subject** (`adsl`, `dm`) and give it to `ts.subject_data`. N comes from
   there. A subject without an event has no row in the events, so N can never come from the events.
3. **Choose the steps** from the tables below, and read `references/tables.md` or `references/figures.md` for a program
   to start from.
4. **Run it, print the table and read its notes.** They name the methods, the excluded subjects and what 100% is. The
   conditions of `where` are not in the notes: put them in the title or a footnote.
5. **Check two numbers with plain pandas**, one N and one count.
6. **Save it**, or give the printed table in the answer.

## The parameters of `table()`

| Parameter | What to give |
|---|---|
| first argument | The records: events, visits, laboratory values. Leave it out for a table about the subjects themselves |
| `id` | Only in `ts.table()`: the variable with the subject. In its place: `one_row_per_subject=True`, or `count_rows=True` to count events |
| `columns` | What stands side by side, the outer one first: `["TRT01A", "SEX"]`. |
| `stats_in_columns`, `variables_in_columns` | `True`: each statistic, or each variable of `.add_summary()`, has a column of its own |
| `layout` | `"compact"` (default): all names at the left in one column. `"tabular"`: each level in a column of its own. `{"AVISIT": "tabular"}`: only this variable of `row_groups` |
| `row_groups` | A name for each value above its rows: `["PARAM", "AVISIT"]` |
| `subgroups` | Variables of the subjects. The rows repeat for all subjects and for each value: `["SEX", "AGEGR1"]` |
| `pages` | A page for each value: `"PARAM"` |
| `where` | Which records: `{"TRTEMFL": "Y"}` |
| `per_subject` | One value for each subject: `{"AETOXGR": "highest"}`, `"lowest"`, or for a text a list: `{"AESEV": ["MILD", "MODERATE", "SEVERE"]}`. The last one wins, so write the worst last. With a term in the rows, the worst is taken within each term. Or all classes of `levels` in a list: the highest class |
| `denominator` | What 100% is: `"column_n"` (default), `"with_value"`, `"with_record"`, `"row_total"`. A variable stands in `denominator_by`: `denominator_by="BNRIND"` |
| `total` | A column with all subjects: `"All patients"` |
| `levels` | Order, names and classes of values: `{"SEX": {"Women": "F"}}`, `{"AGE": {"Below 65": "<65", "65 or older": ">=65"}}`, or another variable that has the order: `{"AVISIT": "AVISITN"}`. **The printed text first, then the value in the data** |
| `labels` | Texts for variables: `{"AGE": "Age (years)"}` |
| `count_stats`, `summary_stats` | The statistics of all counts and of all summaries: `count_stats="n"`, `summary_stats=["n", "mean (sd)"]`. `stats` in a step replaces them |

`ts.subject_data` takes `id`, `by`, `where`, `levels`, `labels`, `count_stats` and `summary_stats` for all tables of the study, and `crossover=True` if
each subject gets several treatments.

`where` is a dictionary, in every place: `{"SAFFL": "Y"}`, `{"AVISIT": ["Week 8", "Week 16"]}`, `{"AGE": ">=65"}`,
`{"AVAL": ">450, <=480"}`, `{"TRTSDT": ">=2024-03-04"}`, `{"TRTSDT": "2024-03"}` (the whole month), `{"CHG": "not missing"}`. `None` as a value means missing.

**A value that no record holds yet stops the table**, because it may be a typing error. Name it in `levels`:
`safety.table(adae, where={"AEOUT": "FATAL"}, levels={"AEOUT": ["FATAL"]})`. Then a row that you wrote with `rows` prints 0, and a
table with only `.add_count("AEDECOD")` prints the words of `.no_data()`.

Variable names and values are case-sensitive.

## The steps that add something

| The user wants | Step |
|---|---|
| Subjects with a value or an event, "n (%)" | `.add_count("SEX")`, `.add_count(rows="Severe", where={"AESEV": "SEVERE"})` |
| Rows that you write yourself, each with its condition | `.add_count(rows={"Any adverse event": {}, "Severe": {"AESEV": "SEVERE"}})`. `{}` counts everybody with a record |
| One row for each of several yes/no variables | `.add_count(rows=["DTHFL", "EFFFL"])`, with the texts from `labels=`. `Y`, `1` and `True` are yes. Another value: `yes="Yes"`. The most frequent first: `sort="frequency"` |
| One row for everybody with a record, then the values or terms below it | `rows=` in the same step: `.add_count("AEDECOD", inside="AEBODSYS", rows="Any adverse event")` |
| Another name for the variable in one step | `label="Severity"` in the step. `label=False` leaves the name out. A text for all steps stands in `labels=` of the table |
| Statistics of numbers | `.add_summary("AGE", stats="mean (sd)")`. One statistic as text stands in the row of the name. A list gives each statistic a row of its own, below the name, also a list with one: `stats=["mean (sd)"]` |
| 999 or -9 stands for a missing value | `na_values={"AGE": [999], "LB*": [-9]}` in `ts.subject_data` for the variables of the subjects, in `.table()` for those of the records, or in `ts.table`. Every figure takes the same word: `safety.plot.boxplot(adlb, "AVAL", na_values={"AVAL": [-9]})`. Always with the variable |
| The limit stands in the data, such as 3 x ULN | `where={"AVAL": ">3*ANRHI"}`, also in `rows` and in the classes of `levels`. Only a number times a variable of the same data frame |
| The data are counted already, one row for so many persons | `ts.table(counts, columns="arm", weight="count")`, in place of `id`. Whole numbers only |
| Many variables with similar names | `.add_summary("LB*", stats={"LB*": "median (q1, q3)"})`. A star stands for any letters, also in `.add_count("*FL")`, `rows=["*FL"]` and `levels={"LB*": [...]}`. The exact name comes before a pattern |
| Rows from other data in one step | `.add_summary("AVAL", data=adlb, where={"PARAMCD": "ALT", "AVISIT": "Week 8"}, label="ALT at week 8")`. N stays |
| One line above several steps, or several steps with other data | `ts.concat({"Baseline": table1, "Adverse events": table2})`. Title, footnotes and `.save()` come after it |
| Rates per patient-year | `.add_rate("AEDECOD", count="subjects", time="TRTDURD", time_unit="days", until="ASTDY")`. One row for any event has `rows="Any adverse event"` in place of `"AEDECOD"`. Several rows are one step: `rows={"Any event": {}, "Serious": {"AESER": "Y"}}`, and `until` ends the time of each at its own first event |
| Kaplan-Meier results | `.add_survival(time="AVAL", time_unit="months", event={"CNSR": 0})` |
| Regression, ANCOVA, MMRM | `.add_model("logistic", event={"died": 1}, predictors=["age"])`. `per={"AGE": 10}` gives the estimate for 10 years, and `estimates=["crude", "adjusted"]` puts each predictor alone beside all together. Example below |
| Numbers from another program | `.add_numbers(frame, rows="label", columns="arm", stats="{mean:.1f}")` |
| Differences, ratios, p-values | `.add_comparison("difference (ci)", "p-value", reference="Placebo")` |
| All variables of the subjects at once | `.add_all(categorical=["ICU"], stats={"Age": "median [q1, q3]"})`. Categories are counted, numbers summarized. `.add_all("Age", "ICU")` takes only these |
| The number that is 100%, in a column | `.add_denominator()`, or with another label `.add_denominator(label="Patients")`. It needs a 100% that is not N: `denominator_by="BNRIND"`, or a `denominator` other than `"column_n"`. A subject with an empty later value counts in it, one without a record does not |
| The number of missing values of each variable, in a column | `.add_missing()`. Without it, `.add_count` prints a row "Missing" |
| A note below the table | `.add_footnote("Text")`, with a mark at a row: `rows="Severe"` |

A logistic model starts from the subjects, and the treatment is one of the predictors. Each predictor that is text needs a
category in `reference`:

```python
safety.table(labels={"TRT01A": "Treatment", "AGE": "Age (years)", "SEX": "Sex"}).add_model(
    "logistic",
    event={"EOSSTT": "DISCONTINUED"},
    predictors=["TRT01A", "AGE", "SEX"],
    reference={"TRT01A": "Placebo", "SEX": "F"},
    per={"AGE": 10},
    estimates=["crude", "adjusted"],
)
```

- **`stats` is written as the cell should look**: `"mean (sd)"`, `"median (q1, q3)"`, `"n (%)"`, `"n"`, `"events"`,
  `"% (90% exact ci)"`. One text gives one row, a list one row for each text. A dictionary has your labels:
  `{"Average": "mean"}`.
- **`at_least`** is `"5%"` in at least one treatment, or a number of subjects. The percent is that of the cells. With
  `denominator="row_total"` each row adds up to 100 %, so `"5%"` means 5 % of the subjects of a treatment (N). **`top=10`** prints the 10 most
  frequent values. **`sort`** is `"frequency"` (subjects), `"events"` (all events) or `"alphabetical"`.
  **`sort_by`** is the name of one treatment, `sort_by="Placebo"`, in place of `sort`. Grades below a term keep their order. All three also work with several `rows=`.
- **`at_risk`** limits all rows of a step to those who can have them, `{"SEX": "M"}`, or one row:
  `{"Prostate cancer": {"SEX": "M"}}`.
- **`.add_comparison`** holds for all rows of the table. The word carries the level and the method:
  `"difference (90% miettinen-nurminen ci)"`. `tests="fisher"` chooses the test, `covariates=["BASE"]` and `strata=["SITEID"]` adjust,
  `groups="Xanomeline High Dose"` limits the treatments, `groups=["Xanomeline High Dose", "Any dose"]` also compares a class of `levels=`
  that combines several, `reference=["Placebo", "Xanomeline Low Dose"]` has two references, `p_adjust="holm"` corrects the p-values
  of one row for the number of treatments, with `across="rows"` those of each treatment for the number of rows (terms,
  variables), with `across="table"` all of them, and `each="row"` gives a p-value to each value of a
  variable. For ordered categories, `tests="row means"` or `"wilcoxon"` gives one p-value for the whole variable. The
  treatments must stand in the columns.

### Words for the cells

| Step | Words of `stats` |
|---|---|
| `.add_summary` | `n`, `missing`, `mean`, `sd`, `se`, `median`, `q1`, `q3`, `iqr`, `min`, `max`, `range`, `sum`, `cv`, `geometric mean`, `geometric cv`, `p10` for a percentile. `"mean (ci)"` has an interval. Without `stats`: n, mean (SD), median, and min, max |
| `.add_count` | `n`, `%`, `n/N (%)`, `events`, `n (%) [events]`, `% (ci)`, `cumulative n`, `cumulative %`. Without `stats`: `n (%)` |
| `.add_rate` | `rate (ci)`, `n`, `n (%)`, `events`, `years` for the time at risk, `at risk` |
| `.add_survival` | `events (%)`, `events/n`, `censored (%)`, `median (ci)`, `q1, q3`, `min, max`, `follow-up`, `mean time to 12 (ci)`, and for the times of `times=`: `event-free (ci)`, `at risk`, `cumulative events` |
| `.add_model` | `n`, `events (%)`, `estimate (ci)`, `mean (ci)` for adjusted means, `p-value`. `estimate (se)` only if the estimate is no ratio, as in a linear model |

Two words in one text need a sign between them: `"mean (sd)"` or `"min, max"`, and not `"mean sd"`.

| The row shows | Words of `.add_comparison` | Default test, and others for `tests` |
|---|---|---|
| A percentage | `difference (ci)`, `risk ratio (ci)`, `odds ratio (ci)` | `chi-square`; `fisher`, `chi-square or fisher`, `trend` |
| A mean | `difference (ci)`, `adjusted mean (se)` with `covariates` | `t test`, or `anova` for three or more treatments |
| A median | `median difference (ci)` | `wilcoxon`, or `kruskal-wallis` for three or more treatments |
| A geometric mean | `mean ratio (ci)` | `t test` of the logarithms |
| A rate | `rate ratio (ci)`, `rate difference (ci)` | `exact` |
| Time to an event | `hazard ratio (ci)`, `difference at 12 (ci)`, `median difference (ci)` | `log-rank`; `wilcoxon`, `wald` |
| Any of them | `p-value`, and with `subgroups` `interaction p-value` | The same subjects in both treatments: `paired t test`, `signed rank`, `mcnemar` |

One call can have words for several kinds of rows: `"difference (ci)"` for the means and `"odds ratio (ci)"` for the
percentages. Without `reference`, a p-value compares all treatments at once.

## The steps that change the look

| Step | Example |
|---|---|
| Decimals | `.precision(mean=".2f", percent=".0f")`. P-values have three; for a level of 0.025 write `.precision(p=".4f")`, in figures too |
| Column headers, "N" | `.column_headers({"Xanomeline High Dose": "81 mg"}, n_text="n = {n}")` |
| One header over several columns | A dictionary inside: `.column_headers({"Active": {"Xanomeline Low Dose": "Low", "Xanomeline High Dose": "High"}})` |
| Column headers of a comparison or a model | `.column_headers({"difference (ci)": "Difference (95% CI)", "p-value": "P"})`: the words of the step |
| First column | `.row_labels(header="Characteristic", width="40%")`. With `layout="tabular"` a list, one header for each column: `header=["Variable", "Level"]`. A column of a row group is named in `.column_headers({"AVISIT": "Visit"})` |
| The names of row groups and variables in columns of their own | `layout="tabular"` in `table()` |
| Look of the names of row groups | `.row_groups(bold=True)`. This also holds for the classes of `inside=`. For one variable `.row_groups("AVISIT", italic=True)` |
| Names of the statistics | `.stat_labels({"n (%)": "No. (%)"})`, `.stat_labels(visible=False)` leaves them out where another name stands. Of different statistics only the one with the most rows goes: `Sex, n (%)` becomes `Sex`, `Age, mean (SD)` stays, and a note says "n (%) where no other statistic is named." |
| N beside a row group or a subgroup, "Women (N=53)" | It follows `n_text` of `.column_headers()`. Only there: `.row_groups(n_text="{n}")` or `.row_groups(n=False)` |
| Cells | `.cells(rows="Severe", bold=True)`, `.cells(when="zero", text="0 (0.0)")` |
| Color by value | `.cells(when={"percent": ">=20"}, bold=True, background="#F6C9C0")`. Name the number: `percent`, `n`, `mean`, and `p` for a p-value |
| Lines | `.borders("between rows", color="gray")` |
| Empty lines | They come by themselves between the rows of two steps. `.blank_lines(after="AVISIT")`, `.blank_lines(visible=False)` |
| A row label, a cell or a note | `.replace_text({"Missing": "Unknown"})` |
| A decimal comma, 1,5 | `.formats(decimal_mark=",")`; texts of the data stay |
| Words on a page without records | `.no_data("No subject had an event.", valign="middle")`, `column_headers=False` leaves out the column headers. For a `where` that no record fulfills yet: `levels={"AESER": ["Y", "N"]}` in `table()` |
| Whole look | `.theme("journal")` for articles, `.theme("fda")` for the layout of the FDA safety guide, with `.row_labels(header="Characteristic")` and the drug before the control. Without it: Courier New 9 pt for study reports |
| One look for the whole study | `safety = safety.theme(ours)` with `ours = tr.Theme().font("Arial", fontsize=9).precision(mean=".2f")`: all tables, listings and figures have it, and the steps of a table win |
| Paper | `.page(size="a4", orientation="portrait", margins=1, fontsize=8, width="100%", align="left")` |
| Page breaks | `.page_breaks(keep_together=True)`, `column_groups=[["Placebo"], ["Xanomeline High Dose"]]`, `repeat_columns=` |
| Lines at the top and bottom edge of the paper | `.page_header(left="Study ABC-123", right="Page {page} of {pages}")`, `.page_footer(...)` |
| Files | `.save("t.pdf", "t.docx", "t.rtf", "t.xlsx")`. `"t.tex"` is LaTeX for an article. `data=True` also saves the numbers as CSV |

The steps can stand in any order. `.theme("journal")` never overwrites another step.

```python
events = (
    events.precision(percent=".0f")
    .column_headers({"Xanomeline High Dose": "81 mg"}, n_text="n = {n}")
    .row_labels(header="Class and term")
    .row_labels(width="40%")
    .cells(rows="Any adverse event", bold=True)
    .borders("between rows", color="gray")
    .blank_lines(visible=False)
    .replace_text({"Serious": "Serious adverse event"})
    .theme("journal")
    .page(size="a4", orientation="portrait", margins=1, fontsize=9)
    .page_breaks(keep_together=True)
    .page_header(left="Study ABC-123", right="Page {page} of {pages}")
    .page_footer(left="Data of 15 Jan 2026")
    .title("Table 14.3.1", "Adverse events", bold=True)
)
events.save("events.pdf", "events.docx", "events.rtf", "events.xlsx", data=True)
```

## Take numbers out, and check a cell

```python
numbers = table.numbers  # a data frame, one row for each number, not rounded
printed = table.frame  # the finished table as a data frame, every cell as text
women = numbers[numbers["row"] == "Sex, n (%) > Women"]  # the numbers of one printed row
print(table.explain("Mean (SD)", "Placebo"))  # who is counted, what 100% is
records = table.explain("Women", "Placebo").records  # the rows of the data behind the cell
gt = table.to_gt()  # to go on with great_tables
```

If several rows have the same text, write what stands above it: `.explain("Week 8 > Mean (SD)", "Placebo")`.

To use the same steps in several tables, write a function and `.pipe()` it:

```python
def our_look(table, study):
    return table.theme("journal").page_header(left=study)


table = table.pipe(our_look, "Study ABC-123")
```

## Several tables and figures in one file

`tr.Report` of `tabreport` takes a list. `tabreport` is installed together with this package:

```python
import tabreport as tr

figure = safety.plot.boxplot("AGE", labels={"AGE": "Age (years)"})
tr.Report(
    [table, events, tr.Report(figure, width=6).title("Figure 14.1.1", "Age")]
).page_header(right="Page {page} of {pages}").save(
    "report.pdf", "report.docx", "report.rtf", "report.xlsx"
)
```

`tr.Report(frame, row_labels="label", indent="level", row_groups="PARAM", pages="SEX")` lays out a data frame of finished
texts, such as a listing. For a figure it takes `width`, `height`, `align` and `alt`. Its skill has more.

## Other functions

| The user wants | Write |
|---|---|
| A look at raw data | `ts.describe(data)`; one variable in full `ts.describe(data, "race")`; by group `ts.describe(data, "race", by="sex")` |
| The same as a file | `ts.describe(data).save("overview.xlsx")`. An id and free text print only how many different values they have. The file is not anonymous: counts of 1 and the smallest and largest value stand in it |
| A listing of records, such as serious events | `safety.listing(adae, columns=["USUBJID", "AGE", "AEDECOD"], where={"AESER": "Y"}, row_groups="TRT01A")`, then `.title()` and `.save()` as for a table |
| A listing with a page for each treatment | `safety.listing(adae, columns=["USUBJID", "AEDECOD"], pages="TRT01A").title("Adverse events", "Treatment: {TRT01A}")`. The braces print the value of the page |
| A listing with several variables in one column | A list in the list: `columns=[["AEBODSYS", "AEDECOD"], ["ASTDY", "AENDY"]]`, `row_groups=[["USUBJID", "TRT01A"], ["AGE", "SEX", "RACE"]]`. Each variable prints on its own line, with a slash at its end, and the label too |
| Correlations | `ts.correlations(data, ["age", "weight"])` |
| One statistic | `ts.stat.t_test(a, b)`; `ts.stat.find("hazard")` lists the names |
| A figure | `safety.plot.means(...)`, see `references/figures.md` |

## Decisions that belong to the user

Take these from the analysis plan or the request. If they are not there, choose the usual one, and **say in the
answer what you chose**:

- The population (`SAFFL`, `ITTFL`, `EFFFL`), and the treatment that was planned (`TRT01P`, for efficacy) or
  received (`TRT01A`, for safety).
- Which adverse events count. For a safety table these are usually the treatment-emergent ones, `TRTEMFL == "Y"`.
  "Related to the drug" can have several values in the data: print them, and say which ones you counted.
- The test, the covariates and the group to compare with. Do not try several tests and report the smallest p-value.
- What a missing value means.

Never send rows of patient data to a website or another service. The package works on this computer.

## Common mistakes

| Mistake | Write |
|---|---|
| `safety.table(by="SEX")` | `columns="SEX"`. `by` belongs to `ts.subject_data()` and to figures |
| `where="AESER == 'Y'"` | `where={"AESER": "Y"}` |
| `levels={"SEX": {"F": "Women"}}` | `levels={"SEX": {"Women": "F"}}` |
| `safety.table().add_count("AEDECOD")` | `safety.table(adae).add_count("AEDECOD")`: the variable stands in the events |
| `safety.table(adae, where={"SEX": "F"})` | `where={"SEX": "F"}` in `ts.subject_data()`, so N counts women only |
| `ts.table(adae).add_count(...)` | `id="USUBJID"` is missing. Better: `ts.subject_data(adsl, ...)`, so N has the subjects without an event too |
| `stats="N"`, `stats="mean (std)"` | N stands in the column header. `stats="mean (sd)"` |
| A subject counts in several grades or severities, or the table stops for that reason | `per_subject={"AETOXGR": "highest"}` in `table()`. For a text: `{"AESEV": ["MILD", "MODERATE", "SEVERE"]}` |
| `event="CNSR"` | `event={"CNSR": 0}`: the value that means the event happened |
| `.add_comparison("difference (ci)")` | `reference="Placebo"` is missing |
| `.footnote()`, `.header()`, `.spanner()`, `.add_p()` | `.add_footnote()`, `.column_headers()`, `.add_comparison("p-value")` |
| A percentage of all subjects for a measurement that some never had | `denominator="with_record"` or `"with_value"` |
| Counting rows with `value_counts()` for "n (%)" | `.add_count()` counts each subject once. For records: `stats="events"` |
| Calculating a row by hand | One more row in `.add_count(rows={...})` |
| `.add_count(label="Any adverse event")` | `.add_count(rows="Any adverse event")`. `label` is another name for a variable, `rows` is a row with numbers |
| `.add_count(rows="SEX")` | `.add_count("SEX")`. A text in `rows` is what prints. Only a list names variables, `rows=["DTHFL"]`, and they hold yes or no |
| `label=""`, `heading=False` | `label=False` |
| `.add_count("SEX", "RACE", label="Sex")` | One step for each variable, or `labels={"SEX": "Sex", "RACE": "Race"}` in `.table()` |
| `.add_part("Safety")`, `.add_heading("Safety")` | `label="Safety"` in the step below it. Above several steps: `ts.concat({"Safety": ...})` |
| `ts.concat` with one step in each block | `label=` in each step, and `data=` if a step has other data |
| A title or a footnote in a block of `ts.concat` | After it: `ts.concat({...}).title("Table 1")` |
| `denominator="with_record"` and the condition in `where` | `rows={"High": {"ANRIND": "HIGH"}}`. `where` also decides who is 100% |
| The same `stats=` in every step | `count_stats=` or `summary_stats=` in `.table()` |
| Hiding a warning | Read it: it says what is wrong with the table |

An error names the word and what to write instead. Correct the call; do not calculate the table with pandas in its place.

## References

| File | Read it for |
|---|---|
| `references/tables.md` | A program for each usual table |
| `references/figures.md` | Which figure, and a program for the usual ones |
| <https://vthanik.github.io/tabsummary/guide/which-table.html> | All tables and figures, with a link to an example |
