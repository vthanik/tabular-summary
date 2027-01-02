"""Build the website: ``python tools/build_site.py``, then open site/_site/index.html.

Every example and every ``python`` block of a page is run, so that the site shows
what the code really does. An error in one of them stops the build.

``python tools/build_site.py --draft`` leaves out what does not run yet, and lists it.
"""

from __future__ import annotations

import ast
import colorsys
import contextlib
import csv
import hashlib
import inspect
import io
import json
import os
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import textwrap
import tomllib
import warnings
import zipfile
from collections import Counter
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from html import escape
from pathlib import Path
from typing import Any
from unittest import mock

import check_names
import findable
import matplotlib
import pypdfium2
import see_data
import stat_words
import tabreport as tr
from graph_layout import graph_layout, graph_names
from PIL import Image, ImageChops

import tabsummary as ts

matplotlib.use("Agg")  # Plots need no window.

ROOT = Path(__file__).parents[1]
DOCS, SITE = ROOT / "docs", ROOT / "site-new"
DONE = ROOT / "site"
"""The finished site. The old one stays until the new one is ready."""
EXAMPLES_OF = DOCS / "examples"
OUT = SITE / "pages"
DRAFT = "--draft" in sys.argv
WEB = "https://vthanik.github.io/tabsummary/examples/data/"
LONG = 40
"""A table with more rows is shown in part, with a button for the rest."""

