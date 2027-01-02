# `tabsummary.stat`

Every statistic is also a function in `ts.stat`. Use it if you need one number or one test, without
a table. Click a name in the lists below for its parameters and examples.

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
high = adsl.query("TRT01A == 'Xanomeline High Dose'")["WEIGHTBL"]
placebo = adsl.query("TRT01A == 'Placebo'")["WEIGHTBL"]

ts.stat.t_test(high, placebo)
```

**Input.** `x`, `y`, `time`, `event`, `group` and similar parameters are lists of values: a Python
list, a NumPy array, or a variable of a data frame. Missing values are left out. The functions for
percentages take counts instead: `events` is the number of subjects with the event in each group, and
`denominator` the number of all subjects.

```python
ts.stat.risk_difference(events=[28, 12], denominator=[75, 75])
```

**Result.** A descriptive statistic is a number. A test or an estimate is an `Answer`. It prints one
line for each value, in three parts: the estimate, the test, and more numbers of the method. A
function with several results prints a table with one row for each:

```python
groups = {name: rows["WEIGHTBL"] for name, rows in adsl.groupby("TRT01A")}
ts.stat.tukey(groups)
```

A model is a `Fit`, which [`.add_model()`](table/add_model.md) shows as a table. Its parts are explained in
[Models](stat/models.md).

Write the name of a line after a dot to use its value. The numbers are not rounded then. Values below
`More` are in a dictionary.

```python
answer = ts.stat.t_test(high, placebo)
answer.p_value, answer.more["sd_pooled"]
```

The parts of an `Answer`:

| Part | Meaning |
|---|---|
| `measure` | What was estimated or tested, such as `"mean difference"` |
| `estimate`, `std_error` | The estimate and its standard error. A ratio has no `std_error`: its error is on the log scale |
| `conf_low`, `conf_high` | The confidence interval |
| `confidence`, `conf_method` | Its level, such as `0.95`, and how it was calculated |
| `statistic`, `df`, `df2` | The test statistic and its degrees of freedom. `df2` is the second number of an F test |
| `p_value`, `method` | The p-value and the name of the test |
| `n` | How many values were used |
| `note` | What you should know about the result, in one sentence |
| `more` | Other numbers of the method, by name |

A part is `None` if the function does not give it, and `nan` if it cannot be calculated from these data. `note` often
says why.

`as_dict()` gives all parts but `more`. Several answers make a data frame:

```python
answers = [ts.stat.t_test(groups[name], placebo) for name in ["Xanomeline Low Dose", "Xanomeline High Dose"]]
pd.DataFrame(answers, index=["Xanomeline Low Dose", "Xanomeline High Dose"])[["estimate", "conf_low", "p_value"]]
```

**Methods.** `help(ts.stat.risk_difference)` lists the methods of a function, with the option of SAS
or R that gives the same result. If you know the name of a statistic in SAS or R, search for it with
[`ts.stat.find`](#find), or see [SAS and R equivalents](../guide/names.md).

## `find`

{{stat find}}

**Examples**

```python
ts.stat.find("PROC FREQ")
```

```python
ts.stat.find("compare two percents")
```

{{statistics}}
