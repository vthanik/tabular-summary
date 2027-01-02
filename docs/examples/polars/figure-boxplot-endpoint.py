import polars as pl
import tabreport as tr

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adlb = pl.read_csv("data/adlb.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={"TRT01A": "Treatment"},
)
# One row for each patient: the last value after baseline
after = adlb.filter(pl.col("PARAMCD") == "CREAT", pl.col("AVISITN") > 1)
after = after.drop_nulls(["AVAL", "BASE"]).sort("AVISITN")
last = after.unique("USUBJID", keep="last", maintain_order=True).select(
    "USUBJID", "BASE", "AVAL", "CHG"
)
both = last.rename({"BASE": "Baseline", "AVAL": "Last value"}).unpivot(
    ["Baseline", "Last value"],
    index="USUBJID",
    variable_name="TIME",
    value_name="VALUE",
)

model = (
    safety.table(last)
    .add_summary("CHG", stats="mean")
    .add_comparison(
        "adjusted mean",
        "difference (ci)",
        "p-value",
        reference="Placebo",
        covariates="BASE",
    )
    .precision(".1f", p=".3f")
    .numbers
)
model = model.filter(pl.col("kind") != "summary")
values = safety.plot.boxplot(
    both,
    "VALUE",
    x="TIME",
    levels={"TIME": ["Baseline", "Last value"]},
    labels={"TIME": "", "VALUE": "Creatinine (umol/L)"},
).means()
changes = (
    safety.plot.boxplot(last, "CHG", labels={"CHG": "Change (umol/L)"})
    .means()
    .add_refline(y=0)
)
rows = {
    "Adjusted mean": "mean",
    "Difference from placebo": "difference",
    "95% CI": "difference ci low",
    "p-value": "p",
}
for name, statistic in rows.items():
    some = model.filter(pl.col("statistic") == statistic)
    changes = changes.add_table(some, text="text", x="group", label=name)
figure = ts.plot.combine([values, changes], width_ratios=[5, 4]).layout(
    width=9, height=5
)

(
    tr.Report(figure)
    .title(
        "Figure 14.3.4.13",
        "Creatinine: baseline, last value and change",
        "Safety population",
    )
    .add_footnote(
        "Adjusted mean, difference and p-value: ANCOVA with the baseline value."
    )
    .save(
        "figure-boxplot-endpoint.pdf",
        "figure-boxplot-endpoint.docx",
        "figure-boxplot-endpoint.rtf",
        "figure-boxplot-endpoint.xlsx",
    )
)
