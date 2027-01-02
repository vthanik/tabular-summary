# Titles, borders and files

These steps set the look of a table, the paper and the file. They stand in the same chain as the steps that calculate,
in any order. The package `tabreport` provides them, and its tables have the same steps. Each section here has one
example and a link to the page with all details.

| Step | What it does |
|---|---|
| [`title`](#title), [`add_footnote`](#add_footnote) | Text above and below the table |
| [`column_headers`](#column_headers), [`row_labels`](#row_labels), [`row_groups`](#row_groups), [`stat_labels`](#stat_labels) | Column headers, row labels, names of row groups and of statistics |
| [`cells`](#cells), [`borders`](#borders), [`blank_lines`](#blank_lines), [`replace_text`](#replace_text), [`formats`](#formats), [`no_data`](#no_data) | Single cells, lines, empty rows, other texts |
| [`theme`](#theme) | Look of the whole table |
| [`page`](#page), [`page_header`](#page_header), [`page_footer`](#page_footer), [`page_breaks`](#page_breaks) | The paper |
| [`save`](#save) | Write the file |

Many steps take the same parameters for the look of a text: `bold`, `italic`, `underline`, `color`, `background`, `fontsize`
and `align`. A color is a name such as `"navy"` or a code such as `"#1F4E79"`. `visible=False` hides the part.

## See also

| | |
|---|---|
| [`Table.pipe`](pipe.md) | Use the same steps for several tables |
| [Change the look](../../guide/style.md) | User guide |
| [Save to PDF, Word, RTF and Excel](../../guide/files.md) | User guide |

## Examples

All examples continue with these two tables:

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
advs = pd.read_csv("data/advs.csv")
adae = pd.read_csv("data/adae.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={"AGE": "Age (years)", "SEX": "Sex"},
)
table = safety.table().add_summary("AGE", stats="mean (sd)").add_count("SEX")
vitals = safety.table(
    advs,
    where={"PARAMCD": ["DIABP", "PULSE"], "AVISIT": ["Baseline", "Week 24"]},
    row_groups=["PARAM", "AVISIT"],
    labels={"PARAM": "Vital sign", "AVISIT": "Visit", "AVAL": "Value"},
).add_summary("AVAL", stats=["n", "mean (sd)"])
table
```

### `title`

One text for each line. The title is repeated on every page:

```python
table.title("Table 14.1.1", "Demographic data", bold=True)
```

`{SEX}` in a title prints the value of a variable in `pages`. Write no `f` in front of this text:
[the reason](../../guide/files.md#no-f-in-front-of-the-title).
[All about titles](https://vthanik.github.io/tabreport/reference/title.html).

### `add_footnote`

Each call adds a note. With `rows` or `columns`, the row, column header or cell gets a mark. A dictionary explains
abbreviations:

```python
(
    table.add_footnote("Age at the first dose.", rows="Age (years), mean (SD)")
    .add_footnote({"SD": "standard deviation"})
)
```

[All about footnotes](https://vthanik.github.io/tabreport/reference/add_footnote.html).

### `column_headers`

A dictionary gives a column another header. `n=False` leaves out the numbers of subjects, and `n_text` changes their
text:

```python
table.column_headers({"Xanomeline High Dose": "High dose (81 mg)"}, n_text="n = {n}")
```

A column of [`add_comparison`](add_comparison.md) or [`add_model`](add_model.md) is called by the word that made it:

```python
(
    table.add_summary("AGE", stats="mean (sd)")
    .add_comparison("difference (ci)", "p-value", reference="Placebo", groups="Xanomeline High Dose")
    .column_headers({"difference (ci)": "Difference (95% CI)", "p-value": "P"})
)
```

If several treatments are compared, each column keeps their names, and your text stands below them. The same words work
in `columns` of `cells`, `borders` and `add_footnote`, such as `.cells(columns="p-value", bold=True)`. A header above
several columns changes in the same way: `.column_headers({"Crude": "Unadjusted"})`.

To put one header over several columns, write a dictionary inside the dictionary:

```python
table.column_headers(
    {"Active treatment": {"Xanomeline Low Dose": "54 mg", "Xanomeline High Dose": "81 mg"}}
)
```

Numbers inside the table, such as "Women (N=53)", take the same text. `n=False` does not remove them, because they are the
100% of the rows below them. [`row_groups`](#row_groups) changes or removes only these numbers.

In a table without `columns`, the only column is called `"All subjects"` here.

[All about column headers](https://vthanik.github.io/tabreport/reference/column_headers.html).

### `row_labels`

The header and the look of the first column:

```python
table.row_labels(header="Characteristic", width="40%")
```

With `layout="tabular"` there are several such columns. A list gives each its header, from left to right:

```python
both = safety.table(layout="tabular").add_summary("WEIGHTBL").add_count("SEX")
both.row_labels(header=["Variable", "Level"])
```

[All about row labels](https://vthanik.github.io/tabreport/reference/row_labels.html).

### `row_groups`

The look of the names above the rows, such as the visits. `names` chooses one variable of several, or one row group by its name, such as
`"Baseline"`:

```python
vitals.row_groups("AVISIT", italic=True)
```

[`layout=`](../table.md#layout-the-names-at-the-left) in `table` decides whether a name stands above its rows or in a
column of its own. In files with pages, a name is printed again at the top of the next page. `repeat=True` prints it in every row.

`n_text` changes the number of subjects beside the name of a row group or a subgroup. Without it, the number looks as in the
column headers:

```python
by_sex = safety.table(row_groups="SEX").add_summary("AGE", stats=["n", "mean (sd)"])
by_sex.row_groups(n_text="{n}")
```

`n=False` prints no number there:

```python
by_sex.row_groups(n=False)
```

[Rows or columns](../../guide/style.md#put-the-names-of-row-groups-in-rows-or-in-columns) says when to use which.
[All about row groups](https://vthanik.github.io/tabreport/reference/row_groups.html).

### `stat_labels`

The names of the statistics, such as "n (%)" and "Mean (SD)". A dictionary gives them another text wherever they stand:

```python
table.stat_labels({"n (%)": "No. (%)", "Mean (SD)": "Mean (std. dev.)"})
```

`visible=False` removes the name where it stands after the name of a variable, as in "Sex, n (%)", and where it stands
once below each treatment. A row that is called only "Mean (SD)"
keeps its name, because a number never stands without one. If the rows have different statistics, only the one that most
rows have goes. With "n (%)" in two rows and "mean (SD)" in one, "Sex, n (%)" becomes "Sex", "Age, mean (SD)" stays,
and a note says "n (%) where no other statistic is named.":

```python
table.stat_labels(visible=False)
```

For the columns of a comparison, such as "Xanomeline High Dose minus Placebo (95% CI)", write
[`.column_headers()`](#column_headers). [All about these names](https://vthanik.github.io/tabreport/reference/stat_labels.html).

### `cells`

Changes the look or the text of cells. Choose them by `rows`, by `columns`, or by their number with `when`:

```python
table.cells(when={"percent": ">=60"}, bold=True, background="#FFF2CC")
```

`when` looks at the number that is not rounded. `"zero"` and `"missing"` are possible too, for example
`cells(when="missing", text="ND")`. To print `<11` in place of a small count, read
[Hide small counts](../../guide/style.md#hide-small-counts) first: a total can still show the number. [All about cells](https://vthanik.github.io/tabreport/reference/cells.html).

### `borders`

Name the place of a line, such as `"above column headers"`, `"below column headers"`, `"between rows"`, `"below table"` or
`"around"`. `visible=False` removes it:

```python
table.borders("between rows", linestyle="dotted", color="gray")
```

[All places and line styles](https://vthanik.github.io/tabreport/reference/borders.html).

### `blank_lines`

You need no step for the usual empty rows. They stand between two row groups, and between the rows of two steps. Rows
that you write with `rows=` stand together without an empty row, also those of two steps. Here one stands below "Any
adverse event", because a list follows:

```python
(
    safety.table(adae, where={"TRTEMFL": "Y"})
    .add_count(rows="Any adverse event")
    .add_count("AEDECOD", at_least="12%", sort="frequency")
)
```

`visible=False` leaves out all empty rows:

```python
vitals.blank_lines(visible=False)
```

`after` names a variable. Then an empty row stands only where the value of this variable changes:

```python
vitals.blank_lines(after="PARAM")
```

[All about empty rows](https://vthanik.github.io/tabreport/reference/blank_lines.html).

### `replace_text`

Another text instead of a printed one: a row label, the name of a row group, a whole cell or a footnote. Write the
printed text exactly, then your own. An empty text removes a footnote. A column header has its own step,
[`.column_headers()`](#column_headers), and a title `.title()`:

```python
table.replace_text({"F": "Female", "M": "Male"})
```

[All about other texts](https://vthanik.github.io/tabreport/reference/replace_text.html).

### `formats`

`decimal_mark=","` prints a decimal comma, 1,5 and not 1.5:

```python
table.formats(decimal_mark=",")
```

- All numbers that the table prints get it, also `<0,001` and our own words, such as `97,5% CI`.
- Two numbers then have a semicolon between them: `45,1; 80,2`.
- Texts of your data stay as they are: `10.5% cream`, and the name of a group such as `0.5`. To change one, write
  `.replace_text({"0.5": "0,5"})`.
- The `text` column of [`.numbers`](numbers.md) has the comma too, and `value` is still a number. In Excel a cell with
  one number stays a number.
- For all tables of a study, write the step into the theme of the study:
  `safety.theme(tr.Theme().formats(decimal_mark=","))`.

Only the two marks are possible:

```{.python .error}
table.formats(decimal_mark=";")
```

[All about the form of numbers and dates](https://vthanik.github.io/tabreport/reference/formats.html).

### `no_data`

What a page without records prints, "No data" if you say nothing. `valign="middle"` puts the words in the middle of
the page of a PDF, Word or RTF file:

```{.python .pages}
nobody = safety.table(adae.head(0)).add_count("AEDECOD").title("Deaths")
nobody.no_data("No subject died.", valign="middle")
```

`column_headers=False` also leaves out the column headers and the lines:

```{.python .pages}
nobody.no_data("No subject died.", valign="middle", column_headers=False)
```

In a real study, nobody may have died yet. Then `where={"AEOUT": "FATAL"}` stops the table, because the value could be a
typing error. Name the value in `levels`, and the table prints your words:

```python
early = adae[adae["AEOUT"] != "FATAL"]
(
    safety.table(early, where={"AEOUT": "FATAL"}, levels={"AEOUT": ["FATAL"]})
    .add_count("AEDECOD")
    .no_data("No subject died.")
)
```

With `pages`, only the pages without records change. A block or a row group without records prints the same words below its
name. Excel, HTML, Markdown and PNG files have no page to fill, so there the words always stand directly below the
column headers. The words cannot be empty:

```{.python .error}
nobody.no_data("")
```

[All about tables without data](https://vthanik.github.io/tabreport/reference/no_data.html).

### `theme`

`"clinical"`, the default, is Courier New 9 pt on landscape paper. `"journal"` is Times New Roman 10 pt on upright
paper, without empty rows. `"fda"` is the layout of the [FDA safety guide](../../guide/fda-tables.md), with a line between
two blocks of rows:

```python
table.theme("journal")
```

You can also write [a theme of your own](https://vthanik.github.io/tabreport/reference/own_theme.html), and give it to
all tables of a study at once: [`safety.theme(ours)`](../subject_data.md#theme-one-look-for-the-whole-study).
[All about themes](https://vthanik.github.io/tabreport/reference/theme.html).

### `page`

Paper, margins in inches, size of the text, and width of the table:

```{.python .pages}
table.page(size="a4", orientation="portrait", margins=1, fontsize=9, width="100%")
```

[All about the page](https://vthanik.github.io/tabreport/reference/page.html).

### `page_header`

Text in the upper margin, on the left, in the center and on the right. `{page}` is the number of the page and `{pages}`
how many there are:

```{.python .pages}
table.page_header(left="Protocol: ABC-123", right="Page {page} of {pages}")
```

[All about page headers](https://vthanik.github.io/tabreport/reference/page_header.html).

### `page_footer`

The same in the lower margin. `{program}` is the name of your program and `{datetime}` the time in UTC:

```{.python .pages}
table.page_footer(left="Draft", right="Confidential")
```

[All about page footers](https://vthanik.github.io/tabreport/reference/page_footer.html).

### `page_breaks`

A page ends where it is full. `keep_together` keeps the rows of a row group on one page, and `column_groups` divides a
wide table:

```{.python .pages}
vitals.page_breaks(
    keep_together="AVISIT", column_groups=[["Placebo", "Xanomeline Low Dose"], ["Xanomeline High Dose"]]
)
```

[All about page breaks](https://vthanik.github.io/tabreport/reference/page_breaks.html).

### `save`

The ending of the name chooses the format. One call can write several files:

```{.python .skip}
table.save("table-1.pdf", "table-1.docx", "table-1.rtf", "table-1.xlsx")
```

For an article in LaTeX, `.tex` writes the table as a part of it. `\input{table1.tex}` puts it into the article:

```{.python .skip}
table.theme("journal").title("Table 1", "Baseline characteristics").save("table1.tex")
```

[Tables for an article](../../guide/article.md#latex) shows the rest. `.html`, `.md` and `.png` are possible too.
`data=True` also saves the printed values and the numbers that are not rounded as CSV files.
[All about files](https://vthanik.github.io/tabreport/reference/save.html).

### Errors

A text that the table does not have:

```{.python .error}
table.replace_text({"Females": "Women"})
```

A place that no line has:

```{.python .error}
table.borders("under the table")
```
