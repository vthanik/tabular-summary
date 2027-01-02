"""The website and the README: all code runs, and every link has a target.

What a table prints is not tested, only that the README shows what really comes out.
"""

from __future__ import annotations

import contextlib
import importlib
import inspect
import io
import re
import runpy
import shutil
import sys
import warnings
from pathlib import Path
from typing import Any

import pytest
import tabreport as tr

import tabsummary as ts

ROOT = Path(__file__).parents[2]
DOCS = ROOT / "docs"
PAGES = sorted(path.relative_to(DOCS) for path in DOCS.rglob("*.md"))
EXAMPLES = sorted(path.stem for path in (DOCS / "examples").glob("*.py"))
FDA = {path.stem for path in (DOCS / "examples/fda").glob("*.py")}
SIMPLE = sorted(path.stem for path in (DOCS / "examples/simple").glob("*.py"))


@pytest.fixture(scope="module")
def site(tmp_path_factory: pytest.TempPathFactory) -> Any:
    """The build script, writing into an empty folder."""
    pytest.importorskip("pypdfium2")
    sys.path.insert(0, str(ROOT / "tools"))
    build = importlib.import_module("build_site")
    out = tmp_path_factory.mktemp("pages")
    shutil.copytree(DOCS, out, dirs_exist_ok=True)
    old, build.OUT = build.OUT, out
    yield build
    build.OUT = old
    sys.path.remove(str(ROOT / "tools"))


@pytest.mark.parametrize("path", PAGES, ids=str)
def test_every_block_of_a_page_runs(site: Any, path: Path) -> None:
    made, late = site.page(path)
    assert not late
    code = len(
        re.findall(r"^ *```(?:python|\{\.python)", (DOCS / path).read_text(), re.M)
    )
    skipped = (DOCS / path).read_text().count(".skip")
    assert len(made) > 0 or code == skipped


@pytest.mark.parametrize("name", EXAMPLES)
def test_every_example_makes_its_files(site: Any, name: str) -> None:
    title, first, told, made = site.example(name)
    assert title and first
    assert told == "", "an example must not warn"
    for kind in ("pdf", "docx", "rtf", "xlsx"):
        assert (site.OUT / f"examples/{name}.{kind}").stat().st_size > 1000
        if name in FDA:
            assert (site.OUT / f"examples/{name}-fda.{kind}").stat().st_size > 1000
    page = (site.OUT / f"examples/{name}.md").read_text("utf-8")
    assert page.count(site.FDA) == page.count(f"MADE-fda-{name}-") == (name in FDA)
    if name in FDA:  # the second result is that of the second program
        code = (DOCS / f"examples/fda/{name}.py").read_text("utf-8")
        number = re.match(r'"""(Table|Figure)s? (\d+)', code)
        (key,) = (one for one in made if "fda-" + name in one and "files" not in one)
        assert number and [*made.values()].count(made[key]) == 1
        if number[1] == "Table":  # a figure is a picture without words
            assert f"Table {number[2]}" in re.sub("<[^>]*>", "", made[key])


def test_a_page_with_different_data_in_turn_says_which_you_see(site: Any) -> None:
    *_, made = site.example("reactions-any")
    says = "The program uses different data in turn. You see the first."
    assert sum(says in html for html in made.values()) == 2  # both tabs


