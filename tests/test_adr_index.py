"""Tests for `luria index` — link rebasing across outputs, and the two renders.

The index renders the same ADR row into two places a directory apart:
`docs/decisions/README.md` and `docs/decisions/tags/<tag>.md`. Every relative
link in a row has to be rewritten for where it lands, or it 404s in one of them
— which is exactly what happened to four `Superseded — by [ADR-NNN](…)` notes
before this existed, and what made summaries link-free until ADR-005.

The second half covers `render = "document"` (ADR-012), where the same trap
arrives from a different direction: the fragments live one directory *below*
the page they assemble into.
"""

import re
import sys
from pathlib import Path

# unresolved-ok-file: ADR-404 — fixture code, deliberately not real. ADR-404 was
# here until the project's own sequence reached it; see ADR-014's closing note.
REPO = Path(__file__).resolve().parents[1]

from luria import adr_index as builder  # noqa: E402
from luria import doc_refs  # noqa: E402
from luria.config import Scheme  # noqa: E402
from tests._publication import bind_documents  # noqa: E402

rebase = builder.rebase_links


def test_relative_targets_are_rebased():
    assert rebase("see [ADR-404](adr-404-x.md)", "../") == \
        "see [ADR-404](../adr-404-x.md)"
    assert rebase("see [dp](../design-principles.md#13-a)", "../") == \
        "see [dp](../../design-principles.md#13-a)"


def test_absolute_and_anchor_targets_are_left_alone():
    """A URL, a root-relative path and a same-page anchor mean the same thing
    from any directory — rewriting them would break them."""
    for target in ("https://github.com/dmarx/strata-g/issues/551",
                   "mailto:x@y.z", "/docs/x.md", "#a-heading"):
        text = f"see [x]({target})"
        assert rebase(text, "../") == text


def test_no_prefix_is_a_no_op():
    """README.md renders from the ADRs' own directory, so its rows are the
    unmodified text — that's what kept the ADR-004 migration byte-identical."""
    text = "see [ADR-404](adr-404-x.md) and [#1](https://example.com/1)"
    assert rebase(text, "") == text


def test_row_rebases_summary_and_status_together(tmp_path, monkeypatch):
    """The row's own link was always rebased; the summary and the status note
    are prose rendered into the same row and need the same treatment. Four
    supersession links 404'd on the tag pages until this held."""
    from luria import config
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    adr_dir = config.current().schemes["ADR"].dir
    adr_dir.mkdir(parents=True)
    (adr_dir / "ADR-001.md").write_text(
        "---\nstatus: 'Superseded — by [ADR-002](ADR-002.md)'\n"
        "tags:\n- record\n"
        "summary: 'refines [ADR-002](ADR-002.md)'\n---\n\n# ADR-001: Old\n")

    adr = builder.load_adrs()[0]
    assert "](ADR-002.md)" in adr.row()            # from the index
    row = adr.row("../")                            # from tags/, one deeper
    assert "](../ADR-002.md)" in row
    assert row.count("](ADR-002.md)") == 0          # summary AND status rebased
    config.reset()


def test_every_generated_relative_link_resolves():
    """The property the rebasing exists for, checked against the real corpus.
    Covers every render — scheme views and journal books both go through
    `outputs()`.

    Code spans are skipped for the same reason the hyperlink lint skips them:
    a link inside backticks is a *quotation* of a link, and the devlog quotes
    several broken ones on purpose.

    A target resolves if it is on disk or is itself a view this render
    writes: a branch carries no regenerated views (ADR-068), so the
    book a new entry opens exists only in `outputs()` until `main` commits
    it."""
    rendered = builder.outputs()
    broken = []
    for path, text in rendered.items():
        quoted = doc_refs.code_spans(text)
        for m in builder.RELATIVE_LINK_RE.finditer(text):
            if doc_refs.in_html_block(m.start(), quoted):
                continue
            file = m.group(1).split("#")[0]
            if not file:
                continue
            target = (path.parent / file).resolve()
            if not target.exists() and target not in rendered:
                broken.append(f"{path.name} -> {m.group(1)}")
    assert broken == []


