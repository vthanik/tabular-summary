# Rank tests

Tests that use the order of the values and not their size. They need no normal distribution. For the same
tests in a table, see [`.add_comparison()`](../table/add_comparison.md).

The examples on this page use these data:

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adqs = pd.read_csv("data/adqs.csv")

high = adsl.query("TRT01A == 'Xanomeline High Dose'")["TRTDURD"]
placebo = adsl.query("TRT01A == 'Placebo'")["TRTDURD"]
low = adsl.query("TRT01A == 'Xanomeline Low Dose'")["TRTDURD"]
groups = {"Placebo": placebo, "Xanomeline Low Dose": low, "Xanomeline High Dose": high}

week_24 = adqs.query("AVISIT == 'Week 24'")
```

## `wilcoxon`

{{stat wilcoxon}}

**Examples**

Were subjects on the high dose treated for fewer days than subjects on placebo?

```python
ts.stat.wilcoxon(high, placebo)
```

The exact test, for small groups:

```python
x, y = [12, 15, 9, 20], [22, 17, 25, 30, 28]
ts.stat.wilcoxon(x, y, method="exact")
```

All methods for these values:

```python
methods = ["normal", "t", "exact"]
answers = [ts.stat.wilcoxon(x, y, name) for name in methods]
pd.DataFrame(answers, index=methods)[["statistic", "p_value"]]
```

Without the continuity correction:

```python
ts.stat.wilcoxon(x, y, correction=False)
```

## `hodges_lehmann`

{{stat hodges_lehmann}}

**Examples**

The size of the difference that belongs to the Wilcoxon test, in days:

```python
ts.stat.hodges_lehmann(high, placebo)
```

The exact interval, for small groups:

```python
ts.stat.hodges_lehmann([12, 15, 9, 20], [22, 17, 25, 30, 28], method="exact")
```

## `signed_rank`

{{stat signed_rank}}

**Examples**

The ADAS-Cog score of the same subjects at Week 24 and at baseline:

```python
ts.stat.signed_rank(week_24["AVAL"], week_24["BASE"])
```

Is the change different from 2 points?

```python
ts.stat.signed_rank(week_24["AVAL"], week_24["BASE"], center=2)
```

One group against a fixed value:

```python
ts.stat.signed_rank(adsl["AGE"], center=75)
```

All methods, for the changes of 10 subjects:

```python
few = week_24["CHG"].head(10)
methods = ["sas", "exact", "t", "normal"]
answers = [ts.stat.signed_rank(few, method=name) for name in methods]
pd.DataFrame(answers, index=methods)[["statistic", "p_value"]]
```

## `sign_test`

{{stat sign_test}}

**Example**

```python
ts.stat.sign_test(week_24["AVAL"], week_24["BASE"])
```

## `kruskal_wallis`

{{stat kruskal_wallis}}

**Example**

```python
ts.stat.kruskal_wallis(groups)
```

## `van_der_waerden`

{{stat van_der_waerden}}

**Example**

```python
ts.stat.van_der_waerden(groups)
```

## `median_test`

{{stat median_test}}

**Example**

```python
ts.stat.median_test(groups)
```

## `jonckheere`

{{stat jonckheere}}

**Example**

Does the duration of treatment change with the dose? The groups must be in the order of the doses.

```python
ts.stat.jonckheere([placebo, low, high])
```

## `friedman`

{{stat friedman}}

**Example**

One row for each subject, one column for each visit:

```python
visits = adqs.pivot(index="USUBJID", columns="AVISIT", values="AVAL")
ts.stat.friedman(visits[["Week 8", "Week 16", "Week 24"]])
```

## `ks_test`

{{stat ks_test}}

**Examples**

```python
ts.stat.ks_test(high, placebo)
```

Small groups, with both methods:

```python
methods = ["asymptotic", "exact"]
answers = [ts.stat.ks_test(x, y, name) for name in methods]
pd.DataFrame(answers, index=methods)[["statistic", "p_value"]]
```

## `ansari_bradley`

{{stat ansari_bradley}}

**Example**

```python
ts.stat.ansari_bradley(high, placebo)
```

## `mood_test`

{{stat mood_test}}

**Example**

```python
ts.stat.mood_test(high, placebo)
```
