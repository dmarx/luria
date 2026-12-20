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
from _value_views import value_pages, with_value_views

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


# ── render = "document" (ADR-012) ────────────────────────────────────────


def value(root: Path, number: int, title: str, body: str = "Body.",
              **front) -> Path:
    path = root / "docs" / "values" / f"VP-{number:03d}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["status: Active", f"title: {title!r}", "tags:", "- record"]
    lines += [f"{k}: {v}" for k, v in front.items()]
    path.write_text("---\n" + "\n".join(lines) + "\n---\n\n"
                    f"# VP-{number:03d}: {title}\n\n{body}\n")
    return path


VP_SCHEME_ARGS = dict(render="document")


def vp_scheme(root: Path, **roles) -> Scheme:
    return Scheme("VP", root / "docs" / "values",
                  output=root / "docs" / "values.md",
                  **VP_SCHEME_ARGS, **roles)


def render(root: Path, **roles) -> str:
    scheme = vp_scheme(root, **roles)
    return builder.render_document(scheme, builder.load_scheme(scheme))


def test_document_demotes_the_heading_and_renumbers(project):
    value(project, 3, "Fire before trusting")
    out = render(project)
    assert "## 3. Fire before trusting" in out
    assert "# VP-003" not in out


def test_document_emits_a_stable_anchor(project):
    """Keyed to the number, not the wording — a principle is a living document
    and its heading moves (ADR-012)."""
    value(project, 3, "Fire before trusting")
    # `id`, not `name`: the anchor has to be reachable by
    # `getElementById`, which is all a single-page router has (ADR-099).
    assert '<a id="vp-3"></a>' in render(project)


def test_document_strips_the_frontmatter(project):
    value(project, 1, "A value", **{"version": 2})
    out = render(project)
    assert "status: Active" not in out and "tags:" not in out


def test_metadata_line_carries_version_and_origin(project):
    value(project, 1, "A value", **{"version": 2, "origin": "'An incident.'"})
    assert "*v2 · **Active** · origin: An incident*" in render(project)


def test_every_principle_states_its_status(project):
    """No status is the silent default: which word means in force is the
    record's to say (ADR-167), so the page states each one — and a
    principle nobody believes any more is exactly what a reader needs told."""
    path = value(project, 1, "A value")
    path.write_text(path.read_text().replace("status: Active", "status: Rejected"))
    assert "**Rejected**" in render(project)


def test_influenced_by_renders_as_a_followable_backlink(project):
    """Relative to where the text *renders* — `docs/`, not the fragment's own
    directory — which is the trap that caught two links in the first eight.
    Under the record layout the decision sources are a tree away (ADR-021),
    and the relpath is derived so this asserts the rule, not the location."""
    import os
    from luria.config import current
    from tests import _scheme
    _scheme.decision(project, 4, "Active")
    value(project, 1, "A value", influenced_by="[ADR-004]")
    target = os.path.relpath(current().schemes["ADR"].dir / "ADR-004.md",
                             vp_scheme(project).output.parent)
    # "Shaped by" renders the reference the scheme's `influence` role names.
    assert f"[ADR-004]({target})" in render(project, influence="influenced_by")


def test_an_unresolvable_backlink_stays_a_bare_code(project):
    """DP-1: say what can be said, rather than linking to nothing."""
    value(project, 1, "A value", influenced_by="[ADR-404]")
    out = render(project, influence="influenced_by")
    assert "shaped by ADR-404" in out and "](" not in out.split("shaped by")[1]


def test_without_an_influence_role_nothing_is_shaped_by(project):
    """The field name alone means nothing (the ADR on explicit relations):
    with no `influence` role, an `influenced_by:` list is just frontmatter."""
    value(project, 1, "A value", influenced_by="[ADR-404]")
    assert "shaped by" not in render(project)


def test_outputs_covers_every_scheme(project, monkeypatch):
    """One `luria index`, every scheme — so the staleness check picks up a new
    scheme the moment it is configured, with no second command to remember."""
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
    from luria import config
    config.reset()

    out = builder.outputs()
    assert project / "docs" / "values.md" in out
    assert project / "docs" / "decisions" / "README.md" in out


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


def test_prefix_for_collocated_scheme_is_empty():
    """Unset `output` is the old layout — view beside sources — and its
    rendering must stay byte-identical, or every pre-record project's index
    goes stale on upgrade."""
    s = Scheme("ADR", REPO / "x")
    assert builder.prefix_for(s, s.view) == ""


