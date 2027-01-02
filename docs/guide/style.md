# Change the look

A table is ready to save without any of the steps on this page. They change its column headers, texts, lines, colors
and decimals. A step for the look never changes how a number is calculated.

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
    labels={"AGE": "Age (years)", "BMIBL": "BMI", "SEX": "Sex"},
)
table = (
    safety.table()
    .add_summary("AGE", "BMIBL", stats=["mean (sd)", "median"])
    .add_count("SEX")
    .title("Table 1", "Baseline characteristics", "Safety population")
)
table
```

What each part is called, and where it stands: [The parts of a table](parts.md).

Each step returns a table, so you can put one after the other. The order of the steps does not matter, with one
exception: of two steps that change the same thing, the last one counts.

| You want to change | Step |
|---|---|
| Title, footnotes | [`title`](../reference/table/look.md#title), [`add_footnote`](../reference/table/look.md#add_footnote) |
| Column headers, N below them | [`column_headers`](../reference/table/look.md#column_headers) |
| Width and look of the row labels | [`row_labels`](../reference/table/look.md#row_labels) |
| Where the names at the left stand, in one column or in several | [`layout=`](../reference/table.md#layout-the-names-at-the-left) of `table` |
| Look of the names of row groups, N beside them | [`row_groups`](../reference/table/look.md#row_groups) |
| Names of the statistics | [`stat_labels`](../reference/table/look.md#stat_labels) |
| Color, font style and place of cells | [`cells`](../reference/table/look.md#cells) |
| Lines, empty lines | [`borders`](../reference/table/look.md#borders), [`blank_lines`](../reference/table/look.md#blank_lines) |
| A row label, a cell or a note | [`replace_text`](../reference/table/look.md#replace_text) |
| The words on a page without records | [`no_data`](../reference/table/look.md#no_data) |
| A decimal comma, a dash in the intervals | [`formats`](../reference/table/look.md#formats) |
| Decimals | [`precision`](../reference/table/precision.md) |
| Paper, size of the text, page numbers | [`page`](../reference/table/look.md#page), [`page_header`](../reference/table/look.md#page_header), [`page_footer`](../reference/table/look.md#page_footer) |
| Everything at once | [`theme`](../reference/table/look.md#theme) |

## Write titles and footnotes

Each text is one line. A footnote with `rows` or `columns` gets a mark at this row or column. A dictionary
explains abbreviations, and this line is always the last one:

```python
(
    table
    .add_footnote("Weight divided by the square of the height.", rows="BMI")
    .add_footnote({"BMI": "body mass index", "SD": "standard deviation"})
    .add_footnote("Source: ADSL.")
)
```

Name the row as it is printed, here `BMI`.

## Change column headers and texts

`column_headers` takes the printed header and the text that you want. `\n` starts a line:

```python
(
    table
    .column_headers({"Xanomeline High Dose": "Drug\n81 mg", "Xanomeline Low Dose": "Drug\n54 mg"})
    .row_labels(header="Characteristic")
)
```

`n=False` leaves the number of subjects out, and `n_text` changes how it is written:

```python
table.column_headers(n_text="n = {n}")
```

`stat_labels` changes the name of a statistic. Write the statistic as in `stats`, then your text:

```python
table.stat_labels({"mean (sd)": "Average (SD)"})
```

`replace_text` replaces any other text of the table: a cell, a row label or a note. Give the whole text:

```python
table.replace_text({"Women": "Female", "Men": "Male"})
```

If no cell has this text, the table stops with a message, so a spelling mistake does not go unnoticed.

## Put the names of row groups in rows or in columns

`row_groups=` repeats the rows of a table for each reaction, each visit or each laboratory test. The names of these
row groups can stand in rows or in columns. This table has two levels, the reaction and the dose:

```python
diary = pd.read_csv("data/vax_diary.csv")
vaccinated = ts.subject_data(
    pd.read_csv("data/vax_adsl.csv"),
    id="USUBJID",
    by="TRT01A",
    levels={"TRT01A": ["Vaccine", "Placebo"]},
)
grades = {
    "Any grade": {"GRADE": ">=1"},
    "Grade 2 or higher": {"GRADE": ">=2"},
    "Grade 3": {"GRADE": 3},
}


def reactions(layout):
    return vaccinated.table(
        diary,
        row_groups=["REACTION", "DOSE"],
        where={"REACTION": ["Pain", "Redness"]},
        denominator="with_record",
        per_subject={"GRADE": "highest"},
        labels={"REACTION": "Reaction", "DOSE": "Dose"},
        layout=layout,
    ).add_count(rows=grades)


