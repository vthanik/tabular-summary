"""The examples in the layout of the FDA guide: ``docs/examples/fda/``.

Their numbers are pinned in ``printed/fda/``. Write them new with ``PRINTED=write``, as
in ``test_printed.py``.
"""

from __future__ import annotations

import ast
import os
import re
from pathlib import Path

import pytest
from test_printed import EXAMPLES, NAMES, PRINTED, printed_by

ROOT = Path(__file__).parents[2]
FDA = EXAMPLES / "fda"
FDA_NAMES = sorted(path.stem for path in FDA.glob("*.py"))


def test_every_example_named_in_the_guide_has_the_layout_of_the_guide() -> None:
    page = (ROOT / "docs/guide/fda-tables.md").read_text("utf-8")
    rows = [
        line for line in page.splitlines() if re.match(r"\| (Table|Figure)s? ", line)
    ]
    named = set(re.findall(r"\.\./examples/([\w-]+)\.md", "\n".join(rows)))
    assert len(rows) > 40
    assert sorted(named) == FDA_NAMES
    assert named <= set(NAMES)


@pytest.mark.parametrize("name", FDA_NAMES)
def test_the_number_of_an_example_stands_in_its_row_of_the_guide_page(
    name: str,
) -> None:
    page = (ROOT / "docs/guide/fda-tables.md").read_text("utf-8")
    code = (FDA / f"{name}.py").read_text("utf-8")
    title = re.match(r'"""(Table|Figure)s? (\d+)', code)
    assert title
    named = set()
    for line in page.splitlines():
        cells = line.split(" | ")
        kind = re.match(r"\| (Table|Figure)s? ", line)
        if kind and kind[1] == title[1] and f"/{name}.md" in line:
            for first, last in re.findall(r"(\d+)(?: to (\d+))?", cells[0]):
                named |= {*range(int(first), int(last or first) + 1)}
    assert int(title[2]) in named


@pytest.mark.parametrize("name", FDA_NAMES)
def test_a_program_prints_what_it_printed(
    monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    code = (FDA / f"{name}.py").read_text("utf-8")
    assert len(re.findall(r'\.theme\(\s*"fda"', code)) == 1
    number = re.match(r'"""(Table|Figure)s? (\d+).* of the guide\n\n', code)
    assert number and f'"{number[1]} {number[2]}",' in code
    for kind in ("pdf", "docx", "rtf", "xlsx"):
        assert code.count(f'"{name}-fda.{kind}",') == 1
    text = printed_by(monkeypatch, code, name)
    file = PRINTED / f"fda/{name}.txt"
    if os.environ.get("PRINTED") == "write":
        file.parent.mkdir(exist_ok=True)
        file.write_text(text, "utf-8")
    assert text == file.read_text("utf-8")


@pytest.mark.parametrize(
    "name", [one for one in FDA_NAMES if not (EXAMPLES / f"polars/{one}.py").exists()]
)
def test_polars_prints_the_same(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    """The page says that only the words for reading a file change."""
    pytest.importorskip("pypdfium2")
    monkeypatch.syspath_prepend(ROOT / "tools")
    from build_site import as_polars

    code = as_polars((FDA / f"{name}.py").read_text("utf-8"))
    text = printed_by(monkeypatch, code, name)
    assert text == (PRINTED / f"fda/{name}.txt").read_text("utf-8")


def data_steps(path: Path) -> list[str]:
    """What a program does with its data before it calls tabsummary."""
    body = ast.parse(path.read_text("utf-8")).body
    lines = [ast.unparse(one) for one in body if not isinstance(one, ast.Expr)]
    other = r"import |from |arms = |[\s\S]*\b(ts|safety)\."
    return [line for line in lines if not re.match(other, line)]


@pytest.mark.parametrize(
    "name",
    [
        "adverse-events-more-frequent",
        "adverse-events-rate-difference",
        "adverse-events-risk-difference",
        "disposition-treatment-trial",
        "exposure-patient-years",
        "figure-lab-available",
        "figure-onset",
        "lab-last-value",
        "lab-levels",
        "vital-blood-pressure",
    ],
)
def test_the_tab_polars_has_the_data_steps_of_this_program_too(name: str) -> None:
    """They are those of the usual program, which the tab writes in Polars."""
    steps, usual = data_steps(FDA / f"{name}.py"), data_steps(EXAMPLES / f"{name}.py")
    assert steps
    assert [one for one in steps if one not in usual] == []


def test_no_print_is_left_of_a_program_that_is_gone() -> None:
    printed = sorted(path.stem for path in (PRINTED / "fda").glob("*.txt"))
    assert printed == FDA_NAMES