EXAMPLES = {
    "Clinical trial": {
        "Disposition": "screening enrolment enrolment-month disposition "
        "disposition-reasons disposition-groups disposition-periods "
        "disposition-treatment-trial visits criteria deviations "
        "populations populations-treated populations-site populations-reasons "
        "questionnaires figure-flow figure-dates",
        "Demographics and baseline": "demographics frequency medical-history "
        "medications medications-name substance-use",
        "Exposure": "exposure exposure-patient-years exposure-dose "
        "exposure-cycles exposure-changes exposure-vaccine",
        "Efficacy": "response response-subgroups response-dose survival-trial "
        "survival-time-points "
        "survival-stage subgroups ancova ancova-visits intercurrent-events "
        "intercurrent-events-visits figure-survival "
        "figure-hazard figure-states figure-forest figure-waterfall figure-swimmer "
        "figure-spider figure-ecdf",
        "Adverse events": "adverse-events-overview "
        "adverse-events-overview-severe adverse-events-overview-serious "
        "adverse-events-overview-difference "
        "serious-adverse-events adverse-events-of-interest "
        "adverse-events-special-interest adverse-events-interest-difference "
        "adverse-events-query adverse-events-narrow-broad adverse-events-topics "
        "adverse-events-class-term "
        "adverse-events-any-event adverse-events-rows "
        "adverse-events-descending "
        "adverse-events-subjects-events adverse-events-columns "
        "adverse-events-sex adverse-events-how-often "
        "adverse-events-how-often-term "
        "adverse-events-severity adverse-events-severity-class "
        "adverse-events-grade adverse-events-grade-columns adverse-events-related "
        "adverse-events-difference adverse-events-risk-difference "
        "adverse-events-more-frequent adverse-events-pooled-doses "
        "adverse-events-strata adverse-events-men adverse-events-exposure "
        "adverse-events-exposure-grade adverse-events-rate-difference "
        "adverse-events-event-rate adverse-events-event-rate-difference "
        "adverse-events-rate-periods "
        "adverse-events-dose dose-limiting-toxicity application-site-events "
        "adverse-events-time adverse-events-time-blocks adverse-events-age "
        "adverse-events-age-columns adverse-events-demographics "
        "deaths deaths-compared deaths-subjects "
        "figure-dots figure-radar figure-incidence figure-onset figure-heatmap "
        "figure-venn "
        "figure-upset figure-event-duration figure-timeline figure-profile",
        "Vaccine reactions": "reactions-grade reactions-any reactions-fever "
        "reactions-duration diary diary-days diary-staff",
        "Injection site": "injection-events injection-size injection-subjects "
        "injection-visits",
        "Laboratory": "lab-by-visit lab-change-beside lab-shift lab-shift-visits "
        "lab-shift-missing "
        "lab-shift-grade lab-grade-visit lab-change-range lab-grade-increase "
        "urinalysis "
        "lab-grade lab-grade-columns lab-worsening "
        "lab-marked lab-levels lab-last-value lab-low-high lab-new-abnormal "
        "lab-highest-lowest lab-one-page "
        "liver-overview lab-liver liver-shift liver-quadrants "
        "liver-events liver-biopsy liver-restart "
        "liver-restart-times figure-boxplot-limits figure-boxplot-endpoint "
        "figure-shift figure-shift-panels figure-liver figure-profile-liver "
        "figure-lab-available figure-with-table",
        "Vital signs and ECG": "vital-below vital-beside vital-columns "
        "vital-statistics vital-change-rows vital-blood-pressure vital-listing "
        "ecg ecg-by-visit ecg-limits-visits ecg-categories ecg-increase-rows "
        "ecg-findings ecg-difference "
        "figure-means figure-boxplot figure-boxplot-means figure-ecg-difference",
        "Pharmacokinetics": "concentration-time concentration-subjects "
        "concentration-statistics concentration "
        "pk-parameters pk-parameters-subjects pk-cohorts dose-proportionality "
        "food-effect crossover "
        "figure-concentration figure-concentration-log "
        "figure-concentration-subjects figure-concentration-each",
        "Listings": "listing adverse-events-listing patient-listing deaths-listing "
        "disposition-listing lab-listing liver-listing ecg-listing",
    },
    "Articles": {
        "Participants": "table-one table-one-article table-one-by-group "
        "table-one-journal table-one-balance every-column first-rows "
        "figure-flow-article",
        "Comparing groups": "means-groups means-by-day by-outcome before-after "
        "correlations growth injuries injury-rates combined figure-scatter "
        "figure-pairs",
        "Regression": "models-beside factors-yes-no figure-odds",
        "Survival": "survival-article factors-survival figure-survival-article",
        "One trial, from start to end": "trial-characteristics trial-difference "
        "trial-cross trial-response trial-death trial-survival",
        "Agreement and diagnosis": "diagnosis figure-roc figure-agreement",
        "Reviews and existing results": "review-studies finished-numbers figure-review",
        "Other data": "sales cars",
    },
    "More": {
        "Page and layout": "page-header one-page-each wide-table no-data "
        "several-outputs footnotes coloured-cells fonts-borders",
    },
}
"""The order of a study report (ICH E3), without its numbers: each company has its
own. The articles are in the order of a paper. In each section the tables come first,
then the figures."""
MENU = {
    "enrolment": "Enrollment by site",
    "enrolment-month": "Enrollment by month",
    "disposition": "Overview",
    "disposition-reasons": "Detailed reasons",
    "disposition-groups": "Reasons in groups",
    "disposition-periods": "By study period",
    "disposition-treatment-trial": "Treatment and trial",
    "criteria": "Criteria not met",
    "populations": "Populations",
    "populations-treated": "Populations, all treated",
    "populations-site": "Populations by site",
    "populations-reasons": "Reasons for exclusion",
    "questionnaires": "Questionnaires",
    "figure-flow": "Patient flow (CONSORT)",
    "figure-dates": "Histogram of enrollment",
    "demographics": "Overview",
    "frequency": "Cumulative percentages",
    "medications-name": "Medications by name",
    "substance-use": "Tobacco, alcohol, caffeine",
    "exposure": "Overview",
    "exposure-patient-years": "Duration and patient-years",
    "exposure-dose": "Dose, duration, patient-years",
    "exposure-cycles": "Cycles and dose intensity",
    "exposure-changes": "Delays, reductions, missed doses",
    "exposure-vaccine": "Vaccine doses",
    "response-subgroups": "Response by subgroup",
    "response-dose": "Response by dose and line",
    "survival-time-points": "Survival at time points",
    "survival-stage": "Survival by stage",
    "subgroups": "Survival by subgroup",
    "ancova": "Change at week 24 (ANCOVA)",
    "ancova-visits": "Change by visit (ANCOVA)",
    "intercurrent-events-visits": "Intercurrent events by visit",
    "figure-hazard": "Hazard over time",
    "figure-states": "On and off treatment",
    "figure-forest": "Forest plot",
    "figure-waterfall": "Waterfall plot",
    "figure-swimmer": "Swimmer plot",
    "figure-spider": "Spider plot",
    "figure-ecdf": "Cumulative distribution",
    "adverse-events-overview": "Overview",
    "adverse-events-overview-severe": "Overview, all and severe",
    "adverse-events-overview-serious": "Overview, serious in a block",
    "adverse-events-overview-difference": "Overview, compared",
    "serious-adverse-events": "Serious events",
    "adverse-events-of-interest": "One event of interest",
    "adverse-events-special-interest": "Events of special interest",
    "adverse-events-interest-difference": "Event of interest, compared",
    "adverse-events-query": "By query, narrow and broad",
    "adverse-events-narrow-broad": "Narrow beside broad",
    "adverse-events-topics": "Groups of similar terms",
    "adverse-events-class-term": "By class and term",
    "adverse-events-any-event": "By class, with any event",
    "adverse-events-rows": "Subjects and events in rows",
    "adverse-events-descending": "By frequency",
    "adverse-events-subjects-events": "Patients and events",
    "adverse-events-columns": "Patients and events in columns",
    "adverse-events-sex": "By sex",
    "adverse-events-how-often": "Events per patient",
    "adverse-events-how-often-term": "Events per patient and term",
    "adverse-events-severity": "By severity",
    "adverse-events-severity-class": "By severity and class",
    "adverse-events-grade": "By grade group",
    "adverse-events-grade-columns": "By grade, in columns",
    "adverse-events-related": "By relationship to drug",
    "adverse-events-difference": "Compared with placebo",
    "adverse-events-risk-difference": "By risk difference",
    "adverse-events-more-frequent": "More frequent than with placebo",
    "adverse-events-pooled-doses": "Each dose and all doses",
    "adverse-events-strata": "Stratified by study",
    "adverse-events-men": "In one sex only",
    "adverse-events-exposure": "Exposure-adjusted",
    "adverse-events-exposure-grade": "Exposure-adjusted, by grade",
    "adverse-events-rate-difference": "Exposure-adjusted, compared",
    "adverse-events-event-rate": "Per 100 patient-years",
    "adverse-events-event-rate-difference": "Per 100 patient-years, compared",
    "adverse-events-rate-periods": "Rates in two periods",
    "adverse-events-dose": "After each dose",
    "application-site-events": "Application site events",
    "adverse-events-time": "By time on treatment",
    "adverse-events-time-blocks": "In blocks of time",
    "adverse-events-age": "By age group",
    "adverse-events-age-columns": "By age, in columns",
    "adverse-events-demographics": "By sex, age and race",
    "deaths-subjects": "Deaths, with a list",
    "deaths-compared": "Deaths, compared",
    "figure-dots": "Dot plot",
    "figure-radar": "Radar plot",
    "figure-incidence": "Time to discontinuation",
    "figure-onset": "Time to the first event",
    "figure-event-duration": "Start and length of events",
    "figure-heatmap": "Heat map",
    "figure-venn": "Venn diagram",
    "figure-upset": "UpSet plot",
    "figure-timeline": "Timeline of one patient",
    "reactions-grade": "By highest grade",
    "reactions-any": "Any reaction",
    "reactions-fever": "Fever",
    "reactions-duration": "Duration",
    "diary": "Diary cards",
    "diary-days": "Diary entries on each day",
    "diary-staff": "Diary entries by the staff",
    "injection-events": "Injections and events",
    "injection-size": "Size and effect",
    "injection-subjects": "Each subject",
    "injection-visits": "By visit",
    "lab-by-visit": "By visit",
    "lab-change-beside": "Change beside the value",
    "lab-shift": "Shift from baseline",
    "lab-shift-visits": "Shift at each visit",
    "lab-shift-missing": "Shift with missing values",
    "lab-shift-grade": "Shift to the worst grade",
    "lab-grade-visit": "Grade at each visit",
    "lab-change-range": "Change to low or high",
    "lab-grade-increase": "Increase of the grade",
    "urinalysis": "Urinalysis",
    "lab-grade": "Worst grade",
    "lab-grade-columns": "Worst grade in columns",
    "lab-worsening": "Worse than at baseline",
    "lab-marked": "Marked abnormalities",
    "lab-levels": "Values beyond limits",
    "lab-last-value": "Last value beyond limits",
    "lab-low-high": "Low or high values",
    "lab-new-abnormal": "New low or high values",
    "lab-highest-lowest": "Highest and lowest values",
    "lab-one-page": "One test on one page",
    "liver-overview": "Liver findings, overview",
    "liver-shift": "Liver tests, shift",
    "liver-quadrants": "Liver tests by quadrant",
    "liver-restart": "Restart after a liver event",
    "liver-restart-times": "Times around a restart",
    "figure-shift": "Baseline and highest value",
    "figure-shift-panels": "Shift, a panel per treatment",
    "figure-liver": "Hy's law plot",
    "figure-profile-liver": "Liver tests of one patient",
    "figure-lab-available": "Results available by visit",
    "figure-with-table": "Figure and table on a page",
    "vital-below": "Change below the value",
    "vital-beside": "Change beside the value",
    "vital-columns": "One column per statistic",
    "vital-statistics": "Treatments below each other",
    "vital-change-rows": "Categories of the change",
    "vital-blood-pressure": "Blood pressure categories",
    "vital-listing": "Labels in separate columns",
    "ecg": "QTc above the limits",
    "ecg-by-visit": "ECG by visit",
    "ecg-limits-visits": "New values above limits, by visit",
    "ecg-categories": "ECG categories",
    "ecg-increase-rows": "ECG increase, in rows",
    "ecg-difference": "Difference from placebo",
    "figure-means": "Mean change by visit",
    "figure-boxplot": "Box plot by visit",
    "figure-boxplot-means": "Box plot above the means",
    "figure-boxplot-limits": "Box plot with normal limits",
    "figure-boxplot-endpoint": "Baseline, last value, change",
    "figure-ecg-difference": "Plot of the difference",
    "concentration-time": "Concentration by time",
    "concentration-subjects": "Concentration, each subject",
    "concentration-statistics": "Concentration, all statistics",
    "concentration": "Parameters",
    "pk-parameters": "Parameters, all statistics",
    "pk-parameters-subjects": "Parameters of each subject",
    "pk-cohorts": "Parameters, groups compared",
    "food-effect": "Food effect",
    "crossover": "Crossover trial",
    "figure-concentration": "Concentration curve",
    "figure-concentration-log": "Linear and logarithmic",
    "figure-concentration-subjects": "Curve of each subject",
    "figure-concentration-each": "A page for each subject",
    "listing": "Adverse events",
    "adverse-events-listing": "Several variables in one column",
    "patient-listing": "One patient on each page",
    "deaths-listing": "Deaths",
    "disposition-listing": "Unclear reasons for stopping",
    "lab-listing": "High laboratory values",
    "liver-listing": "Liver tests with flags",
    "ecg-listing": "ECG with flags",
    "table-one-article": "Table 1 of an article",
    "table-one-by-group": "Table 1 by group",
    "table-one-journal": "Table 1, journal layout",
    "table-one-balance": "Balance of the groups",
    "first-rows": "First rows of the data",
    "figure-flow-article": "Flow of the participants",
    "means-groups": "Means (mean ± SD)",
    "means-by-day": "Means on several days",
    "by-outcome": "With and without the outcome",
    "injury-rates": "Injury rates",
    "combined": "Several blocks in one table",
    "figure-scatter": "Scatter plot",
    "figure-pairs": "Scatter plots in a grid",
    "models-beside": "Three linear models",
    "factors-yes-no": "Logistic model",
    "figure-odds": "Odds ratio plot",
    "survival-article": "By sex",
    "factors-survival": "Cox model",
    "figure-survival-article": "Curves of two groups",
    "trial-characteristics": "Characteristics",
    "trial-difference": "Difference",
    "trial-cross": "Cross table",
    "trial-response": "Logistic model",
    "trial-death": "Cox model",
    "trial-survival": "Survival",
    "figure-roc": "ROC curves",
    "figure-agreement": "Bland-Altman plot",
    "finished-numbers": "Numbers from another program",
    "figure-review": "Forest plot of a review",
    "page-header": "Page header and footer",
    "one-page-each": "One page for each value",
    "wide-table": "A wide table",
    "several-outputs": "Several outputs in one file",
}
"""Short names for the menu, which stand below the name of their group: "By severity"
below "Adverse events". An example that is not here has its title in the menu."""
REFERENCE = {
    "Tables": {
        "making": (
            "Start a table",
            "Say who is counted and what stands where. For a study with several data "
            "frames start with `subject_data`, for one data frame with `table`. "
            "`concat` puts small tables below each other.",
            "subject_data table concat describe correlations",
        ),
        "table/rows": (
            "Add rows and comparisons",
            "Steps of a table. Most add rows, and `add_all` the rows of all columns. "
            "`add_comparison` adds the differences, "
            "ratios and p-values, `add_missing` the number of missing values, and "
            "`add_denominator` the number that is 100%. "
            "Every step returns a table, so you can chain them.",
            "add_count add_summary add_all add_rate add_survival add_model "
            "add_numbers add_comparison add_missing add_denominator",
        ),
        "table/using": (
            "Decimals and results",
            "Steps and properties that set the decimals, give the numbers behind the "
            "table, or pass it on.",
            "precision frame numbers explain to_gt pipe",
        ),
        "table/look": (
            "Titles, borders and files",
            "",
            "title add_footnote column_headers row_labels row_groups "
            "stat_labels cells borders blank_lines replace_text formats no_data "
            "theme page page_header page_footer page_breaks save",
        ),
        "errors": ("Errors and warnings", "", ""),
    },
    "Figures": {
        "plot/time-to-event": (
            "Time to event",
            "Curves of the time to an event, such as death or progression.",
            "survival cumulative_incidence hazard",
        ),
        "plot/effects": (
            "Effects",
            "Differences and ratios between groups.",
            "forest dots volcano butterfly",
        ),
        "plot/tumor": (
            "Cancer trials",
            "Tumor size, response and time on treatment of each subject.",
            "waterfall swimmer spider",
        ),
        "plot/over-time": (
            "Over time",
            "Values at each visit, for groups or for single subjects.",
            "means lines concentration states",
        ),
        "plot/counts": (
            "Counts and distributions",
            "Frequencies of categories, distributions of numbers, and missing values.",
            "bars radar histogram boxplot ecdf heatmap missing",
        ),
        "plot/two-numbers": (
            "Two numeric columns",
            "Relations between two columns, and diagnostic plots.",
            "scatter pairs bland_altman dose_response roc qq",
        ),
        "plot/laboratory": (
            "Laboratory",
            "Laboratory values with their normal limits.",
            "shift hys_law",
        ),
        "plot/one-patient": (
            "One subject",
            "All data of a single subject over time.",
            "timeline profile",
        ),
        "plot/flow-and-sets": (
            "Flow and sets",
            "Numbers of subjects in the stages of a trial, and overlaps of categories.",
            "flow sankey sunburst venn upset",
        ),
        "plot/together": (
            "Several figures",
            "Figures beside and below each other, with the letters A, B and C.",
            "combine",
        ),
    },
}
"""The groups of the API reference: first the tables, then the figures."""
FIGURE = ts.plot.Figure | ts.plot.Combined
AS_PAGES = (
    "page-header",
    "one-page-each",
    "wide-table",
    "several-outputs",
    "figure-with-table",
)
"""Examples about the paper: a page header and a new page are only in the files."""
NO_TABS = ("lab-shift-missing",)
"""Every other example with a version in Polars shows its data before and after the
data steps. Here a new row is put together from two rows of one file, the patient and
the visit. Its page would say that the visit of a row had changed."""
KINDS = {
    "pdf": "PDF", "docx": "Word", "rtf": "RTF", "xlsx": "Excel", "py": "Python"
}  # fmt: skip


# ---- what the package makes -------------------------------------------------


