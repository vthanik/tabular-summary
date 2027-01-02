{{signature}}

## See also

| | |
|---|---|
| [`Table.add_summary`](../table/add_summary.md) | Descriptive statistics of the subjects |
| [`plot.sankey`](sankey.md) | Changes between categories from visit to visit |
| [Change a figure](../figure.md) | Colors, texts and size: a method for each part |
| [Patient flow, overlap and missing data](../../guide/figures/flow.md) | User guide |

## Parts

{{parts}}

## Parameters

`data`
:   Data frame with one row for each subject. `by` names the variable with the groups. A subject
    without a group was not randomized and counts as excluded. After
    [`ts.subject_data`](../subject_data.md), leave out `data`, `id` and `by`.

`assessed`
:   Number of subjects assessed for eligibility, for example `assessed=306`. Needed only if the data
    do not contain all of them. Together with `excluded`, the numbers must add up.

`excluded`
:   Why subjects were not randomized.

    - If the data contain only randomized subjects: a dictionary with your own reasons and their
      numbers, for example `excluded={"Declined": 16, "Too ill": 5}`.
    - If the data contain the others too: a variable with the reason, for example
      `excluded="why_excluded"`, or any other form of `stopped`.

    If you leave out `assessed` and `excluded`, and every subject has a group, the figure starts
    with the groups.

`received`
:   Condition for the subjects who received the treatment, for example `received={"SAFFL": "Y"}`, where
    `SAFFL` is `Y` after a first dose. The box of each group then shows how many received it and how
    many did not.

`not_received`
:   Why subjects did not receive the treatment, written in the forms of `stopped`, for example
    `not_received="why_not"`, a variable with the reason. Without `received`, all other subjects count
    as treated. With both, the two must agree.

`stopped`
:   Subjects who discontinued, and why. `excluded`, `not_received`, `lost` and `excluded_from_analysis` accept the
    same forms.

    - A variable with the reason, empty for all others, for example `stopped="DCSREAS"`, where
      `DCSREAS` is the reason for discontinuation. If the variable also has a value such as
      `Completed`, select the rows with a condition, as below. Otherwise these subjects count too.
    - A condition, without a reason, for example `stopped={"EOSSTT": "DISCONTINUED"}`, where `EOSSTT` is
      the status at the end of the study.
    - Your own text for each reason, with its condition, for example `stopped={"Withdrew consent":
      {"DCSREAS": "Withdrawal by subject"}}`.
    - A variable and a condition that selects rows, for example `stopped={"value": "DCSREAS", "where":
      {"EOSSTT": "DISCONTINUED"}}`. An empty reason is shown as `Reason not recorded`.
    - A variable of another data frame, for example `stopped={"data": ends, "value": "reason"}`. `"where"`
      selects its rows, and `"id"` names its subject variable if it differs.

    The most frequent reason comes first, `Other` last. Two reasons for one subject raise an error.

`lost`
:   Subjects lost to follow-up, usually a condition, for example `lost={"DCSREAS": "Lost to
    follow-up"}`. All forms of `stopped` work. A subject in both `lost` and `stopped` is counted in
    `lost`.

`analyzed`
:   Condition for the subjects in the analysis. The box also counts those who were left out.

    - One analysis, for example `analyzed={"EFFFL": "Y"}`, where `EFFFL` is `Y` for the subjects in the
      efficacy analysis.
    - Several analyses, each with a name, for example `analyzed={"Efficacy": {"EFFFL": "Y"}, "Safety":
      {"SAFFL": "Y"}}`.

    If you leave out `analyzed` and `excluded_from_analysis`, there is no such box.

`excluded_from_analysis`
:   Why subjects are not in the analysis, written in the forms of `stopped`. Only for a single
    analysis. Without `analyzed`, all other subjects count as analyzed.

## Examples