# ── A value, for the tests below ─────────────────────────────────────────


def value(root: Path, number: int, title: str, body: str = "Body.",
              **front) -> Path:
    path = root / "docs" / "values" / f"VP-{number:03d}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["status: Active", f"title: {title!r}", "tags:", "- record"]
    lines += [f"{k}: {v}" for k, v in front.items()]
    path.write_text("---\n" + "\n".join(lines) + "\n---\n\n"
                    f"# VP-{number:03d}: {title}\n\n{body}\n")
    return path



def test_a_page_read_as_one_is_mantle_s_too(project, monkeypatch):
    """A scheme read as one page is written by mantle's publication
    (`scheme-document`, ADR-180), as an index is (ADR-171): `luria index`
    renders neither."""
    from tests import _scheme
    _scheme.decision(project, 1, "Active")
    value(project, 1, "A value")
    (project / "luria.yaml").write_text(
        """
        issue_url: https://example.test/issues/{n}
        schemes:
          ADR:
            dir: docs/decisions
          VP:
            dir: docs/values
            render: document
            output: docs/values.md
        """)
    bind_documents(project)
    from luria import config
    config.reset()

    assert builder.outputs() == {}


# ── Filenames and titles (ADR-013) ───────────────────────────────────────


def test_filename_is_the_code(project):
    scheme = builder.current().schemes["ADR"]
    assert scheme.filename(13) == "ADR-013.md"
    assert scheme.filename("4") == "ADR-004.md"


def test_a_legacy_slug_filename_is_still_read(project):
    """Most projects arrive with `adr-010-some-title.md`, and refusing to read
    them would make adoption a rename-everything-first proposition. Luria
    writes the short form and reads both."""
    from tests import _scheme
    path = _scheme.decision(project, 10, "Active")
    path.rename(path.parent / "adr-010-some-old-title.md")
    assert set(builder.current().schemes["ADR"].documents()) == {10}


def test_a_readme_is_not_a_document(project):
    """`README.md`, `README.stub`, `_template.md` and `tags.yaml` share the
    directory with the sources — the scheme's own filename rule is what tells
    them apart, and it is the only such rule in the package."""
    from tests import _scheme
    _scheme.decision(project, 1, "Active")
    decisions = project / "docs" / "decisions"
    (decisions / "README.md").write_text("# Index\n")
    (decisions / "_template.md").write_text("---\nstatus: Proposed\n---\n")
    assert set(builder.current().schemes["ADR"].documents()) == {1}


def test_title_frontmatter_wins_over_the_heading(project):
    from tests import _scheme
    path = _scheme.decision(project, 1, "Active", title="The real title")
    path.write_text(path.read_text().replace(
        "# ADR-001: The real title", "# ADR-001: A stale heading"))
    assert builder.load_adrs()[0].title == "The real title"


def test_the_heading_is_the_fallback(project):
    """A project mid-adoption has decisions with no `title:` yet, and a blank
    index cell would be worse than a heading-derived one."""
    from tests import _scheme
    path = _scheme.decision(project, 1, "Active", title="From the heading")
    path.write_text(path.read_text().replace(
        "title: 'From the heading'\n", ""))
    assert builder.load_adrs()[0].title == "From the heading"


# ── The read/write boundary (ADR-021) ────────────────────────────────────


def test_stub_lives_with_the_sources_and_links_from_the_index(project):
    """The stub is authored, so it sits on the write side; the view directory
    holds only what the generator wrote (ADR-021). It is the index's prose,
    so a link in it resolves from where mantle's publication writes the
    index (ADR-171)."""
    from luria import config
    (project / "luria.yaml").write_text(
        """
        issue_url: https://example.test/issues/{n}
        schemes:
          ADR:
            dir: record/decisions.d
        """)
    config.reset()
    from tests import _scheme
    _scheme.decision(project, 1, "Active")
    stub = project / "record" / "decisions.d" / "README.stub"
    stub.write_text("# Mine\n\nProse.\n\n{categories}\n\n{table}\n")
    (project / "views.yaml").write_text(
        "files:\n  adr-index:\n    layout: scheme-index\n    scheme: ADR\n"
        "    output: docs/decisions/README.md\n")
    config.reset()
    assert config.current().link_base(stub) == project / "docs" / "decisions"