class Made(dict[str, str]):
    """Finished HTML, by the word that stands for it in the Markdown.

    The tables are put in after the site is made, so nothing reads or changes them.
    """

    def put(self, html: str, stem: str) -> str:
        word = f"MADE-{stem}-{len(self)}-END"
        self[word] = html
        return word


PAGE, WIDE_PAGE = 710, 950
"""Room for a table in pixels: beside the list of the headings, and on a page without
it, such as an example or a guide that starts with ``hide: [toc]``."""


def shown(value: Any, room: int = PAGE) -> str:
    """HTML of what a block of code ends with."""
    if isinstance(value, ts.stat.Answer | list):
        return text(repr(value))
    if isinstance(value, FIGURE):
        return picture(value)
    if isinstance(value, tr.Report):
        return table(value, room)
    if isinstance(value, ts.Table):
        # The site makes a wide table smaller, so the paper must not limit it.
        return table(tr.Report(value).page(margins=0.25), room)
    kind = type(value).__module__.split(".")[0]
    if kind == "great_tables":
        return table(tr.Report(value), room)
    if kind in ("pandas", "polars") and hasattr(value, "columns"):
        return table(tr.Report(_as_text(value)).page(margins=0.25), room)
    return text(value if isinstance(value, str) else repr(value))


def text(words: str) -> str:
    wide = " wide" * (max(map(len, words.splitlines()), default=0) > 83)
    return f'<pre class="says{wide}">{escape(words.rstrip())}</pre>'


def _as_text(frame: Any) -> Any:
    """A data frame as it is printed: numbers with at most six digits."""
    import pandas as pd

    frame = frame if isinstance(frame, pd.DataFrame) else frame.to_pandas()

    return pd.DataFrame(
        {str(c): [see_data.printed(v) for v in frame[c]] for c in frame.columns}
    )


def table(report: tr.Report, room: int = PAGE) -> str:
    """The table as it is, on the background of the site.

    A table that is wider than ``room`` gets smaller letters, so that no cell is broken
    into two lines.
    """
    html = str(report._repr_html_())
    if "<img" in html:
        return f'<div class="made">{html}</div>'
    html = html.replace("background:#FFFFFF;color:#000000;", "")
    html = html.replace('style="color:#000000;padding', 'style="padding')
    html = re.sub(r"([\w-]+):([^;\"]*?)(#[0-9A-F]{6})", _night, html)
    # Without a class, the site puts a table in a box of its own, with a scrollbar.
    html = html.replace("<table ", '<table class="is-made" ')
    inches = [
        sum(map(float, re.findall(r'<col style="width:([\d.]+)in"', one)))
        for one in re.findall(r"<colgroup>.*?</colgroup>", html)
    ]
    fit = max(0.66, min(1.0, room / (96 * max(inches, default=0) + 10)))
    small = f' style="zoom:{fit:.2f}"' if fit < 1 else ""
    if small:  # A line thinner than one pixel can disappear: it keeps its thickness.
        html = re.sub(
            r"([\d.]+)pt (?=solid|double|dashed|dotted)",
            lambda line: f"{float(line[1]) / fit:.3f}pt ",
            html,
        )
    html = f'<div class="made"><div{small}>{html}</div></div>'
    if "trp-bar" in html:  # It has buttons of its own.
        return html
    return part(html, "rows") if html.count("<tr") > LONG else html


def picture(figure: Any) -> str:
    """The pages of a figure, as drawings that stay sharp."""
    return "".join(
        _as_image(one._bytes("svg").decode("utf-8"),
                  one._layout_of().width * 96 / 72, one)
        for one in figure._pages()
    )  # fmt: skip


def _as_image(svg: str, wide: float, figure: Any) -> str:
    import base64

    code = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    alt = escape(str(getattr(figure, "alt", "") or "The figure"))
    return (
        f'<img class="sheet" src="data:image/svg+xml;base64,{code}" alt="{alt}" '
        f'width="{wide:.0f}">'
    )


def _night(found: re.Match[str]) -> str:
    """A colour with a second one for the dark site: dark cells with light text."""
    name, before, color = found.groups()
    r, g, b = (int(color[i : i + 2], 16) / 255 for i in (1, 3, 5))
    hue, light, much = colorsys.rgb_to_hls(r, g, b)
    if name.startswith("background"):
        light, much = 0.2 + (1 - light) * 0.25, much * 0.6
    elif name == "color":
        light = 0.95 if light > 0.75 else 0.92 - light * 0.4
    else:
        light = 0.92 - light * 0.74
    dark = "".join(
        f"{round(x * 255):02X}" for x in colorsys.hls_to_rgb(hue, light, much)
    )
    return f"{name}:{before}light-dark({color},#{dark})"


def part(html: str, what: str) -> str:
    """The top of something long, with a button for the rest."""
    key = f"all-{what}-{len(html)}"
    return (
        f'<div class="long" markdown><input type="checkbox" id="{key}">\n\n{html}'
        f'\n\n<label for="{key}">Show all {what}</label></div>'
    )


def small_pages(name: str, into: Path) -> str:
    """All pages of a file beside each other. A click opens the PDF at that page."""
    out = []
    pdf = pypdfium2.PdfDocument(into / f"{name}.pdf")
    for number, page in enumerate(pdf, 1):
        dots = page.render(scale=1.2).to_pil().convert("RGB")
        dots.save(into / f"{name}-page-{number}.png", optimize=True)
        out.append(
            f'<a href="{name}.pdf#page={number}"><img src="{name}-page-{number}.png" '
            f'alt="Page {number} of {len(pdf)}" width="{dots.width}" '
            f'height="{dots.height}" loading="lazy"></a>'
        )
    return f'<div class="pages">{"".join(out)}</div>'


def sheets(report: tr.Report, stem: Path) -> str:
    """The first three pages of the file, without their empty edges."""
    paper = io.BytesIO()
    report.save(paper, format="pdf")
    pdf, out = pypdfium2.PdfDocument(paper.getvalue()), []
    for number in range(1, min(len(pdf), 3) + 1):
        page = pdf[number - 1].render(scale=2.2).to_pil().convert("RGB")
        blank = Image.new("RGB", page.size, "white")
        left, top, right, low = ImageChops.difference(page, blank).getbbox()
        # The same on both sides, so that a table in the center stays there.
        edge = max(0, min(left, page.width - right) - 9)
        page = page.crop((edge, max(0, top - 9), page.width - edge, low + 9))
        page.save(f"{stem}-{number}.png", optimize=True)
        # As large as on paper: 2.2 dots for a point, and 96 pixels for an inch.
        out.append(
            f'<img class="sheet" src="{stem.name}-{number}.png" '
            f'alt="Page {number} of {len(pdf)}" '
            f'width="{round(page.width / 2.2 * 96 / 72)}">'
        )
    return "".join(out)


# ---- examples ---------------------------------------------------------------


def example(name: str) -> tuple[str, list[list[str]], str, Made] | str:
    """Run one file, and write its page. Gives title, outputs, warnings and HTML."""
    source, guide = (EXAMPLES_OF / f"{folder}{name}.py" for folder in ("", "fda/"))
    title, words, code = _parts(source)
    into, made = OUT / "examples", Made()
    try:
        saved, all_of_it, told = _ran(source)
        again = _ran(guide) if guide.exists() else None
    except Exception as error:
        if DRAFT:
            return f"{name}: {type(error).__name__}: {error}"
        raise
    plot = saved[0]._ready()[0].figure is not None
    links = made.put(_links_of(name, code), f"files-{name}")
    pages = name in AS_PAGES
    show = small_pages(name, into) if pages else _result(saved[0], all_of_it)
    show = made.put(show, f"examples-{name}")
    if has_tabs(name):
        with contextlib.chdir(into):
            files = _look_on(source, code, saved)
        show = _seen(name, files, show, "Figure" if plot else "Table", made)
    parts = [
        f"---\nhide: [toc]\nicon: {icon(name, title)}\n---\n\n# {title}",
        words,
        _programs(name, code),
        show,
        links,
    ]
    if again:
        parts.insert(1, f"Below it is also [in the layout of the FDA guide]({FDA}).")
        parts += _as_in_the_guide(name, guide, again, made)
        told += again[2]
    (into / f"{name}.md").write_text("\n\n".join(parts), "utf-8")
    rows = [_row(name, title, one) for report in saved for one in report._ready()]
    rows = [row for i, row in enumerate(rows) if row[0] not in [r[0] for r in rows[:i]]]
    return title, rows, "; ".join(told), made


def _parts(source: Path) -> tuple[str, str, str]:
    """The title of a program, the words below it, and the program without them."""
    code = source.read_text("utf-8")
    title, _, words = (ast.get_docstring(ast.parse(code)) or "").partition("\n\n")
    return title, words, code.split('"""', 2)[2].strip()


def _ran(source: Path) -> tuple[list[tr.Report], dict[str, Any], list[str]]:
    """What a program saves, all that it makes, and its warnings."""
    saved: list[tr.Report] = []
    save = tr.Report.save

    def keep(self: tr.Report, *files: str, **words: Any) -> tr.Report:
        saved.append(self)
        return save(self, *files, **words)

    into = OUT / "examples"
    with contextlib.chdir(into), warnings.catch_warnings(record=True) as seen:
        warnings.simplefilter("always")
        with mock.patch.object(tr.Report, "save", keep):
            all_of_it = runpy.run_path(str(source), run_name=source.stem)
    return saved, all_of_it, [str(w.message) for w in seen]


def _result(report: tr.Report, all_of_it: dict[str, Any]) -> str:
    """The figure of a program, or its table."""
    if report._ready()[0].figure is not None:
        return shown(all_of_it["figure"])
    return table(report, WIDE_PAGE)


FDA = "#in-the-layout-of-the-fda-guide"