def test_split_scheme_rows_link_into_the_source_tree(project, monkeypatch):
    """An index rendered away from its sources reaches back with a relative
    prefix — the row's own link, the summary's links and the status note all
    take the same one."""
    from luria import config
    (project / "luria.yaml").write_text(
        """
        issue_url: https://example.test/issues/{n}
        schemes:
          ADR:
            dir: record/decisions.d
            output: docs/decisions
            axis: tags
            fields:
              tags:
                many: true
        """)
    with_value_views(project)
    from tests import _scheme
    _scheme.decision(project, 1, "Active", summary="see [ADR-002](ADR-002.md)")
    _scheme.decision(project, 2, "Active")

    rendered = builder.outputs()
    index = rendered[project / "docs" / "decisions" / "README.md"]
    assert "[ADR-001](../../record/decisions.d/ADR-001.md)" in index
    assert "see [ADR-002](../../record/decisions.d/ADR-002.md)" in index
    tag = rendered[project / "docs" / "decisions" / "tags" / "record.md"]
    assert "[ADR-001](../../../record/decisions.d/ADR-001.md)" in tag


def test_stub_lives_with_the_sources_and_renders_in_the_view(project):
    """The stub is authored, so it sits on the write side; the view directory
    holds only what the generator wrote (ADR-021)."""
    from luria import config
    (project / "luria.yaml").write_text(
        """
        issue_url: https://example.test/issues/{n}
        schemes:
          ADR:
            dir: record/decisions.d
            output: docs/decisions
        """)
    config.reset()
    from tests import _scheme
    _scheme.decision(project, 1, "Active")
    stub = project / "record" / "decisions.d" / "README.stub"
    stub.write_text("# Mine\n\nProse.\n\n{categories}\n\n{table}\n")

    index = builder.outputs()[project / "docs" / "decisions" / "README.md"]
    assert index.startswith("# Mine")


def test_orphans_reports_strays_in_every_view_dir(project):
    from luria import config
    (project / "luria.yaml").write_text(
        """
        issue_url: https://example.test/issues/{n}
        schemes:
          ADR:
            dir: record/decisions.d
            output: docs/decisions
        journals:
          devlog:
            dir: record/devlog.d
            output: docs/devlog
        """)
    config.reset()
    from tests import _scheme
    _scheme.decision(project, 1, "Active")
    rendered = builder.outputs()
    for path, text in rendered.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    assert builder.orphans(rendered) == []

    stray = project / "docs" / "decisions" / "notes.md"
    stray.write_text("# Handwritten\n")
    assert builder.orphans(rendered) == [stray]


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


def _rfc_project(tmp_path, monkeypatch):
    """A project whose only index scheme is RFC, so the tag page has to name
    something other than this package's own vocabulary."""
    from luria import config
    (tmp_path / "luria.yaml").write_text(
        """
        issue_url: https://example.test/{n}
        vocabularies:
          rfc-tags:
            network:
              label: Network
              blurb: routing and transport. HTTP and gRPC both live here
        schemes:
          RFC:
            dir: record/rfcs.d
            output: docs/rfcs
            render: index
            axis: tags
            fields:
              tags:
                vocabulary: rfc-tags
                many: true
                closed: false
        """)
    d = tmp_path / "record" / "rfcs.d"
    d.mkdir(parents=True)
    (d / "RFC-001.md").write_text(
        "---\nstatus: Active\ntitle: 'A proposal'\nversion: 1\n"
        "tags:\n- network\ndate: '2026-01-01'\n---\n\n# RFC-001: A proposal\n")
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    with_value_views(tmp_path)
    return config.current().schemes["RFC"]


def _axis_page(root, scheme, value: str = "network") -> str:
    return value_pages(root, "RFC")[scheme.tag_dir / f"{value}.md"]


def test_an_axis_page_names_its_own_scheme_not_decisions(tmp_path, monkeypatch):
    """A project's RFC tag page should not be titled after this package's
    decisions — the same rule DEFAULT_STUB already states for the index.

    Rendered by the value-page template since ADR-098: the axis's pages go
    through the same template as every other field's, into the same kind of
    directory, and `render_tag_page` was the second copy of it."""
    scheme = _rfc_project(tmp_path, monkeypatch)
    page = _axis_page(tmp_path, scheme)
    assert "# RFCs with `tags` `network`" in page
    assert "ADRs" not in page
    assert "1 of 1 RFC documents." in page
    assert "decisions." not in page


def test_an_axis_page_blurb_keeps_its_casing(tmp_path, monkeypatch):
    """The old renderer sentence-cased the blurb with a hand-rolled
    `raw[:1].upper()`, because `str.capitalize()` lowercases everything
    after the first character and silently destroyed a blurb running to
    more than one sentence. The one template prints it as written."""
    scheme = _rfc_project(tmp_path, monkeypatch)
    page = _axis_page(tmp_path, scheme)
    assert ("**Network** — routing and transport. HTTP and gRPC both live "
            "here." in page)
    assert "http and grpc" not in page
