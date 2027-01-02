# Tables of the FDA safety guide

The FDA has a guide with 60 tables and 22 figures about the safety of a drug: [Standard Safety Tables and
Figures: Integrated Guide](https://www.fda.gov/media/187065/download), version 2.0, April 2025. Find the number
of your table on this page and open our example. Its second part, "In the layout of the FDA guide", has the
program, the result and the files. Replace the variables with your own.

The guide says that it exists "to support clinical reviewers in their use of the ST&F outputs during safety
data review". So it is written for the reviewers at the FDA, and it does not say that a company must use these
layouts. Your statistical analysis plan decides. The [cardinal](https://pharmaverse.github.io/cardinal/) catalog
shows many of the same tables, made in R. Neither the FDA nor cardinal has checked our examples.

| Term | Meaning |
|---|---|
| Risk difference | The percentage with the drug minus the percentage with the control |
| OCMQ | A group of preferred terms for one medical concept, defined by the FDA. In full: OND custom medical query |
| Narrow, broad | A narrow OCMQ has only the terms that fit the concept closely. A broad one has more terms |
| Level 1, 2, 3 | Limits for a laboratory value. Level 3 is the furthest from normal |
| Incidence rate | The subjects with an event, divided by the time that all subjects were at risk |

## What the tables of the guide look like

`.theme("fda")` sets the look. The words are yours, so you write them:

| In the guide | How you get it |
|---|---|
| Name of the drug, dose, N and `n (%)` on lines of their own | `.column_headers({"Xanomeline High Dose": "Xanomeline\nHigh Dose"})`. N and `n (%)` come by themselves |
| N without brackets, `N=86` | Nothing, every table prints it so. Only `.theme("journal")` has brackets |
| The drug first, then the control, then all subjects | `levels={"TRT01A": ["Xanomeline High Dose", "Placebo"]}` and `total="Total population"` |
| A header above the row labels | `.row_labels(header="Characteristic")` |
| "Risk difference" above the last column | `.column_headers({"difference (ci)": "Risk difference\n% (95% CI)"})` |
| A line between two blocks of rows | `.theme("fda")` |
| Numbers at the right of the column | `.theme("fda")` |
| Number and title in one bold line at the left | `.theme("fda")` |
| Source, notes and abbreviations in small letters directly below the table | `.theme("fda")` and `.add_footnote()`. If the table has several pages, they stand at the bottom of each. Notes that the table makes itself stand before yours, and abbreviations at the end |

## Table 2: demographics

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
arms = ["Xanomeline High Dose", "Placebo"]

safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y", "TRT01A": arms},
    levels={
        "TRT01A": arms,
        "SEX": {"Male": "M", "Female": "F"},
        "AGEGR1": {"18 to 64": "18-64", "65 or older": ">64"},
    },
    labels={
        "AGE": "Age, years",
        "AGEGR1": "Age groups (years)",
        "SEX": "Sex",
        "RACE": "Race",
        "ETHNIC": "Ethnicity",
        "AEBODSYS": "System organ class",
        "AEDECOD": "Preferred term",
    },
).theme("fda")
drug = {"Xanomeline High Dose": "Xanomeline\nHigh Dose"}
(
    safety.table(total="Total population")
    .add_count("SEX")
    .add_summary("AGE", stats=["mean (sd)", "median (min, max)"])
    .add_count("AGEGR1", "RACE", "ETHNIC")
    .row_labels(header="Characteristic")
    .column_headers(drug)
    .title("Table 2", "Demographics and baseline characteristics, safety population")
    .add_footnote("Source: ADSL.")
    .add_footnote(
        {
            "n": "number of subjects with the characteristic",
            "N": "number of subjects in the treatment arm",
            "SD": "standard deviation",
        }
    )
)
```

The total counts the two groups of this table, not the whole study. A race that nobody has gets no row. To print it
with 0, name it in `levels`: see [Show a category without
subjects](order.md#show-a-category-without-subjects).

## Table 14: adverse events

`reference="Placebo"` names the group to subtract:

```python
(
    safety.table(adae, where={"TRTEMFL": "Y"})
    .add_count(rows="Any adverse event")
    .add_count("AEDECOD", inside="AEBODSYS", at_least="10%")
    .add_comparison("difference (ci)", reference="Placebo")
    .column_headers({**drug, "difference (ci)": "Risk difference\n% (95% CI)"})
    .title("Table 14", "Subjects with adverse events, safety population")
    .add_footnote("Source: ADSL and ADAE.")
)
```

Polars works the same: write `import polars as pl` and `pl.read_csv`. Where the programs differ, you
see two tabs.

The guide usually puts the largest risk difference first. [By risk
difference](../examples/adverse-events-risk-difference.md) shows how. The confidence intervals are not adjusted
for the number of comparisons, here as in the guide.

## If your table uses OCMQs

Our example data have no OCMQs, so our examples show system organ classes. Add two variables to your adverse
events, one for the organ system and one for the OCMQ. Then use the same program with these variables:

- Two levels: `add_count("OCMQ", inside="ORGSYS")`.
- Three levels: `add_count("AEDECOD", inside=["ORGSYS", "OCMQ"])`.

`ORGSYS` and `OCMQ` stand for the names of your variables. A term can belong to several OCMQs. Give it one row for
each, and do not add the numbers of different OCMQs.

## Subjects and exposure

| Table or figure | Content | Our example | What to change |
|---|---|---|---|
| Table 1 | List of the trials | [Studies of a review](../examples/review-studies.md) | The text of each cell |
| Table 2 | Demographics and baseline | [Demographics](../examples/demographics.md) | The variables |
| Table 3 | Screening and enrollment | [Screening](../examples/screening.md) | `by` a variable with the trial, for a column for each trial |
| Table 4 | Analysis populations | [Populations](../examples/populations.md) | The populations. The guide also has the intent-to-treat, the modified intent-to-treat and the per-protocol population |
| Table 5 | Stopped the treatment or the trial, with reasons | [Treatment and trial](../examples/disposition-treatment-trial.md) | Nothing |
| Table 6 | Duration of treatment, patient-years | [Duration and patient-years](../examples/exposure-patient-years.md) | The periods, such as 12 months. The row `n` is not in the guide: leave out `"n"` if no duration is missing |
| Figure 1 | Time until the treatment is stopped | [Kaplan-Meier curves](../examples/figure-survival.md) | The program in the layout of the guide has it. The usual one shows survival |
| Figure 13 | Time to the last follow-up | [Kaplan-Meier curves](../examples/figure-survival.md) | `time` is the day of the last follow-up, and `event` says who left the study |

## Adverse events

| Table or figure | Content | Our example | What to change |
|---|---|---|---|
| Table 7 | Overview | [Overview with risk differences](../examples/adverse-events-overview-difference.md) | A row for each reason why an event was serious |
| Table 8 | Deaths and causes | [Deaths with risk differences](../examples/deaths-compared.md) | The causes of death |
| Table 9 | List of all deaths | [Listing of deaths](../examples/deaths-listing.md) | A variable with the words of the investigator |
| Table 10 | Serious events | [By risk difference](../examples/adverse-events-risk-difference.md) | `where={"TRTEMFL": "Y", "AESER": "Y"}`, without `at_least` |
| Table 12 | Events that led to stopping the treatment | [By risk difference](../examples/adverse-events-risk-difference.md) | `where` with the action taken, such as `"AEACN": "Drug withdrawn"`, without `at_least` |
| Table 14 | All events by class and term | [By risk difference](../examples/adverse-events-risk-difference.md) | The value of `at_least` |
| Table 15 | Common events | [More frequent than with placebo](../examples/adverse-events-more-frequent.md) | Leave out the second condition, the difference from placebo |
| Table 16 | Incidence rates and their difference | [Rate differences](../examples/adverse-events-rate-difference.md) | The value of `at_least` |
| Table 18 | One event of interest | [Event of interest with risk differences](../examples/adverse-events-interest-difference.md) | `where` with your event |
| Tables 19, 50, 51 | Events by sex, age, race and ethnicity | [By demographic subgroup](../examples/adverse-events-demographics.md) | The example is Table 51. Table 19: `where` with one event. Table 50: `"AESER": "Y"` |
| Tables 23 to 28 | Rates with an open-label extension | [Rates in two periods](../examples/adverse-events-rate-periods.md) | The example is Table 28, with two columns. Tables 23, 24, 26 and 27 have one: keep one period. Tables 23 to 25 have the terms that the review team chose. See [One rate for each period](#one-rate-for-each-period) |
| Table 39 | Listing of events that led to stopping | [Listing](../examples/listing.md) | `where` and the columns |
| Table 40 | More frequent than with the control | [More frequent than with placebo](../examples/adverse-events-more-frequent.md) | The two limits |
| Figure 2 | System organ classes | [Dot plot](../examples/figure-dots.md) | `"AEBODSYS"` in place of `"AEDECOD"` |
| Figures 4, 11, 14 | Time to the first event | [Time to onset](../examples/figure-onset.md) | The event |
| Figure 12 | Rate of an event over time | [Hazard](../reference/plot/hazard.md) | `.error_bars()`. The rate is per subject and year, not per 100 |

## Adverse events by OCMQ

| Table or figure | Content | Our example | What to change |
|---|---|---|---|
| Tables 11, 13 | Serious events, and events that led to stopping | [By risk difference](../examples/adverse-events-risk-difference.md) | Two levels, and `where` as in Tables 10 and 12 |
| Table 17 | Narrow and broad beside each other | [Narrow beside broad](../examples/adverse-events-narrow-broad.md) | See [Narrow and broad](#narrow-and-broad-beside-each-other) |
| Tables 29, 30, 31, 43 | OCMQs with their terms | [Groups of similar terms](../examples/adverse-events-topics.md) | Three levels: `inside=["ORGSYS", "OCMQ"]` |
| Table 32 | Terms that are in no OCMQ | [By risk difference](../examples/adverse-events-risk-difference.md) | Keep the rows without an OCMQ: `adae[adae["OCMQ"].isna()]` |
| Tables 33, 34, 44, 45 | OCMQs of men, and of women | [By risk difference](../examples/adverse-events-risk-difference.md) | `"SEX": "M"` or `"SEX": "F"` in `where` of `ts.subject_data` |
| Tables 41, 42 | Listings of selected OCMQs | [Listing](../examples/listing.md) | `where` and the columns |
| Tables 46 to 49 | OCMQs with rules, such as muscle injury | [Elevated liver tests](../examples/lab-liver.md) | It shows how pandas joins two findings within some days. The rules are in the guide |
| Figure 3 | Frequent OCMQs | [Dot plot](../examples/figure-dots.md) | The variable with the OCMQ in place of `"AEDECOD"` |

## Laboratory values and vital signs

| Table or figure | Content | Our example | What to change |
|---|---|---|---|
| Table 20 | Kidney tests beyond the limits | [Values beyond three levels](../examples/lab-levels.md) | The tests and the limits |
| Tables 21, 22 | Liver tests by quadrant | [Liver tests by quadrant](../examples/liver-quadrants.md) | The example is Table 21. Table 22: `ALKPH` with the limit 2 in place of ALT and AST with the limit 3 |
| Table 35 | Mean change over time | [Laboratory values by visit](../examples/lab-by-visit.md) | The tests and the visits. The mean at each visit is in the usual layout only |
| Tables 36 to 38 | Blood pressure by category, low blood pressure | [Blood pressure](../examples/vital-blood-pressure.md) | The limits |
| Tables 52, 53 | Last value on treatment, beyond the limits | [Last value beyond limits](../examples/lab-last-value.md) | The tests and the limits. See [The last value on treatment](#the-last-value-on-treatment) |
| Tables 54, 55 | Listings of values beyond the limits | [Listing of laboratory values](../examples/lab-listing.md) | The tests and the limits |
| Tables 56 to 60 | Lists of limits, no results | None | Take the limits from the guide |
| Figures 5, 21 | Subjects with and without a result | [Available results](../examples/figure-lab-available.md) | The test, and the end of the trial in place of the last dose |
| Figures 6, 9 | Mean change over time | [Mean change](../examples/figure-means.md) | The tests |
| Figure 7 | Liver injury, ALT or AST | [Hy's law](../examples/figure-liver.md) | `liver=["ALT", "AST"]` |
| Figure 8 | Liver injury, alkaline phosphatase | [Hy's law](../examples/figure-liver.md) | `liver="ALKPH"` and `limits=(2, 2)` |
| Figures 10, 16 to 20 | Median and quartiles over time | [Box plot](../examples/figure-boxplot.md) | The test |
| Figures 15, 22 | Baseline against the highest or lowest value | [Shift plot](../examples/figure-shift.md) | The test. It has no regression line: see [What the package does not do](#what-the-package-does-not-do) |

## Three cases that need one more step

### Narrow and broad beside each other

Table 17 has two blocks of columns. Give each event one row for each scope, with `Narrow` or `Broad` in a variable
`SCOPE`. Then write `columns=["SCOPE", "TRT01A"]` and `per_subject={"SCOPE": "each"}` in `safety.table`. The risk
difference is calculated in each block. A narrow term also belongs to the broad group, so it needs two rows. The
program is in [Narrow and broad terms beside each other](../examples/adverse-events-narrow-broad.md).

### The last value on treatment

Your analysis plan says how many days after the last dose a value still counts. Here it must be from the day of the last
dose or earlier. Keep one row for each subject and test first, then count:

=== "pandas"

    ```python
    adlb = pd.read_csv("data/adlb.csv").merge(adsl[["USUBJID", "TRTDURD"]])
    on_treatment = (adlb["AVISITN"] > 1) & (adlb["ADY"] <= adlb["TRTDURD"])
    after = adlb[on_treatment & adlb["AVAL"].notna()]
    last = after.sort_values("AVISITN").groupby(["USUBJID", "PARAMCD"]).tail(1)
    ```

=== "Polars"

    ```python
    adlb = pl.read_csv("data/adlb.csv")
    after = adlb.join(adsl.select("USUBJID", "TRTDURD"), on="USUBJID").filter(
        pl.col("AVISITN") > 1,
        pl.col("ADY") <= pl.col("TRTDURD"),
        pl.col("AVAL").is_not_null(),
    )
    last = after.sort("AVISITN").unique(["USUBJID", "PARAMCD"], keep="last")
    ```

The program is in [Last laboratory value on treatment](../examples/lab-last-value.md).

Do not use `per_subject={"AVISITN": "highest"}` for this. A condition in `rows` on another variable, here the value, is
applied first. So the table would count a low value at any visit: for potassium below 3.6 mmol/L 5 and 6 subjects, not 2
and 2.

### One rate for each period

Tables 23 to 28 show a controlled period and its open-label extension. Make a data set with one row for each
subject and period, with the days at risk in this period, and write `crossover=True` in `ts.subject_data`, with
the period in `by`. To print the rate with its confidence interval, use
`stats="{n} ({rate:.1f}) [{rate ci:.1f}]"` in `add_rate`. We have no example data with an extension, so [Rates in two
periods](../examples/adverse-events-rate-periods.md) uses the first 84 days as the controlled period.

## What the package does not do

- **Sort by the risk difference.** `sort` takes the frequency or a column header. [By risk
  difference](../examples/adverse-events-risk-difference.md) makes the table twice: once for the order, and
  once to print.
- **Keep the rows above a rate.** `at_least` in `add_rate` looks at subjects and percentages. For "incidence rate
  of at least X" (Tables 26 to 28), take the terms from `.numbers` first, then filter the events.
- **Put the mean at each visit beside the mean change and the difference**, as in Table 35. The mean change and the
  difference stand side by side, and the mean needs a table of its own.
- **Draw a regression line in a shift plot** (Figures 15 and 22).
  [`plot.scatter`](../reference/plot/scatter.md) with `fit="linear"` draws one for each treatment.

## Sources

- FDA, Center for Drug Evaluation and Research: [Standard Safety Tables and Figures: Integrated
  Guide](https://www.fda.gov/media/187065/download), version 2.0, April 2025.
- pharmaverse: [cardinal](https://pharmaverse.github.io/cardinal/), a catalog of tables, listings and figures.