def _as_in_the_guide(name: str, source: Path, run: Any, made: Made) -> list[str]:
    """The same table with the layout of the FDA guide: program, result and files."""
    title, words, code = _parts(source)
    shutil.copy(source, OUT / f"examples/{name}-fda.py")
    files = [(f"{name}-fda.{kind}", label, "") for kind, label in KINDS.items()]
    files += [(f"data/{file}", file, "") for file in _data_of(code)]
    steps = (EXAMPLES_OF / f"polars/{name}.py").exists()
    return [
        "## In the layout of the FDA guide",
        f"**{title}.** {words} All tables of the guide: [Tables of the FDA safety "
        "guide](../guide/fda-tables.md).",
        f"```python\n{code}\n```",
        "The tab Polars above shows how to write data steps like these in Polars."
        if steps
        else polars_words(code),
        made.put(_result(run[0][0], run[1]), f"fda-{name}"),
        made.put(_files(files), f"files-fda-{name}"),
    ]


def _look_on(source: Path, code: str, reports: list[tr.Report]) -> list[see_data.File]:
    """Run the program once more, and see its data.

    The labels that its rows have now must not change the ``reports``.
    """
    again: list[tr.Report] = []
    keep, watch = (
        lambda self, *_, **__: again.append(self) or self,
        see_data.watch(str(source)),
    )
    try:
        with warnings.catch_warnings(), mock.patch.object(tr.Report, "save", keep):
            warnings.simplefilter("ignore")
            with watch as seen:
                runpy.run_path(str(source), run_name=source.stem)
        looks = [[one._repr_html_() for one in some] for some in (reports, again)]
        if looks[0] != looks[1]:
            raise ValueError(
                "It has another result if the rows of its files have other numbers. "
                "Write merge to put two files together, not their row numbers"
            )
        return see_data.files(seen, code)
    except Exception as error:
        raise ValueError(
            f"{source.stem}: {error}. If its page can not show the data before and "
            "after the data steps, put its name into NO_TABS in tools/build_site.py"
        ) from error


def has_tabs(name: str) -> bool:
    """Does the page show the data? Without a version in Polars there are no steps."""
    return (EXAMPLES_OF / f"polars/{name}.py").exists() and name not in NO_TABS


def _links_of(name: str, code: str) -> str:
    """The files of an example, with its program and its data.

    With a version in Polars there are two links "Python", and the style shows the one
    of the open tab.
    """
    files = [(f"{name}.{kind}", label, "") for kind, label in KINDS.items()]
    shutil.copy(EXAMPLES_OF / f"{name}.py", OUT / "examples")
    polars = EXAMPLES_OF / f"polars/{name}.py"
    if polars.exists():
        shutil.copy(polars, OUT / f"examples/{name}-polars.py")
        files[-1] = (f"{name}.py", "Python", ' class="in-pandas"')
        files.append((f"{name}-polars.py", "Python", ' class="in-polars"'))
    files += [(f"data/{file}", file, "") for file in _data_of(code)]
    return _files(files)


def _data_of(code: str) -> list[str]:
    """The data files that a program reads."""
    return list(dict.fromkeys(re.findall(r"data/([\w.]+)", code)))


def _files(files: list[tuple[str, str, str]]) -> str:
    """The links of some files: the file, its label, and the class if it has one."""
    links = "".join(
        f'<a{look} href="{file}" download>{label}</a>\n' for file, label, look in files
    )
    return f'<p class="files">Download it as {links}</p>'


def _programs(name: str, code: str) -> str:
    """The program of an example, in tabs if it can be written in several ways.

    A program in ``polars/`` is the whole program in Polars. Without one, the program
    runs with Polars as it is, and one sentence says so.
    """
    program = f"```python\n{code}\n```"
    simple, polars = _simple(name), EXAMPLES_OF / f"polars/{name}.py"
    if not simple and not polars.exists():
        return f"{program}\n\n{polars_words(code)}"
    tabs = [_tab("pandas", program)]
    if simple:
        words = "The same tables, with what repeats written once."
        tabs = [_tab("Simple", *simple), _tab("Short", words, program)]
    if polars.exists():
        words = polars.read_text("utf-8").strip()
        tabs.append(_tab("Polars", f"```python\n{words}\n```"))
    return "\n\n".join(tabs)


def _seen(name: str, files: Any, show: str, what: str, made: Made) -> str:
    """Tabs with the data, the data after the changes and the result, which is open."""
    says = see_data.several(files)
    tabs = [_tab("The data", made.put(says + see_data.before(files), f"data-{name}"))]
    if changed := see_data.after(files):
        changed = made.put(says + changed, f"changes-{name}")
        tabs.append(_tab("After the changes", changed))
    tabs.append(_tab(what, show).replace("===", "===+", 1))
    box = 'class="steps" role="group" aria-label="From the data to the result"'
    return f"<div {box} markdown>\n\n" + "\n\n".join(tabs) + "\n\n</div>"


def polars_words(code: str) -> str:
    """What to write for Polars, if the program only reads files."""
    calls = dict.fromkeys(re.findall(r"\bpd\.\w+", code))
    write = " and ".join(f"`{call.replace('pd', 'pl', 1)}`" for call in calls)
    return f"Polars works the same: write {write}." if write else ""


def as_polars(code: str) -> str:
    """The program with the words of ``polars_words``."""
    code = code.replace("import pandas as pd", "import polars as pl")
    return re.sub(r"\bpd\.", "pl.", code)


def _simple(name: str) -> list[str]:
    """The same table without loops, if there is a program for it in ``simple/``.

    Gives the words and the program.
    """
    file = EXAMPLES_OF / f"simple/{name}.py"
    if not file.exists():
        return []
    code = file.read_text("utf-8")
    words = ast.get_docstring(ast.parse(code)) or "The same table, step by step."
    if code.startswith('"""'):
        code = code.split('"""', 2)[2]
    return [words, f"```python\n{code.strip()}\n```"]


def _tab(name: str, *parts: str) -> str:
    """One of several tabs beside each other."""
    return f'=== "{name}"\n\n' + textwrap.indent("\n\n".join(parts), "    ")


def _plain(words: str) -> str:
    """Text of a program, as it is, in Markdown."""
    return re.sub(r"([\\`*_{}\[\]<>#~^$|])", r"\\\1", words)


def _row(name: str, title: str, report: Any) -> list[str]:
    """A line of the list of outputs: title, kind, population. The number of the table
    is left out, because each company numbers in its own way."""
    first, *more = [*report.says.titles, ""]
    kind = re.match(r"(Table|Figure|Listing) \d", first)
    if not kind:
        return [f"[{title}]({name}.md)", "Table", ""]
    says = [_plain(str(line)) for line in more if line]
    return [f"[{says[0]}]({name}.md)", kind[1], says[1] if len(says) > 1 else ""]


STATISTICS = {
    "Descriptive statistics": "n missing mean median mode smallest largest total "
    "value_range q1 q3 quantile iqr sd variance se cv mad trimmed_mean skewness "
    "kurtosis geometric_mean geometric_sd geometric_se geometric_cv describe "
    "frequencies",
    "Means": "t_test mean_ci median_ci sd_ci geometric_mean_ci geometric_mean_ratio "
    "anova welch_anova equal_variances effect_size standardized_difference normality "
    "dip",
    "Rank tests": "wilcoxon signed_rank sign_test hodges_lehmann kruskal_wallis "
    "van_der_waerden median_test jonckheere friedman ks_test ansari_bradley mood_test",
    "Percentages": "proportion binomial_test risk_difference risk_ratio odds_ratio "
    "beta_posterior number_needed chi_square fisher barnard boschloo cochran_armitage "
    "goodness_of_fit mcnemar bowker cochran_q standardized_difference_shares",
    "Stratified analyses": "cmh common_risk_difference common_risk_ratio "
    "common_odds_ratio stratified_proportion breslow_day zelen gail_simon "
    "mantel_fleiss van_elteren",
    "Event rates": "rate rate_difference rate_ratio stratified_rate_ratio "
    "poisson_test time_at_risk",
    "Survival": "kaplan_meier life_table log_rank log_rank_one_sample hazard_ratio "
    "survival_difference survival_quantile_difference rmst proportional_hazards "
    "follow_up mean_events recurrent_ratio win_ratio cumulative_incidence "
    "gray_test fine_gray",
    "Models": "linear logistic ordinal poisson negative_binomial cox mmrm crossover "
    "emax pool_imputations",
    "Multiple comparisons": "p_adjust dunnett tukey",
    "Correlation and agreement": "correlation association kappa icc bland_altman",
    "Diagnostic tests": "diagnostic roc compare_roc",
    "Curves": "cumulative normal_plot smooth",
    "Surveys": "survey_design survey_mean survey_total survey_sd survey_quantile "
    "survey_proportion survey_risk_difference survey_t_test survey_anova "
    "survey_chi_square survey_rank_test",
    "Search": "find",
}
"""The functions of ``ts.stat``, by subject."""


def outputs(made: dict[str, Any]) -> str:
    """All examples, as the list of outputs in an analysis plan."""
    out = []
    for part_, groups in EXAMPLES.items():
        out.append(f"## {part_}")
        for group, names in groups.items():
            rows = [row for n in names.split() if n in made for row in made[n][1]]
            out.append(f'### {group}\n\n<div class="outputs" markdown>\n')
            head = "| Title | Kind | Population |\n|---|---|---|"
            if part_ == "Articles":  # They have no analysis sets.
                head = "| Title | Kind | |\n|---|---|---|"
            out.append(head + "".join(f"\n| {' | '.join(row)} |" for row in rows))
            out.append("</div>")
    return "\n\n".join(out)


def short(name: str, title: str) -> str:
    """The name of an example in the menu."""
    return MENU.get(name, title.removeprefix("Figure: "))


def icon(name: str, title: str) -> str:
    """The letter before that name: T for a table, F for a figure, L for a listing."""
    listing = '"Listing ' in (EXAMPLES_OF / f"{name}.py").read_text("utf-8")
    letter = "l" if listing else "t"
    return f"lucide/square-letter-{'f' if title.startswith('Figure: ') else letter}"


