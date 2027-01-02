# Means

Tests and confidence intervals for means. For the same tests in a table, see
[`.add_comparison()`](../table/add_comparison.md).

The examples on this page use these data:

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adpp = pd.read_csv("data/adpp.csv")
adqs = pd.read_csv("data/adqs.csv")

high = adsl.query("TRT01A == 'Xanomeline High Dose'")["WEIGHTBL"]
placebo = adsl.query("TRT01A == 'Placebo'")["WEIGHTBL"]
groups = {name: values for name, values in adsl.groupby("TRT01A")["WEIGHTBL"]}
```

## `t_test`

{{stat t_test}}

**Examples**

The difference of two means, the first group minus the second:

```python
ts.stat.t_test(high, placebo)
```

With one variance for both groups:

```python
ts.stat.t_test(high, placebo, equal_variances=True)
```

The same subjects twice, here the ADAS-Cog score at Week 24 and at baseline:

```python
week_24 = adqs.query("AVISIT == 'Week 24'")
ts.stat.t_test(week_24["AVAL"], week_24["BASE"], paired=True)
```

One group against a fixed value:

```python
ts.stat.t_test(placebo, mean=65)
```

Noninferiority: is the mean of the high dose higher than the mean of placebo minus 5 kg?

```python
ts.stat.t_test(high, placebo, not_worse_by=5, higher_is_better=True)
```

Equivalence: do the means of both groups differ by less than 8 kg?

```python
ts.stat.t_test(high, placebo, equal_within=8)
```

## `mean_ci`

{{stat mean_ci}}

**Example**

```python
ts.stat.mean_ci(placebo)
```

## `median_ci`

{{stat median_ci}}

**Example**

```python
ts.stat.median_ci(placebo)
```

## `sd_ci`

{{stat sd_ci}}

**Example**

```python
ts.stat.sd_ci(placebo)
```

## `geometric_mean_ci`

{{stat geometric_mean_ci}}

**Example**

```python
cmax = adpp.loc[adpp["PARAMCD"] == "CMAX", ["USUBJID", "AVAL"]].merge(adsl)
ts.stat.geometric_mean_ci(cmax["AVAL"])
```

## `geometric_mean_ratio`

{{stat geometric_mean_ratio}}

**Example**

Cmax of the high dose divided by that of the low dose, with a 90% interval:

```python
ts.stat.geometric_mean_ratio(
    cmax.query("TRT01A == 'Xanomeline High Dose'")["AVAL"],
    cmax.query("TRT01A == 'Xanomeline Low Dose'")["AVAL"],
    confidence=0.90,
)
```

## `anova`

{{stat anova}}

**Example**

`groups` holds the weights of each treatment group, by name.

```python
ts.stat.anova(groups)
```

## `welch_anova`

{{stat welch_anova}}

**Example**

```python
ts.stat.welch_anova(groups)
```

## `equal_variances`

{{stat equal_variances}}

**Example**

Two groups, with the default method:

```python
ts.stat.equal_variances([high, placebo])
```

Three groups, with each method that allows it:

```python
methods = ["brown-forsythe", "levene", "levene absolute", "bartlett"]
answers = [ts.stat.equal_variances(groups, name) for name in methods]
pd.DataFrame(answers, index=methods)[["statistic", "df", "df2", "p_value"]]
```

## `effect_size`

{{stat effect_size}}

**Examples**

```python
ts.stat.effect_size(high, placebo)
```

All methods, for the first group minus the second and the other way round. With `"glass"` the size changes
too, because it uses the SD of the second group:

```python
methods = ["cohen", "hedges", "glass"]
answers = [ts.stat.effect_size(high, placebo, name) for name in methods]
answers += [ts.stat.effect_size(placebo, high, name) for name in methods]
pd.DataFrame(answers, index=methods * 2)[["estimate", "conf_low", "conf_high"]]
```

## `standardized_difference`

{{stat standardized_difference}}

**Example**

```python
ts.stat.standardized_difference(high, placebo)
```

## `normality`

{{stat normality}}

**Examples**

```python
ts.stat.normality(placebo)
```

All tests, for the weight and for the days of treatment on the high dose:

```python
days = adsl.query("TRT01A == 'Xanomeline High Dose'")["TRTDURD"]
methods = ["shapiro-wilk", "anderson-darling", "cramer-von mises", "kolmogorov-smirnov"]
answers = [ts.stat.normality(placebo, name) for name in methods]
answers += [ts.stat.normality(days, name) for name in methods]
pd.DataFrame(answers, index=methods * 2)[["statistic", "p_value", "note"]]
```

## `dip`

{{stat dip}}

**Examples**

The flippers of penguins, all three species together:

```python
penguins = pd.read_csv("data/penguins.csv")
ts.stat.dip(penguins["flipper_length"])
```

One species:

```python
ts.stat.dip(penguins.query("species == 'Gentoo'")["flipper_length"])
```

A variable with text stops with an error:

```{.python .error}
ts.stat.dip(penguins["species"])
```
