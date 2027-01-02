# Stratified analyses

These functions compare two groups within strata, for example within each sex or site, and combine the
results. Each stratum is one row: the events of the first group, then those of the second group.

The examples on this page use these data:

```python
import pandas as pd
import tabsummary as ts
```

The subjects who stopped treatment early, on the high dose and on placebo. The first row holds the women, the second
row the men:

```python
events = [[22, 19], [23, 9]]
denominator = [[35, 53], [37, 33]]
```

## `cmh`

{{stat cmh}}

**Examples**

```python
ts.stat.cmh(events, denominator)
```

For more than two groups or categories, give one table for each stratum. Here, each subject has the severity
of the worst adverse event: 0 for no event, 1 for mild, 2 for moderate and 3 for severe. The groups are 1 for placebo,
2 for the low dose and 3 for the high dose:

```python
adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv").query("TRTEMFL == 'Y'")
severity = adae["AESEV"].map({"MILD": 1, "MODERATE": 2, "SEVERE": 3})
worst = adsl["USUBJID"].map(severity.groupby(adae["USUBJID"]).max())
worst = worst.fillna(0).astype(int).rename("worst")
tables = [pd.crosstab(some["TRT01AN"], worst) for _, some in adsl.groupby("SEX")]
tables[0]
```

```python
ts.stat.cmh(tables)
```

The severity has an order, so its mean score can be compared too. If the doses have an order, look at the correlation:

```python
kinds = ["any difference", "row means", "correlation"]
answers = [ts.stat.cmh(tables, kind=name) for name in kinds]
pd.DataFrame(answers, index=kinds)[["statistic", "df", "p_value"]]
```

All scores:

```python
scores = ["table", "rank", "ridit", "modridit"]
answers = [ts.stat.cmh(tables, kind="row means", scores=name) for name in scores]
pd.DataFrame(answers, index=scores)[["statistic", "df", "p_value"]]
```

Your own scores, here the doses in mg, and a severe event that counts three times a moderate one:

```python
ts.stat.cmh(
    tables, kind="correlation", row_scores=[0, 54, 81], column_scores=[0, 1, 2, 6]
)
```

## `common_risk_difference`

{{stat common_risk_difference}}

**Examples**

```python
ts.stat.common_risk_difference(events, denominator)
```

All methods:

```python
methods = ["mantel-haenszel", "miettinen-nurminen", "miettinen-nurminen cmh weights"]
methods += ["newcombe", "minimum risk", "minimum risk uncorrected", "summary score"]
answers = [ts.stat.common_risk_difference(events, denominator, name) for name in methods]
pd.DataFrame(answers, index=methods)[["estimate", "conf_low", "conf_high", "p_value"]]
```

## `common_risk_ratio`

{{stat common_risk_ratio}}

**Example**

```python
ts.stat.common_risk_ratio(events, denominator)
```

## `common_odds_ratio`

{{stat common_odds_ratio}}

**Examples**

```python
ts.stat.common_odds_ratio(events, denominator)
```

With exact limits, for small counts:

```python
ts.stat.common_odds_ratio(events, denominator, method="exact")
```

## `stratified_proportion`

{{stat stratified_proportion}}

**Examples**

One group only, here the high dose: 22 of 35 women and 23 of 37 men.

```python
ts.stat.stratified_proportion([22, 23], denominator=[35, 37])
```

With your own weights, for a population with 60% women:

```python
ts.stat.stratified_proportion([22, 23], denominator=[35, 37], weights=[60, 40])
```

## `breslow_day`

{{stat breslow_day}}

**Examples**

```python
ts.stat.breslow_day(events, denominator)
```

Without the adjustment of Tarone:

```python
ts.stat.breslow_day(events, denominator, tarone=False)
```

## `zelen`

{{stat zelen}}

**Example**

```python
ts.stat.zelen(events, denominator)
```

## `gail_simon`

{{stat gail_simon}}

**Examples**

```python
ts.stat.gail_simon(events, denominator)
```

For any other effect, such as differences of means in three regions:

```python
ts.stat.gail_simon(estimates=[-2.1, -0.4, 1.3], std_errors=[0.8, 0.9, 1.0])
```

## `mantel_fleiss`

{{stat mantel_fleiss}}

**Example**

```python
ts.stat.mantel_fleiss(events, denominator)
```

## `van_elteren`

{{stat van_elteren}}

**Example**

The duration of treatment, compared within women and within men:

```python
high = adsl.query("TRT01A == 'Xanomeline High Dose'")
placebo = adsl.query("TRT01A == 'Placebo'")
ts.stat.van_elteren(high["TRTDURD"], placebo["TRTDURD"], high["SEX"], placebo["SEX"])
```
