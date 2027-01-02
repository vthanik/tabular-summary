<h1 align="center">
  <a href="https://vthanik.github.io/tabsummary/">
    <img src="https://vthanik.github.io/tabsummary/favicon.svg" alt="" width="96">
  </a>
  <br>
  tabsummary
</h1>

<p align="center">
  <b>Documentation</b>:
  <a href="https://vthanik.github.io/tabsummary/start.html">Get started</a>
  -
  <a href="https://vthanik.github.io/tabsummary/guide/which-table.html">User guide</a>
  -
  <a href="https://vthanik.github.io/tabsummary/examples/">Examples</a>
  -
  <a href="https://vthanik.github.io/tabsummary/reference/">API reference</a>
</p>

## tabsummary: tables and figures for clinical trials and journal articles

tabsummary turns a pandas or Polars data frame into a finished table or figure. It calculates the numbers, runs the
tests and writes footnotes that name the methods. The default methods follow SAS. You write a table as a chain of
steps, one for each part of it:

- **Say who is counted**: `ts.subject_data()` holds the subjects and the treatments, so
  [N is right in every table](https://vthanik.github.io/tabsummary/guide/subjects.html)
- **Add rows**: `add_count()` for subjects with an event or a characteristic, `add_summary()` for means and medians,
  and steps for rates, survival and regression models
- **Add columns**: `add_comparison()` for differences, ratios and p-values
- **Draw figures**: `ts.plot` has forest, waterfall, Kaplan-Meier and
  [other figures](https://vthanik.github.io/tabsummary/guide/figures.html)
- **Save files**: PDF, Word, RTF and Excel through [`tabreport`](https://github.com/vthanik/tabreport), and a live table
  in Jupyter, Quarto and marimo
- **Check the results**: we ran 4,041 numbers in SAS 9.4 and
  [explain each one that differs](https://vthanik.github.io/tabsummary/guide/proof.html)

Say the name as "tabular summary". You type it as `tabsummary`.

## A table

First say who is counted: here the patients of the safety population, in three treatment groups. Then add the rows.
The files are small public data from this repository. To run the program without a copy of the repository, write
`https://vthanik.github.io/tabsummary/examples/data/` in place of `docs/examples/data/`.

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("docs/examples/data/adsl.csv")  # one row for each patient
adae = pd.read_csv("docs/examples/data/adae.csv")  # one row for each adverse event

safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
table = (
    safety.table(adae, where={"TRTEMFL": "Y"}, labels={"AEDECOD": "Preferred term"})
    .add_count(rows="Any adverse event")
    .add_count("AEDECOD", at_least="12%", sort="frequency")
    .title("Table 1", "Frequent adverse events")
    .add_footnote("Safety population.")
    .save("table-1.pdf", "table-1.docx", "table-1.rtf", "table-1.xlsx")
)
print(table)
```

```text
                                     Table 1
                             Frequent adverse events
─────────────────────────────────────────────────────────────────────────────────
                              Placebo   Xanomeline Low Dose  Xanomeline High Dose
                               N=86            N=96                  N=72
Preferred term                 n (%)           n (%)                n (%)
─────────────────────────────────────────────────────────────────────────────────
Any adverse event            65 (75.6)       84 (87.5)            68 (94.4)

Pruritus                      8 ( 9.3)       21 (21.9)            25 (34.7)
Application site pruritus     6 ( 7.0)       23 (24.0)            21 (29.2)
Erythema                      8 ( 9.3)       14 (14.6)            14 (19.4)
Application site erythema     3 ( 3.5)       13 (13.5)            14 (19.4)
Rash                          5 ( 5.8)       13 (13.5)             8 (11.1)
Application site irritation   3 ( 3.5)        9 ( 9.4)             9 (12.5)
Dizziness                     2 ( 2.3)        9 ( 9.4)            10 (13.9)
─────────────────────────────────────────────────────────────────────────────────
Rows with at least 12% in any group are shown.
Each subject is counted once in each row and can be in more than one row.
Safety population.
```

A patient with three headaches is counted once. A patient without an event still counts in N.

Ask the table where a number comes from:

```python
print(table.explain("Pruritus", "Placebo"))
```

```text
Pruritus | Placebo: 8 (9.3)
Counts 8 subjects with 11 records: TRT01A: Placebo; TRTEMFL: Y; Preferred term: Pruritus.
100 % is 86 subjects: all subjects of this column and page.
n = 8
percent = 9.302325581
```

## A figure

```python
adsl = pd.read_csv("docs/examples/data/cancer_adsl.csv")
adtte = pd.read_csv("docs/examples/data/cancer_adtte.csv")

patients = ts.subject_data(adsl, id="USUBJID", by="TRT01P")
figure = (
    patients.plot.survival(adtte, time="AVAL", event={"CNSR": 0}, where={"PARAMCD": "OS"})
    .add_comparison("hazard ratio (ci)", "p-value", reference="Chemotherapy")
    .x_axis(label="Months")
    .y_axis(label="Alive (%)")
)
figure.save("survival.png")
```

[See such a figure with its program and its files](https://vthanik.github.io/tabsummary/examples/figure-survival.html)

## Where to go next

| You want to | Read |
|---|---|
| Make your first table, with ten words | [Get started](https://vthanik.github.io/tabsummary/start.html) |
| Find the table that you need | [Which table do I need?](https://vthanik.github.io/tabsummary/guide/which-table.html) |
| Start from a finished program | [Examples](https://vthanik.github.io/tabsummary/examples/) |
| Make the Table 1 of an article | [Table 1 in Python](https://vthanik.github.io/tabsummary/guide/table-1.html) |
| Look at new data | [Get to know your data](https://vthanik.github.io/tabsummary/guide/first-look.html) |

## Installation

tabsummary is not on PyPI yet. Install it from GitHub, together with pandas or Polars:

```sh
pip install git+https://github.com/vthanik/tabsummary pandas
```

It needs Python 3.11 or later. [Installation](https://vthanik.github.io/tabsummary/install.html) explains each step,
also for Windows, uv and Jupyter, and how to update. This is a first version, and names can still change until version 1.0.

## Use it with an AI assistant

The package has a skill: text files that tell Claude Code, Codex, Cursor and other assistants how to use it.

```text
/plugin install tabsummary --marketplace vthanik/tabsummary
```

That line is for Claude Code. For the others, type `npx skills add vthanik/tabsummary` in a terminal. Then ask in
plain words. [Prompts to copy](https://vthanik.github.io/tabsummary/skill.html) are on the website.

## Contributing

If a number or a table looks wrong, [open an issue](https://github.com/vthanik/tabsummary/issues) with the
smallest data frame that shows it.

<details>
<summary><b>Run the tests and build the website</b></summary>

```sh
git clone https://github.com/vthanik/tabsummary
cd tabsummary
uv sync --all-groups
uv run pytest -n 4
uv run python tools/build_site.py
```

The website is then in `site/_site/index.html`.

</details>

## License

tabsummary is licensed under the [MIT License](LICENSE). The example data have their own licenses, listed in
[SOURCES.txt](docs/examples/data/SOURCES.txt).