CONSORT is the guideline for reports of randomized trials, and it requires this figure. `adsl`
comes from a public CDISC study and has one row for each subject. `TRT01P` is the planned
treatment.

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
trial = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01P",
    levels={"TRT01P": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
)
```

### The groups

Without further parameters, the figure shows how many subjects each group has:

```python
trial.plot.flow()
```

Without `ts.subject_data`, pass the data frame and its variables. `liver` has the patients of a trial
in liver disease:

```python
liver = pd.read_csv("data/liver.csv")
ts.plot.flow(
    liver,
    id="patient",
    by="treatment",
    levels={"treatment": ["Placebo", "Drug"]},
)
```

### The whole figure

Each parameter adds a step of the trial. The other examples show them one at a time:

```python
complete = trial.plot.flow(
    assessed=306,
    excluded={"Did not pass the screening": 52},
    received={"SAFFL": "Y"},
    lost={"DCSREAS": "Lost to follow-up"},
    stopped="DCSREAS",
    analyzed={"EFFFL": "Y"},
)
complete
```

### `assessed=`: how many were assessed

`adsl` contains only randomized subjects, 254 of them. State how many were assessed for eligibility. The others
were excluded:

```python
trial.plot.flow(assessed=306)
```

### `excluded=`: why subjects were not randomized

Give each reason with its number. Together with the randomized subjects, they must add up to `assessed`:

```python
trial.plot.flow(assessed=306, excluded={"Did not pass the screening": 52})
```

If the data also contain the subjects who were not randomized, you need no numbers. They are
the ones without a group. `excluded` then names the variable with the reason:

```python
small = pd.DataFrame(
    {
        "patient": range(1, 41),
        "group": ["Placebo"] * 15 + ["New drug"] * 15 + [None] * 10,
        "why_excluded": [None] * 30 + ["Declined"] * 6 + ["Too ill"] * 4,
        "treated": ["yes"] * 14 + ["no"] + ["yes"] * 13 + ["no"] * 2 + [None] * 10,
        "why_not": [None] * 14 + ["Declined"] + [None] * 13 + ["Too ill"] * 2 + [None] * 10,
    }
)
simulated = ts.subject_data(
    small, id="patient", by="group", levels={"group": ["Placebo", "New drug"]}
)
simulated.plot.flow(excluded="why_excluded")
```

### `received=`: who received the treatment

`received` is a condition. The box of each group then counts who received the treatment and who did not:

```python
simulated.plot.flow(received={"treated": "yes"})
```

### `not_received=`: why subjects did not receive it

`not_received` names the variable with the reason. All subjects without a reason count as treated:

```python
simulated.plot.flow(not_received="why_not")
```

### `stopped=`: who discontinued, and why

A variable with the reason. It is empty for subjects who did not stop:

```python
trial.plot.flow(stopped="DCSREAS")
```

A condition counts the subjects, without a reason. In this simulated cancer trial, `EOTSTT` is the
status at the end of the treatment:

```python
cancer = pd.read_csv("data/cancer_adsl.csv")
ts.plot.flow(cancer, id="USUBJID", by="TRT01P", stopped={"EOTSTT": "STOPPED"})
```

A dictionary sets your own text for each reason. A list combines several values:

```python
trial.plot.flow(
    stopped={
        "Adverse event or death": {"DCSREAS": ["Adverse event", "Death"]},
        "Own wish": {"DCSREAS": "Withdrawal by subject"},
        "Lost to follow-up": {"DCSREAS": "Lost to follow-up"},
        "Other": {
            "DCSREAS": [
                "Lack of efficacy",
                "Physician decision",
                "Protocol violation",
                "Study terminated by sponsor",
            ]
        },
    }
)
```

Many data frames also have a value for the subjects who finished. Without a condition, they would
count as stopped. `"where"` leaves them out:

```python
finished = adsl.assign(reason=adsl["DCSREAS"].fillna("Completed"))
ts.plot.flow(
    finished,
    id="USUBJID",
    by="TRT01P",
    levels={"TRT01P": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    stopped={"value": "reason", "where": {"EOSSTT": "DISCONTINUED"}},
)
```

A variable of another data frame. `adds` has a row for each subject and period, and `"where"` selects the
subjects who withdrew in the first period:

```python
adds = pd.read_csv("data/adds.csv")
trial.plot.flow(
    stopped={
        "data": adds,
        "value": "REASON",
        "where": {"PERIOD": "Titration", "STATUS": "Withdrawn"},
    }
)
```

### `lost=`: lost to follow-up

These subjects have their own line and are not counted again under `Stopped treatment`:

```python
trial.plot.flow(lost={"DCSREAS": "Lost to follow-up"}, stopped="DCSREAS")
```

### `analyzed=`: who is in the analysis

`EFFFL` is `Y` for the subjects in the efficacy analysis. The box also counts those who were left out:

```python
trial.plot.flow(analyzed={"EFFFL": "Y"})
```

Several analyses, each with its name:

```python
trial.plot.flow(analyzed={"Efficacy": {"EFFFL": "Y"}, "Safety": {"SAFFL": "Y"}})
```

### `excluded_from_analysis=`: why subjects are not in the analysis

Here, the reasons are in a data frame of their own. All subjects without a reason count as analyzed:

```python
adexcl = pd.read_csv("data/adexcl.csv")
trial.plot.flow(excluded_from_analysis={"data": adexcl, "value": "REASON"})
```

### Change the texts

The keys are the texts of the figure, and the values are your own. A text of the groups, such as
`Allocated to`, changes in all boxes at once:

```python
complete.replace_text({
        "Randomized": "Randomised",
        "Allocated to": "Planned for",
        "Received it": "Got at least one dose",
        "Did not receive it": "Got no dose",
    })
```

For the names of the groups, use `levels`. The key is the name in the figure:

```python
trial.plot.flow(
    levels={
        "TRT01P": {
            "Placebo": "Placebo",
            "54 mg per day": "Xanomeline Low Dose",
            "81 mg per day": "Xanomeline High Dose",
        }
    }
)
```

### Change the colors and the size

`.group()` fills the boxes of a group, `.boxes()` changes all of them:

```python
(
    complete.boxes(linewidth=0.5)
    .group("Placebo", color="#EEF0F3")
    .group("Xanomeline Low Dose", color="#CFE0F3")
    .group("Xanomeline High Dose", color="#8DB4DE")
)
```

The arrows become longer in a taller figure. Width and height are in inches:

```python
trial.plot.flow(stopped="DCSREAS").layout(height=5)
```

### Get the numbers

`.numbers` has one row for each line of text in the figure:

```python
complete.numbers.head(8)
```

### Errors

The numbers must add up. Here, 306 subjects were assessed and 254 randomized, so 52 were
excluded, not 50:

```{.python .error}
trial.plot.flow(assessed=306, excluded={"Did not pass the screening": 50})
```

The figure requires groups:

```{.python .error}
ts.plot.flow(adsl, id="USUBJID")
```
