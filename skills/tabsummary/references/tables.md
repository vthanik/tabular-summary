# Programs for the usual tables

Each program uses these data and subjects. Replace the files and the variables with those of the user. `print(table)`
shows the table, and `table.save("table.pdf", "table.docx", "table.rtf", "table.xlsx")` writes the files.

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
adlb = pd.read_csv("data/adlb.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"SEX": {"Women": "F", "Men": "M"}},
    labels={
        "AGE": "Age (years)",
        "AGEGR1": "Age group",
        "SEX": "Sex",
        "RACE": "Race",
        "AEBODSYS": "System organ class",
        "AEDECOD": "Preferred term",
        "PARAM": "Test",
        "AVISIT": "Visit",
    },
)
```

## Baseline characteristics of a trial

```python
table = (
    safety.table(total="All patients")
    .add_summary("AGE", stats=["n", "mean (sd)", "median", "min, max"])
    .add_count("AGEGR1", "SEX", "RACE")
)
```

A subject without a value gets the row "Missing". `denominator="with_value"` takes these subjects out of the 100%.
In a row with only a condition, `rows={"Diabetes": {"DIAB": 1}}`, it takes out those without a value in `DIAB`.
The table says nothing about missing numbers, such as an age, unless you ask: `stats=["mean (sd)", "missing"]`. A step
can have its own `denominator` and `where`, and `each="row"` gives a p-value to each value of a variable:

```python
table = (
    safety.table(labels={"TRTDURD": "Days on treatment, completed"})
    .add_count("RACE", denominator="with_value")
    .add_summary("TRTDURD", stats="median (min, max)", where={"EOSSTT": "COMPLETED"})
    .add_comparison("p-value", each="row", tests={"RACE": "fisher"})
)
```

## Table 1 of an article

One data frame, one row for each person, with p-values:

```python
lung = pd.read_csv("data/lung.csv")
table = (
    ts.table(
        lung,
        id="patient",
        columns="sex",
        labels={"age": "Age (years)", "weight_loss": "Weight loss (pounds)"},
    )
    .add_summary("age", stats="mean (sd)")
    .add_summary("weight_loss", stats="median (q1, q3)")
    .add_count(rows="ECOG 2 or more", where={"ecog": ">=2"})
    .precision(percent=".0f", p=".2f")
    .add_comparison("p-value", tests={"age": "t test", "ECOG 2 or more": "fisher"})
    .theme("journal")
)
```

For a randomized trial, `.add_comparison("standardized difference", reference="Placebo")` is often asked for in place of
p-values.

## Overview of adverse events

Each row is a condition on the events. Without `where`, the row counts every subject with an event:

```python
table = (
    safety.table(adae, where={"TRTEMFL": "Y"})
    .add_count(
        rows={
            "Any adverse event": {},
            "Any severe adverse event": {"AESEV": "SEVERE"},
            "Any serious adverse event": {"AESER": "Y"},
            "Any adverse event leading to death": {"AEOUT": "FATAL"},
        }
    )
    .add_footnote("Coded as severe by the investigator.", rows="Any severe adverse event")
)
```

## Adverse events by class and term

```python
table = (
    safety.table(adae, where={"TRTEMFL": "Y"})
    .add_count(rows="Any adverse event")
    .add_count("AEDECOD", inside="AEBODSYS", at_least="5%", sort="frequency")
)
```

`at_least` is a rule for the last variable, the terms. Subjects and events side by side:

```python
table = safety.table(
    adae, columns="TRT01A", stats_in_columns=True, where={"TRTEMFL": "Y"}
).add_count(
    "AEDECOD", stats=["n (%)", "events"], at_least="10%", sort_by="Xanomeline High Dose"
)
```

One header over several columns is a dictionary inside the dictionary:

```python
table = table.column_headers(
    {
        "Active treatment": {
            "Xanomeline Low Dose": "54 mg",
            "Xanomeline High Dose": "81 mg",
        }
    }
)
```

Events that only some subjects can have need their own 100%. For one row among others, write its text too,
`at_risk={"Prostate cancer": {"SEX": "M"}}`:

```python
prostate = ["Benign prostatic hyperplasia", "Prostate cancer"]
table = safety.table(adae, where={"AEDECOD": prostate}).add_count(
    "AEDECOD", at_risk={"SEX": "M"}
)
```

## Adverse events by highest severity

Each subject is counted once in each row, at the highest severity. For a text, list the values, the lowest first:

```python
table = (
    safety.table(
        adae,
        where={"TRTEMFL": "Y"},
        per_subject={"AESEV": ["MILD", "MODERATE", "SEVERE"]},
        levels={"AESEV": {"Mild": "MILD", "Moderate": "MODERATE", "Severe": "SEVERE"}},
        labels={"AESEV": "Severity"},
    )
    .add_count("AESEV")
    .add_count("AESEV", inside="AEDECOD", at_least="10%")
)
```

## Grades in the columns, a page for each treatment

`levels` can combine grades and add a total:

```python
cancer = pd.read_csv("data/cancer_adsl.csv")
cancer_ae = pd.read_csv("data/cancer_adae.csv")
trial = ts.subject_data(
    cancer,
    id="USUBJID",
    by="TRT01P",
    levels={"TRT01P": ["Chemotherapy", "New drug"], "SEX": {"Women": "F", "Men": "M"}},
    labels={"TRT01P": "Treatment", "SEX": "Sex", "STAGE": "Stage"},
)
table = (
    trial.table(
        cancer_ae,
        columns="AETOXGR",
        pages="TRT01P",
        per_subject={"AETOXGR": "highest"},
        levels={"AETOXGR": {"Grade 1-2": [1, 2], "Grade 3-5": [3, 4, 5], "Any": [1, 2, 3, 4, 5]}},
        labels={"AETOXGR": "Highest grade", "AEDECOD": "Preferred term"},
    )
    .add_count(rows="Any adverse event")
    .add_count("AEDECOD", sort="frequency")
)
```

## Adverse events compared with placebo

```python
table = (
    safety.table(adae, where={"TRTEMFL": "Y"})
    .add_count("AEDECOD", at_least="10%")
    .add_comparison("difference (ci)", "p-value", reference="Placebo", groups="Xanomeline High Dose", tests="fisher")
)
```

## Rates per 100 patient-years

`count="subjects"` counts the first event of each subject, and `until` ends the time at risk on that day.
`count="events"` counts all events:

```python
at_risk = {
    "count": "subjects",
    "time": "TRTDURD",
    "time_unit": "days",
    "until": "ASTDY",
    "per": "100 years",
}
table = (
    safety.table(adae, columns="TRT01A", stats_in_columns=True, where={"TRTEMFL": "Y"})
    .add_rate(rows="Severe", where={"AESEV": "SEVERE"}, stats=["n", "rate (ci)"], **at_risk)
    .add_rate(
        "AEDECOD", stats=["n", "rate (ci)"], at_least="12%", sort="frequency", **at_risk
    )
)
```

## Disposition

```python
stopped = {"EOSSTT": "DISCONTINUED"}
table = (
    safety.table()
    .add_count(rows={"Completed": {"EOSSTT": "COMPLETED"}, "Discontinued": stopped})
    .add_count("DCSREAS", label="Reason for discontinuation", where=stopped, sort="frequency")
)
```

## Laboratory values by visit

```python
table = safety.table(
    adlb,
    row_groups=["PARAM", "AVISIT"],
    levels={"AVISIT": "AVISITN"},  # this variable has the order of the visits
    labels={"AVAL": "Value", "CHG": "Change from baseline"},
).add_summary("AVAL", "CHG", stats=["n", "mean (sd)"])
```

The visits at the left, and a column for each statistic. The visit names the row, so leave `label` out:

```python
table = safety.table(
    adlb,
    where={"PARAMCD": "ALT"},
    stats_in_columns=True,
    row_groups="AVISIT",
    layout="tabular",
    levels={"AVISIT": "AVISITN"},
    labels={"AVISIT": "Visit"},
).add_summary("AVAL", stats=["n", "mean", "sd"])
```

Value and change side by side, one test on each page:

```python
table = (
    safety.table(
        adlb,
        columns="TRT01A", variables_in_columns=True,
        pages="PARAM",
        row_groups="AVISIT",
        levels={"AVISIT": "AVISITN"},
        labels={"AVAL": "Value", "CHG": "Change"}, layout="tabular")
    .add_summary("AVAL", "CHG", stats=["n", "mean (sd)"])
    .title("Table 14.3.4.1", "{PARAM}")
    .row_labels(header="Statistic")
    .page_breaks(
        column_groups=[["Placebo", "Xanomeline Low Dose"], ["Xanomeline High Dose"]],
        keep_together="AVISIT",
    )
)
```

`{PARAM}` in the title prints the test of the page. `column_groups` names the columns of each page, for a table that is
too wide, and the row labels stand on all of them. `repeat_columns` repeats another column too, such as the placebo group.

## A value above a limit at any visit

With `denominator="with_record"`, only subjects with a value of this test count. Without it, a subject who was never
measured counts as a subject below the limit:

```python
adeg = pd.read_csv("data/adeg.csv")
table = (
    safety.table(
        adeg,
        where={"PARAMCD": "QTCF", "AVISITN": ">1"},
        denominator="with_record",
    )
    .add_count(rows={"QTcF above 450 ms": {"AVAL": ">450"}}, stats="n/N (%)")
    .add_comparison("difference (ci)", reference="Placebo")
)
```

Classes of a number come from `levels`:

```python
table = safety.table(
    adeg,
    row_groups="AVISIT",
    where={"PARAMCD": "QTCF"},
    denominator="with_value",
    levels={
        "AVISIT": "AVISITN",
        "AVAL": {"450 ms or less": "<=450", "451 to 480 ms": ">450, <=480", "Above 480 ms": ">480"},
    },
    labels={"AVAL": "QTcF"},
).add_count("AVAL")
```

## Shift from baseline

Rows are the baseline, columns the highest later value:

```python
order = {"Low": "LOW", "Normal": "NORMAL", "High": "HIGH"}
table = safety.table(
    adlb,
    columns=["TRT01A", "ANRIND"],
    row_groups="PARAM",
    where={"AVISITN": ">1"},
    per_subject={"ANRIND": ["LOW", "NORMAL", "HIGH"]},
    levels={"BNRIND": order, "ANRIND": order},
    labels={"BNRIND": "Baseline", "ANRIND": "Highest value after baseline"},
).add_count("BNRIND")
```

`denominator_by="BNRIND"` gives the percentages of the subjects with the same baseline.

## Change from baseline, adjusted (ANCOVA)

```python
adqs = pd.read_csv("data/adqs.csv")
visits = ["Week 8", "Week 16", "Week 24"]
efficacy = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01P",
    where={"EFFFL": "Y"},
    levels={"TRT01P": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"], "AVISIT": visits},
    labels={"CHG": "Change from baseline", "BASE": "baseline score", "AVISIT": "Visit"},
)
table = (
    efficacy.table(adqs, row_groups="AVISIT")
    .add_summary("CHG", stats=["n", "mean (sd)"])
    .add_comparison(
        "adjusted mean (se)", "difference (ci)", "p-value",
        reference="Placebo", covariates=["BASE", "SITEGR1"], p_adjust="holm",
    )
)
```

## Change from baseline, all visits in one model (MMRM)

Use the visits after baseline only. Without `TRT01P*AVISIT` the model has one difference for all visits together:

```python
table = efficacy.table(adqs, where={"AVISIT": visits}).add_model(
    "mmrm",
    value="CHG",
    time="AVISIT",
    predictors=["TRT01P*AVISIT", "BASE*AVISIT", "SITEGR1"],
    reference={"TRT01P": "Placebo"},
    show=["TRT01P"],
    stats=["n", "mean (se)", "estimate (ci)", "p-value"],
)
```

The covariance is unstructured, with Kenward-Roger degrees of freedom. If the analysis plan names others, write them:
`options={"covariance": "ar(1)", "df": "satterthwaite"}`.

## Time to event

`event` is the value that means the event happened. In ADaM data that is `CNSR` 0. `times` adds the percentage without the
event at these times:

```python
adtte = pd.read_csv("data/cancer_adtte.csv")
table = (
    trial.table(adtte, where={"PARAMCD": "OS"}, labels={"AVAL": "Overall survival"})
    .add_survival(time="AVAL", time_unit="months", event={"CNSR": 0}, times=[12, 24])
    .add_comparison("hazard ratio (ci)", "p-value", reference="Chemotherapy", strata=["STAGE"])
)
```

Data in days, printed in months:

```python
table = ts.table(lung, id="patient", columns="sex", labels={"days": "Survival"}).add_survival(
    time="days",
    time_unit="days",
    display_unit="months",
    event={"died": 1},
    times="every 6",
    stats=["events (%)", "median (ci)", "event-free (ci)", "at risk"],
)
```

## Treatment effect in subgroups

```python
table = (
    trial.table(
        adtte,
        where={"PARAMCD": "OS"},
        subgroups=["SEX", "STAGE"],
        labels={"AVAL": "Overall survival"},
    )
    .add_survival(time="AVAL", time_unit="months", event={"CNSR": 0}, stats="events/n")
    .add_comparison("hazard ratio (ci)", "interaction p-value", reference="Chemotherapy")
)
```

The same words work with `.add_count()` and `"difference (ci)"`. For the forest plot see `figures.md`.

## Response rate

```python
table = (
    trial.table()
    .add_count(rows="Objective response", where={"BOR": ["CR", "PR"]}, stats="n (%) (ci)")
    .add_comparison("odds ratio (ci)", "p-value", reference="Chemotherapy", strata=["STAGE"])
)
```

## Regression

The kind is `"linear"`, `"logistic"`, `"ordinal"`, `"poisson"`, `"negative binomial"`, `"cox"` or `"mmrm"`. Text is
used as categories by itself: name the category to compare with in `reference`. Text such as `"701"`, or `"<0.5"` beside
`"1.2"`, stops: make the variable numeric, or write `classes=["site"]`. A number with few different values, such
as a score, needs `classes=["ecog"]` for categories or `classes=[]` for a number. The estimate of a number belongs to an
increase of 1. `per={"age": 10}` gives that of 10 years. A table with a model holds models only:

```python
table = ts.table(
    lung, id="patient", labels={"age": "Age (years)", "sex": "Sex", "ecog": "ECOG score"}
).add_model(
    "cox",
    time="days",
    event={"died": 1},
    predictors=["age", "sex", "ecog"],
    classes=[],
    reference={"sex": "Men"},
    per={"age": 10},
)
```

Each predictor in a model of its own (crude), and beside it the model with all of them (adjusted):

```python
births = pd.read_csv("data/births.csv")
table = ts.table(
    births, id="mother", labels={"age": "Age (years)", "smokes": "Smoker"}
).add_model(
    "logistic",
    event={"low_weight": "yes"},
    predictors=["age", "smokes"],
    reference={"smokes": "no"},
    estimates=["crude", "adjusted"],
    stats=["estimate (ci)", "p-value"],
)
```

Your own models beside each other: `predictors={"Model 1": ["smokes"], "Model 2": ["smokes", "age"]}`.

Several outcomes in one call: `value=["AUC", "CMAX"]`, or for variables of yes and no `event=["RESP24", "REMIT24"]` in a
logistic model. The labels come from `labels` of the table.

## Crossover trial

The data have one row for each subject and treatment. The comparison needs a paired test:

```python
crossover = pd.read_csv("data/crossover.csv")
volunteers = ts.subject_data(crossover, id="SUBJECT", by="TREATMENT", crossover=True)
table = (
    volunteers.table(labels={"AUC": "AUC (h*ng/mL)"})
    .add_summary("AUC", stats="mean (sd)")
    .add_comparison("difference (ci)", "p-value", reference="Reference", tests="paired t test")
)
```

The ratio of geometric means from a model with subject, period and treatment:

```python
table = ts.table(crossover, id="SUBJECT").add_model(
    "linear",
    value="AUC",
    predictors=["SUBJECT", "PERIOD", "TREATMENT"],
    classes=["PERIOD"],
    reference={"TREATMENT": "Reference"},
    show=["TREATMENT"],
    log=True,
    label="Treatment",
    stats=["mean (90% ci)", "estimate (90% ci)"],
)
```

## Several blocks in one table

If one step stands below each line, write `label=` in the step. `data=` gives a step its own records. It starts without
the filter of the table, and N stays:

```python
table = (
    safety.table()
    .add_count("SEX")
    .add_summary(
        "AVAL",
        data=adlb,
        where={"PARAMCD": "ALT", "AVISIT": "Week 24"},
        label="ALT at week 24 (U/L)",
        stats=["n", "mean (sd)"],
    )
)
```

If several steps stand below one line, each block is a table of its own. `ts.concat` puts them below each other. The
title, the footnotes and `.save()` come after it:

```python
table = ts.concat(
    {
        "Demographics": safety.table().add_summary("AGE", stats="mean (sd)").add_count("SEX"),
        "Adverse events": safety.table(
            adae,
            where={"TRTEMFL": "Y"},
            levels={"AESEV": {"Mild": "MILD", "Moderate": "MODERATE", "Severe": "SEVERE"}},
        )
        .add_count(rows="Any adverse event")
        .add_count(
            "AESEV",
            label="Highest severity",
            per_subject={"AESEV": ["MILD", "MODERATE", "SEVERE"]},
        ),
        "Liver tests at week 24": safety.table(
            adlb, where={"AVISIT": "Week 24"}, row_groups="PARAM", labels={"AVAL": "Value"}
        ).add_summary("AVAL", stats="mean (sd)"),
    }
).title("Table 1. Overview")
```

## The same statistics in all steps

`count_stats` is for the counts, `summary_stats` for the summaries. `stats` in a step replaces them:

```python
table = (
    safety.table(
        count_stats="n", summary_stats=["n", "mean (sd)"], labels={"WEIGHTBL": "Weight (kg)"}
    )
    .add_summary("AGE", "WEIGHTBL")
    .add_count("SEX", "RACE")
)
```

## Numbers that another program calculated

One row of the frame for each cell. `stats` has the names of its variables in braces:

```python
results = pd.DataFrame(
    {
        "quartile": ["Median", "Q3"] * 2,
        "arm": ["Drug", "Drug", "Placebo", "Placebo"],
        "estimate": [9.8, 17.2, 6.4, 11.8],
        "low": [8.1, 14.0, 5.1, 9.9],
        "high": [11.6, 21.5, 7.9, 14.4],
    }
)
table = ts.table().add_numbers(
    results,
    rows="quartile",
    columns="arm",
    stats="{estimate:.1f} ({low:.1f}, {high:.1f})",
)
```

## A listing

A listing shows the data and calculates nothing. `tabreport` lays it out:

```python
import tabreport as tr

severe = adae[adae["AESEV"] == "SEVERE"].sort_values(["USUBJID", "ASTDY"])
table = (
    tr.Report(severe, row_groups="USUBJID", layout="tabular")
    .column_headers({"USUBJID": "Patient", "AEDECOD": "Adverse event", "ASTDY": "First day"})
    .page_breaks(keep_together="USUBJID")
    .title("Listing 16.2.7", "Severe adverse events")
)
```