def menu(made: dict[str, Any]) -> str:
    """The examples, and the reference with a page that opens each group."""
    out = ["  - Examples:\n"]
    for part_, groups in EXAMPLES.items():
        # A menu without a page stops zensical, and a draft can have such groups.
        full = {g: [n for n in some.split() if n in made] for g, some in groups.items()}
        first = len(out) == 1
        if first or any(full.values()):
            out.append(f"      - {part_}:\n")
        if first:
            out.append("          - examples/index.md\n")
        for group, names in full.items():
            if names:
                out.append(f'          - "{group}":\n')
            for n in names:
                said = short(n, made[n][0])
                out.append(f'              - "{said}": examples/{n}.md\n')
    out.append("  - API reference:\n")
    for part_, groups in REFERENCE.items():
        first = "index.md" if part_ == "Tables" else "plot/index.md"
        out.append(f"      - {part_}:\n          - reference/{first}\n")
        for file, (group, _, names) in groups.items():
            if file in SINGLE:
                out.append(f"          - reference/{file}.md\n")
                continue
            out.append(f"          - {group}:\n")
            out.append(f"              - reference/{file}/index.md\n")
            for name in names.split():
                link = f"reference/{Path(file).parent / name}.md"
                label = _called(name, part_ == "Figures")
                out.append(f'              - "{label}": {link}\n')
    out.append("      - Change a figure:\n          - reference/figure.md\n")
    out += [f"          - reference/figure/{slug(g)}.md\n" for g in METHODS]
    out.append("      - Single statistics:\n          - reference/stat.md\n")
    some = [f"reference/stat/{slug(g)}.md" for g in STATISTICS if g != "Search"]
    out += [f"          - {one}\n" for one in (*some, "guide/names.md")]
    out.append("      - Releases:\n          - changelog.md\n")
    return "".join(out)


# ---- the pages that open the reference ----------------------------------------


def _called(name: str, drawn: bool = False) -> str:
    """``table`` for a function, ``Table.add_count`` for a step, ``plot.survival`` for a
    figure: the path without the name of the package, which only the title has."""
    if drawn:
        return f"plot.{name}"
    return f"Table.{name}" if hasattr(ts.Table, name) else name


SINGLE = ("table/look", "errors")
"""Groups that are one page, which `DOCS` has. Its steps have a heading each."""


def _first(name: str, drawn: bool = False) -> str:
    """The first sentence of what a function says about itself."""
    home = ts.plot if drawn else ts.Table if hasattr(ts.Table, name) else ts
    says = inspect.getdoc(getattr(home, name)) or ""
    says = " ".join(says.split("\n\n")[0].split())
    return re.split(r"(?<=[.?]) ", says)[0].replace("``", "`")


def reference() -> dict[str, str]:
    """A box for each group on the first page of the tables and of the figures, and a
    page for each group."""
    pages = {}
    for part_, groups in REFERENCE.items():
        drawn = part_ == "Figures"
        boxes = []
        for file, (group, about, names) in groups.items():
            box = file.removeprefix("plot/")
            inside = "table/" if file.startswith("table/") else ""
            if file in SINGLE:
                boxes.append(f"- [{group}]({file}.md)\n")
                for name in names.split():
                    boxes.append(f"    - [`{name}`]({file}.md#{name})\n")
                continue
            boxes.append(f"- [{group}]({box}/index.md)\n")
            rows = ""
            for name in names.split():
                boxes.append(f"    - [`{_called(name, drawn)}`]({inside}{name}.md)\n")
                rows += f"| [`{_called(name, drawn)}`](../{name}.md) "
                rows += f"| {_first(name, drawn)} |\n"
            pages[f"{file}/index"] = (
                f"# {group}\n\n{about}\n\n"
                '<div class="functions" markdown>\n\n| Name | What it does |\n'
                "|---|---|\n"
                f"{rows}\n</div>\n"
            )
        if not drawn:
            boxes.append("- [Single statistics](stat.md)\n")
            for group in STATISTICS:
                if group != "Search":
                    boxes.append(f"    - [{group}](stat/{slug(group)}.md)\n")
        all_ = "".join(boxes)
        pages["plot/index" if drawn else "index"] = (
            f'<div class="boxes" markdown>\n\n{all_}\n</div>'
        )
    return pages


# ---- pages with code --------------------------------------------------------

_BLOCK = re.compile(
    r"^( *)```(?:python|\{\.python ([^}]*)\})\n(.*?)^\1```\n", re.M | re.S
)


def page(path: Path) -> tuple[Made, list[str]]:
    """Run the blocks of one page in order, and put what they make below them.

    ``.error`` shows the message of an error, ``.quiet`` only what the code makes,
    ``.pages`` the pages of the file, and ``.skip`` is not run.

    A page with a tab "Polars" runs once more with Polars alone. Every table has to
    print the same.
    """
    text_ = (DOCS / path).read_text("utf-8")
    stem = str(path.with_suffix("")).replace("/", "-")
    made, late = Made(), []
    room = WIDE_PAGE if text_.startswith("---\nhide: [toc]") else PAGE

    def write(code: str, space: str, marks: str, value: Any, told: str) -> str:
        lines = re.search(r'hl_lines="[^"]*"', marks)
        out = [f"```python {lines[0] if lines else ''}\n{code}```"]
        if ".quiet" in marks:
            out = []
        if told:
            out.append(made.put(text(told), stem))
        if ".pages" in marks:
            file = OUT / path.parent / f"{path.stem}-{len(made)}"
            out.append(made.put(sheets(value, file), stem))
        elif value is not None:
            out.append(made.put(shown(value, room), stem))
        return textwrap.indent("\n\n".join(out), space) + "\n"

    said: dict[str, object] = {"__name__": path.stem}
    polars = dict(said)

    def run(found: re.Match[str]) -> str:
        where, tab = f"{path}, block {len(made) + 1}", _tab_of(found)
        try:
            if tab == "Polars":
                return write(*run_block(found, polars, where))
            done = run_block(found, said, where)
            if '=== "Polars"' in found.string and tab != "pandas":
                again = run_block(found, polars, f"{where}, with Polars", as_polars)
                # A data frame prints in the way of its library, all else is the same.
                if not hasattr(done[3], "head") and str(done[3]) != str(again[3]):
                    raise RuntimeError(f"{where}: Polars prints something else")
            return write(*done)
        except Exception as error:
            if not DRAFT:
                raise
            late.append(f"{path}: {type(error).__name__}: {str(error)[:150]}")
            return ""

    with working_folder(), warnings.catch_warnings():
        warnings.simplefilter("error")
        text_ = _BLOCK.sub(run, text_)
    if path.parts[0] == "reference":
        text_ = _PARAMETERS.sub("", text_)  # They stand below the call.
        # So does the text before it.
        text_ = re.sub(r"\A.*?(?=\{\{signature\}\})", "", text_, flags=re.S)
    names = "|".join(LISTS)
    text_ = re.sub(rf"\{{\{{({names})\}}\}}", lambda m: LISTS[m[1]](path), text_)
    text_ = re.sub(r"\{\{stat (\w+)\}\}", lambda m: statistic(m[1]), text_)
    text_ = re.sub(r"\{\{method (\w+)\}\}", lambda m: method(m[1]), text_)
    (OUT / path).write_text(text_, "utf-8")
    return made, late


def _tab_of(found: re.Match[str]) -> str:
    """The name of the tab in which a block stands, or nothing."""
    names = re.findall(r'^ *=== "(.*)"$', found.string[: found.start()], re.M)
    return names[-1] if found[1] and names else ""


@contextlib.contextmanager
def working_folder() -> Any:
    """An empty folder with ``data/`` in it, as a reader has it."""
    with tempfile.TemporaryDirectory() as folder:
        shutil.copytree(EXAMPLES_OF / "data", Path(folder) / "data")
        with contextlib.chdir(folder):
            yield


def run_block(
    found: re.Match[str],
    said: dict[str, object],
    where: str,
    change: Callable[[str], str] = str,
) -> tuple[str, str, str, Any, str]:
    """Run one block. Gives its code, its place, its marks, its value and its words."""
    space, marks = found[1], found[2] or ""
    code = change(textwrap.dedent(found[3]))
    if ".skip" in marks:
        return code, space, marks, None, ""
    try:
        # The files of the website are those in ``data/``.
        value, printed = _run(code.replace(WEB, "data/"), said, where)
        if ".error" in marks and isinstance(value, FIGURE):
            value._bytes("svg")  # Some errors come when a figure is drawn.
        if ".error" in marks and isinstance(value, ts.Table | tr.Report):
            value._repr_html_()  # And some when a table is calculated.
    except (ts.SummaryError, tr.ReportError, KeyError, AttributeError) as error:
        if ".error" not in marks:
            raise
        words = error.args[0] if isinstance(error, KeyError) else error
        return code, space, marks, None, f"{type(error).__name__}: {words}\n"
    if ".error" in marks:
        raise RuntimeError(f"{where} gives no error")
    return code, space, marks, value, printed


def _run(code: str, said: dict[str, object], where: str) -> tuple[object, str]:
    """The value of the last line, and what was printed."""
    tree = ast.parse(code)
    last = tree.body.pop() if isinstance(tree.body[-1], ast.Expr) else None
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        exec(compile(tree, where, "exec"), said)
        value = None
        if isinstance(last, ast.Expr):
            value = eval(compile(ast.Expression(last.value), where, "eval"), said)
    return value, printed.getvalue()


# ---- lists that the package itself knows -------------------------------------

_KINDS = (
    ("IntoDataFrame", "`DataFrame`"),
    (r"Literal\[False\]", "`False`"),
    ("Mapping", "`dict`"),
    ("Sequence", "`list`"),
    ("Callable", "function"),
    ("tuple", "`tuple`"),
    ("Names", "`str` or `list[str]`"),
    ("Rules", "`dict`"),
    ("Any", "any value"),
    ("Loc|Linestyle", "`str`"),
)
"""A type of the code, and the word for it in the list of the parameters.

The call above the list has the exact types, as a type checker reads them. The list
says what you write: ``dict`` and not ``Mapping``. These are the names that Python
itself uses, so they are the same in an error message and in other documentation.
"""


def kind(said: str, needed: bool) -> str:
    """``str or list[str]``, from the type of a parameter."""
    if not needed:  # The default says it already.
        said = said.replace(" | None", "")
    words = []
    for one in _split(said):
        if one.startswith("Literal[") and one != "Literal[False]":
            words += [f"`{json.dumps(word)}`" for word in ast.literal_eval(one[7:])]
            continue
        words.append(next((w for pattern, w in _KINDS if re.match(pattern, one)), ""))
        words[-1] = words[-1] or f"`{one}`"
        if found := re.fullmatch(r"Sequence\[(str|int|float)\]", one):
            words[-1] = f"`list[{found[1]}]`"
    *some, last = dict.fromkeys(words)
    return f"{', '.join(some)} or {last}" if some else last