def test_a_collocated_view_dir_is_not_policed(project):
    """With no separate `output` the scheme's directory holds the sources —
    calling every ADR an orphan would fail the entire pre-record layout."""
    from luria import config
    (project / "luria.yaml").write_text(
        """
        issue_url: https://example.test/issues/{n}
        schemes:
          ADR:
            dir: docs/decisions
        """)
    config.reset()
    from tests import _scheme
    _scheme.decision(project, 1, "Active")
    rendered = builder.outputs()
    for path, text in rendered.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    # The ADR source sits in the same directory as the rendered index, and it
    # is not an orphan — only the tag dir is policed here.
    assert builder.orphans(rendered) == []


def test_a_pipe_in_a_summary_stays_one_cell(tmp_path, monkeypatch):
    """A literal `|` in a summary is a cell delimiter to the table parser: the
    row grows extra columns and the summary's tail lands in the status column
    (#14 — ADR-003's status vocabulary listing put 'Proposed' there). The
    renderer escapes, because a summary is prose and escaping is table syntax."""
    from luria import config
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    adr_dir = config.current().schemes["ADR"].dir
    adr_dir.mkdir(parents=True)
    (adr_dir / "ADR-001.md").write_text(
        "---\nstatus: Active\ntags:\n- record\n"
        "summary: 'a closed vocabulary (Active | Proposed | Rejected)'\n"
        "---\n\n# ADR-001: Vocab\n")

    row = builder.load_adrs()[0].row()
    # Unescaped pipes bound exactly the four cells — code, title, summary,
    # status — and every pipe inside the summary is `\|`.
    assert re.findall(r"(?<!\\)\|", row) == ["|"] * 5
    assert "(Active \\| Proposed \\| Rejected)" in row
    config.reset()


def test_a_hand_escaped_pipe_is_not_double_escaped(tmp_path, monkeypatch):
    """An author who worked around #14 by writing `\\|` in the source must not
    get `\\\\|` — a stray backslash and a broken row again. The escape
    normalises both spellings to one."""
    from luria import config
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    adr_dir = config.current().schemes["ADR"].dir
    adr_dir.mkdir(parents=True)
    (adr_dir / "ADR-001.md").write_text(
        "---\nstatus: Active\ntags:\n- record\n"
        "summary: 'data is {subject: node\\|selection}'\n"
        "---\n\n# ADR-001: Macro\n")

    row = builder.load_adrs()[0].row()
    assert "node\\|selection" in row
    assert "\\\\|" not in row
    config.reset()


def test_title_and_summary_are_separate_columns(tmp_path, monkeypatch):
    """The middle column used to be one blob — summary when present, else
    title — under a header that said "Title", so any document with a summary
    showed its summary mislabelled. Title now has its own column, and the
    summary cell is honestly empty when there is none, rather than a
    fallback papering over the gap."""
    from luria import config
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    adr_dir = config.current().schemes["ADR"].dir
    adr_dir.mkdir(parents=True)
    (adr_dir / "ADR-001.md").write_text(
        "---\nstatus: Active\ntags:\n- record\ntitle: 'The choice'\n"
        "summary: 'Why, and what lost.'\n---\n\n# ADR-001: The choice\n")
    (adr_dir / "ADR-002.md").write_text(
        "---\nstatus: Active\ntags:\n- record\ntitle: 'Terse one'\n"
        "---\n\n# ADR-002: Terse one\n")

    with_summary, without = (a.row() for a in builder.load_adrs())
    assert "| The choice | Why, and what lost. |" in with_summary
    assert "| Terse one |  |" in without, "no summary → an empty cell, not the title twice"
    assert builder.TABLE_HEAD.startswith("| # | Title | Summary | Status |")
    config.reset()


