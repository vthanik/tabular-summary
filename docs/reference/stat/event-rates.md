# Event rates

Events per time at risk, for example per 100 subject-years. For rates in a table, see
[`.add_rate()`](../table/add_rate.md).

The examples on this page use these data:

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
```

The first rash of each subject, and the years at risk until then:

```python
first = adae.query("AEDECOD == 'Rash' and TRTEMFL == 'Y'").groupby("USUBJID")["ASTDY"].min()
adsl["RASHDY"] = adsl["USUBJID"].map(first)
```

## `time_at_risk`

{{stat time_at_risk}}

**Examples**

```python
risk = ts.stat.time_at_risk(
    adsl["RASHDY"] / 365.25, adsl["TRTDURD"] / 365.25, group=adsl["TRT01A"]
)
risk["Xanomeline High Dose"]
```

| Part of the result | Meaning |
|---|---|
| `events` | Subjects with the event during their follow-up |
| `person_time` | The sum of the times at risk |
| `n` | All subjects |
| `late` | Subjects whose event came after the end of their follow-up. It is not counted |
| `time`, `event` | One value for each subject, for [`kaplan_meier`](survival.md#kaplan_meier) |

`rate()` gives the rate, with the parameters `per`, `method` and `confidence` of [`rate`](#rate):

```python
risk["Xanomeline High Dose"].rate(per=10)
```

## `rate`

{{stat rate}}

**Examples**

`risk` holds the number of subjects with the event, `events`, and their time at risk, `person_time`:

```python
high, placebo = risk["Xanomeline High Dose"], risk["Placebo"]
ts.stat.rate(high.events, high.person_time)
```

With your own numbers, 28 events in 310 years:

```python
ts.stat.rate(28, 310)
```

All methods, and for no event in 310 years:

```python
methods = ["exact", "byar", "normal", "log"]
answers = [ts.stat.rate(28, 310, method=name) for name in methods]
answers += [ts.stat.rate(0, 310, method=name) for name in methods]
pd.DataFrame(answers, index=methods * 2)[["estimate", "conf_low", "conf_high"]]
```

## `rate_difference`

{{stat rate_difference}}

**Examples**

```python
ts.stat.rate_difference(
    [high.events, placebo.events], [high.person_time, placebo.person_time]
)
```

Both methods, for 28 events against 12, and for 5 against none:

```python
methods = ["miettinen-nurminen", "normal"]
years = [310, 295]
answers = [ts.stat.rate_difference([28, 12], years, method=name) for name in methods]
answers += [ts.stat.rate_difference([5, 0], years, method=name) for name in methods]
pd.DataFrame(answers, index=methods * 2)[["estimate", "conf_low", "conf_high", "p_value"]]
```

## `rate_ratio`

{{stat rate_ratio}}

**Examples**

```python
ts.stat.rate_ratio(
    [high.events, placebo.events], [high.person_time, placebo.person_time]
)
```

The exact method, for few events:

```python
ts.stat.rate_ratio(
    [high.events, placebo.events],
    [high.person_time, placebo.person_time],
    method="exact",
)
```

All methods for the same numbers of events:

```python
methods = ["log", "exact", "exact by likelihood", "mid-p"]
answers = [ts.stat.rate_ratio([28, 12], years, name) for name in methods]
answers += [ts.stat.rate_ratio([5, 0], years, name) for name in methods]
pd.DataFrame(answers, index=methods * 2)[["estimate", "conf_low", "conf_high", "p_value"]]
```

## `stratified_rate_ratio`

{{stat stratified_rate_ratio}}

**Example**

One row for each stratum, the first group first:

```python
ts.stat.stratified_rate_ratio([[8, 3], [20, 9]], [[90, 85], [220, 210]])
```

## `poisson_test`

{{stat poisson_test}}

**Examples**

Is a rate of 28 events in 310 years higher than the known rate of 5 per 100 years?

```python
ts.stat.poisson_test(28, 310, rate=5, alternative="greater")
```

All methods, for a rate that is different from 5:

```python
methods = ["exact", "exact by likelihood", "mid-p"]
answers = [ts.stat.poisson_test(28, 310, rate=5, method=name) for name in methods]
pd.DataFrame(answers, index=methods)[["p_value", "conf_low", "conf_high"]]
```
