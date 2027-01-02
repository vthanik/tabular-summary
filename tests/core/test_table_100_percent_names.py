"""The note on 100 % names its rows, unless it is true for all of them.

Each case has the true text written by hand. ``where=`` stands in the table, in a step,
in both or in none; the rows come from ``rows=``, from values, from sections and from
``ts.concat()``.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest
from table_data import EVENTS, SEVERITY, only_page, pilot, row, safety

import tabsummary as ts

RECORD, KNOWN = "with_record", "with_value"
SERIOUS, MILD = {"serious": "Y"}, {"sev": "MILD"}
SAID = "100 % is the subjects with a record"
ABOVE = f"{SAID} for the label above the rows"
VALUE = "100 % is the subjects with a value"
WORST: dict[str, Any] = {"per_subject": {"sev": SEVERITY}}
RELATED = {"Any": {}, "Related": {"related": "RELATED"}}


def events(**words: Any) -> Any:
    """100 % is who has a record."""
    if "denominator_by" not in words:
        words = {"denominator": RECORD, **words}
    return safety().table(EVENTS, **words)


def shares(table: Any) -> list[str]:
    return [note for note in only_page(table).notes if "100 %" in note]


def serious() -> Any:
    """The program of the review: some steps with a filter, one without."""
    return (
        events()
        .add_count("sev", where=SERIOUS, label="Serious, by severity")
        .add_count(rows=RELATED, where=SERIOUS)
    )


CASES: dict[str, tuple[Callable[[], Any], list[str]]] = {
    # ---- where= in some steps, and no row with N
    "where= in some steps": (
        lambda: serious().add_count("sev", label="All, by severity"),
        [f"Serious, by severity; Any; Related: {SAID} (serious: Y).",
         f"All, by severity: {SAID}."],
    ),
    "where= in some steps, beside a row with N": (
        lambda: serious()
        .add_count("sev", label="All, by severity")
        .add_count("class", denominator="column_n"),
        [f"Serious, by severity; Any; Related: {SAID} (serious: Y).",
         f"All, by severity: {SAID}."],
    ),
    "the same where= in all steps": (
        serious, [f"Percentages: {SAID} (serious: Y)."]
    ),
    "the same where= in all steps with another 100 %": (
        lambda: serious().add_count("class", denominator="column_n"),
        ["Where 100 % is not N, it is the subjects with a record (serious: Y)."],
    ),
    "another where= in each step with a label": (
        lambda: events().add_count("term", where=SERIOUS, label="Serious")
        .add_count("term", where=MILD, label="Mild"),
        [f"Percentages: {ABOVE}."],
    ),
    "another where= in three labels, and a step without one": (
        lambda: events().add_count("term", where=SERIOUS, label="Serious")
        .add_count("term", where=MILD, label="Mild")
        .add_count("term", where={"sev": "SEVERE"}, label="Severe")
        .add_count("class").add_count("sev", denominator="column_n"),
        [f"Serious, Mild and Severe: {ABOVE}.", f"class: {SAID}."],
    ),
    # ---- steps with the same name
    "two steps with the same name": (
        lambda: events().add_count("sev", where=SERIOUS).add_count("sev"),
        [f"sev (1 of 2): {SAID} (serious: Y).", f"sev (2 of 2): {SAID}."],
    ),
    "three steps with the same name, one with N": (
        lambda: events().add_count("sev", where=SERIOUS)
        .add_count("sev", denominator="column_n").add_count("sev"),
        [f"sev (1 of 3): {SAID} (serious: Y).", f"sev (3 of 3): {SAID}."],
    ),
    "the same name and the same 100 %": (
        lambda: events().add_count("sev").add_count("sev")
        .add_count("term", denominator="column_n"),
        [f"sev: {SAID}."],
    ),
    "the same label with two conditions": (
        lambda: events().add_count("term", label="Terms", where=SERIOUS)
        .add_count("term", label="Terms", where=MILD),
        [f"Terms (1 of 2): {SAID} (serious: Y).",
         f"Terms (2 of 2): {SAID} (sev: MILD)."],
    ),
    # ---- rows without a line above them
    "label=False": (
        lambda: events(denominator="column_n")
        .add_count("sex", label=False, denominator=RECORD).add_count("race"),
        [f"sex: {SAID}."],
    ),
    "label=False below the text of a block": (
        lambda: ts.concat({
            "Who": events(denominator="column_n")
            .add_count("sex", label=False, denominator=RECORD).add_count("race"),
            "Events": events(denominator="column_n").add_count("term"),
        }),
        [f"Who, sex: {SAID}."],
    ),
    "the same row in a block": (
        lambda: ts.concat({
            "": events(denominator="column_n").add_count(rows="Any", denominator=KNOWN,
                                                  where=MILD),
            "Serious": events(where=SERIOUS).add_count(rows=RELATED)}),
        [f"Any (1 of 2): {VALUE} of sev.", f"Serious: {SAID} (serious: Y)."],
    ),
    "events with an N of their own": (
        lambda: events().add_count(rows=RELATED).add_count("term")
        .add_count(rows=RELATED, count_rows=True, label="Events"),
        ["Where 100 % is not N, it is the subjects with a record.",
         "Events: 100 % is the records of this column."],
    ),
    # ---- rows=
    "rows= with a condition each, below one label": (
        lambda: events(denominator=KNOWN).add_count(
            rows={"Mild": MILD, "Related": {"related": "RELATED"}}, label="Kind"),
        [f"Kind, Mild: {VALUE} of sev.", f"Kind, Related: {VALUE} of related."],
    ),
    "rows= with four conditions, all rows": (
        lambda: events(denominator=KNOWN).add_count(rows=FOUR),
        [f"Percentages: {VALUE}."],
    ),
    "rows= with four conditions, beside a row with N": (
        lambda: events(denominator=KNOWN).add_count(rows=FOUR)
        .add_count("term", denominator="column_n"),
        ["Where 100 % is not N, it is the subjects with a value."],
    ),
    "rows= with four conditions, beside a third 100 %": (
        lambda: events(denominator=KNOWN).add_count(rows=FOUR)
        .add_count("term", denominator=RECORD)
        .add_count("class", denominator="column_n"),
        [f"R1, R2, R3 and R4: {VALUE}.", f"term: {SAID}."],
    ),
    "the row above the values": (
        lambda: events().add_count("term", rows="Any", where=SERIOUS)
        .add_count("class"),
        [f"Any: {SAID} (serious: Y).", f"class: {SAID}."],
    ),
    # ---- subjects at risk: one row with neither N nor a record
    "subjects at risk": (
        lambda: events(denominator="column_n")
        .add_count("term", at_risk={"Rash": {"sex": "M"}})
        .add_count("sev", denominator=RECORD).add_count("class", denominator=RECORD)
        .add_count("related", denominator=RECORD),
        ["Rash: 100 % is the subjects at risk (sex: M).",
         f"sev, class and related: {SAID}."],
    ),
    "subjects at risk in one of two steps with the same row": (
        lambda: events(denominator="column_n")
        .add_count("term", at_risk={"Rash": {"sex": "M"}})
        .add_count("term", inside="class"),
        ["term, Rash: 100 % is the subjects at risk (sex: M)."],
    ),
    # ---- where= in the table
    "where= in the table": (
        lambda: events(where=SERIOUS).add_count("term"), [f"Percentages: {SAID}."]
    ),
    "where= in the table and in a step": (
        lambda: events(where=SERIOUS).add_count("term").add_count("sev", where=MILD)
        .add_count("sev", where={"sev": "SEVERE"}),
        [f"term: {SAID}.", f"sev: {SAID} (sev: SEVERE)."],
    ),
    "the filter of one block": (
        lambda: ts.concat({"Serious": events(where=SERIOUS).add_count("term"),
                           "All": events().add_count("term")}),
        [f"Serious: {SAID} (serious: Y).", f"All: {SAID}."],
    ),
    "the filter of one block, and of a step in the other": (
        lambda: ts.concat({"Serious": events(where=SERIOUS).add_count("term"),
                           "Too": events().add_count("term", where=SERIOUS)}),
        [f"Percentages: {SAID} (serious: Y)."],
    ),
    "another filter in each block": (
        lambda: ts.concat({"Serious": events(where=SERIOUS).add_count("term"),
                           "Mild": events(where=MILD).add_count("term")}),
        [f"Percentages: {ABOVE}."],
    ),
    "what the filters of all blocks share is not said": (
        lambda: ts.concat({
            "Serious": events(where={"teae": "Y", **SERIOUS}).add_count("term"),
            "All": events(where={"teae": "Y"}).add_count("term")}),
        [f"Serious: {SAID} (serious: Y).", f"All: {SAID}."],
    ),
    "blocks without a text": (
        lambda: ts.concat([events(where=SERIOUS).add_count("term"),
                           events().add_count("term")]),
        [f"term (1 of 2): {SAID} (serious: Y).", f"term (2 of 2): {SAID}."],
    ),
    "a label that says nothing about the filter of its neighbor": (
        lambda: ts.concat({
            "Events": events().add_count("term", where=SERIOUS, label="Serious")
            .add_count("class", where=MILD)}),
        [f"Events, Serious: {SAID} (serious: Y).",
         f"Events, class: {SAID} (sev: MILD)."],
    ),
    "data= in one step, with a filter": (
        lambda: safety().table(denominator=RECORD)
        .add_count("term", data=EVENTS, where=SERIOUS)
        .add_count("sev", data=EVENTS),
        [f"term: {SAID} (serious: Y).", f"sev: {SAID}."],
    ),
    # ---- sections, and a filter that acts before the step looks at the records
    "sections of the table": (
        lambda: events(row_groups="class")
        .add_count("term", where=SERIOUS, label="Serious")
        .add_count("term"),
        [f"Serious: {SAID} of the same class (serious: Y).",
         f"term: {SAID} of the same class."],
    ),
    "sections of a step": (
        lambda: events(denominator="column_n")
        .add_count("sev", row_groups="class", label="By class", where=SERIOUS,
                   denominator=RECORD)
        .add_count("sev", **WORST),
        [f"By class: {SAID} of the same class (serious: Y)."],
    ),
    "a value among the records of a filter": (
        lambda: events(denominator=KNOWN)
        .add_count("related", row_groups="class", where=SERIOUS),
        [f"Percentages: {VALUE} in the same class (serious: Y)."],
    ),
    "the same class among the records of a filter": (
        lambda: events(denominator_by="class")
        .add_count("term", row_groups="class", where=SERIOUS),
        [f"Percentages: {SAID} of the same class (serious: Y)."],
    ),
    "the worst value of a filter": (
        lambda: events().add_count("sev", where=SERIOUS, label="Serious", **WORST)
        .add_count("sev", **WORST),
        [f"Serious: {SAID} (serious: Y).", f"sev: {SAID}."],
    ),
}  # fmt: skip
FOUR = {
    "R1": MILD, "R2": SERIOUS, "R3": {"teae": "Y"}, "R4": {"related": "RELATED"}
}  # fmt: skip


@pytest.mark.parametrize("name", CASES)
def test_the_note_is_true_for_the_rows_that_it_names(name: str) -> None:
    make, want = CASES[name]
    assert shares(make()) == want


def test_the_program_of_the_review_counts_as_its_notes_say() -> None:
    """The 100 % of each row, counted with pandas, as the note of the row says it."""
    people, adae = pilot("adsl"), pilot("adae")
    study = ts.subject_data(people, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
    some = {"where": {"AESER": "Y"}, "stats": "n/N (%)"}
    table = (
        study.table(adae, where={"TRTEMFL": "Y"}, denominator=RECORD)
        .add_count("AESEV", label="Serious, by severity", **some)
        .add_count(rows={"Any serious": {}, "Probable": {"AEREL": "PROBABLE"}}, **some)
        .add_count("AESEV", label="All, by severity", stats="n/N (%)")
    )
    assert shares(table) == [
        f"Serious, by severity; Any serious; Probable: {SAID} (AESER: Y).",
        f"All, by severity: {SAID}.",
    ]
    teae = adae[(adae["TRTEMFL"] == "Y") & adae["USUBJID"].isin(people["USUBJID"])]
    arms = ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]
    for label, own in (("Any serious", teae[teae["AESER"] == "Y"]),
                       ("All, by severity > MILD", teae)):  # fmt: skip
        arm = own["USUBJID"].map(people.set_index("USUBJID")["TRT01A"])
        whole = [own[arm == one]["USUBJID"].nunique() for one in arms]
        found = {one: table.explain(label, one).text for one in arms}
        assert all(
            f"100 % is {n} subject" in found[one]
            for one, n in zip(arms, whole, strict=True)
        )


def test_a_note_about_subjects_is_not_about_the_rows_that_count_events() -> None:
    once = "ach subject is counted once in each row and can be in more than one row."
    table = (
        events(denominator="column_n")
        .add_count("term", count_rows=True, label="Events")
        .add_count("term", label="Subjects")
    )
    page = only_page(table)
    assert row(page, "Events") and f"Subjects: e{once}" in page.notes
    plain = events(denominator="column_n").add_count("term", label="Subjects")
    assert f"E{once}" in only_page(plain).notes