def _split(said: str) -> list[str]:
    """``A | B[C | D]`` as ``A`` and ``B[C | D]``."""
    out, deep = [""], 0
    for one in said:
        deep += (one == "[") - (one == "]")
        if one == "|" and not deep:
            out.append("")
        else:
            out[-1] += one
    return [one.strip() for one in out]


def call(path: str, what: Any, code: str = "") -> str:
    """How a function is called, with the types and defaults that it really has."""
    if isinstance(what, property):
        back = _types(inspect.signature(what.fget).return_annotation)
        return _call(path, None, back, code)
    here = inspect.signature(what)
    rows, named = [], False
    for key, one in here.parameters.items():
        if key == "self":
            continue
        star = {one.VAR_POSITIONAL: "*", one.VAR_KEYWORD: "**"}.get(one.kind, "")
        if one.kind is one.KEYWORD_ONLY and not named:
            rows.append("<span>*,</span>")  # From here on, each one needs its name.
        named = named or one.kind in (one.KEYWORD_ONLY, one.VAR_POSITIONAL)
        row = f"{star}<b>{key}</b>"
        if one.annotation is not one.empty:
            row += f": <i>{_types(one.annotation)}</i>"
        if one.default is not one.empty:
            text = repr(one.default)
            text = json.dumps(one.default) if isinstance(one.default, str) else text
            row += f" = {escape(text, quote=False)}"
        rows.append(f"<span>{row},</span>")
    back = "" if inspect.isclass(what) else _types(here.return_annotation)
    return _call(path, rows, back, code)


def _call(path: str, rows: list[str] | None, back: str, code: str) -> str:
    before, _, name = path.rpartition(".")
    line = f"{before}{'.' * bool(before)}<strong>{name}</strong>"
    if rows is not None:
        line += f"({''.join(rows)})" if rows else "()"
    if back:
        line += f" \u2192 <i>{back}</i>"
    if code:
        line += f'<a class="source" href="{code}">[source]</a>'
    return f'<div class="call"><code>{line}</code></div>'


def _types(said: Any) -> str:
    """The types as Python writes them, with the quotes of this website."""
    said = said if isinstance(said, str) else getattr(said, "__name__", str(said))
    return escape(said.replace("'", '"'), quote=False)


def signature(path: Path) -> str:
    """How a function is called, what it says about itself, and its parameters."""
    name = path.stem
    drawn, step = path.parent.name == "plot", path.parent.name == "table"
    what = getattr(ts.plot if drawn else ts.Table if step else ts, name)
    path_ = _called(name, drawn)
    title = f"# `tabsummary.{path_}`\n\n"
    text_, args, gives, fails = _prose(what)
    text_ = _linked(text_, path)
    own = own_words(path)
    says = {k: own.pop(k, _ticks(v)) for k, v in _says(args).items()}
    if drawn and name in ts.plot.__all__:
        for key in data_words() & says.keys() - own_words(path).keys():
            says[key] += " [All ways to write it](index.md#shared-parameters)"
    rows = []
    words_ = {} if isinstance(what, property) else inspect.signature(what).parameters
    for key, one in words_.items():
        if key in ("self", "words", "options") and key not in says:
            continue
        star = {one.VAR_POSITIONAL: "*", one.VAR_KEYWORD: "**"}.get(one.kind, "")
        if key not in says:
            sys.exit(f"{name}: the parameter {key} is not explained")
        about, default = _default(says.pop(key), one)
        about = _about(about, path, key)
        rows.append(f"`{star}{key}`{_kind(one)}{default}\n:   {about}\n")
    # Words that many functions share, and that stand only in the text.
    if own:
        sys.exit(f"{path}: no such parameter: {', '.join(own)}")
    for key, about in says.items():
        about, default = _default(about, None)
        about = _about(about, path, key)
        rows.append(f"`{key}`{default}\n:   {about}\n")
    line = call(path_ if step else f"tabsummary.{path_}", what)
    out = f"{title}{line}\n\n{text_}\n"
    if rows:
        out += '\n## Parameters\n\n<div class="parameters" markdown>\n\n'
        out += "\n".join(rows) + "\n</div>\n"
    back = _linked(gives, path)
    errors = "../errors.md" if drawn or step else "errors.md"
    about = "\n\n".join(
        f"[`{error}`]({errors})\n:   {' '.join(why.split())}\n"
        for error, why in re.findall(
            r"^(\w+): (.*(?:\n +.*)*)", _linked(fails, path), re.M
        )
    )
    if back:
        out += f"\n## Returns\n\n{back}\n"
    if about:
        out += '\n## Raises\n\n<div class="parameters" markdown>\n\n'
        out += f"{about}\n</div>\n"
    return out


def _unwrapped(words: str) -> str:
    """Each paragraph in one line, and each item of a list."""
    parts = []
    for one in words.split("\n\n"):
        before, *items = re.split(r"(?:^|\n) *- ", one)
        listed = "\n".join(f"- {' '.join(item.split())}" for item in items)
        parts += [" ".join(before.split()), listed]
    return "\n\n".join(filter(None, parts))


def _linked(words: str, path: Path) -> str:
    """Markdown, where the name of a function leads to its page."""
    drawn = path.parent.name == "plot"
    up = "../" if path.parent.name in ("plot", "table") else ""
    pages, plots = {}, {}
    for file, group in REFERENCE["Tables"].items():
        for n in group[2].split():
            one = f"{file}.md#{n}" if file in SINGLE else f"{Path(file).parent / n}.md"
            pages[n] = up + one
    for group in REFERENCE["Figures"].values():
        plots |= {n: f"{up}plot/{n}.md" for n in group[2].split()}
    if drawn:  # `.title()` is a step of the figure here.
        pages |= {
            n: _method_link(n, up) for some in METHODS.values() for n in some.split()
        }

    def link(found: re.Match[str]) -> str:
        before, name = found[1], found[2]
        figure = before == "ts.plot." or (drawn and not before)
        some = plots if figure else pages
        if name not in some or name == path.stem:
            return found[0]
        return f"[{found[0]}]({some[name]})"

    words = _unwrapped(words.replace("``", "`"))
    if "](" in words:
        return words
    words = re.sub(r"`(ts\.plot\.|ts\.|\.|)(\w+)(?:\(\))?`", link, words)
    if path.stem == "table":
        return words
    return words.replace("`Table`", f"[`Table`]({up}table.md)")


def statistics(_: Path) -> str:
    """The functions of ``ts.stat`` by subject, each with a link to its place."""
    grouped = [name for names in STATISTICS.values() for name in names.split()]
    there = {n for n in ts.stat.__all__ if inspect.isfunction(getattr(ts.stat, n))}
    if wrong := there.symmetric_difference(grouped):
        sys.exit(f"STATISTICS and ts.stat differ: {', '.join(sorted(wrong))}")
    out = []
    for group, names in STATISTICS.items():
        if group == "Search":  # `find` stands on the page itself
            continue
        out.append(f'## {group}\n\n<div class="functions" markdown>\n')
        out.append("| Name | What it does |\n|---|---|")
        for name in names.split():
            what = inspect.getdoc(getattr(ts.stat, name)) or ""
            says = " ".join(_ticks(what.split("\n\n")[0]).split())
            out.append(f"| [`{name}`](stat/{slug(group)}.md#{name}) | {says} |")
        out.append("\n</div>\n")
    return "\n".join(out)


def statistic(name: str) -> str:
    """One function of ``ts.stat``: its call, what it does, and all its parameters."""
    what = getattr(ts.stat, name)
    doc = inspect.getdoc(what) or ""
    about = re.split(r"\n(?:Parameters\n-+|Args:)\n", doc)[0]
    rows = []
    for key, one in inspect.signature(what).parameters.items():
        star = "*" if one.kind is one.VAR_POSITIONAL else ""
        says, default = _default(_word_of(name, key), one)
        rows.append(f"`{star}{key}`{_kind(one)}{default}\n:   {says}\n")
    lines = "\n".join(rows)
    return (
        f"{call(f'tabsummary.stat.{name}', what)}\n\n{_linked_stat(about, name)}"
        f'\n\n<div class="parameters" markdown>\n\n{lines}\n</div>'
    )


METHODS = {
    "Axes and grid": "x_axis y_axis x2_axis y2_axis axis_labels tick_labels axis_lines "
    "grid minor_grid borders",
    "Legend and texts": "legend colorbar group groups title add_footnote "
    "panel_labels add_stats axis_table text_columns data_labels replace_text formats",
    "Lines, symbols and areas": "lines points fit_lines bars inner_bars cells areas "
    "bands boxes whiskers medians means outliers error_bars censored marks arrows "
    "reflines shading brackets stripes",
    "Put something in": "add_comparison add_line add_points add_bars add_table "
    "add_refline add_shading add_text add_bracket",
    "The whole figure": "font layout theme precision pipe customize save show",
    "Read a figure": "numbers results notes alt",
}
"""The methods of a figure, by subject. Each subject has a page."""


def _method_link(name: str, up: str) -> str:
    group = next(g for g, some in METHODS.items() if name in some.split())
    return f"{up}figure/{slug(group)}.md#{name}"


def methods(_: Path) -> str:
    """The methods of a figure by subject, each with a link to its place."""
    home = ts.plot.Figure
    grouped = [name for names in METHODS.values() for name in names.split()]
    there = {n for n in dir(home) if not n.startswith("_")}
    if wrong := there.symmetric_difference(grouped):
        sys.exit(f"METHODS and Figure differ: {', '.join(sorted(wrong))}")
    out = []
    for group, names in METHODS.items():
        out.append(f'## {group}\n\n<div class="functions" markdown>\n')
        out.append("| Name | What it does |\n|---|---|")
        for name in names.split():
            says = _ticks((inspect.getdoc(getattr(home, name)) or "").split("\n\n")[0])
            out.append(f"| [`{name}`]({_method_link(name, '')}) | {says} |")
        out.append("\n</div>\n")
    return "\n".join(out)


