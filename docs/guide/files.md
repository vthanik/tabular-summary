# Save to PDF, Word, RTF and Excel

`.save()` writes a table to files. It lays the table out on pages, with its title, its footnotes and its page
numbers, and repeats the column headers on every page.

```python
import pandas as pd
import tabreport as tr
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={
        "TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"],
        "SEX": {"Women": "F", "Men": "M"},
    },
    labels={
        "AGE": "Age (years)",
        "SEX": "Sex",
        "WEIGHTBL": "Weight (kg)",
        "AVAL": "Value",
        "PARAM": "Laboratory test",
        "AVISIT": "Visit",
        "AEBODSYS": "System organ class",
        "AEDECOD": "Preferred term",
    },
)
table = (
    safety.table()
    .add_summary("AGE", "WEIGHTBL")
    .add_count("SEX")
    .title("Table 1", "Baseline characteristics")
)
table.save("table-1.pdf", "table-1.docx", "table-1.rtf", "table-1.xlsx")
```

The end of the name decides the kind of file:

| File | What you get | Good for |
|---|---|---|
| `.pdf` | Finished pages, with the fonts inside the file | Reading, printing, sending |
| `.docx` | A real Word table that you can edit | Reports and articles |
| `.rtf` | The same for programs that ask for RTF | Submissions, joining many tables |
| `.xlsx` | An Excel sheet with the whole table | Working in Excel |
| `.tex` | A LaTeX table. It needs the package `great_tables`. [How to use it](article.md#latex) | Articles written in LaTeX |
| `.html` | One long table without pages | Web pages, email |
| `.md` | The text of the table, without colors and fonts | GitHub, notes |
| `.png` | One picture of the whole table. It needs the package `pypdfium2` | Slides |

Existing files are replaced. The folder must exist. In the Excel file, a single number such as `75.0` is a
number that Excel can add and sort. `12 (34.5)` and `<0.001` are text, exactly as printed.

`.save()` gives the table back, so you can write it at the end of a chain and still see the table.

## Add a footnote, a page number or other paper

These steps stand before `.save()`:

```{.python .pages}
(
    table
    .add_footnote("Age is the age at the first dose.")
    .page_header(left="Study ABC-123", right="Page {page} of {pages}")
    .page(size="a4", orientation="portrait", fontsize=8)
)
```

`{page}` prints the number of the page, and `{pages}` the number of all pages. Your footnotes follow those of
the table. All steps for the look: [Change the look](style.md).

## Save the numbers beside the table

`data=True` writes two more files for the person who checks the table:

```python
table.save("table-1.docx", "table-1.xlsx", data=True)
```

| File | What is in it |
|---|---|
| `table-1.csv` | The printed values, one row for each row of the table |
| `table-1-numbers.csv` | The numbers behind them without rounding, one row for each number |

In the second file `row`, `column` and `statistic` name each number. A row also names the rows above it, for example
`Age (years) > Mean (SD)`, so you can merge the file with your own calculation.

With the second file you can also see [what changed since the last data cut](data-cut.md).

A name in `data` puts the printed values elsewhere, for example `data="qc/table-1.parquet"`. The name ends in
`.csv`, `.parquet` or `.json`.

## One page for each value, in one document

This is known as "page by". Name the variable in `pages`, and each of its values starts a new page. `{PARAM}`
in the title prints the value of the page:

```{.python .pages}
adlb = pd.read_csv("data/adlb.csv")
laboratory = (
    safety.table(
        adlb,
        where={"PARAMCD": ["ALT", "CREAT"]},
        pages="PARAM",
        row_groups="AVISIT",
        levels={"AVISIT": "AVISITN"},
    )
    .add_summary("AVAL", stats=["n", "mean (sd)"])
    .title("Table 2", "Laboratory values by visit", "{PARAM}")
    .page_header(right="Page {page} of {pages}")
)
laboratory.save("laboratory.pdf", "laboratory.docx", "laboratory.rtf", "laboratory.xlsx")
laboratory
```

If you leave the value out of the title, it is printed above the table. In Excel, each value has a sheet.

With a variable of the subjects, such as `pages="SEX"`, N in the column headers is the number of women or men in each
treatment.

The complete examples: [one page for each laboratory test](../examples/one-page-each.md), [one page for each
line of therapy](../examples/response-dose.md) and [one page for each stage of a
cancer](../examples/survival-stage.md).

### No `f` in front of the title

Write `"Sex: {SEX}"` and not `f"Sex: {SEX}"`. The package fills the braces, and each page gets its own value. With an
`f`, Python fills them first, before the package sees the text:

- If your program never gave a value to the name `SEX`, Python stops: `name 'SEX' is not defined`.
- If it did, for example with `SEX = "F"`, the title of every page says F, also on the page of the men.

## One file for each page value

Write the variable in the name of the file, in braces. Each value gets a file of its own:

```python
by_sex = (
    safety.table(pages="SEX")
    .add_summary("AGE", "WEIGHTBL")
    .title("Table 3", "Baseline characteristics", "{SEX}")
)
by_sex.save("base_{SEX}.pdf", "base_{SEX}.docx", "base_{SEX}.rtf", "base_{SEX}.xlsx")
```

This writes `base_Women.pdf`, `base_Men.pdf`, and so on.

## Several tables in one file

Give a list to `tr.Report`. It writes one document. Each table starts on a new page, and the page numbers
continue:

```python
both = tr.Report([table, laboratory]).page_header(right="Page {page} of {pages}")
both.save("tables.pdf", "tables.docx", "tables.rtf", "tables.xlsx")
```

[Several blocks in one table, several tables in one file](combine.md) has more about lists.

## Tables that are too long

A long table continues on the next page. The title, the column headers and the footnotes are printed on every
page. If a page ends inside a class, the next one repeats the name of the class with `(continued)`. You do not
have to set anything:

```{.python .pages}
adae = pd.read_csv("data/adae.csv")
events = (
    safety.table(adae, where={"TRTEMFL": "Y"})
    .add_count("AEDECOD", inside="AEBODSYS", at_least="3%", sort="frequency")
    .title("Table 4", "Adverse events by class and term")
    .page(fontsize=10)
)
events
```

| You want | Write |
|---|---|
| Your own word | `.replace_text({"(continued)": "(cont.)"})` |
| Only the name of the class | `.replace_text({"(continued)": ""})` |
| No page break inside a class, if the class fits on one page | `.page_breaks(keep_together=True)` |

This is the same in PDF, Word and RTF files. If you add lines by hand in Word, a page can get too long, and Word
then starts an extra page.

## Tables that are too wide

A table that is wider than the paper continues on the next page, with its row labels printed again. The letters
never shrink without your order. To get everything on one page, use a smaller font, `.page(fontsize=8)`,
smaller margins, `.page(margins=0.5)`, or fewer decimals.

To choose the columns of each page, list the labels:

```{.python .pages}
events.page_breaks(column_groups=[["Placebo", "Xanomeline Low Dose"], ["Xanomeline High Dose"]])
```

[A complete example](../examples/wide-table.md) has three columns for each treatment. The website of `tabreport`
shows [all settings of a page](https://vthanik.github.io/tabreport/guide/pages.html).

## Figures

`tr.Report` lays out a figure on a page, with the same steps as a table:

```python
patients = pd.read_csv("data/lung.csv")
curves = ts.plot.survival(
    patients, time="days", event={"died": 1}, by="sex", time_unit="days"
)
figure = tr.Report(curves).title("Figure 1", "Survival of men and women")
figure.save("figure-1.pdf", "figure-1.docx", "figure-1.rtf", "figure-1.xlsx")
figure
```

`dpi=` in `.save()` sets the resolution. The default is 300 dots per inch. More about the figures themselves:
[Figures](figures.md).

## Insert final tables into your own Word document

Save the table to a Word file, open it, copy the table and paste it into your article or report. It is a real
Word table, so its fonts and lines come with it, and you can edit it there:

```python
table.save("table-1.docx")
```

You can also copy a table from a notebook and paste it into Word.

## Show a table in a terminal

In `python` or `ipython`, enter the name of the table. It is shown as text:

=== "python"

    ```{.text .no-copy}
    >>> import pandas as pd
    >>> import tabsummary as ts
    >>> patients = pd.read_csv("data/lung.csv")
    >>> table = ts.table(patients, one_row_per_subject=True, columns="sex").add_summary("age")
    >>> table
    ────────────────────────────────────
                   Men          Women
    age           N=138         N=90
    ────────────────────────────────────
    n          138           90
    Mean (SD)   63.3 (9.14)  61.1 (8.85)
    Median      64.0         61.0
    Min, Max    39, 82       41, 77
    ────────────────────────────────────
    ```

=== "ipython"

    ```{.text .no-copy}
    In [1]: import pandas as pd

    In [2]: import tabsummary as ts

    In [3]: patients = pd.read_csv("data/lung.csv")

    In [4]: table = ts.table(patients, one_row_per_subject=True, columns="sex").add_summary("age")

    In [5]: table
    Out[5]:
    ────────────────────────────────────
                   Men          Women
    age           N=138         N=90
    ────────────────────────────────────
    n          138           90
    Mean (SD)   63.3 (9.14)  61.1 (8.85)
    Median      64.0         61.0
    Min, Max    39, 82       41, 77
    ────────────────────────────────────
    ```

In a script, use `print(table)`. A long table ends with a line that says how many rows are left. A figure
cannot be shown as text. Save it to a file to view it.

## Long tables in a notebook

Jupyter, marimo and VS Code show a table of up to 100 rows in full. Longer tables are shown in pages of 50
rows, with buttons to turn the pages and a button `Show all`. A saved file always contains all rows.

## Go on with `great_tables`

`.to_gt()` gives a table of the package `great_tables`, so all methods of that package are available:

```python
(
    safety.table()
    .add_summary("AGE", "WEIGHTBL")
    .add_count("SEX")
    .to_gt()
    .tab_header("Baseline characteristics")
    .tab_options(table_font_size="13px")
)
```

Page headers, page breaks and the paper have no place in it. If your table has them, a warning says what was
left out.

## All arguments

[`save`](../reference/table/look.md#save), [`page`](../reference/table/look.md#page),
[`page_breaks`](../reference/table/look.md#page_breaks) and
[`to_gt`](../reference/table/to_gt.md).
