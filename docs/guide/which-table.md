# Which table do I need?

This page leads from the table that you want to the words that make it. Find your table in the list, copy the
short program, and replace the variables with your own. Below the programs stand the common
tables and figures of a clinical trial and of a journal article, each with a link to its example.

For the layouts of the safety tables that FDA reviewers use, see [Tables of the FDA safety
guide](fda-tables.md). The PHUSE papers show more safety tables and figures, and comment on each one: see [Displays of
the PHUSE papers](phuse-displays.md).

To check your data first, see [Get to know your data](first-look.md) and [Check study
data](check-data.md).

## From the table to the words

Every table starts with the people, `ts.subject_data(...)`, or with a single data set, `ts.table(...)`. Then each
step adds rows:

| You want to show | Words | Program | Guide |
|---|---|---|---|
| Age, weight, a score: numbers | `add_summary` | [Describe the people](#describe-the-people) | [Table 1](table-1.md) |
| Sex, race, a response: categories | `add_count` | [Describe the people](#describe-the-people) | [Describe data](describe.md) |
| Adverse events, medications, diagnoses | `table(events)`, `add_count` | [Count events](#count-events) | [Events](events.md) |
| The highest grade of each subject | `per_subject` | [Count the highest grade](#count-the-highest-grade) | [Highest grade](events.md#show-the-highest-grade) |
| Events per 100 patient-years | `add_rate` | [Adjust for exposure](#adjust-for-exposure) | [Exposure](events.md#adjust-for-exposure-time) |
| Values at each visit | `row_groups`, `add_summary` | [Summarize visits](#summarize-visits) | [Values over time](over-time.md) |
| Baseline against a later result | `columns`, `add_count` | [Show a shift](#show-a-shift) | [Shift tables](shift.md) |
| A difference and a p-value | `add_comparison` | [Compare treatments](#compare-treatments) | [Comparisons](compare.md) |
| Time to death or to another event | `add_survival` | [Analyze the time to an event](#analyze-the-time-to-an-event) | [Survival](survival.md) |
| The effect in men, in women, in each stage | `subgroups` | [Show subgroups](#show-subgroups) | [Subgroups](subgroups.md) |
| Odds ratios or slopes of a model | `add_model` | [Fit a model](#fit-a-model) | [Models](models.md) |
| Several of these in one table | `label`, `ts.concat` | [One line above several steps](combine.md#put-one-line-above-several-steps) | [Several blocks](combine.md) |
| Numbers that you calculated elsewhere | `add_numbers` | [Print your own numbers](#print-your-own-numbers-or-a-listing) | [Numbers](numbers.md) |
| A list with one row for each record | `safety.listing` | [Print a listing](#print-your-own-numbers-or-a-listing) | [Listing](../examples/listing.md) |

At the end of the chain, `.title(...)` adds a title and `.save(...)` writes the files: [Save to PDF, Word, RTF
and Excel](files.md).

## One short program for each kind

All programs of this section use these data:

```python
import pandas as pd
import tabreport as tr
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")  # one row for each subject
adae = pd.read_csv("data/adae.csv")  # one row for each adverse event
adlb = pd.read_csv("data/adlb.csv")  # one row for each laboratory result

safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={"AEDECOD": "Preferred term", "AVISIT": "Visit"},
)
```

Polars works the same: write `import polars as pl` and `pl.read_csv`. Where the programs differ, you
see two tabs.

### Describe the people

```python
(
    safety.table(labels={"AGE": "Age (years)", "SEX": "Sex"})
    .add_summary("AGE")
    .add_count("SEX")
)
```

### Count events

```python
(
    safety.table(adae, where={"TRTEMFL": "Y"})
    .add_count(rows="Any adverse event")
    .add_count("AEDECOD", at_least="12%", sort="frequency")
)
```

### Count the highest grade

```python
(
    safety.table(
        adae,
        where={"TRTEMFL": "Y"},
        per_subject={"AESEV": ["MILD", "MODERATE", "SEVERE"]},
        levels={"AESEV": {"Mild": "MILD", "Moderate": "MODERATE", "Severe": "SEVERE"}},
        labels={"AESEV": "Highest severity"},
    )
    .add_count("AESEV")
)
```

### Adjust for exposure

```python
(
    safety.table(adae, where={"TRTEMFL": "Y"})
    .add_rate(
        "AEDECOD",
        count="subjects",
        time="TRTDURD",
        time_unit="days",
        until="ASTDY",
        at_least="15%",
    )
)
```

### Summarize visits

```python
(
    safety.table(
        adlb,
        where={"PARAMCD": "ALT"},
        row_groups="AVISIT",
        levels={"AVISIT": "AVISITN"},
        labels={"AVAL": "ALT (U/L)"},
    )
    .add_summary("AVAL", stats=["n", "mean (sd)"])
)
```

### Show a shift

```python
order = {"Low": "LOW", "Normal": "NORMAL", "High": "HIGH"}
(
    safety.table(
        adlb,
        where={"PARAMCD": "ALT", "AVISIT": "Week 8"},
        columns=["TRT01A", "ANRIND"],
        levels={"BNRIND": order, "ANRIND": order},
        labels={"BNRIND": "Baseline"},
    )
    .add_count("BNRIND")
)
```

### Compare treatments

```python
(
    safety.table(labels={"WEIGHTBL": "Weight (kg)"})
    .add_summary("WEIGHTBL", stats="mean (sd)")
    .add_comparison("difference (ci)", "p-value", reference="Placebo", groups="Xanomeline High Dose")
)
```

### Analyze the time to an event

These data have one row for each patient with lung cancer, so the table starts with `ts.table`:

```python
lung = pd.read_csv("data/lung.csv")
(
    ts.table(lung, id="patient", columns="sex", labels={"days": "Survival (months)"})
    .add_survival(
        time="days",
        time_unit="days",
        display_unit="months",
        event={"died": 1},
        times=[6, 12],
    )
    .add_comparison("hazard ratio (ci)", "p-value", reference="Men")
)
```

### Show subgroups

```python
cancer = pd.read_csv("data/cancer_adsl.csv")
efficacy = ts.subject_data(
    cancer,
    id="USUBJID",
    by="TRT01P",
    where={"ITTFL": "Y"},
    levels={"TRT01P": ["Chemotherapy", "New drug"]},
)
(
    efficacy.table(
        subgroups=["SEX", "STAGE"], labels={"SEX": "Sex", "STAGE": "Stage"}
    )
    .add_count(rows="Response", where={"BOR": ["CR", "PR"]}, stats="n/N (%)")
    .add_comparison("difference (ci)", reference="Chemotherapy")
)
```

### Fit a model

```python
births = pd.read_csv("data/births.csv")
(
    ts.table(
        births,
        id="mother",
        labels={"mother_weight": "Weight of the mother (lb)", "smokes": "Smokes"},
    )
    .add_model(
        "logistic",
        event={"low_weight": "yes"},
        predictors=["mother_weight", "smokes"],
        reference={"smokes": "no"},
    )
)
```

### Print your own numbers, or a listing

A listing has one line for each record. [`.listing()`](../reference/subject_data.md#listing-the-records-themselves) joins
the records with the subjects, so the treatment is there too:

```python
safety.listing(
    adae,
    columns=["USUBJID", "AEDECOD", "ASTDY"],
    where={"AESER": "Y"},
    row_groups="TRT01A",
    labels={"USUBJID": "Subject", "AEDECOD": "Adverse event", "ASTDY": "First day"},
)
```

`pages` starts a page for each treatment that has such a record. The variable in braces prints its value in the title:

```python
safety.listing(
    adae,
    columns=["USUBJID", "AEDECOD", "ASTDY"],
    where={"AESER": "Y"},
    pages="TRT01A",
    labels={"USUBJID": "Subject", "AEDECOD": "Adverse event", "ASTDY": "First day"},
).title("Serious adverse events", "Treatment: {TRT01A}")
```

A list inside `columns` is one column. Its variables stand below each other, `["AEBODSYS", "AEDECOD"]`: [adverse events
with several variables in one column](../examples/adverse-events-listing.md).

`tr.Report` prints a data frame as it is, such as numbers from another program:

```python
found = pd.DataFrame({"Model": ["Logistic", "Cox"], "Estimate": ["0.71", "0.65"]})
tr.Report(found)
```

For numbers with a treatment in each column: [Print numbers that you calculated
elsewhere](numbers.md#print-numbers-that-you-calculated-elsewhere).

## Terms

| Term | Meaning |
|---|---|
| Analysis population | The subjects included in a table. Select them with `where` |
| Safety population | All subjects who received the study treatment, grouped by the treatment they actually received |
| Efficacy population | The subjects defined in the analysis plan for the efficacy analysis, usually grouped by planned treatment |
| Baseline | The last value before the first dose |
| ADaM | The CDISC standard for analysis data sets: `adsl` has one row per subject, `adae` one row per adverse event |

## Common tables

### Tables of a clinical trial

The [examples](../examples/index.md) are arranged in similar groups. Each has its program and its PDF, Word, RTF
and Excel file. The last column names the most important words of the program. `tr` is the package `tabreport`,
which lays out a table on pages.

| Group | Table | Data set | Words |
|---|---|---|---|
| Study population | [Analysis populations](../examples/populations.md) | `adsl` | `add_count` |
| | [Enrollment by country and site](../examples/enrolment.md) | `adsl` | `add_count` |
| | [Demographics](../examples/demographics.md) | `adsl` | `add_summary`, `add_count` |
| | [Frequencies and cumulative percentages](../examples/frequency.md) | `adsl` | `add_count` |
| | [Medical history](../examples/medical-history.md) | `admh` | `add_count` |
| | [Disposition](../examples/disposition.md): completion and reasons for discontinuation | `adsl` | `add_count` |
| | [Disposition with detailed reasons](../examples/disposition-reasons.md) | `adds` | `add_count` |
| | [Disposition with the reasons in groups](../examples/disposition-groups.md) | `adsl` | `add_count` |
| | [Disposition in each study period](../examples/disposition-periods.md) | `adds` | `add_count`, `row_groups` |
| | [Discontinuation of the treatment and of the trial](../examples/disposition-treatment-trial.md) | `adds` | `add_count`, `ts.concat` |
| | [Listing of patients who stopped for an unclear reason](../examples/disposition-listing.md) | `adds` | `tr.Report` |
| | [Visits attended](../examples/visits.md) | `adlb` | `add_count`, `row_groups` |
| | [Inclusion and exclusion criteria not met](../examples/criteria.md) | `adscreen` and `adie` | `add_count`, `row_groups` |
| | [Protocol deviations](../examples/deviations.md) | `addv` | `add_count` |
| | [Reasons for exclusion from a population](../examples/populations-reasons.md) | `adexcl` | `add_count` |
| | [Questionnaires completed](../examples/questionnaires.md) | `adcoa` | `add_summary`, `add_count`, `per_subject`, `row_groups` |
| | [Tobacco, alcohol and caffeine](../examples/substance-use.md) | `adsu` | `add_summary`, `add_count` |
| Exposure and medications | [Extent of exposure](../examples/exposure.md) | `adsl` or `adex` | `add_summary`, `add_count` |
| | [Duration of treatment and patient-years](../examples/exposure-patient-years.md) | `adsl` or `adex` | `add_summary`, `add_count` |
| | [Dose, duration and patient-years](../examples/exposure-dose.md) | your own data | `add_summary`, `add_count` |
| | [Cycles and dose intensity](../examples/exposure-cycles.md) | `adex` | `add_summary`, `add_count` |
| | [Dose delays, interruptions and reductions](../examples/exposure-changes.md) | `adex` | `add_summary`, `add_count` |
| | [Vaccine doses received](../examples/exposure-vaccine.md) | your own data | `add_count` |
| | [Concomitant medications](../examples/medications.md) | `adcm` | `add_count` |
| | [Concomitant medications by name](../examples/medications-name.md) | `adcm` | `add_count` |
| Efficacy | [Best overall response](../examples/response.md) | `adrs` | `add_count`, `add_comparison` |
| | [Overall survival](../examples/survival-trial.md) | `adtte` | `add_survival`, `add_comparison` |
| | [Progression-free survival at fixed times](../examples/survival-time-points.md) | `adtte` | `add_survival`, `add_comparison` |
| | [One page for each subgroup](../examples/survival-stage.md) | `adtte` | `add_survival`, `pages` |
| | [Response in several subgroups](../examples/response-subgroups.md) | `adsl` or `adrs` | `add_count`, `subgroups` |
| | [Response by dose, one page for each line of therapy](../examples/response-dose.md) | `adsl` or `adrs` | `add_count`, `pages` |
| | [Change from baseline](../examples/ancova.md) | `adqs` or similar | `add_summary`, `add_comparison` |
| | [Change from baseline by visit, with adjusted means (ANCOVA)](../examples/ancova-visits.md) | `adqs` or similar | `add_summary`, `add_comparison`, `row_groups` |
| | [Intercurrent events](../examples/intercurrent-events.md) | `adice` | `add_summary`, `add_count`, `per_subject`, `row_groups` |
| | [Intercurrent events up to each visit](../examples/intercurrent-events-visits.md) | `adice` | `add_count`, `pages` |
| Adverse events | [Adverse events: overview](../examples/adverse-events-overview.md) | `adae` | `add_count` |
| | [Overview with serious events in their own block](../examples/adverse-events-overview-serious.md) | `adae` | `add_count` |
| | [Overview with risk differences](../examples/adverse-events-overview-difference.md) | `adae` | `add_count`, `add_comparison`, `per_subject`, `ts.concat` |
| | [Serious events: subjects, events, related and fatal](../examples/serious-adverse-events.md) | `adae` | `add_count`, `row_groups`, `ts.concat` |
| | [One event of interest: characteristics and outcome](../examples/adverse-events-of-interest.md) | `adae` | `add_count`, `per_subject` |
| | [Events of special interest with confidence intervals](../examples/adverse-events-special-interest.md) | `adae` | `add_count` |
| | [One event of interest with risk differences](../examples/adverse-events-interest-difference.md) | `adae` | `add_count`, `add_comparison`, `per_subject` |
| | [Events of a query, narrow and broad terms](../examples/adverse-events-query.md) | `adae` | `add_count`, `add_comparison`, `row_groups` |
| | [Narrow and broad terms beside each other](../examples/adverse-events-narrow-broad.md) | `adae` | `add_count`, `add_comparison`, `per_subject` |
| | [Groups of similar terms](../examples/adverse-events-topics.md) | `adae` | `add_count`, `add_comparison` |
| | [By system organ class and preferred term](../examples/adverse-events-class-term.md) | `adae` | `add_count` |
| | [With a row for any event in each class](../examples/adverse-events-any-event.md) | `adae` | `add_count` |
| | [Subjects and events in separate rows](../examples/adverse-events-rows.md) | `adae` | `add_count`, `row_groups` |
| | [By descending frequency](../examples/adverse-events-descending.md) | `adae` | `add_count` |
| | [By risk difference, the largest first](../examples/adverse-events-risk-difference.md) | `adae` | `add_count`, `add_comparison` |
| | [More frequent than with placebo](../examples/adverse-events-more-frequent.md) | `adae` | `add_count`, `add_comparison` |
| | [Each dose and all doses together, compared with placebo](../examples/adverse-events-pooled-doses.md) | `adae` | `add_count`, `add_comparison` |
| | [Several studies, risk difference by study](../examples/adverse-events-strata.md) | `adae` | `add_count`, `add_comparison` |
| | [Number of events per patient, for each term](../examples/adverse-events-how-often-term.md) | `adae` | `add_count`, `per_subject` |
| | [By maximum severity](../examples/adverse-events-severity.md) | `adae` | `add_count`, `per_subject` |
| | [One column for each severity, one page for each treatment](../examples/adverse-events-severity-class.md) | `adae` | `add_count`, `pages`, `per_subject` |
| | [By grade group](../examples/adverse-events-grade.md) | `adae` | `add_count`, `per_subject` |
| | [One column for each grade](../examples/adverse-events-grade-columns.md) | `adae` | `add_count`, `pages`, `per_subject` |
| | [After each dose](../examples/adverse-events-dose.md) | your own data | `add_count`, `row_groups` |
| | [Dose-limiting toxicities](../examples/dose-limiting-toxicity.md) | `adae` | `add_count` |
| | [Application site events, counted as events](../examples/application-site-events.md) | `adae` | `add_summary`, `add_count` |
| | [Per 100 patient-years](../examples/adverse-events-exposure.md) | `adae` | `add_rate` |
| | [Per 100 patient-years, by highest grade](../examples/adverse-events-exposure-grade.md) | `adae` | `add_rate`, `per_subject` |
| | [Per 100 patient-years, with rate differences](../examples/adverse-events-rate-difference.md) | `adae` | `add_rate`, `add_comparison` |
| | [Rate of all events, with rate differences](../examples/adverse-events-event-rate-difference.md) | `adae` | `add_rate`, `add_comparison` |
| | [Rates in the controlled period and at any time](../examples/adverse-events-rate-periods.md) | `adae` | `add_rate` |
| | [In blocks of time](../examples/adverse-events-time-blocks.md) | `adae` | `add_count` |
| | [By age group](../examples/adverse-events-age.md) | `adae` | `add_count` |
| | [Overview by age, in columns](../examples/adverse-events-age-columns.md) | `adae` | `add_count` |
| | [By sex, age, race and ethnicity](../examples/adverse-events-demographics.md) | `adae` | `add_count`, `subgroups` |
| | [Deaths](../examples/deaths.md) | `adsl` | `add_count` |
| | [Deaths by time and cause, with risk differences](../examples/deaths-compared.md) | `adsl` and `adae` | `add_count`, `add_comparison`, `ts.concat` |
| | [Deaths with the numbers of the subjects](../examples/deaths-subjects.md) | `adae` | `tr.Report` |
| | [Listing of deaths](../examples/deaths-listing.md) | `adsl` | `tr.Report` |
| | [Listing of adverse events](../examples/listing.md) | `adae` | `safety.listing` |
| | [Adverse events with several variables in one column](../examples/adverse-events-listing.md) | `adae` | `columns=[["AEBODSYS", "AEDECOD"], ...]` |
| | [Profile of a patient on each page](../examples/patient-listing.md) | `admh`, `adcm`, `adae` | `pages`, `row_groups` |
| Vaccines and injections | [Vaccine reactions by highest grade](../examples/reactions-grade.md) | your own data | `add_count`, `per_subject`, `row_groups` |
| | [Any reaction after vaccination](../examples/reactions-any.md) | your own data | `add_count`, `per_subject` |
| | [Fever, by temperature](../examples/reactions-fever.md) | your own data | `add_count`, `per_subject`, `row_groups` |
| | [Duration of reactions](../examples/reactions-duration.md) | your own data | `add_summary`, `row_groups` |
| | [Diary cards: returned and complete](../examples/diary.md) | your own data | `add_summary`, `add_count`, `row_groups` |
| | [Diary cards: entries on each day](../examples/diary-days.md) | your own data | `add_count`, `per_subject`, `row_groups` |
| | [Diary cards: entries made by the staff](../examples/diary-staff.md) | your own data | `add_count` |
| | [Injection site events: injections and events](../examples/injection-events.md) | your own data | `add_summary`, `add_count`, `per_subject`, `ts.concat` |
| | [Injection site events: size and effect](../examples/injection-size.md) | your own data | `add_summary`, `add_count` |
| | [Injection site events: each subject](../examples/injection-subjects.md) | your own data | `add_summary`, `add_count`, `per_subject`, `ts.concat` |
| | [Injection site events at each visit](../examples/injection-visits.md) | your own data | `add_count`, `per_subject`, `row_groups` |
| Laboratory | [Laboratory values by visit](../examples/lab-by-visit.md) | `adlb` | `add_summary`, `row_groups` |
| | [Change beside the value](../examples/lab-change-beside.md) | `adlb` | `variables_in_columns=True` |
| | [Laboratory shift table](../examples/lab-shift.md) | `adlb` | `add_count`, `per_subject`, `row_groups` |
| | [Shift at each visit](../examples/lab-shift-visits.md) | `adlb` | `add_count`, `pages`, `row_groups` |
| | [Shift with a row for missing values](../examples/lab-shift-missing.md) | `adlb` | `add_count`, `row_groups` |
| | [Change to low, normal or high](../examples/lab-change-range.md) | `adlb` | `add_count`, `row_groups` |
| | [Increase of the grade](../examples/lab-grade-increase.md) | `adlbgr` | `add_count`, `row_groups` |
| | [Shift table by toxicity grade](../examples/lab-shift-grade.md) | `adlb` with grades | `add_count`, `pages`, `row_groups` |
| | [Grade at each visit](../examples/lab-grade-visit.md) | `adlb` with grades | `add_count`, `row_groups`, `pages` |
| | [Worst grade](../examples/lab-grade.md) | `adlb` with grades | `add_count`, `per_subject`, `row_groups` |
| | [Worst grade, grades in columns](../examples/lab-grade-columns.md) | `adlbgr` | `add_count`, `pages`, `per_subject`, `row_groups` |
| | [Marked abnormalities](../examples/lab-marked.md) | `adlb` with limits | `add_count`, `row_groups` |
| | [Values beyond three levels](../examples/lab-levels.md) | `adlb` | `add_count`, `add_comparison` |
| | [Last value on treatment, beyond the limits](../examples/lab-last-value.md) | `adlb` | `add_count`, `add_comparison` |
| | [Low or high, by group of tests](../examples/lab-low-high.md) | `adlb` | `add_count`, `row_groups` |
| | [Values that became low or high, all tests](../examples/lab-new-abnormal.md) | `adlb` | `add_count`, `add_comparison`, `row_groups` |
| | [Highest and lowest values, compared with placebo](../examples/lab-highest-lowest.md) | `adlb` | `add_summary`, `add_comparison`, `row_groups` |
| | [One page for one test: figure, shift table and percentage](../examples/lab-one-page.md) | `adlb` | `tr.one_page`, `ts.plot.shift`, `add_count` |
| | [Listing of high laboratory values](../examples/lab-listing.md) | `adlb` | `tr.Report` |
| | [Liver tests over time, with flags beside the values](../examples/liver-listing.md) | `adlbhy` | `safety.listing` |
| | [Liver findings: events, tests, or both](../examples/liver-overview.md) | `adae` and `adlbhy` | `add_count`, `add_comparison` |
| | [Liver tests: shift between multiples of the upper limit](../examples/liver-shift.md) | `adlb` | `add_count`, `levels` |
| | [Liver tests by quadrant](../examples/liver-quadrants.md) | `adlb` | `add_count` |
| | [Urinalysis: increase from baseline](../examples/urinalysis.md) | `adur` | `add_count` |
| | [Liver events](../examples/liver-events.md) | `adliver` | `add_count`, `ts.concat` |
| | [Liver biopsy and imaging](../examples/liver-biopsy.md) | `adliver` | `add_summary`, `add_count`, `ts.concat` |
| | [Treatment started again after a liver event](../examples/liver-restart.md) | `adliver` | `add_count` |
| | [Times around a restart](../examples/liver-restart-times.md) | `adliver` | `add_summary`, `add_count` |
| Vital signs, ECG, pharmacokinetics | [Vital signs](../examples/vital-below.md) | `advs` | `add_summary`, `row_groups` |
| | [Categories of the change, treatments below each other](../examples/vital-change-rows.md) | `advs` | `add_count`, `row_groups` |
| | [Blood pressure: highest value by category, and low values](../examples/vital-blood-pressure.md) | `advs` | `add_count`, `add_comparison` |
| | [ECG: QTc interval](../examples/ecg.md) | `adeg` | `add_count`, `row_groups` |
| | [ECG: new values above the limits, by visit](../examples/ecg-limits-visits.md) | `adeg` | `add_count`, `add_comparison`, `row_groups` |
| | [Statistics in columns, treatments below each other](../examples/vital-statistics.md) | `advs` | `add_summary`, `row_groups` |
| | [ECG: categories of the value and of the increase](../examples/ecg-categories.md) | `adeg` | `add_count`, `row_groups` |
| | [ECG: categories of the increase, treatments below each other](../examples/ecg-increase-rows.md) | `adeg` | `add_count`, `row_groups` |
| | [ECG findings by visit](../examples/ecg-findings.md) | `adeg` | `add_count`, `row_groups` |
| | [ECG: difference from placebo at each visit](../examples/ecg-difference.md) | `adeg` | `add_model` |
| | [ECG listing with a flag for each limit](../examples/ecg-listing.md) | `adeg` | `tr.Report` |
| | [Concentrations of each subject](../examples/concentration-subjects.md) | `adpc` | `tr.Report`, `add_summary`, `row_groups` |
| | [Concentrations: all statistics beside each other](../examples/concentration-statistics.md) | `adpc` | `add_summary`, `row_groups` |
| | [Drug concentration over two days](../examples/figure-concentration.md) | `twodoses` | `ts.plot.concentration` |
| | [Mean concentration, linear and logarithmic](../examples/figure-concentration-log.md) | `adpc` | `ts.plot.concentration`, `ts.plot.combine` |
| | [Drug concentration of each subject, with the mean](../examples/figure-concentration-subjects.md) | `twodoses` | `ts.plot.lines` |
| | [Concentration, one page for each subject](../examples/figure-concentration-each.md) | `twodoses` | `ts.plot.lines`, `ts.plot.combine` |
| | [Pharmacokinetic parameters](../examples/concentration.md) | `adpp` | `add_summary`, `row_groups` |
| | [Pharmacokinetic parameters: all statistics](../examples/pk-parameters.md) | `adpp` | `add_summary`, `row_groups` |
| | [Pharmacokinetic parameters: each subject, parameters in columns](../examples/pk-parameters-subjects.md) | `adpp` | `tr.Report`, `add_summary` |
| | [Groups compared with a ratio](../examples/pk-cohorts.md) | your own data | `add_summary`, `add_comparison`, `row_groups` |
| | [Dose proportionality](../examples/dose-proportionality.md) | your own data | `add_model` |
| | [Food effect](../examples/food-effect.md) | your own data | `add_model`, `ts.concat` |
| | [Crossover trial: ratio of geometric means](../examples/crossover.md) | `adpp` | `add_model` |

The CDISC standard for collected data (SDTM) assigns most observations to three classes:

| Class | Content | Tables above |
|---|---|---|
| Interventions | Treatments that the subject took or received | Exposure and medications |
| Events | Planned and unplanned occurrences during or before the study | Adverse events, medical history, disposition, deviations |
| Findings | Results of measurements, tests and questionnaires | Laboratory, vital signs, ECG, pharmacokinetics |

Study population and efficacy are sections of the study report, not classes of the data.

### Define the analysis populations first

Make one `subject_data` for each population and give it a clear name:

```python
arms = ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]
safety = ts.subject_data(
    adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"}, levels={"TRT01A": arms}
)
efficacy = ts.subject_data(
    adsl, id="USUBJID", by="TRT01P", where={"EFFFL": "Y"}, levels={"TRT01P": arms}
)
```

| Table | Start with |
|---|---|
| Adverse events, laboratory, vital signs, exposure | `safety.table(...)` |
| Response, survival, change of a score | `efficacy.table(...)` |

The column headers show the size of each group. The efficacy population is smaller than the safety
population:

```python
efficacy.table(labels={"AGE": "Age (years)"}).add_summary("AGE", stats="mean (sd)")
```

### Tables of an article

Most journals ask authors to follow a reporting guideline: CONSORT for randomized trials, STROBE for
observational studies. Both start with the participants, then the results.

| Section | Content | Table | Words |
|---|---|---|---|
| Participants | Characteristics at baseline, the usual Table 1 | [Baseline characteristics](../examples/table-one.md) | `add_summary`, `add_count`, `add_comparison` |
| | With the levels and the missing values in columns | [Table 1 of a published article](../examples/table-one-article.md) | `add_summary`, `add_count`, `add_missing`, `row_labels` |
| | By group, with missing values, tests and standardized differences | [Table 1 by group](../examples/table-one-by-group.md) | `add_all`, `add_missing`, `add_comparison` |
| | The same table in a journal layout | [Table 1 in a journal layout](../examples/table-one-journal.md) | `add_summary`, `add_count`, `add_comparison`, `theme` |
| | Balance between randomized groups | [Standardized differences](../examples/table-one-balance.md) | `add_summary`, `add_count`, `add_comparison` |
| | With all participants in a column, medians and p-values | [Characteristics of two treatment groups](../examples/trial-characteristics.md) | `add_summary`, `add_count`, `add_comparison` |
| | A few rows of the data, as they are | [First rows of the data](../examples/first-rows.md) | `tr.Report`, `cells`, `theme` |
| Comparing groups | Mean ± SD of several groups | [Means of three groups](../examples/means-groups.md) | `add_summary`, `add_comparison` |
| | Means at several times, with a p-value for each | [Means of four groups on several days](../examples/means-by-day.md) | `add_summary`, `add_comparison`, `row_groups` |
| | Differences with their confidence intervals | [Difference between two treatments](../examples/trial-difference.md) | `add_comparison` |
| | Two variables against each other | [Cross table of two variables](../examples/trial-cross.md) | `add_count`, `add_comparison` |
| | Frequency of the outcome by characteristic | [With and without the outcome](../examples/by-outcome.md) | `add_summary`, `add_count`, `add_comparison` |
| | Measurements before and after treatment | [Before and after therapy](../examples/before-after.md) | `add_summary`, `add_comparison` |
| | Correlation between measurements | [Correlation matrix](../examples/correlations.md) | `ts.correlations` |
| | Measurements at several times | [Body weight over time](../examples/growth.md) | `add_summary`, `row_groups` |
| | Number of participants with an event | [Injuries by sport](../examples/injuries.md) | `add_count` |
| | Adverse events by treatment | [Adverse events compared with placebo](../examples/adverse-events-difference.md) | `add_count`, `add_comparison` |
| | Treatment effect in subgroups | [Survival by subgroup](../examples/subgroups.md) | `add_survival`, `add_comparison`, `subgroups` |
| Regression | Predictors of a binary outcome | [Logistic regression](../examples/factors-yes-no.md) | `add_model` |
| | Crude beside adjusted, with the intervals of R | [Predictors of tumor response](../examples/trial-response.md) | `add_model` |
| | Several models in one table | [Three linear models beside each other](../examples/models-beside.md) | `add_model` |
| Survival | Time to an event | [Survival by sex](../examples/survival-article.md) | `add_survival`, `add_comparison` |
| | Survival at some times, by treatment | [Survival at 12 and 24 months](../examples/trial-survival.md) | `add_survival`, `add_comparison` |
| | Predictors of survival | [Predictors of death](../examples/factors-survival.md) | `add_model` |
| Diagnosis | Accuracy of a diagnostic test | [Sensitivity and specificity](../examples/diagnosis.md) | `add_numbers` |
| Reviews | One row per study | [Studies in a review](../examples/review-studies.md) | `add_numbers` |

Data for an article seldom have an `adsl` file or a `SAFFL` variable. Use the names of your own
variables, for example `ts.table(patients, id="patient", columns="group").add_summary("age")`. If each row is one
person and there is no variable with a number for the person, write `one_row_per_subject=True`.

The rows need not be persons: see [Pizza sales by size](../examples/sales.md) and [Cars by
country](../examples/cars.md).

## Common figures

### Figures of a clinical trial

| Group | Content | Figure | Function |
|---|---|---|---|
| Subjects and efficacy | Subjects screened, randomized and analyzed | [Patient flow](../examples/figure-flow.md) | `ts.plot.flow` |
| | Survival over time | [Kaplan-Meier curves](../examples/figure-survival.md) | `ts.plot.survival` |
| | Hazard in intervals of time | [Hazard](../reference/plot/hazard.md) | `ts.plot.hazard` |
| | Treatment effect in each subgroup | [Forest plot](../examples/figure-forest.md) | `ts.plot.forest` |
| | Best change in tumor size of each subject | [Waterfall](../examples/figure-waterfall.md) | `ts.plot.waterfall` |
| | Time on treatment of each subject | [Swimmer](../examples/figure-swimmer.md) | `ts.plot.swimmer` |
| | Change over time in each subject | [Spider](../examples/figure-spider.md) | `ts.plot.spider` |
| | Percent of subjects in each state over time | [States over time](../reference/plot/states.md) | `ts.plot.states` |
| | Distribution of the change from baseline | [Cumulative distribution](../examples/figure-ecdf.md) | `ts.plot.ecdf` |
| Adverse events | Percentages and difference from placebo | [Dot plot](../examples/figure-dots.md) | `ts.plot.dots` |
| | Time to discontinuation due to an adverse event | [Cumulative incidence](../examples/figure-incidence.md) | `ts.plot.cumulative_incidence` |
| | Time to the first event of one kind | [Time to onset](../examples/figure-onset.md) | `ts.plot.survival` |
| | Start and length of an event in each patient | [Start and length of events](../examples/figure-event-duration.md) | `ts.plot.swimmer` |
| | Many events in several groups | [Heat map](../examples/figure-heatmap.md) | `ts.plot.heatmap` |
| | Profile of adverse events of each group | [Radar plot](../reference/plot/radar.md) | `ts.plot.radar` |
| | Overlap of two events | [Venn diagram](../examples/figure-venn.md) | `ts.plot.venn` |
| | Events that occur together | [UpSet plot](../examples/figure-upset.md) | `ts.plot.upset` |
| | Adverse events of one subject | [Timeline](../examples/figure-timeline.md) | `ts.plot.timeline` |
| | Laboratory values and events of one subject | [Patient profile](../examples/figure-profile.md) | `ts.plot.profile` |
| | Liver tests and adverse events of one subject | [Liver profile](../examples/figure-profile-liver.md) | `ts.plot.profile` |
| Laboratory and vital signs | Baseline against the highest value | [Shift plot](../examples/figure-shift.md) | `ts.plot.shift` |
| | The same, with a panel for each treatment | [Shift plot in panels](../examples/figure-shift-panels.md) | `ts.plot.shift` |
| | Potential drug-induced liver injury | [Hy's law](../examples/figure-liver.md) | `ts.plot.hys_law` |
| | Patients on treatment with and without a result | [Available results](../examples/figure-lab-available.md) | `ts.plot.bars` |
| | Mean change at each visit | [Mean change](../examples/figure-means.md) | `ts.plot.means` |
| | Spread of the values at each visit | [Box plot](../examples/figure-boxplot.md) | `ts.plot.boxplot` |
| | Spread, with the values outside the normal range | [Box plot with limits](../examples/figure-boxplot-limits.md) | `ts.plot.boxplot` |
| | Spread and means below each other | [Box plot above the means](../examples/figure-boxplot-means.md) | `ts.plot.boxplot`, `ts.plot.means` |
| | Baseline, last value and change | [Baseline, last value, change](../examples/figure-boxplot-endpoint.md) | `ts.plot.boxplot`, `ts.plot.combine` |
| | Adjusted difference from placebo at each visit | [ECG difference](../examples/figure-ecg-difference.md) | `add_model`, `ts.plot.Figure` |
| | A figure and a table on one page | [Figure with a table](../examples/figure-with-table.md) | `tr.one_page` |

### Figures of an article

| Content | Figure | Function |
|---|---|---|
| Participants screened, enrolled and followed up | [Participant flow](../examples/figure-flow-article.md) | `ts.plot.flow` |
| Correlation of two measurements | [Scatter plot](../examples/figure-scatter.md) | `ts.plot.scatter` |
| Correlation of several measurements | [Scatter plots of all pairs](../reference/plot/pairs.md) | `ts.plot.pairs` |
| Predictors of the outcome | [Odds ratios of a model](../examples/figure-odds.md) | `ts.plot.forest` |
| Time to an event | [Survival curves](../examples/figure-survival-article.md) | `ts.plot.survival` |
| Accuracy of a diagnostic test | [ROC curves](../examples/figure-roc.md) | `ts.plot.roc` |
| Agreement of two devices | [Bland-Altman plot](../examples/figure-agreement.md) | `ts.plot.bland_altman` |
| Results of the studies in a review | [Forest plot of a review](../examples/figure-review.md) | `ts.plot.forest` |

[All figures](../reference/plot/index.md)

## Page layout

These examples change the page layout, not the results:

| Layout | Example |
|---|---|
| Study name and page number in the header or footer | [Page header and footer](../examples/page-header.md) |
| Page by: one page per laboratory test, in one document | [One page for each](../examples/one-page-each.md) |
| Many columns | [A wide table](../examples/wide-table.md) |
| A table when nobody had an event | [No events](../examples/no-data.md) |
| Several outputs in one file | [Several tables in one file](../examples/several-outputs.md) |
| Your own footnotes and symbols | [Footnotes and symbols](../examples/footnotes.md) |
| High values highlighted | [Colored cells](../examples/coloured-cells.md) |
| Fonts, colors and borders | [Fonts, colors and borders](../examples/fonts-borders.md) |

## Sources

- Clinical trials: the [CDISC SDTM Implementation
  Guide](https://www.cdisc.org/standards/foundational/sdtmig), and [ICH
  E3](https://database.ich.org/sites/default/files/E3_Guideline.pdf) for the study report. E3 places
  the tables in sections 14.1 (demographic data), 14.2 (efficacy) and 14.3 (safety), and the table
  numbers of the examples follow this scheme.
- Safety tables: [Standard Safety Tables and Figures: Integrated
  Guide](https://www.fda.gov/media/187065/download), version 2.0, April 2025, written by the FDA for its
  reviewers, and the [cardinal](https://pharmaverse.github.io/cardinal/) catalog, which makes many of these
  tables in R. [Tables of the FDA safety guide](fda-tables.md) lists them with our examples.
- Safety displays: nine papers of a working group of [PHUSE](https://phuse.global/working-groups/deliverables), 2013 to
  2025. [Displays of the PHUSE papers](phuse-displays.md) lists them with our examples.
- Articles: [CONSORT 2025](https://www.equator-network.org/reporting-guidelines/consort/) and
  [STROBE](https://www.strobe-statement.org/).