def method(name: str) -> str:
    """One method of a figure: its call, what it does, and all its parameters."""
    what = getattr(ts.plot.Figure, name)
    text_, args, _, _ = _prose(what)
    known = {n for some in METHODS.values() for n in some.split()} - {name}
    text_ = re.sub(
        r"`\.?(\w+)(?:\(\))?`",
        lambda m: f"[{m[0]}]({_method_link(m[1], '../')})" if m[1] in known else m[0],
        text_.replace("``", "`"),
    )
    rows = []
    for key, about in _says(args).items():
        one = inspect.signature(what).parameters[key]
        star = {one.VAR_POSITIONAL: "*", one.VAR_KEYWORD: "**"}.get(one.kind, "")
        about, default = _default(_ticks(about), one)
        rows.append(f"`{star}{key}`{_kind(one)}{default}\n:   {about}\n")
    line = call(f"Figure.{name}", what).replace("<i>Self</i>", "<i>Figure</i>")
    out = f"{line}\n\n{text_}"
    if rows:
        lines = "\n".join(rows)
        out += f'\n\n<div class="parameters" markdown>\n\n{lines}\n</div>'
    return out


def parts(path: Path) -> str:
    """What you see in one figure, and the method that changes it."""
    from tabsummary.plot._nouns import NOUNS, SAYS, says_of
    from tabsummary.plot._parts import parts_of

    shown_ = parts_of(path.stem)
    out = ["| Part | Method | At first |", "|---|---|---|"]
    axes = {"x_axis": True, "y_axis": True} if "axis_lines" in shown_ else {}
    # A part with a sentence of its own is always there, such as the names of stages.
    when = {k: v for k, v in _WHEN.items() if k not in SAYS.get(path.stem, {})}
    when |= _WHEN_IN.get(path.stem, {})
    for name, first in (axes | shown_).items():
        if hasattr(ts.plot.Figure, name):
            part_ = f"**{NOUNS[name].name}.** {says_of(path.stem, name)}"
            says = when.get(name, "shown" if first else "hidden")
            link = f"[`.{name}()`]({_method_link(name, '../')})"
            out.append(f"| {part_} | {link} | {says} |")
    return "\n".join(out)


_WHEN = {
    "title": "without text",
    "add_footnote": "shown",
    "reflines": "after `.add_refline()`",
    "legend": "with groups",
    "panel_labels": "with `panels`",
}
"""Parts that depend on what the figure was given."""
_WHEN_IN = {
    "scatter": {"fit_lines": "with `fit`", "bands": 'with `fit="linear"`'},
    "swimmer": {
        "inner_bars": "with `inner_bars`", "marks": "with `marks`",
        "arrows": "with `ongoing`", "data_labels": 'with `"text"` in `marks`',
    },
}  # fmt: skip
"""The same for the parts of one figure."""


def _word_of(name: str, key: str) -> str:
    """What a parameter means, from the first place that says it."""
    if own := stat_words.OWN.get(f"{name}.{key}"):
        return own
    also = [n for n, some in stat_words.MODELS.items() if name in some.split()]
    for one in (name, *reversed(also)):
        doc = inspect.getdoc(getattr(ts.stat, one)) or ""
        told = _says(doc.partition("\nArgs:\n")[2])
        table = doc.partition("\nParameters\n----------\n")[2]
        for part_ in re.split(r"\n(?=\S)", table):
            keys, _, about = part_.partition("\n")
            told |= dict.fromkeys(keys.split(", "), about)
        if key in told:
            return _ticks(" ".join(told[key].split()))
    if key not in stat_words.SHARED:
        sys.exit(f"ts.stat.{name}: the parameter {key} is not explained")
    return stat_words.SHARED[key]


def _linked_stat(words: str, here: str) -> str:
    """A docstring as Markdown. The name of another function leads to its place."""
    pages = {n: slug(g) for g, some in STATISTICS.items() for n in some.split()}
    own = inspect.signature(getattr(ts.stat, here)).parameters

    def link(found: re.Match[str]) -> str:
        name = found[1]
        if name not in pages or name in (here, *own):
            return found[0]
        page = "../stat" if name == "find" else pages[name]
        return f"[{found[0]}]({page}.md#{name})"

    words = words.replace("``", "`").replace("The words are those of `poisson`.", "")
    lines: list[str] = []
    for line in words.split("\n"):
        if line.startswith("- ") and lines and not lines[-1].startswith(("- ", "  ")):
            lines.append("")  # Markdown wants a gap above a list.
        lines.append(line)
    return re.sub(r"`(\w+)(?:\(\))?`", link, "\n".join(lines))


_PARAMETERS = re.compile(r"^## Parameters\n(.*?)(?=^## )", re.M | re.S)


def own_words(path: Path) -> dict[str, str]:
    """The parameters that the page itself explains, in its part ``## Parameters``.

    They are longer than in the docstring: each form that you can write, what happens
    if you leave it out, and what to look out for.
    """
    found = _PARAMETERS.search((DOCS / path).read_text("utf-8"))
    pairs = re.findall(
        r"^`(\w+)`\n:   (.*?)(?=^`\w+`\n:|\Z)", found[1] if found else "", re.M | re.S
    )
    return {key: about.rstrip() for key, about in pairs}


def data_words() -> set[str]:
    """The words about the rows and groups that all figures share."""
    index = (DOCS / "reference/plot/index.md").read_text("utf-8")
    return set(re.findall(r"^`(\w+)`\n:   ", index, re.M))


def slug(head: str) -> str:
    """The name of a heading, as the website makes it."""
    return re.sub(r"[-\s]+", "-", re.sub(r"[^\w\s-]", "", head).strip().lower())


def _about(about: str, path: Path, key: str) -> str:
    """The words about a setting, with a link to its first example."""
    examples = (DOCS / path).read_text("utf-8").partition("\n## Examples\n")[2]
    parts = re.findall(r"^### ([^\n]*)\n(.*?)(?=^### |\Z)", examples, re.M | re.S)
    named = [head for head, _ in parts if re.search(rf"`{key}=?`", head)]
    used = [head for head, code in parts if re.search(rf"\b{key}=", code)]
    if not (heads := named or used):
        return about
    if re.search(r"\n\n(?! )", about):  # the link would be shown as code
        sys.exit(f"{path}: the words about {key} end in a text of the page")
    return f"{about}\n\n    [See the example](#{slug(heads[0])})"


def _says(args: str) -> dict[str, str]:
    """What a docstring says about each word."""
    out = {}
    for keys, about in re.findall(
        r"^    \*{0,2}(\w+(?:, \w+)*): (.*(?:\n        .*)*)", args, re.M
    ):
        out |= dict.fromkeys(keys.split(", "), about)
    return out


def _ticks(words: str) -> str:
    return " ".join(words.split()).replace("``", "`")


def _prose(what: Any) -> tuple[str, str, str, str]:
    """A docstring: its text, its parameters, what comes back, and the errors."""
    doc = inspect.getdoc(what) or ""
    doc = re.split(r"\nExamples:\n", doc)[0]
    parts = re.split(r"\n(Args|Returns|Raises):\n", doc)
    found = dict(zip(parts[1::2], parts[2::2], strict=True))
    args = re.split(r"\n(?=\S)", found.get("Args", ""), maxsplit=1)[0]
    gives, fails = (
        textwrap.dedent(found.get(k, "")).strip() for k in ("Returns", "Raises")
    )
    return parts[0].strip(), args, gives, fails


def _kind(one: Any) -> str:
    said = kind(str(one.annotation), one.default is one.empty)
    return f' <span class="kind">{said}</span>'


def _default(about: str, one: Any) -> tuple[str, str]:
    """The text without its ``Default: ...``, and the default beside the name."""
    default = ""
    if one is not None and one.default not in (one.empty, None):
        default = repr(one.default)
        if isinstance(one.default, str):
            default = json.dumps(one.default)
        default = f"`{default}`"
    first, _, rest = about.partition("\n\n")
    if found := re.search(r"(?:^|\s)Default:\s([^\n]+(?:\n    \S[^\n]*)*)$", first):
        words = " ".join(found[1].split())
        if not re.search(r"[.:;] \S", words) and len(words) < 60:
            default = words.removesuffix(".")
            first = first[: found.start()].rstrip()
            about = first + ("\n\n" + rest if rest else "")
    return about, f' <span class="default">Default: {default}</span>' if default else ""


def _entries() -> dict[str, tuple[Any, ...]]:
    """All statistics, by the subject of their module."""
    import importlib
    import pkgutil

    out = {}
    for module in pkgutil.iter_modules(ts.stat.__path__):
        if not module.name.startswith("_"):
            one = importlib.import_module(f"tabsummary.stat.{module.name}")
            if entries := getattr(one, "CATALOGUE", ()):
                out[module.name] = entries
    return out


SUBJECTS = {
    "numbers": "Continuous data: means, spread, shape, correlation",
    "ranks": "Rank tests",
    "shares": "Percentages",
    "strata": "Stratified analyses of percentages",
    "rates": "Incidence rates",
    "survival": "Time to event",
    "competing": "Competing events",
    "multiple": "Multiple testing",
    "linear": "Linear models",
    "logistic": "Logistic models",
    "count": "Models for counts",
    "cox_model": "Cox models",
    "mmrm": "Mixed models for repeated measures",
    "other_models": "Other models",
    "agreement": "Agreement and diagnostic accuracy",
    "relation": "Distribution and smoothing",
    "survey": "Survey data",
}


def catalogue(_: Path) -> str:
    """Every statistic with its names in SAS and R."""
    out = []
    entries = _entries()
    for name in sorted(entries, key=lambda n: [*SUBJECTS, n].index(n)):
        out.append(f"## {SUBJECTS.get(name, name.replace('_', ' ').capitalize())}\n")
        out.append('<div class="names" markdown>\n')
        out.append("| What | Here | SAS | R |\n|---|---|---|---|")
        for e in entries[name]:
            here = "<br>".join(
                f"`{x}`" for x in (e.in_table, e.direct) if x and x != "-"
            )
            what = f"**{e.name}**<br>{_cell(e.question)}"
            out.append(f"| {what} | {_cell(here)} | {_cell(e.sas)} | {_cell(e.r)} |")
        out.append("\n</div>\n")
    return "\n".join(out)