reactions("compact")
```

With `"compact"`, the default, each name has a row of its own, and the rows below it are indented. `"tabular"` prints the
names in columns:

```python
reactions("tabular").row_labels(header="Highest grade")
```

You can choose the place for each variable. Here the reaction stands in a row and the dose in a column:

```python
reactions({"DOSE": "tabular"}).row_labels(header="Highest grade")
```

| | Rows, the default | Columns |
|---|---|---|
| Use it for | Most tables | Listings, and two or more levels with short names |
| A long name, such as "Systolic blood pressure (mmHg)" | Has the whole line | Takes room from the numbers |
| The number of subjects of a row group, "Women (N=53)" | Stands below each treatment | Stands after the name, if it is the same for all treatments |
| Width | Narrower | Wider: one more column for each level |
| Length | One more line for each name | Shorter |

`layout` is set for each table. A theme cannot hold it.

## Color cells

`cells` takes `rows`, `columns` or `when` to say which cells, and then how they look:

```python
(
    table
    .cells(columns="Xanomeline High Dose", background="#F2F2F2")
    .cells(rows="Sex", bold=True)
    .cells(when={"percent": ">=60"}, color="firebrick")
)
```

Name the number that you mean: `n` or `percent` in a cell with "n (%)", and `mean` or `sd` in "mean (SD)". `when`
looks at the number behind the cell, without rounding. Many readers print in black and white, so do not
let a color be the only sign: say in a footnote what it means, or add `bold=True`.

`visible=False` hides rows or columns. `align="decimal"` puts the decimal points below each other in any font.

## Hide small counts

Some organizations do not allow counts below 11 in a report, because a reader could recognize a person. Print `<11` in
their place:

```python
origin = safety.table(labels={"ETHNIC": "Ethnicity"}).add_count("ETHNIC")
hidden = origin.cells(when={"n": "<11"}, text="<11")
hidden
```

!!! warning "A total can still show the small number"

    Look at Placebo: N is 86 and the second row has 83. So the first row must be 86 - 83 = 3. The package does not check
    this.

Hide a second number too, so that nobody can subtract. Here it is the other row:

```python
hidden.cells(
    rows="Not Hispanic or Latino",
    columns=["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"],
    text="not shown",
)
```

Check these places as well, before you give the table to others:

- A column for all subjects, or a row for all of them, such as "Any adverse event".
- Another table of the same report with the same subjects.
- The file `...-numbers.csv` of `.save(..., data=True)`. It has all numbers, **also the hidden ones**. Do not send it
  with the table.

## Change lines and empty lines

```python
(
    table
    .borders("above column headers", "below table", linewidth=1.5)
    .borders("between rows", color="lightgray")
    .blank_lines(visible=False)
)
```

`"all"`, `"around"` and `"between columns"` are other places. `visible=False` in `borders` removes a line.

In a table with row groups, `blank_lines(after="AVISIT")` puts an empty line after each visit.

## Choose a theme

A theme sets the whole look. There are three:

| | `"clinical"`, the default | `"fda"` | `"journal"` |
|---|---|---|---|
| Use it for | Study reports | The layout of the [FDA safety guide](fda-tables.md) | Articles |
| Font | Courier New, 9 points | Arial, 9 points | Times New Roman, 10 points |
| Paper | Landscape | Landscape | Portrait |
| Lines | Three | The same, and one between two blocks of rows | Three |
| Empty lines between blocks | Yes | No | No |
| N in the column header | `N=86` | `N=86` | `(N=86)` |
| P-values | Three decimals: `0.235` | Three decimals: `0.235` | Two decimals: `0.23`. Three below 0.10: `0.049` |

```{.python .pages}
table.add_comparison("p-value").theme("journal")
```

A theme lies below all other steps, wherever you write it. A step that says something else wins, for example
`.theme("journal").page(orientation="landscape")`.

## Prepare a table for a journal

No theme has the name of a journal, because the rules differ and change. Read the instructions for authors.
This is what journals often ask for:

| They ask for | You write |
|---|---|
| A real table that they can edit | `.save("table-1.docx")` |
| One file for each table | One `.save()` for each table |
| Abbreviations below the table | `.add_footnote({"SD": "standard deviation"})` |
| The number of subjects only in the text | `.column_headers(n=False)` |
| Balance between the groups instead of p-values | `.add_comparison("standardized difference", reference="Placebo")` |
| The width of one column | `.page(width="89mm")` |
| Figures with 600 dots per inch | `.save("figure-1.docx", dpi=600)` |

```{.python .pages}
article = (
    table
    .add_comparison("standardized difference", reference="Placebo", groups="Xanomeline High Dose")
    .add_footnote({"BMI": "body mass index", "SD": "standard deviation"})
    .theme("journal")
)
article.save("table-1.docx", "table-1.pdf", "table-1.rtf", "table-1.xlsx")
article
```

[A complete example](../examples/table-one-journal.md) has its files. For figures, `.theme("journal")` sets the
same font: [Figures](figures.md).

## Make a theme of your own

Most teams have a standard look. `tr.Theme()` has the same steps. Write it once, and use it for all tables:

```{.python .pages}
ours = (
    tr.Theme()
    .font("Arial", fontsize=9)
    .page(size="a4")
    .title(align="left", bold=True)
    .page_header(right="Page {page} of {pages}")
)
table.theme(ours)
```

For all tables, listings and figures of a study, give it to the subjects. Then no table needs `.theme(ours)`:

```{.python .skip}
safety = safety.theme(ours)
```

[All about it](../reference/subject_data.md#theme-one-look-for-the-whole-study).

`tr.Theme("journal")` starts from the theme for a journal, and `tr.Theme("fda")` from that of the FDA guide. The words of a title and the names of rows belong to
one table, so they cannot stand in a theme.

## Use one function for the whole study

A standard also has statistics and decimals, such as four decimals for a p-value. Write them as a function that
takes a table and returns it. `.pipe()` applies the function within the chain:

```python
def house_style(table):
    return (
        table
        .theme(ours)
        .precision(mean=".1f", sd=".2f", percent=".1f", p=".4f")
        .page_footer(left="Study ABC-123")
    )


(
    safety.table()
    .add_summary("AGE", stats="mean (sd)")
    .add_comparison("p-value")
    .pipe(house_style)
)
```

A step after `.pipe(house_style)` changes a single table.

Give the statistics that all tables share a name of their own:

```python
HOUSE_STATS = ["n", "mean (sd)", "median", "min, max"]
safety.table().add_summary("BMIBL", stats=HOUSE_STATS).pipe(house_style)
```

Save the function, the theme and the list in a module, for example `house.py`, so that the whole team can import
them:

```{.python .skip}
from house import HOUSE_STATS, house_style
```
