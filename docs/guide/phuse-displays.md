# Displays of the PHUSE papers

PHUSE is an international society of people who work with clinical trial data. One of its working groups wrote nine
papers about safety tables and figures. They show the layout of each display, say why it is useful, and name the
displays that the authors advise against. Find your display on this page, read the advice, open our example, and
replace the variables with your own.

The papers give advice. They are not rules of an authority, and your statistical analysis plan decides. PHUSE has not
checked our examples. The advice on this page is a short summary in our own words, so read the paper before you
decide.

| Paper | Content | Year |
|---|---|---|
| [WP-003](https://phuse.s3.eu-central-1.amazonaws.com/Deliverables/Safety%20Analytics/WP-003.pdf) | [Adverse events](#wp-003-adverse-events) | 2017 |
| [WP-044](https://phuse.s3.eu-central-1.amazonaws.com/Deliverables/Safety%20Analytics/WP-044.pdf) | [Safety topics of interest](#wp-044-safety-topics-of-interest) | 2021 |
| [WP-032](https://phuse.s3.eu-central-1.amazonaws.com/Deliverables/Safety%20Analytics/WP-032.pdf) | [Demographics, disposition and medications](#wp-032-demographics-disposition-and-medications) | 2018 |
| [WP-041](https://phuse.s3.eu-central-1.amazonaws.com/Deliverables/Safety%20Analytics/WP-041.pdf) | [Vital signs, ECG and laboratory: means](#wp-041-vital-signs-ecg-and-laboratory-means) | 2013 |
| [WP-039](https://phuse.s3.eu-central-1.amazonaws.com/Deliverables/Safety%20Analytics/WP-039.pdf) | [Vital signs, ECG and laboratory: outliers and shifts](#wp-039-vital-signs-ecg-and-laboratory-outliers-and-shifts) | 2015 |
| [WP-068](https://phuse.s3.eu-central-1.amazonaws.com/Deliverables/Safety%20Analytics/WP-068.pdf) | [Laboratory values, new advice](#wp-068-laboratory-values-new-advice) | 2022 |
| [WP-091](https://phuse.s3.eu-central-1.amazonaws.com/Deliverables/Safety%20Analytics/WP-091.pdf) | [Liver safety](#wp-091-liver-safety) | 2025 |
| [WP-038](https://phuse.s3.eu-central-1.amazonaws.com/Deliverables/Safety%20Analytics/WP-038.pdf) | [Thorough QT studies](#wp-038-thorough-qt-studies) | 2016 |
| [WP-040](https://phuse.s3.eu-central-1.amazonaws.com/Deliverables/Safety%20Analytics/WP-040.pdf) | [Pharmacokinetics](#wp-040-pharmacokinetics) | 2014 |

All papers stand in the [list of PHUSE](https://phuse.global/working-groups/deliverables).

| Term | Meaning |
|---|---|
| Risk difference | The percentage with the drug minus the percentage with placebo |
| Pooled doses | All doses of the drug together, in one column |
| SMQ | Standardised MedDRA query: a fixed list of preferred terms for one medical topic |
| Narrow, broad | A narrow term fits the topic closely. A broad term may belong to it |
| Incidence rate | The patients with an event, divided by the time at risk. Each patient counts once |
| Event rate | All events, also repeated ones, divided by the time at risk |
| Study size adjusted | Percentages of several studies, weighted by the size of each study |

## A complete example

Most tables of the paper on adverse events have the same columns: each dose, placebo, all doses together, and the
risk differences. `levels` makes the group "Any dose", and `groups` names the columns to compare:

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")

safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={
        "TRT01A": {
            "Xanomeline Low Dose": "Xanomeline Low Dose",
            "Xanomeline High Dose": "Xanomeline High Dose",
            "Placebo": "Placebo",
            "Any dose": ["Xanomeline Low Dose", "Xanomeline High Dose"],
        }
    },
    labels={"AEDECOD": "Preferred term"},
)
(
    safety.table(adae, where={"TRTEMFL": "Y"})
    .add_count(rows="Any adverse event")
    .add_count("AEDECOD", at_least="15%", sort_by="Any dose")
    .add_comparison(
        "difference (ci)", reference="Placebo", groups=["Xanomeline Low Dose", "Xanomeline High Dose", "Any dose"]
    )
    .title("Table 11.4", "Common adverse events", "Safety population")
)
```

Without `groups`, only the single doses are compared. [Medications by name](../examples/medications-name.md) has such
a group and no comparison.

## WP-003: adverse events

The title is "Analysis and Displays Associated with Adverse Events".

### One study

| Display | Content | Advice of the paper | Our example | What to change |
|---|---|---|---|---|
| Table 11.1 | Overview | Some authors found it unnecessary. It stays, because a study report needs a short overview | [Overview with risk differences](../examples/adverse-events-overview-difference.md) | Your doses, as in [the example above](#a-complete-example) |
| Table 11.2 | All deaths, during and after the treatment | Only if deaths are frequent. Otherwise the listing is enough | [Deaths with risk differences](../examples/deaths-compared.md) | The end of the treatment phase |
| Table 11.3 | All events by class and term | ICH E3 asks for it. The most frequent class stands first | [Each dose and all doses](../examples/adverse-events-pooled-doses.md) | Leave out `at_least` |
| Table 11.4 | Common events, terms only | For small studies, in place of Figure 11.1 | [Each dose and all doses](../examples/adverse-events-pooled-doses.md) | Leave out `inside` |
| Figure 11.1 | Common events: percentages and risk differences | Better than the table, unless the study is very small | [Dot plot](../examples/figure-dots.md) | The limit in `at_least` |
| Table 11.5 | Highest severity for each term | Not for cancer studies. The table is long, so make it only if somebody asks | [By severity](../examples/adverse-events-severity.md) | See [Severity with risk differences](#severity-with-risk-differences) |
| Table 11.6 | Highest grade for each term | For cancer studies only | [By grade group](../examples/adverse-events-grade.md) | See [Severity with risk differences](#severity-with-risk-differences) |
| Listing 11.1 | Deaths | If a study has several phases, sort by patient and print the treatment as a column | [Listing of deaths](../examples/deaths-listing.md) | A variable with the words of the investigator |
| Table 11.7 | Serious events | A listing is enough for a few events. With many events, add the classes | [Each dose and all doses](../examples/adverse-events-pooled-doses.md) | `where={"TRTEMFL": "Y", "AESER": "Y"}`, without `inside` and `at_least` |
| Table 11.8 | Events that led to stopping the treatment | With many events, add the classes | [Each dose and all doses](../examples/adverse-events-pooled-doses.md) | `where` with the action taken, such as `"AEACN": "Drug withdrawn"`, without `inside` and `at_least` |
| Table 11.9 | Events of special interest, your own list | If no SMQ fits the topic | [Groups of similar terms](../examples/adverse-events-topics.md) | One topic with your terms |
| Table 11.10 | Events of special interest, SMQ | If there is an SMQ for the topic | [By query](../examples/adverse-events-query.md) | The terms of your SMQ |

### Several studies together

These displays have the treatments of all studies together. The risk difference is stratified by study, and
[Stratified by study](../examples/adverse-events-strata.md) shows the word for it, `strata`. The papers also print
percentages that are adjusted for the size of the studies. The package has no column for them: see [What the package
does not do](#what-the-package-does-not-do).

| Display | Content | Advice of the paper | Our example | What to change |
|---|---|---|---|---|
| Tables 12.1, 12.2, 12.4, 12.7 to 12.10 | The tables of one study again | As for one study. Simple percentages of all studies can mislead, so look at each study too | [Stratified by study](../examples/adverse-events-strata.md) | The rows of the table for one study |
| Table 12.3 | Class, high level term and preferred term | One problem can be split into many rare terms. The level between shows it | [Stratified by study](../examples/adverse-events-strata.md) | `inside=["AEBODSYS", "AEHLT"]` |
| Listing 12.1 | Deaths | By study and treatment | [Listing of deaths](../examples/deaths-listing.md) | `row_groups=["STUDYID", "TRT01A"]` |
| Figure 12.2 | One event in subgroups | The test is on the odds ratio, but the figure shows the risk difference. Leave out subgroups with fewer than 5 patients in an arm | [Forest plot](../examples/figure-forest.md) | The percentages stand there as text, not as dots |
| Table 12.11 | Groups of similar terms | So that a signal is not hidden in many small rows | [Groups of similar terms](../examples/adverse-events-topics.md) | Your groups, and `strata` |
| Table 12.12 | Overview by age, patients with the drug only | Expected in Europe | [By age, in columns](../examples/adverse-events-age-columns.md) | Rows for a stay in hospital, a danger to life and disability |
| Table 12.13 | All events beside the related ones | Only for Japan | [By relationship to drug](../examples/adverse-events-related.md) | In `levels`, a group "All" with all values in place of "Not related" |

### Optional, or not recommended

| Display | Content | Advice of the paper | Our example | What to change |
|---|---|---|---|---|
| Table 17.1 | All events by term, no classes | Not recommended: Tables 11.3 and 11.4 show it already | [By frequency](../examples/adverse-events-descending.md) | Nothing |
| Table 17.2 | Related events by term | Not recommended, except for Japan: an opinion about the cause helps little | [Compared with placebo](../examples/adverse-events-difference.md) | `where` with `"AEREL": ["POSSIBLE", "PROBABLE"]`, and leave out `"p-value"` |
| Table 17.3 | Percentages and rates | Optional, if the time of treatment differs between the arms | [Exposure-adjusted, compared](../examples/adverse-events-rate-difference.md) | `stats="{n} ({percent:.1f}) / {years:.1f} [{rate:.1f}]"` |
| Figure 17.1 | Kaplan-Meier curve of the first event | Optional, for an event of interest. Not for several studies together | [Time to the first event](../examples/figure-onset.md) | The event |
| Figures 17.2, 17.3 | Bars by severity and by treatment | Not recommended. Bars by severity can help for an event of interest | [`plot.bars`](../reference/plot/bars.md) | `stack` with the severity, or `panels` with the treatment |
| No number | Volcano plot, hazard over time | Optional | [`plot.volcano`](../reference/plot/volcano.md), [Hazard over time](../examples/figure-hazard.md) | The events |

### Severity with risk differences

In Tables 11.5 and 11.6 some rows overlap: a patient with a severe event is also in "Moderate or severe". Write the
group in `levels`. The paper leaves the risk difference out of the rows for mild and moderate, but this package
prints it in all rows:

```python
study = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y", "TRT01A": ["Xanomeline High Dose", "Placebo"]},
    levels={"TRT01A": ["Xanomeline High Dose", "Placebo"]},
    labels={"AEDECOD": "Preferred term", "AESEV": "Maximum severity"},
)
(
    study.table(
        adae,
        where={"TRTEMFL": "Y"},
        per_subject={"AESEV": ["MILD", "MODERATE", "SEVERE"]},
        levels={
            "AESEV": {
                "Mild": "MILD",
                "Moderate": "MODERATE",
                "Severe": "SEVERE",
                "Moderate or severe": ["MODERATE", "SEVERE"],
            }
        },
    )
    .add_count(rows="Any adverse event")
    .add_count("AESEV", inside="AEDECOD", at_least="20%")
    .add_comparison("difference (ci)", reference="Placebo")
)
```

## WP-044: safety topics of interest

The title is "Analysis and Displays Associated with Safety Topics of Interest". Here placebo stands first, because an
effect of the dose is then easier to see. Keep one order in all tables of your study.

| Display | Content | Advice of the paper | Our example | What to change |
|---|---|---|---|---|
| Figure 7.1 | Patient profile | For rare events. Leave out data that do not help | [Patient profile](../examples/figure-profile.md) | The laboratory tests |
| Figure 7.3 | Start and length of events, a line for each patient | Hard to read with many patients | [Start and length of events](../examples/figure-event-duration.md) | The event |
| No number | Time to the first event, hazard over time | Kaplan-Meier curves of several studies together can mislead | [Time to the first event](../examples/figure-onset.md), [Hazard over time](../examples/figure-hazard.md) | The event |
| Table 7.1 | Incidence rates and their difference | A rate assumes the same risk at all times | [Exposure-adjusted, compared](../examples/adverse-events-rate-difference.md) | `where` with your terms |
| Table 7.2 | Event rates and their difference | If repeated events matter, and all studies recorded them in the same way | [Per 100 patient-years, compared](../examples/adverse-events-event-rate-difference.md) | Your terms |
| Table 7.3 | Patients by their number of events | Sometimes useful | [Events per patient and term](../examples/adverse-events-how-often-term.md) | Your terms |
| Table 7.4 | Percentages in blocks of time | Say if you count the first event of all, or the first in the block. The blocks need the same length | [In blocks of time](../examples/adverse-events-time-blocks.md) | Blocks of 90 days |
| Table 7.5 | Events of special interest, your own list | Name all terms of the list in your document | [Groups of similar terms](../examples/adverse-events-topics.md) | One topic with your terms |
| Table 7.6 | Events of special interest, SMQ | No row for narrow and broad terms together, because this number is too high | [By query](../examples/adverse-events-query.md) | Leave out the row "Any narrow or broad term" |
| Table 7.7 | SMQ with parts | First the totals of the parts, then the terms | [By query](../examples/adverse-events-query.md) | A variable with the part: `inside="PART"` in the last step |
| Table 8.1 | Rates in the controlled period and at any time | Do not compare "any time" with placebo. A similar rate is no proof of safety | [Rates in two periods](../examples/adverse-events-rate-periods.md) | Your extension in place of the first 84 days |
| No number | An event that is made of several others | Show the parts below the total | [Groups of similar terms](../examples/adverse-events-topics.md) | The parts as terms |

The tables for several studies together are the same, with the risk difference [stratified by
study](../examples/adverse-events-strata.md).

## WP-032: demographics, disposition and medications

The title is "Analyses and Displays Associated with Demographics, Disposition, and Medications".

| Display | Content | Advice of the paper | Our example | What to change |
|---|---|---|---|---|
| Table 7.1 | Demographics | At least age, age groups, sex, race, and weight or BMI. Q1 and Q3 as well as the minimum and the maximum | [Demographics](../examples/demographics.md) | `"q1, q3"` in `stats`, and more age groups in `levels`. `denominator="with_value"` prints n/N (%) |
| Figure 7.1 | Flow of the patients | Change it to your design. Show who stopped at each step, and why | [Patient flow](../examples/figure-flow.md) | The steps |
| Table 7.2 | Disposition, reasons in groups | The groups show safety and efficacy at once. Repeat it for each phase of the study | [Reasons in groups](../examples/disposition-groups.md) | Your groups |
| Table 7.3 | Disposition, each reason | If the recorded reasons are already wide groups | [Disposition](../examples/disposition.md) | Nothing |
| Listing 7.1 | Patients who stopped for an unclear reason | So that a reader can see if the true reason was safety or efficacy | [Unclear reasons for stopping](../examples/disposition-listing.md) | The reasons |
| Table 7.4 | Prior medications by name | The most frequent with any dose stands first | [Medications by name](../examples/medications-name.md) | `where` with the prior medications |
| Table 7.5 | Concomitant medications by name | The same. A medication that began before the drug and went on counts too | [Medications by name](../examples/medications-name.md) | Your limit in `at_least` |
| Table 7.6 | Concomitant medications in some classes | Only if a class is of interest | [Concomitant medications](../examples/medications.md) | `where` with the classes |
| Listing 7.2 | All medications | Optional | [Unclear reasons for stopping](../examples/disposition-listing.md) | The data of the medications and their variables |
| Table 15.1 | Medications by all ATC levels | Not recommended, but acceptable | [Concomitant medications](../examples/medications.md) | `inside` with a list of the levels |
| Table 15.2 | Medications by ingredient | Not recommended, but acceptable. A drug with three ingredients counts in three rows | [Medications by name](../examples/medications-name.md) | One row in the data for each ingredient |

## WP-041: vital signs, ECG and laboratory: means

The title begins with "Analyses and Displays Associated with Measures of Central Tendency". It is the oldest paper of the nine.
For laboratory values, [the paper of 2022](#wp-068-laboratory-values-new-advice) changes its advice.

| Display | Content | Advice of the paper | Our example | What to change |
|---|---|---|---|---|
| Figure 7.1 | Box plot of the values by visit, with the statistics below | A figure helps more than a table. Draw the limits of normal only if the same limits hold for all patients | [Box plot with normal limits](../examples/figure-boxplot-limits.md) | The test and its limits |
| Figure 7.2 | Box plot of the change by visit | A p-value only for the last value. A p-value at each visit takes the eye away from the trend | [Box plot with normal limits](../examples/figure-boxplot-limits.md) | `"CHG"` in place of `"AVAL"`, and one line at 0 in place of the limits and the red points. [Baseline, last value, change](../examples/figure-boxplot-endpoint.md) has the numbers of the model |
| Figure 7.3 | Baseline and last value beside the change | If there is one measurement before the treatment and one after it | [Baseline, last value, change](../examples/figure-boxplot-endpoint.md) | The test |
| Figure 7.4 | Means by visit | Possible, but a box plot also shows the spread and the extreme values | [Mean change](../examples/figure-means.md) | `"AVAL"` in place of `"CHG"`, and `.add_shading()` for the normal range |
| Figure 7.5 | Baseline against the last, highest and lowest value | Possible, but a box plot shows a difference between the treatments better | [Shift plot](../examples/figure-shift.md) | Three figures with `per_subject="last"`, `"highest"` and `"lowest"`, joined by `ts.plot.combine` |
| Figures 7.6, 7.7 | Box plots for each study and for all studies | For up to about five studies. Put the study into the model | [Box plot](../examples/figure-boxplot.md) | `by=["STUDYID", "TRT01A"]` |
| Figure 7.8 | Value and change of all studies together | For many studies, if a box for each study does not fit | [Baseline, last value, change](../examples/figure-boxplot-endpoint.md) | `covariates=["BASE", "STUDYID"]` |

## WP-039: vital signs, ECG and laboratory: outliers and shifts

The title begins with "Analyses and Displays Associated with Outliers or Shifts from Normal to Abnormal". In all displays 100% is
the patients who could have the shift: they did not have the abnormal value at baseline, and they have a later value.

| Display | Content | Advice of the paper | Our example | What to change |
|---|---|---|---|---|
| Figure 11.1 | One page for one test, shifts to low: figure, shift table and percentage | The main display. A figure alone, or a shift table alone, makes the reader count | [One test on one page](../examples/lab-one-page.md) | The test and its limits |
| Figure 11.2 | The same for shifts to high | The same | [One test on one page](../examples/lab-one-page.md) | The highest value and the upper limit: `per_subject="highest"`, `uln=` |
| Figures 11.3, 11.4 | The same, with a limit for the change as well | A shift table does not fit such a limit, so leave it out | [Shift plot](../examples/figure-shift.md) | `changes=` with your limit for the change |
| Table 11.1 | Tests without numbers, such as "positive" | Optional. A listing is often enough | [New low or high values](../examples/lab-new-abnormal.md) | Normal and abnormal in place of low and high, and `"p-value"` with `tests="fisher"` |
| Listing | Patients with an abnormal result | In words only, the paper shows no picture of it | [High laboratory values](../examples/lab-listing.md) | The condition |
| Figure 17.1 | Box plot above the percentages, on one page | Seriously considered, but not chosen | [Figure with a table](../examples/figure-with-table.md) | A box plot as the figure |
| Figure 17.7 | Forest plot of the studies | Optional, for more than about six studies | [Forest plot of a review](../examples/figure-review.md) | A row for each study |
| Table 17.2 | All tests in one table | Not chosen in 2015. The paper of 2022 recommends it | [New low or high values](../examples/lab-new-abnormal.md) | `"p-value"` with `tests="fisher"` |

The paper advises against the scatter plot beside a table (Figures 17.2 to 17.5), because the letters become too small,
and against the shift table alone (Table 17.1).

## WP-068: laboratory values, new advice

The title begins with "Analyses and Displays Associated with Laboratory Analyte Measurements". It updates the two papers above.
These are the main changes:

- The whiskers of a box plot end at the 5th and 95th percentile, and the means stand below the boxes.
- A shift plot has a panel for each treatment. A symbol marks a shift, and there are no lines for the limits.
- One table has all tests, so the page for each test and its shift table are gone.
- A difference with a 95% confidence interval stands in place of the p-value.

| Display | Content | Advice of the paper | Our example | What to change |
|---|---|---|---|---|
| Figure 6.1 | Box plot of the values above the means | Count the patients below the figure, also those with a high or a low value | [Box plot above the means](../examples/figure-boxplot-means.md) | The laboratory data, and `"AVAL"` in place of `"CHG"`. Color for high and low values: `add_points` as in [Box plot with normal limits](../examples/figure-boxplot-limits.md) |
| Figure 6.2 | The same for the change | Look at a difference at baseline before you read the change | [Box plot above the means](../examples/figure-boxplot-means.md) | The laboratory data |
| Figure 6.3 | Baseline against the highest value, a panel for each treatment | All panels need the same scale | [Shift, a panel per treatment](../examples/figure-shift-panels.md) | The test |
| Figure 6.4 | The same for the lowest value | The same | [Shift, a panel per treatment](../examples/figure-shift-panels.md) | `per_subject="lowest"`, `lln=` with the lower limit, and a star for the values below it |
| Table 6.1 | All tests: patients who became high or low | The tests stand in groups, such as kidney function | [New low or high values](../examples/lab-new-abnormal.md) | For all doses together, a group "Any dose" as in [the example above](#a-complete-example) |
| Listing 6.1 | Abnormal value, but no baseline value | These patients are not in Table 6.1, so list them | [High laboratory values](../examples/lab-listing.md) | `alt["BNRIND"].isna()` as the first condition |
| Table 6.2 | Highest and lowest value, and the change | For several studies together. Put the study into the model | [Highest and lowest values](../examples/lab-highest-lowest.md) | `covariates=["BASE", "STUDYID"]` |
| Table 6.3 | Table 6.1 for several studies | Look at each study as well | [New low or high values](../examples/lab-new-abnormal.md) | `strata="STUDYID"` in `.add_comparison()`. It has no percentages adjusted for the size of the studies |

## WP-091: liver safety

The title begins with "Recommendations for Analyses and Displays Associated with Hepatotoxicity". It is about the first step,
to find out if a drug may harm the liver. The study of single cases is not part of it. The authors warn that a few
patients can matter, even if no p-value is small. ULN is the upper limit of normal.

| Display | Content | Advice of the paper | Our example | What to change |
|---|---|---|---|---|
| Table 1 | Any finding, adverse event, test, or both | One of the main displays | [Liver findings, overview](../examples/liver-overview.md) | The terms of your SMQ, and the limits |
| Table 2 | Liver tests above several limits | One of the main displays. Use all values, also those of unplanned visits | [Elevated liver tests](../examples/lab-liver.md) | The limits, and the two `.add_comparison()` steps of [Liver findings, overview](../examples/liver-overview.md) |
| Table 3 | Shift between multiples of the ULN | One of the main displays. Patients without a value have their own column | [Liver tests, shift](../examples/liver-shift.md) | The classes 3, 5, 10 and 20 times the ULN |
| Table 4 | Terms of a liver query, narrow and broad | One of the main displays | [By query, narrow and broad](../examples/adverse-events-query.md) | The terms of your SMQ |
| Figure 1 | Highest bilirubin against highest ALT or AST | A figure on the screen helps to find a patient | [Hy's law](../examples/figure-liver.md) | `liver="ALKPH"` and `limits=(2, 2)` for alkaline phosphatase |
| Figure 2 | Baseline against the highest value | The same | [Shift plot](../examples/figure-shift.md), [A panel per treatment](../examples/figure-shift-panels.md) | The test |
| Figure 3 | Mean change by visit, with numbers below | Box plots can stand in place of the intervals | [Mean change](../examples/figure-means.md) | The test |
| Figure 5 | One patient: tests, treatment and adverse events | For each patient with a possible liver injury | [Liver tests of one patient](../examples/figure-profile-liver.md) | The patient. Our data have no gamma-glutamyl transferase (GGT) |

Figure 4 compares the drug with placebo and with another drug in one picture. `plot.dots` has one reference, so make two
figures. The text of the paper says above 3 times the ULN. Our Hy's law plot counts a value of exactly 3 times as well.

## WP-038: thorough QT studies

The title begins with "Analyses and Displays Associated with Thorough QT/QTc Studies". Such a study asks if a drug makes the QT
interval longer. The paper numbers its pages, not its displays, so the table names the page. Three points hold for all
displays:

- The interval is 90%. Its upper limit should stay below 10 ms at each time.
- QTcF is better than QTcB.
- Take the mean of the repeated ECGs of one time before you count. This is work on the data.

| Display | Content | Advice of the paper | Our example | What to change |
|---|---|---|---|---|
| Page 19 | Box plot of the change by time | It shows the spread and single high values | [Box plot](../examples/figure-boxplot.md) | `panels="TRT01A"`, `.means()`, and `.add_refline(y=30)` |
| Page 20, difference | Difference from placebo, for the drug and for the active control | The main picture. The line is at 10 ms for the drug and at 5 ms for the active control | [Plot of the difference](../examples/figure-ecg-difference.md) | The line, and your hours in place of the weeks |
| Page 20, mean change | Mean change of each treatment | Without a model | [Mean change](../examples/figure-means.md) | `stats="mean (se)"` |
| Pages 22 to 24 | The same differences as a table, also for heart rate, PR and QRS | The main table. Heart rate, PR and QRS are useful, but not necessary | [Difference from placebo](../examples/ecg-difference.md) | The ECG interval. It has no one-sided p-value |
| Page 25 | Values and change by time | Only subjects with both values | [ECG by visit](../examples/ecg-by-visit.md) | All visits, and `.add_comparison("difference (ci)", reference="Placebo")`. It has no p-value for the change inside one treatment |
| Page 26 | New values above the limits, by time and at any time | 100% is the subjects who could have a new value. Look up the limits that the agencies use now | [New values above limits, by visit](../examples/ecg-limits-visits.md) | The limits |
| Page 19, no picture | PR, QRS and heart rate beyond limits | Some agencies ask for it | [New values above limits, by visit](../examples/ecg-limits-visits.md) | The ECG interval and its limits |
| Page 27 | New findings in the form of the ECG | 100% is the subjects with an ECG before and after the dose | [ECG findings by visit](../examples/ecg-findings.md) | `add_count` with `inside`, for findings in groups |
| Pages 28 to 30 | Listings of values, changes and repeated ECGs | A flag for each limit, explained below the listing | [ECG with flags](../examples/ecg-listing.md) | A column for each ECG interval |
| Pages 31, 32 | Listings of findings and comments | Part of the full set | [ECG with flags](../examples/ecg-listing.md) | The variables with the findings |

Many of these studies are crossover studies, in which each subject receives all treatments. Our examples are for studies
in which each subject receives one. The package has no model with several times for each subject of a crossover study, and
none for the concentration against the QT interval (page 21).

## WP-040: pharmacokinetics

The title begins with "Analyses and Displays Associated to Non-Compartmental Pharmacokinetics". The package does not calculate
parameters such as AUC and half-life from the concentrations. It prints them.

| Display | Content | Advice of the paper | Our example | What to change |
|---|---|---|---|---|
| Figure 7-1 | Listing of the parameters, one in each row | If the listing must have all parameters | [Listing](../examples/listing.md) | The data of the parameters and their variables |
| Figure 7-2 | Listing of the parameters, one in each column | Shorter and easier to read | [Parameters of each subject](../examples/pk-parameters-subjects.md) | Your parameters |
| Figure 7-3 | Listing of the concentrations | Say below it what the lowest measurable value is | [Concentration, each subject](../examples/concentration-subjects.md) | Your flags |
| Figure 7-4 | Listing of the drug in urine | A value below the lowest measurable value counts as zero | [Concentration, each subject](../examples/concentration-subjects.md) | The data of the urine |
| Figure 7-5 | All subjects in one figure, linear beside logarithmic | The real times of the samples. The same time axis for all treatments | [A page for each subject](../examples/figure-concentration-each.md) | Leave out the subject in `where`, so that one page has all lines |
| Figure 7-6 | One page for each subject | For all subjects. All treatments of a subject stand in one figure | [A page for each subject](../examples/figure-concentration-each.md) | The treatment in `by` |
| Figure 7-7 | Mean concentration, linear beside logarithmic | The planned times. Bars do not go below zero | [Linear and logarithmic](../examples/figure-concentration-log.md) | `stats="geometric mean (geometric sd)"` for the geometric mean |
| Figure 7-8 | Statistics of the parameters | For the time of the peak (tmax) only n, median, minimum and maximum | [Parameters of each subject](../examples/pk-parameters-subjects.md), [Parameters, all statistics](../examples/pk-parameters.md) | Your parameters |
| Figure 7-9 | Statistics of the concentrations, times in rows | Say how values below the lowest measurable value were counted | [Concentration by time](../examples/concentration-time.md) | `row_groups="HOUR"`, and leave out `columns` |
| Figure 7-11 | The same, times in columns | Another form of Figure 7-9 | [Concentration, each subject](../examples/concentration-subjects.md) | Nothing. It is the second table |
| Figure 7-12 | Statistics of the drug in urine | Only the amounts, not the volume | [Parameters of each subject](../examples/pk-parameters-subjects.md) | The data of the urine, and a section for each time interval |

Figure 7-10 estimates the mean from the values above the lowest measurable value (maximum likelihood). The package has no
such statistic.

## General advice

| Topic | Advice of the papers on adverse events | This package |
|---|---|---|
| p-values | None in the displays. If you want them, print the number and no stars | None, unless you write `"p-value"` |
| Differences | Percentages alone hide them. Print the difference with its interval | Write `.add_comparison()` |
| 100% | All treated patients of the arm. For events of one sex, only this sex | The same. See [`at_risk`](../reference/table/add_count.md#at_risk-events-that-only-some-subjects-can-have) |
| Different time of treatment | Use rates, and say what is divided by what | [`add_rate`](../reference/table/add_rate.md) writes the note |
| Limit for common events | Apply it before rounding | The same |
| Order of the rows | The most frequent first. In the figure, the largest difference first | A table is alphabetical, unless you write `sort="frequency"`. The figure puts the largest difference first |
| Several studies | Compare within each study, then join the results | `strata` in `.add_comparison()` |

## What the package does not do

- **Percentages adjusted for the size of the studies.** No step prints them. `ts.stat.stratified_proportion()` gives
  each number, and [`add_numbers`](../reference/table/add_numbers.md) puts it into a table.
- **A risk difference in some rows only**, as in Tables 11.5 and 11.6. It stands in all rows.
- **Dots for the percentages in each subgroup** (Figure 12.2), and the p-value of the interaction for many terms at once
  (Tables 17.4 and 17.5, which the paper does not recommend).
- **A line for each treatment with the numbers of the patients on it** (Figure 7.2 of WP-044).
- **Rates in blocks of time as a figure** (Figure 7.4 of WP-044). [Rates in two
  periods](../examples/adverse-events-rate-periods.md) shows how to make the table.
- **An empty cell if a study has no such arm** (Table 8.2 of WP-044). `row_groups="STUDYID"` prints the studies below
  each other, and such an arm has N=0.
- **The mean number of events over time.** `ts.stat.mean_events()` gives the numbers.
- **The p-value for "is the effect the same in all studies"** (Breslow-Day) in a table, as in WP-039 Figures 12.1 and 12.2.
- **A panel for each comparison in a dot plot** (WP-039 Figure 17.6, WP-091 Figure 4). A figure has one reference.
- **A one-sided p-value against a limit** such as 10 ms (WP-038). `ts.stat.t_test(..., not_worse_by=10)` has it, without
  a model.
- **A model with several times for each subject of a crossover study**, and a model for concentration and QTc (WP-038).
- **The mean of concentrations below the lowest measurable value by maximum likelihood** (WP-040 Figure 7-10).

## Sources

- PHUSE, Safety Analytics: the nine papers in the first table of this page. The links were checked on January 1, 2027.
- PHUSE: [list of all papers](https://phuse.global/working-groups/deliverables).
- FDA: [Standard Safety Tables and Figures](fda-tables.md), with our example for each table.