@pytest.mark.parametrize("name", SIMPLE)
def test_the_simple_version_makes_the_same_table(
    monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    """Of a file with several tables, it can make the first one only."""
    import tabreport as tr

    made: list[tuple[str, int]] = []

    def keep(self: tr.Report, *_: str, **__: Any) -> None:
        made.append((str(self), len(self._ready())))

    monkeypatch.setattr(tr.Report, "save", keep)
    monkeypatch.chdir(DOCS / "examples")
    runpy.run_path(f"{name}.py")
    full, tables = made[0]
    made.clear()
    runpy.run_path(f"simple/{name}.py")
    ((text, count),) = made
    assert count in (1, tables)
    assert full.startswith(f"{text}\n\n") if count < tables else full == text


def test_a_table_made_smaller_keeps_the_thickness_of_its_lines(site: Any) -> None:
    import pandas as pd
    import tabreport as tr

    wide = pd.DataFrame(
        {f"A long name for column {n}": ["12.3 (4.56)"] for n in range(9)}
    )
    html = site.table(tr.Report(wide))
    small = float(re.findall(r'style="zoom:([\d.]+)"', html)[0])
    lines = {float(n) for n in re.findall(r"([\d.]+)pt solid", html)}
    assert small < 0.9
    assert min(lines) * small >= 0.74  # below one pixel, a browser can leave it out


def test_the_gallery_shows_every_example(site: Any) -> None:
    assert sorted(site._names()) == EXAMPLES


def test_the_readme_shows_what_comes_out(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    text = (ROOT / "README.md").read_text("utf-8")
    shutil.copytree(DOCS / "examples/data", tmp_path / "docs/examples/data")
    monkeypatch.chdir(tmp_path)
    said: dict[str, Any] = {}
    blocks = re.findall(r"```python\n(.*?)```(?:\n\n```text\n(.*?)```)?", text, re.S)
    assert sum(bool(shown) for _, shown in blocks) == 2
    for code, shown in blocks:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            exec(code, said)
        lines = [line.rstrip() for line in out.getvalue().splitlines()]
        assert "\n".join(lines) == shown.rstrip("\n")
    assert (tmp_path / "table-1.pdf").exists()


def _anchors(path: Path) -> set[str]:
    """The names of the headings, as the website makes them."""
    heads = re.findall(r"^#+ (.*)$", path.read_text("utf-8"), re.M)
    plain = [re.sub(r"[^\w\s-]", "", head).strip().lower() for head in heads]
    return {re.sub(r"[-\s]+", "-", head) for head in plain}


@pytest.mark.parametrize(
    "path", [ROOT / "README.md", *(DOCS / p for p in PAGES)], ids=lambda p: p.name
)
def test_every_link_has_a_target(path: Path) -> None:
    text = re.sub(r"```.*?```", "", path.read_text("utf-8"), flags=re.S)
    for link in re.findall(r"\]\(([^)]*)\)", text):
        link = re.sub(r"\s", "", link)
        if link.startswith("https://"):
            continue
        file, _, anchor = link.partition("#")
        target = (path.parent / file).resolve() if file else path
        if target.suffix == ".zip" or target.name == "how-we-validate.pdf":
            continue  # The build makes it, and stops if a link has no target.
        if target.parent == DOCS / "examples" and target.stem in EXAMPLES:
            target = target.with_suffix(".py")  # The build makes the page of it.
        assert target.exists(), f"{path.name}: {link}"
        if anchor:
            assert anchor in _anchors(target), f"{path.name}: {link}"


def test_every_page_is_in_the_menu(site: Any) -> None:
    titles = {name: (name,) for name in EXAMPLES}
    menu = (DOCS / "mkdocs.yml").read_text("utf-8") + site.menu(titles)
    listed = re.findall(r"([\w/-]+\.md)\b", menu)
    assert len(listed) == len(set(listed)), "a page is listed twice in the menu"
    made = {f"examples/{name}.md" for name in EXAMPLES}
    made |= {f"reference/{name}.md" for name in site.reference()}
    assert set(listed) == {str(path) for path in PAGES} | made


def test_a_sentence_with_a_colon_is_no_parameter(site: Any) -> None:
    """A line of the text, ``Another interval stands in the word: ...``, is no name."""
    args = "    to, by: The first.\n\n        A second line: more.\n    **words: Rest."
    assert list(site._says(args)) == ["to", "by", "words"]


def test_a_draft_has_no_group_without_a_page_in_the_menu(site: Any) -> None:
    """Zensical stops at such a group."""
    lines = site.menu({"table-one": ("Table 1",)}).splitlines()
    for line, after in zip(lines, [*lines[1:], ""], strict=True):
        if line.endswith(":"):
            depth = len(line) - len(line.lstrip())
            assert len(after) - len(after.lstrip()) > depth, line


def test_the_menu_of_the_examples_is_short(site: Any) -> None:
    """Each name is short, stands once in its group, and does not repeat the group."""
    assert set(site.MENU) <= set(EXAMPLES)
    code = {name: (DOCS / f"examples/{name}.py").read_text() for name in EXAMPLES}
    titles = {n: c.split("\n")[0].strip('"') for n, c in code.items()}
    for groups in site.EXAMPLES.values():
        for group, some in groups.items():
            names = [site.short(name, titles[name]) for name in some.split()]
            for name, said in zip(some.split(), names, strict=True):
                mark = site.icon(name, titles[name])
                plot = titles[name].startswith("Figure: ")
                assert (mark == "lucide/square-letter-f") == plot, said
            assert len(set(names)) == len(names), group
            assert max(map(len, names)) <= 36, group
            assert not [n for n in names if n.startswith(f"{group} ")], group


def test_no_table_ran_together_into_a_paragraph() -> None:
    """The line below the header of a table holds only signs, and a gap is above it."""
    wrong = []
    for path in PAGES:
        lines = (DOCS / path).read_text("utf-8").split("\n")
        for i, line in enumerate(lines):
            if "|---" in line or "|:--" in line:
                good = re.fullmatch(r"\s*\|([-: ]+\|)+", line) and i > 1
                if not good or lines[i - 2].strip() or lines[i - 1].strip()[:1] != "|":
                    wrong.append(f"{path}:{i + 1}")
    assert not wrong


@pytest.mark.parametrize("path", PAGES, ids=str)
def test_no_heading_has_id_or_class_and_a_sign(path: Path) -> None:
    # The site builder takes `id=` in a heading as its own code: the page falls apart.
    text = (DOCS / path).read_text("utf-8")
    assert not re.findall(r"^#+ .*`(?:id|class)=`.*$", text, re.M)


REFERENCE = [p for p in PAGES if p.parts[0] == "reference" and "index" not in p.name]


@pytest.mark.parametrize("path", REFERENCE, ids=str)
def test_every_setting_of_a_function_has_an_example(site: Any, path: Path) -> None:
    text = (DOCS / path).read_text("utf-8")
    if "{{signature}}" not in text:
        return
    head, _, examples = text.partition("\n## Examples\n")
    assert "\n## See also\n" in head
    settings = re.findall(r"^`(\w+)`.*\n:   ", site.signature(path), re.M)
    block = r"```(?:python|\{\.python[^}]*\})\n(.*?)```"
    code = "".join(re.findall(block, examples, re.S))
    first = {  # The examples give them without their name.
        "data",
        "columns",
        "figures",
        "frame",
        "value",
        "variables",
        "heading",
        "kind",
        "comparisons",
        "headings",
        "values",
        "row",
        "format",
        "statistics",
        "tables",
        "function",
        "args",
        "words",
    }
    plots = path.parent.name == "plot" and path.stem in ts.plot.__all__
    if plots and path.stem != "combine":
        assert "\n## Parts\n\n{{parts}}\n" in head
        first |= site.data_words()  # They have their place on index.md.
    missing = [
        word for word in settings
        if word not in first and not re.search(rf"\b{word}=|\"{word}\":", code)
    ]  # fmt: skip
    assert not missing
    told = site.own_words(path).keys() | (first & site.data_words())
    short = [word for word in settings if word not in told]
    assert not short, "explain them in the part ## Parameters"
    if settings:
        assert ".error" in examples, "show one mistake and its message"


def test_every_method_of_a_figure_has_its_place_and_an_example(site: Any) -> None:
    """Colors, sizes and the like mean the same everywhere. All other words of a method
    stand in one of its programs."""
    looks = "color|linewidth|linestyle|alpha|marker|markersize|hatch|edgecolor|"
    looks += "fontsize|bold|italic|underline|group|panel|axis|visible|words|data"
    block = r"```(?:python|\{\.python.*?)\n(.*?)```"
    site.methods(Path())  # It ends with an error if a method has no page.
    for group, names in site.METHODS.items():
        page = DOCS / f"reference/figure/{site.slug(group)}.md"
        text = page.read_text("utf-8")
        for name in names.split():
            part = text.partition(f"## `{name}`\n")[2].split("\n## ")[0]
            assert f"{{{{method {name}}}}}" in part, f"{name} is not on {page.name}"
            code = "".join(re.findall(block, part, re.S))
            assert f".{name}" in code, f"{name} has no example"
            if name.endswith(("_axis", "_points", "_bars")):
                # What one can, its neighbor can too.
                code = text
            method = getattr(ts.plot.Figure, name)
            if isinstance(method, property):
                continue
            for word, one in list(inspect.signature(method).parameters.items())[1:]:
                if one.kind is one.KEYWORD_ONLY and word not in looks.split("|"):
                    assert re.search(rf"\b{word}=", code), f"{name}({word}=)"


def test_every_statistic_has_its_place_and_an_example(site: Any) -> None:
    """The group of a function names its page, and the page calls the function."""
    for group, names in site.STATISTICS.items():
        page = "stat" if group == "Search" else f"stat/{site.slug(group)}"
        text = (DOCS / f"reference/{page}.md").read_text("utf-8")
        for name in names.split():
            part = text.partition(f"## `{name}`\n")[2].split("\n## ")[0]
            assert f"{{{{stat {name}}}}}" in part, f"{name} is not on {page}.md"
            assert f"ts.stat.{name}(" in part, f"{name} has no example"


def test_every_word_of_a_cell_is_explained() -> None:
    from tabsummary import _comparison_words as compared
    from tabsummary._words import NAMES

    sys.path.insert(0, str(ROOT / "tools"))
    try:
        words = importlib.import_module("words")
    finally:
        sys.path.remove(str(ROOT / "tools"))
    told = {word for some in words.NUMBERS.values() for word, *_ in some}
    told |= {word for word, *_ in words.OTHERS}
    told |= {re.sub(r" (?:to|at) \d+$", "", word) for word in told}
    # Written as "n/N", "p-value" and "risk ratio", or by no step of a table.
    told |= {"N", "p", "ratio", "event rate"}
    names = {*NAMES, *(re.sub(r" (?:to|at)$", "", one) for one in compared._NAMES)}
    missing = {name for name in names if name not in told and f"{name} ci" not in told}
    assert not missing


def test_every_method_of_a_table_is_on_the_page_of_its_step() -> None:
    from tabsummary import _add_comparison, _words
    from tabsummary import _comparison_words as compared

    known = {
        "add_count": _words.SHARE_METHODS,
        "add_rate": _words.RATE_METHODS,
        "add_comparison": {
            *(m for own in compared.METHODS.values() for m in own),
            *(m for own in compared.INSIDE_STRATA.values() for m in own),
            *compared.OF_MEANS, *compared.PAIRED, *compared._TESTS.values(),
            *_add_comparison.CORRECTIONS,
        },
    }  # fmt: skip
    for step, names in known.items():
        text = (DOCS / f"reference/table/{step}.md").read_text("utf-8")
        assert not [n for n in names if f"`{n}`" not in text and f'"{n}"' not in text]


def test_every_step_of_the_look_has_its_place_and_an_example(site: Any) -> None:
    """The page is short: an example, and a link to the page with all details."""
    text = (DOCS / "reference/table/look.md").read_text("utf-8")
    elsewhere = {"pipe", "precision", "to_gt"}
    steps = {n for n in dir(ts.Table.__mro__[1]) if n[0] != "_"} - elsewhere
    assert steps == {*site.REFERENCE["Tables"]["table/look"][2].split()}
    for name in steps:
        part = text.partition(f"### `{name}`\n")[2].split("\n### ")[0]
        code = "".join(re.findall(r"```(?:python|\{\.python.*?)\n(.*?)```", part, re.S))
        assert f".{name}(" in code, f"{name} has no example"
        assert f"tabreport/reference/{name}.html" in part, f"{name} has no link"


@pytest.mark.parametrize("page, least", [("index", 8), ("subject_data", 6)])
def test_the_table_of_calls_in_the_reference_runs(page: str, least: int) -> None:
    import pandas as pd

    import tabsummary as ts

    data = DOCS / "examples/data"
    files = ("adsl", "adae", "adlb", "advs")
    said = {f: pd.read_csv(data / f"{f}.csv") for f in files}
    said["safety"] = ts.subject_data(said["adsl"], id="USUBJID", by="TRT01A")
    text = (DOCS / f"reference/{page}.md").read_text("utf-8")
    calls = re.findall(r"^\| .* \| `(safety\.[^`]*)` \|$", text, re.M)
    assert len(calls) >= least
    for call in calls:
        # These data have no time to an event, and no tumors.
        if "adtte" not in call and "adtr" not in call:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", ts.SummaryWarning)
                made = eval(call, dict(said))
                if isinstance(made, tr.Report):  # a listing
                    assert len(made.frame)
                    continue
                assert made if isinstance(made, dict | int) else made.pages[0].rows


def test_the_page_of_line_styles_shows_every_name() -> None:
    from tabsummary.plot._parts import DASHES, HATCHES, MARKERS

    page = (ROOT / "docs/guide/figures/line-styles.md").read_text("utf-8")
    for name in {*DASHES, *MARKERS}:
        assert f'"{name}"' in page, name
    drawn = page.partition("patterns = [")[2].partition("]")[0]
    assert {*HATCHES} - {*drawn} == {"O"}  # a larger "o"


def test_the_page_of_the_data_names_the_source_of_each_file():
    root = Path(__file__).parents[2] / "docs"
    text = (root / "data.md").read_text("utf-8").partition("## Sources")[2]
    said = re.findall(r"`([\w.]+)`", text)
    starts = tuple(name[:-3] for name in said if name.endswith("..."))
    files = {one.stem for one in (root / "examples/data").glob("*.csv")}
    assert not {f for f in files if f not in said and not f.startswith(starts)}


def _sections(path: Path) -> list[tuple[str, str]]:
    """Each heading below "Examples", and the programs that stand below it."""
    text = (DOCS / path).read_text("utf-8").partition("\n## Examples\n")[2]
    text = re.sub(r"^## .*", "", text, flags=re.S | re.M) if "\n## " in text else text
    parts = re.split(r"^### (.*)$", text, flags=re.M)[1:]
    block = r"```(?:python|\{\.python[^}]*\})\n(.*?)```"
    return [
        (head, "".join(re.findall(block, body, re.S)))
        for head, body in zip(parts[::2], parts[1::2], strict=True)
    ]


@pytest.mark.parametrize("path", REFERENCE, ids=str)
def test_an_example_uses_the_words_of_its_heading(path: Path) -> None:
    wrong = [
        f"{head}: {word}"
        for head, code in _sections(path)
        for word in re.findall(r"`\.?(\w+(?:=|\())\)?`", head)
        if word not in code and f'"{word[:-1]}":' not in code
    ]
    assert not wrong


FIRST = {"data", "variables", "frame", "heading", "kind", "comparisons", "statistics"}
FIRST |= {"tables"}


@pytest.mark.parametrize("path", REFERENCE, ids=str)
def test_every_parameter_has_a_heading_of_its_own(site: Any, path: Path) -> None:
    text = (DOCS / path).read_text("utf-8")
    if "{{signature}}" not in text:
        return
    settings = set(re.findall(r"^`(\w+)`.*\n:   ", site.signature(path), re.M))
    heads = " ".join(head for head, _ in _sections(path))
    named = set(re.findall(r"`(\w+)=?`", heads))
    if path.parent.name == "plot":
        named |= site.data_words()  # They have their place on index.md.
    assert not settings - named - FIRST, "show each in a section of its own"


def test_a_list_in_a_docstring_stays_a_list(site: Any) -> None:
    said = "It makes two things:\n- ``one``: the first,\n  and more\n- two\n\nThe\nend."
    path = site.DOCS / "reference/plot/heatmap.md"
    assert site._linked(said, path) == (
        "It makes two things:\n\n- `one`: the first, and more\n- two\n\nThe end."
    )
    page = site._linked(inspect.getdoc(ts.plot.heatmap) or "", path)
    assert page.count("\n- `heatmap(") == 3


def test_the_menu_marks_every_page_whose_title_is_a_listing(site: Any) -> None:
    """Only the page `listing` had the letter L, and the other four the T of a table."""
    for program in sorted((DOCS / "examples").glob("*.py")):
        is_listing = '"Listing 16' in program.read_text("utf-8")
        letter = site.icon(program.stem, "A title")[-1]
        assert letter == ("l" if is_listing else "t"), program.stem
