{{signature}}

A subject counts once in each row, however many records it has. The same step counts the values of a variable of
the subjects, such as the sex, and the terms of records, such as adverse events.

Without a variable, it counts the unique subjects in the data: `add_count(rows="Any adverse event")` is the number of
different `USUBJID` in `adae`. [See the example](#without-a-variable-the-number-of-unique-subjects).

## See also

| | |
|---|---|
| [`table`](../table.md) | What stands beside each other, and what 100 % is |
| [`Table.add_summary`](add_summary.md) | Statistics of a numeric variable |
| [`Table.add_rate`](add_rate.md) | Events for the time at risk |
| [`concat`](../concat.md) | One line above several steps |
| [`Table.add_comparison`](add_comparison.md) | Differences, ratios and p-values |
| [Adverse events and other events](../../guide/events.md) | User guide |

## Parameters

`variables`
:   Variable to count, with a row for each of its values.

    - One variable, for example `add_count("SEX")`.
    - Several variables, for example `add_count("SEX", "RACE")`: one below the other. All other parameters of the call
      then act on each of them.
    - A pattern, for example `add_count("*IND")`: every variable that ends with `IND`, in the order of the data. A star
      stands for any letters. Upper and lower case count, and a pattern that no variable fits stops. It also works in a
      list of yes/no variables, `rows=["*FL"]`, and in `stats`, as in
      [`add_summary`](add_summary.md#a-pattern-for-many-variables).
    - No variable, only `rows`: one row for each text that you write, for example `add_count(rows="Any adverse event")`.

    A value that nobody has is not shown, unless you name it in `levels` of the [table](../table.md). Missing
    values get their own row "Missing" at the end, because 100% is N. With `denominator="with_value"` they are not
    in the 100%, and this row is not printed. [`.add_missing()`](add_missing.md) prints the number in a column in
    place of this row.

`inside`
:   The variable in which this one stands, for example `add_count("AEDECOD", inside="AEBODSYS")` for the terms
    within their class. A list has the outermost one first: `inside=["REGION", "COUNTRY"]`. Each row counts a
    subject once, so a class is not the sum of its terms. A class where nobody has a term has no row below it,
    unless `levels=` names the empty value too, for example `"Not coded": None`.

    `add_count("AEBODSYS", "AEDECOD")` without `inside` stops, because each term belongs to one class and two
    lists below each other are seldom meant. If you want them, write two steps.

`rows`
:   Rows with numbers that you write yourself. A text has no influence on the numbers: it is only what prints.

    - One text, for example `rows="Any adverse event"`: one row. It counts each subject with at least one record.
    - A dictionary, for example `rows={"Any event": {}, "Serious": {"AESER": "Y"}}`: one row for each text. Behind the
      text stands its condition, written as in `where`. `{}` is no condition.
    - A list of yes/no variables, for example `rows=["EFFFL", "DTHFL"]`: one row for each, which counts the subjects
      with yes. The text comes from `labels` of the [table](../table.md).

    With a variable, one such row stands above the values, and with `inside` above the first class. `at_least`, `top`
    and `sort` never change this row, and it also counts the records of the values that are not shown. Without a
    variable, they choose and sort the rows of a list or a dictionary. A row with `{}` always prints, in its place.

    A condition in `rows` only chooses who is counted in this row. 100 % stays N. Only with `denominator="with_value"`,
    it is the subjects with a value in each variable of the condition.

`yes`
:   The value that counts, if `rows` is a list. Default: `Y`, `1` or `True`.

    Without `yes`, a variable may hold only `Y` and `N`, `1` and `0`, or `True` and `False`. Any other value stops the
    table, so a row never prints a wrong 0. If your data hold `Yes` and `No`, write `yes="Yes"`. It is one value for all
    variables of the list.

    A missing value is not yes. 100 % stays N, and a note gives the number of subjects with a missing value. To leave
    them out of the 100 %, write `denominator="with_value"`.

`label`
:   The line without numbers above the rows of this step.

    - A text, for example `label="Highest severity"`. It prints in place of the name of the variable.
    - `False` prints no line.

    Without `label`, the text comes from `labels` of the [table](../table.md), then from the labels of a SAS file, and
    last it is the name of the variable. Use `labels` if you have many variables. A call with two variables takes no
    text in `label`, because one text cannot name both. With `inside`, the line stands above the classes, and by default
    there is none.

`stats`
:   What stands in a cell, written as it should read.

    - `"n (%)"`: number and percentage of subjects. `"n"` and `"%"` print only one of them.
    - `"n/N (%)"`: also the number of subjects that is 100 %.
    - `"events"`: number of records, also repeated ones of one subject. Together:
      `"n (%) [events]"`.
    - `"% (ci)"`: percentage with its 95% confidence interval. The level and the method stand in the word, for
      example `"% (90% exact ci)"`. [All methods](#an-interval-for-the-percentage).
    - `"cumulative n"` and `"cumulative %"`: this row and all rows above it.

    One text gives one row for each value, a list gives several, for example `["n", "%"]`. The keys of a
    dictionary are your own labels, for example `{"Subjects": "n (%)", "Events": "events"}`.

    With braces you also set the decimals: `"{n} ({percent:.2f}%)"`.

    With `stats_in_columns=True` in `table`, each statistic has a column. A statistic that only one step has gets a column that
    is empty in the rows of the other steps: [an example](#stats-what-stands-in-a-cell).

    `stats` replaces `count_stats` of the [table](../table.md) in this step. It is not added to it. Default:
    `count_stats`, or `"n (%)"` if the table has none.

`where`
:   Uses only these records in this step, for example `where={"AESER": "Y"}` for serious events. The conditions are
    written as in [`table`](../table.md), and the `where` of the table applies too. With several variables, the same
    record must meet all of them. The steps before and after this one do not change. Default: all records of the table.

    - **100 %** is still N, all subjects of the treatment. With `denominator="with_record"`, or with `denominator_by` and a
      variable of the records, such as `"AEBODSYS"`, it is the subjects with a record that meets `where`. If
      `denominator_by` names the variable of the rows itself, all subjects with this value are 100 %, and `where` chooses who of them is counted.
    - **With `per_subject`**, `where` comes first. Then one value of each subject is chosen from the records that are
      left.

`denominator`
:   What 100 % is in these rows, if it differs from the table: `"column_n"`, `"with_value"`, `"with_record"` or
    `"row_total"`. [What each of them means](../table.md#denominator-and-denominator_by-what-100-is).

`denominator_by`
:   A variable in place of `denominator`, for example `denominator_by="BNRIND"`: 100 % is the subjects with the same value
    of it.

`at_risk`
:   Who can have the event at all. The percentages are then based on these subjects, and a note says so.

    - For all rows of the step: `at_risk={"SEX": "M"}`, written as in `where`.
    - For some rows: the text of the row, and who can have it, for example `at_risk={"Prostatitis": {"SEX": "M"}}`. The
      condition also holds for the rows below this one, for example the terms of a class or the grades of a term. All
      other rows stay as they are.

    Use variables of the subjects in the condition. Somebody else with the event is not counted, and a note gives the
    number, because the data or the condition may be wrong.

`at_least`
:   Prints only rows that reach this limit in at least one treatment.

    - A percentage, for example `at_least="5%"`.
    - A number of subjects, for example `at_least=10`.
    - A function that gets a row and returns `True` or `False`, for example
      `at_least=lambda row: row.percent["Xanomeline High Dose"] >= 10`. A row has `row.label`, `row.n["Xanomeline High Dose"]` and
      `row.percent["Xanomeline High Dose"]`.

    With `inside`, the limit applies to the innermost rows, the terms. A class prints if one of its terms does, and still counts
    all of its subjects. **A class above the limit is missing if each of its terms is below it.** A total takes
    no part. A note names the limit. Default: all rows.

`top`
:   Prints only the most frequent values of the variable, or of the rows in `rows`, for example `top=5` for five of them.
    Default: all rows.

    The values are counted over all treatments together, and a total takes no part. Values as frequent as the last
    one are shown too. With `inside`, these are the most frequent ones within each class, and the class still counts
    all of its subjects. Each page, row group and subgroup has its own.

    Percentages do not change, and the row "Missing" stays. A p-value for the whole variable uses all values, and a
    note says so. The rows keep their order, so add `sort="frequency"` for the most frequent first. A note names
    the number of values if some are not shown. With `at_least`, both must hold.

`sort`
:   Order of the rows, by a rule.

    - `"frequency"`: the most subjects first, over all treatments. Within a class, the terms are sorted too. If the
      cells show only events, it counts events.
    - `"events"`: the most events first, over all treatments.
    - `"alphabetical"`: from A to Z.

    With `inside`, a variable with an order keeps it, such as the grades below each term. The order comes from `levels`,
    from `per_subject`, or from the data: dates, an ordered category, or a variable with the numbers of the texts, such
    as `AESEVN`. `sort` then sorts the variables without an order. If all have one, it sorts the innermost.

    Default: the order of `levels`, or the order [from the data](../../guide/order.md#set-the-order-of-the-values),
    which is alphabetical for most texts.

`sort_by`
:   The name of one treatment, for example `sort_by="Xanomeline High Dose"`: the most frequent there first. With `inside`, the
    classes are sorted by this treatment too. Write it in place of `sort`, not beside it.

`data`
:   Another data frame for this step, for example `data=adae`. It is joined with the subjects, as in
    [`table`](../table.md), so N and the treatments stay the same.

    The step then starts without the `where` of the table. If the table has a filter and `data` has this variable too,
    the step stops and asks: write the condition again, or `where={}` for all records. The next step uses the data of
    the table again. Default: the data of the table.

`per_subject`
:   Chooses one value for each subject in this step, for example
    `per_subject={"AESEV": ["MILD", "MODERATE", "SEVERE"]}`. It is written as in [`table`](../table.md), and replaces
    the rule of the table for this variable. Default: as in the table.

`row_groups`
:   Variables with a name for each value inside this step, for example `row_groups="AVISIT"`. `[]` is a step without the
    row groups of the table. Default: the row groups of the table.

`id`
:   What this step counts, if it counts events and not subjects: the variable with the number of the event, for example
    `id="AESEQ"`. 100 % is then all events that meet `where`, and the number of these events stands beside `label`.
    The numbers may start again with 1 for each subject. Default: the subjects.

`count_rows`
:   `True` in place of `id`, if each record is one event and no variable has its number. This step then counts the
    records, and a note says so.

## Examples

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A")
```

### Count the values of a variable

Each value of the variable gets a row. Two variables stand below each other:

```python
safety.table(labels={"SEX": "Sex", "RACE": "Race"}).add_count("SEX", "RACE")
```

### Without a variable: the number of unique subjects

Name no variable, and write only the text of the row. The row then counts the unique values of `id` in the data of the
table, here the different `USUBJID` in `adae` after `where`. A subject with five events counts once:

```python
after_dose = safety.table(
    adae,
    where={"TRTEMFL": "Y"},
    labels={
        "AEBODSYS": "System organ class",
        "AEDECOD": "Preferred term",
        "AESEV": "Severity",
    },
)
after_dose.add_count(rows="Any adverse event")
```

The same numbers in pandas, where the treatment comes from `adsl`:

```python
by_hand = adae[adae["TRTEMFL"] == "Y"].merge(adsl[["USUBJID", "TRT01A"]], on="USUBJID")
by_hand.groupby("TRT01A")["USUBJID"].nunique()
```

The text has no influence on the number: "Any adverse event" and "Subjects in the data" count the same. What counts is
the data frame that you give to `table()`:

| Write | The row counts |
|---|---|
| `safety.table().add_count(rows="Subjects")` | All subjects, so it is N |
| `safety.table(adae).add_count(rows="Any adverse event")` | Subjects with at least one record in `adae` |
| `safety.table(adae).add_count(rows="Severe", where={"AESEV": "SEVERE"})` | Subjects with at least one severe record |
| `safety.table(adae).add_count(rows="Events", stats="events")` | Records, not subjects |

### `rows=`: several rows that you write

For several rows, write a dictionary. Behind each text stands its condition, and `{}` counts all records:

```python
after_dose.add_count(
    rows={
        "Any adverse event": {},
        "Any severe adverse event": {"AESEV": "SEVERE"},
        "Any possibly related adverse event": {"AEREL": ["POSSIBLE", "PROBABLE"]},
    }
)
```

With a variable, the row stands above the values. So you see first who had any event, and then how severe:

```python
after_dose.add_count("AESEV", rows="Any adverse event")
```

With `inside`, it is the first row, and the classes follow. To hide the empty lines, write
[`.blank_lines(visible=False)`](look.md#blank_lines):

```python
after_dose.add_count(
    "AEDECOD", inside="AEBODSYS", rows="Any adverse event", at_least="15%"
)
```

### `rows=` and `yes=`: a list of yes/no variables

Write the names in a list. Each variable gets one row, with its text from `labels`:

```python
flags = safety.table(labels={"EFFFL": "Efficacy population", "DTHFL": "Died"})
flags.add_count(rows=["EFFFL", "DTHFL"])
```

`DTHFL` holds `Y` for the subjects who died, and nothing for all others. The note says how many have no value.

In this file, the variables hold `yes` and `no`:

```python
births = pd.read_csv("data/births.csv")
mothers = ts.table(
    births, one_row_per_subject=True, columns="race", labels={"low_weight": "Low birth weight"}
)
mothers.add_count(rows=["low_weight", "smokes"], yes="yes")
```

Without `yes=`, the table stops and names the values:

```{.python .error}
mothers.add_count(rows=["low_weight", "smokes"])
```

### `label=`: the line above the rows

`label` is the text above the rows of a step. This line has no numbers:

```python
after_dose.add_count("AESEV", label="Severity of the events")
```

The table also has a text for this variable, `"Severity"` in `labels`. The text in the step wins:

| The text stands in | It prints |
|---|---|
| `label=` of the step | Always |
| `labels={...}` of the table | If the step has no `label` |
| The labels of a SAS file | If neither of them is there |
| Nowhere | The name of the variable, `AESEV` |

`label=False` prints no line. Use it if the title already says what the rows are. If the table has only this step, the
name of the variable still stands at the top left:

```python
safety.table().add_count("EOSSTT", label=False).title("Status at the end of the study")
```

Two steps, each with its own line. For this you need no [`ts.concat`](../concat.md):

```python
(
    after_dose
    .add_count(rows={"Any": {}, "Severe": {"AESEV": "SEVERE"}}, label="Adverse events")
    .add_count("AEREL", label="Related to the treatment")
)
```

A label has no numbers. For a row with numbers write `rows=`:

```{.python .error}
after_dose.add_count(label="Any adverse event")
```

### `where=`: use only some records

`where` names a variable and the value that it must have. This row counts the subjects with a severe event:

```python
safety.table(adae).add_count(rows="Severe adverse event", where={"AESEV": "SEVERE"})
```

N stays the same: 7 of all 86 subjects on placebo had a severe event, not 7 of those with an event.

`where` holds for this step only. The next step uses all records of the table again:

```python
(
    safety.table(adae)
    .add_count(rows="Severe adverse event", where={"AESEV": "SEVERE"})
    .add_count(rows="Any adverse event")
)
```

With a variable, each of its rows counts only these records. A list means one of these values. Two variables mean that
both must be true for the same event, so these are severe events that are also possibly or probably related:

```python
(
    safety.table(adae, labels={"AEDECOD": "Severe and related"}).add_count(
        "AEDECOD",
        where={"AESEV": "SEVERE", "AEREL": ["POSSIBLE", "PROBABLE"]},
        at_least=2,
    )
)
```

For a number, write the sign into the text:

```python
safety.table().add_count(rows="65 years or older", where={"AGE": ">=65"})
```

The limit can stand in the data too, a number times a variable of the same data frame. A note says how many values have
no limit:

```python
adlb = pd.read_csv("data/adlb.csv")
safety.table(adlb, where={"PARAMCD": "ALT"}).add_count(
    rows={"ALT above ULN": {"AVAL": ">1*ANRHI"}, "ALT above 3 x ULN": {"AVAL": ">3*ANRHI"}}
)
```

| You want | Write |
|---|---|
| one value | `where={"AESER": "Y"}` |
| one of several values | `where={"AEREL": ["POSSIBLE", "PROBABLE"]}` |
| two conditions, both true | `where={"AESEV": "SEVERE", "AESER": "Y"}` |
| a limit | `where={"AGE": ">=65"}` |
| a limit that stands in the data | `where={"AVAL": ">3*ANRHI"}` |
| every value but one; missing values are counted too, and a note says how many | `where={"AEREL": "!=NONE"}` |
| a missing value | `where={"AENDY": None}` |
| any value that is not missing | `where={"AENDY": "not missing"}` |

To leave records out of the whole table, write `where=` in [`table`](../table.md). To choose the subjects, and so to
change N, write it in [`ts.subject_data`](../subject_data.md).

### `where=` or a condition in `rows=`

Often both give the same numbers. In two cases they do not.

**With `denominator="with_record"`**, or with `denominator_by` and a variable of the records, the records that `where`
leaves decide who is 100 %. If `denominator_by` names the variable of the rows itself, all subjects with this value are 100 %, and `where` chooses who
of them is counted. A condition in `rows` only chooses who is counted. Here 100 % is all subjects with an event, and the
row counts those with a severe one:

```python
with_event = safety.table(adae, denominator="with_record")
with_event.add_count(rows={"Severe": {"AESEV": "SEVERE"}}, stats="n/N (%)")
```

With `where`, 100 % would be the subjects with a severe event, and the row would always say 100 %. So the program stops:

```{.python .error}
with_event.add_count(rows="Severe", where={"AESEV": "SEVERE"}, stats="n/N (%)")
```

**With `per_subject`**, `where` acts before the choice, and a condition on the chosen variable in `rows` acts after it:

```python
worst = safety.table(adae, per_subject={"AESEV": ["MILD", "MODERATE", "SEVERE"]})
(
    worst
    .add_count(rows={"The worst event is mild": {"AESEV": "MILD"}})
    .add_count(rows="Has a mild event", where={"AESEV": "MILD"})
)
```

- The first row chooses the worst event of each subject. Then it counts those whose worst event is mild.
- The second row keeps only the mild events. Then it counts everybody who has one, also subjects who had a severe event
  too.

### `inside=`: preferred terms within their class

`inside` names the variable of the outer rows. Each term stands below its class:

```python
events = safety.table(
    adae,
    labels={
        "AEBODSYS": "System organ class",
        "AEDECOD": "Preferred term",
        "AESEV": "Severity",
    },
)
events.add_count("AEDECOD", inside="AEBODSYS", at_least="12%")
```

A subject with two terms of one class counts once in the row of the class. So the class is not the sum of its terms.

For three levels, write the outermost variable first. Here the severity stands below each term of each
class, and the limit acts on the innermost rows, the severities:

```python
events.add_count("AESEV", inside=["AEBODSYS", "AEDECOD"], at_least="12%")
```

### `at_least=`: only the frequent values

At least 12% of the subjects in one of the treatments had the term:

```python
events.add_count("AEDECOD", at_least="12%")
```

For another rule, write a function. It gets one row and says if the row stays. This one looks at one treatment only:

```python
events.add_count(
    "AEDECOD", at_least=lambda row: row.percent["Xanomeline High Dose"] >= 15
)
```

### `sort=` and `sort_by=`: the order of the rows

`"frequency"` puts the value first that the most subjects have, all treatments together. With `inside`, it sorts the
classes, and the terms within each class:

```python
events.add_count("AEDECOD", inside="AEBODSYS", at_least="12%", sort="frequency")
```

`"events"` counts all events, so a term that few subjects had many times moves up:

```python
events.add_count(
    "AEDECOD", at_least="12%", stats="n (%) [events]", sort="events"
)
```

`"alphabetical"` sorts from A to Z, also if the values have another order:

```python
events.add_count("AEDECOD", inside="AEBODSYS", at_least="12%", sort="alphabetical")
```

The name of a treatment sorts by this treatment alone:

```python
events.add_count("AEDECOD", at_least="12%", sort_by="Xanomeline High Dose")
```

### `top=`: the most frequent values

The five terms that the most subjects have, all treatments together, the most frequent first:

```python
events.add_count("AEDECOD", top=5, sort="frequency")
```

`top`, `sort` and `at_least` also work for rows that you write in `rows`. These are the three most frequent of five yes/no
variables, one record for each dose of a vaccine:

```python
doses = ts.table(
    pd.read_csv("data/vax_doses.csv"),
    one_row_per_subject=True,
    columns="DOSE",
    labels={
        "SITEFL": "Reaction at the injection site",
        "SYSTFL": "Systemic reaction",
        "FEVERMED": "Medicine for fever",
        "PREVENT": "Medicine before the dose",
        "ANTIBIO": "Antibiotic",
    },
)
doses.add_count(
    rows=["SITEFL", "SYSTFL", "FEVERMED", "PREVENT", "ANTIBIO"],
    top=3,
    sort="frequency",
)
```

### `stats=`: what stands in a cell

Subjects and events in one cell:

```python
events.add_count("AEDECOD", stats="n (%) [events]", at_least="20%")
```

One row for each, with your own labels:

```python
events.add_count(
    "AEDECOD", stats={"Subjects": "n (%)", "Events": "events"}, at_least="20%"
)
```

Cumulative numbers add up the rows from the top:

```python
(
    safety.table(stats_in_columns=True).add_count(
        "AGEGR1", stats=["n", "%", "cumulative %"]
    )
)
```

With `stats_in_columns=True`, two steps share a column if they have the same statistic. Here only the first step counts events. So the
column `Events` is empty in the rows of the second step:

```python
(
    safety.table(adae, stats_in_columns=True)
    .add_count(rows="Any adverse event", stats=["n (%)", "events"])
    .add_count("AESEV", label="Severity", stats="n (%)")
)
```

If many steps have the same statistics, write them once as `count_stats` in the table. `stats` in a step replaces them,
here in the second step:

```python
(
    safety.table(adae, count_stats="n (%) [events]")
    .add_count(rows="Any adverse event")
    .add_count("AESEV", stats="n (%)")
)
```

### An interval for the percentage

The default is the Wilson method, which is accurate in small groups too:

```python
safety.table().add_count("SEX", stats="% (ci)")
```

Analysis plans often ask for the exact method. The level stands in front of it:

```python
safety.table().add_count("SEX", stats="n, % (90% exact ci)")
```

| Word | Method |
|---|---|
| `wilson` | Wilson score interval, the default |
| `exact` | Clopper-Pearson. Never too narrow, often wider than needed |
| `wald` | Normal approximation. Inaccurate in small groups and near 0 % and 100 % |
| `jeffreys`, `agresti-coull` | Close to Wilson |
| `mid-p` | Close to the exact method, but narrower |
| `wilson corrected`, `wald corrected` | With a continuity correction, a little wider |

A note below the table names the method.

### `denominator=` and `denominator_by=`: another 100 % for some rows

A reason exists only for subjects who stopped early, so 100 % of the reasons are the subjects with a value:

```python
(
    safety.table(labels={"EOSSTT": "Status", "DCSREAS": "Reason"})
    .add_count("EOSSTT")
    .add_count("DCSREAS", denominator="with_value", sort="frequency")
)
```

With `denominator_by="AEDECOD"`, 100 % is the subjects with the same event: how many of those with a pruritus had a
severe one?

```python
(
    safety.table(adae)
    .add_count(
        "AEDECOD",
        where={"AESEV": "SEVERE"},
        denominator_by="AEDECOD",
        stats="n/N (%)",
        at_least=2,
    )
)
```

### `data=`: rows from another data frame

The table is about the subjects. The second step counts records of `adae`. The treatments and N are the same:

```python
(
    safety.table()
    .add_count("SEX")
    .add_count(
        rows={"Any": {}, "Severe": {"AESEV": "SEVERE"}}, data=adae, label="Adverse events"
    )
)
```

For several steps with these data below one line, use [`ts.concat`](../concat.md#different-data).

### `per_subject=`: one value for each subject

In the first step, each subject counts once, with the most severe event. The second step counts all events:

```python
(
    safety.table(adae)
    .add_count(
        "AESEV",
        label="Subjects by highest severity",
        per_subject={"AESEV": ["MILD", "MODERATE", "SEVERE"]},
    )
    .add_count("AESEV", label="Number of events", stats="events")
)
```

### `row_groups=`: a name for each value

Only the second step has a name for each visit:

```python
adlb = pd.read_csv("data/adlb.csv")
(
    safety.table()
    .add_count("SEX")
    .add_count(
        "ANRIND",
        data=adlb,
        where={"PARAMCD": "ALT", "AVISIT": ["Baseline", "Week 24"]},
        row_groups="AVISIT",
        label="Alanine aminotransferase",
    )
)
```

If the table has row groups and one step needs none, write `row_groups=[]`:

```python
(
    safety.table(adlb, row_groups="AVISIT", where={"PARAMCD": "ALT"})
    .add_count("ANRIND")
    .add_count(rows="Any adverse event", data=adae, row_groups=[])
)
```

### `count_rows=` and `id`: percentages of the events

The first step counts subjects. With `count_rows=True`, each record of `adae` is one event, so the second step counts events.
100 % is then all events of the treatment, and their number stands beside the label:

```python
related = {"Severe": {"AESEV": "SEVERE"}, "Related": {"AEREL": ["POSSIBLE", "PROBABLE"]}}
(
    safety.table(adae)
    .add_count(rows=related, label="Subjects")
    .add_count(rows=related, label="Adverse events", count_rows=True)
)
```

If the data have a variable with the number of the event, name it in `id=`. In `ae`, `AESEQ` starts again with 1 for
each subject:

```python
ae = pd.read_csv("data/ae.csv")
safety.table(ae).add_count("AESEV", label="Adverse events", id="AESEQ")
```

### `at_risk=`: events that only some subjects can have

Only men can have these conditions, so only the men are the 100 % of all rows:

```python
admh = pd.read_csv("data/admh.csv")
of_men = ["Benign prostatic hyperplasia", "Prostatic operation"]
safety.table(admh, where={"MHDECOD": of_men}).add_count("MHDECOD", at_risk={"SEX": "M"})
```

If only some rows are about men, write the text of each of these rows:

```python
(
    safety.table(admh, where={"MHDECOD": ["Hypertension", "Benign prostatic hyperplasia"]})
    .add_count("MHDECOD", at_risk={"Benign prostatic hyperplasia": {"SEX": "M"}})
)
```

A subject whose sex is missing counts as not at risk, and a note below the table says how many there are.

### Errors

A variable with a typing mistake:

```{.python .error}
safety.table(adae).add_count("AEDECODE")
```

`N` in place of `n`:

```{.python .error}
safety.table().add_count("SEX", stats="N (%)")
```

One text for two variables:

```{.python .error}
safety.table().add_count("SEX", "RACE", label="Sex")
```

The table has a filter, and `data` has this variable too. Nobody says whether the filter is meant for these records:

```{.python .error}
week_8 = safety.table(pd.read_csv("data/advs.csv"), where={"AVISIT": "Week 8"})
week_8.add_count("ANRIND", data=adlb)
```

A limit without a percent sign:

```{.python .error}
safety.table(adae).add_count("AEDECOD", at_least=0.05)
```

A limit in percent is no number of values:

```{.python .error}
safety.table(adae).add_count("AEDECOD", top="5%")
```

Grades are ordered, so a subject belongs in one row. Say which grade counts:

```{.python .error}
cancer = ts.subject_data(
    pd.read_csv("data/cancer_adsl.csv"), id="USUBJID", by="TRT01P"
)
print(cancer.table(pd.read_csv("data/cancer_adae.csv")).add_count("AETOXGR"))
```