def _cell(words: str) -> str:
    return (
        words.replace("|", "\\|").replace("\n", " ").replace("_", "\\_")
        if ("`" not in words)
        else words.replace("|", "\\|")
    )


def checked(_: Path) -> str:
    """How many numbers are compared with which source."""
    folder = ROOT / "validation/expected"
    kinds: dict[str, Counter[str]] = {}
    for file in sorted(folder.glob("*.csv")):
        with file.open(encoding="utf-8") as rows:
            for row in csv.DictReader(rows):
                kind = _source(row.get("source") or "")
                name = re.sub(r"_(r|sas)$", "", file.stem)
                kinds.setdefault(name, Counter())[kind] += 1
    out = ["| Part | " + " | ".join(HEADS) + " | Together |"]
    out.append("|---" + "|---:" * (len(HEADS) + 1) + "|")
    whole: Counter[str] = Counter()
    for name, counts in kinds.items():
        whole += counts
        cells = [str(counts[h] or "") for h in HEADS]
        label = SUBJECTS.get(name, name.replace("_", " ").capitalize())
        out.append(f"| {label} | {' | '.join(cells)} | {counts.total()} |")
    cells = [str(whole[h] or "") for h in HEADS]
    out.append(f"| **All** | {' | '.join(cells)} | **{whole.total()}** |")
    return "\n".join(out)


def _source(words: str) -> str:
    if words.startswith("SAS"):
        return HEADS[0]
    own = words.startswith(("Formula", "Published"))
    return HEADS[2] if own else HEADS[1]


HEADS = ("SAS manual or output", "R", "Paper or formula")


def total(_: Path) -> str:
    """How many expected values there are."""
    count = 0
    for file in (ROOT / "validation/expected").glob("*.csv"):
        with file.open(encoding="utf-8") as rows:
            count += sum(1 for _ in csv.DictReader(rows))
    return f"{count:,}"


def words(_: Path) -> str:
    """Every statistic of a column of numbers, with a real example."""
    import pandas as pd
    from words import NUMBERS

    placebo = pd.read_csv(EXAMPLES_OF / "data/adsl.csv").query("TRT01A == 'Placebo'")
    out = []
    for group, some in NUMBERS.items():
        out.append(f"### {group}\n")
        out.append("| Statistic | Meaning | Formula | Default | Example |")
        out.append("|---|---|---|---|---|")
        for word, about, formula in some:
            made = ts.table(placebo, id="USUBJID").add_summary("WEIGHTBL", stats=word)
            cell = " ".join(made.pages[0].rows[0][1][0].split())
            default = default_of(word)
            out.append(f"| `{word}` | {about} | {formula} | {default} | {cell} |")
        out.append("")
    return "\n".join(out)


def default_of(word: str) -> str:
    from tabsummary import _words
    from tabsummary._precision import DEFAULTS

    kind = _words.kind_of(word)
    plain = {
        "whole": "integer", "centre": "`data+1`", "spread": "`data+2`",
        "same": "`data`", "share": "`.1f`",
    }  # fmt: skip
    return plain.get(kind) or f"`{DEFAULTS['ratio' if kind == 'effect' else kind]}`"


def other_words(_: Path) -> str:
    """The words of counts, percents and comparisons."""
    from words import DEFAULTS, OTHERS

    out = ["| Statistic | Meaning | Default | Example |", "|---|---|---|---|"]
    for word, about, example_ in OTHERS:
        default = DEFAULTS.get(word) or default_of(word.removesuffix(" to 24"))
        out.append(f"| `{word}` | {about} | {default} | {example_.strip('`')} |")
    return "\n".join(out)


def files(_: Path) -> str:
    """The tables of the examples."""
    import pandas as pd

    out = ["| File | Rows | Columns |\n|---|---:|---|"]
    for file in sorted((EXAMPLES_OF / "data").glob("*.csv")):
        data = pd.read_csv(file)
        names = ", ".join(f"`{c}`" for c in data.columns)
        out.append(
            f"| [`{file.name}`](examples/data/{file.name}) | {len(data)} | {names} |"
        )
    return "\n".join(out)


def _in_guide(name: str) -> str:
    """From a page of figures in the guide."""
    return _method_link(name, "../../reference/")


LISTS = {
    "graph_layout": lambda _: graph_layout(
        lambda name: _in_guide(name).replace(".md", ".html")
    ),
    "graph_names": lambda _: graph_names(_in_guide),
    "signature": signature,
    "statistics": statistics,
    "methods": methods,
    "parts": parts,
    "catalogue": catalogue,
    "checked": checked,
    "files": files,
    "total": total,
    "words": words,
    "other_words": other_words,
}


# ---- everything -------------------------------------------------------------


def main() -> None:
    check_names.main()
    shutil.rmtree(SITE, ignore_errors=True)
    skip = shutil.ignore_patterns("*.py", "mkdocs.yml", ".DS_Store")
    shutil.copytree(DOCS, OUT, ignore=skip)
    shutil.copy(ROOT / "validation/how-we-validate.pdf", OUT / "guide")
    skill = str(OUT / "tabsummary-skill")
    shutil.make_archive(skill, "zip", ROOT / "skills", "tabsummary")
    (OUT / "examples").mkdir(exist_ok=True)
    with zipfile.ZipFile(OUT / "examples/data.zip", "w", zipfile.ZIP_DEFLATED) as box:
        for file in sorted((EXAMPLES_OF / "data").iterdir()):
            if not file.name.startswith("."):
                box.write(file, f"data/{file.name}")
    names = _names()
    there = {path.stem for path in EXAMPLES_OF.glob("*.py")}
    if there != set(names) and not DRAFT:
        sys.exit(f"Not in a group of examples: {there ^ set(names)}")
    names = [name for name in names if name in there]
    pages = [path.relative_to(DOCS) for path in DOCS.rglob("*.md")]
    made, late = Made(), []
    with ProcessPoolExecutor(max(2, (os.cpu_count() or 2) // 2)) as pool:
        done = pool.map(page, pages)
        ran = dict(zip(names, pool.map(example, names), strict=True))
        for more, not_yet in done:
            made.update(more)
            late += not_yet
    late += [one for one in ran.values() if isinstance(one, str)]
    good = {name: one for name, one in ran.items() if not isinstance(one, str)}
    for name, one in good.items():
        made.update(one[3])
        if one[2]:
            print(f"{name}: {one[2][:200]}")
    file = OUT / "examples/index.md"
    list_ = outputs(good)
    file.write_text(file.read_text("utf-8").replace("{{outputs}}", list_), "utf-8")
    for name, words_ in reference().items():
        file = OUT / f"reference/{name}.md"
        file.parent.mkdir(exist_ok=True)
        if file.exists():
            words_ = file.read_text("utf-8").replace("{{boxes}}", words_)
        file.write_text(words_, "utf-8")
    described = findable.describe(OUT)
    config = (DOCS / "mkdocs.yml").read_text("utf-8")
    config = config.replace("  # lists\n", menu(good))
    if DRAFT:
        config = config.replace("strict: true", "strict: false")
    (SITE / "mkdocs.yml").write_text(config, "utf-8")
    built = subprocess.run(
        [Path(sys.executable).parent / "zensical", "build", "-f", SITE / "mkdocs.yml"],
        capture_output=True,
        text=True,
    )
    if built.returncode or "No issues found" not in built.stdout + built.stderr:
        said = re.sub(r"\x1b\[[\d;]*m", "", built.stdout + built.stderr)
        if built.returncode or not DRAFT:
            sys.exit(said)
        print(*dict.fromkeys(re.findall(r"\[ (.*?) \]", said)), sep="\n")
    fill(made)
    about = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"]
    web = about["urls"]["Homepage"]
    words = findable.llms(about["name"], about["description"], web, described)
    (SITE / "_site/llms.txt").write_text(words, "utf-8")
    if late:
        print("Does not run yet:", *late, sep="\n  ")
    # A new figure needs a page in docs/reference/plot, a place in REFERENCE, and an
    # example with its name in EXAMPLES.
    figures = {n for n, one in vars(ts.plot).items() if inspect.isfunction(one)}
    lost = figures - {path.stem for path in (DOCS / "reference/plot").glob("*.md")}
    if lost := {name for name in lost if name[0] != "_"}:
        print("Figures without a page:", *sorted(lost))
    shutil.rmtree(DONE, ignore_errors=True)
    SITE.rename(DONE)
    print(f"Open {DONE / '_site/index.html'}")


_TAB = re.compile(r'(<label for="__tabbed_[^"]*")>([^<]*)</label>')
"""The name of a tab. Its class gives it the same color on every page."""


def fill(made: Made) -> None:
    """Put the finished HTML in the place of its words."""
    left = dict(made)
    # A new look gets a new address, so that no browser shows an old one.
    look = hashlib.sha1((DOCS / "style.css").read_bytes()).hexdigest()[:8]
    word = re.compile(r"(?:<p>)?(MADE-[\w-]+?-END)(?:</p>)?")
    for file in (SITE / "_site").rglob("*.html"):
        old = file.read_text("utf-8")
        new = word.sub(lambda found: left.pop(found[1]), old)
        new = new.replace('style.css">', f'style.css?{look}">')
        new = _TAB.sub(lambda m: f'{m[1]} class="tab-{slug(m[2])}">{m[2]}</label>', new)
        if file.parent.name == "examples":  # The menu is short, the title is not.
            head = re.search(r"<h1[^>]*>(.*?)<a ", new, re.S)
            title = re.search(r"<title>.* - ", new)
            new = new.replace(title[0], f"<title>{head[1]} - ")
        if new != old:
            file.write_text(new, "utf-8")
    index = SITE / "_site/search.json"
    index.write_text(word.sub("", index.read_text("utf-8")), "utf-8")
    if left:
        sys.exit(f"Not on any page: {list(left)}")


def _names() -> list[str]:
    return [
        n for some in EXAMPLES.values() for one in some.values() for n in one.split()
    ]


if __name__ == "__main__":
    main()
