"""Sequences, walked transitively and rendered once (#171).

`edges.py` already reads a reference field as a typed relation and the site
already shows each page's neighbours. What no view answered is "what is the
sequence this document is a step in", which is the thing worth reading — and
the thing the consumer project's documents were each re-describing in their
own words, once per participant, until two of them went stale on the same
fact and were corrected in two places by luck.
"""

from __future__ import annotations

from _config import merged

from pathlib import Path

import pytest

from luria import chains, config


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


CHAIN = """
chains:
  lineage:
    scheme: LIT
    relation: extends
    sibling: compared_against
    output: docs/lineage.md
    title: Lines of work
"""

RELATIONS = """
schemes:
  LIT:
    references:
      extends:
        scheme: LIT
        required: false
        many: true
        converse: extended_by
      extended_by:
        scheme: LIT
        required: false
        many: true
        converse: extends
      compared_against:
        scheme: LIT
        required: false
        many: true
        converse: compared_against
"""


def project(tmp_path, monkeypatch, extra: str = merged(RELATIONS, CHAIN)) -> Path:
    write(tmp_path, "luria.yaml", merged("""
                                  issue_url: https://example.test/issues/{n}
                                  schemes:
                                    LIT:
                                      dir: record/literature.d
                                      output: docs/literature
                                  """, extra))
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    return tmp_path


def note(root: Path, number: int, title: str, *, status: str = "Active",
         extends=(), compared_against=(), corrects=(),
         tags=("record",)) -> Path:
    front = ["---", f"status: {status}", f"title: {title!r}", "tags:"]
    front += [f"- {t}" for t in tags]
    front += ["date: '2026-01-01'"]
    for name, codes in (("extends", extends),
                        ("compared_against", compared_against),
                        ("corrects", corrects)):
        if codes:
            front.append(f"{name}:")
            front += [f"- {c}" for c in codes]
    front += ["---", "", f"# LIT-{number:03d}: {title}", "", "Body."]
    return write(root, f"record/literature.d/LIT-{number:03d}.md",
                 "\n".join(front) + "\n")


# --- the walk ---------------------------------------------------------------

def test_a_line_is_ordered_oldest_first(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    note(root, 1, "The original")
    note(root, 2, "The replacement", extends=["LIT-001"])
    note(root, 3, "The replacement's replacement", extends=["LIT-002"])
    lines = chains.walk()
    assert len(lines) == 1
    assert [d.code for d in lines[0].spine] == ["LIT-001", "LIT-002", "LIT-003"]


def test_a_document_in_no_relation_is_in_no_chain(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    note(root, 1, "Alone")
    assert chains.walk() == []


def test_two_lines_are_two_chains(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    note(root, 1, "One root")
    note(root, 2, "Its successor", extends=["LIT-001"])
    note(root, 3, "Another root")
    note(root, 4, "Its successor", extends=["LIT-003"])
    assert len(chains.walk()) == 2


def test_a_branch_keeps_both_successors(tmp_path, monkeypatch):
    """A line is a DAG, not a list: two papers can replace the same one."""
    root = project(tmp_path, monkeypatch)
    note(root, 1, "The original")
    note(root, 2, "One replacement", extends=["LIT-001"])
    note(root, 3, "Another replacement", extends=["LIT-001"])
    line, = chains.walk()
    assert {d.code for d in line.spine} == {"LIT-001", "LIT-002", "LIT-003"}
    assert line.depth["LIT-002"] == line.depth["LIT-003"] == 1


def test_a_sibling_joins_the_chain_without_joining_the_spine(
        tmp_path, monkeypatch):
    """A rival that extends nothing is still part of the story."""
    root = project(tmp_path, monkeypatch)
    note(root, 1, "The original")
    note(root, 2, "The replacement", extends=["LIT-001"])
    note(root, 3, "The rival", compared_against=["LIT-002"])
    line, = chains.walk()
    assert [d.code for d in line.spine] == ["LIT-001", "LIT-002"]
    assert [d.code for d in line.alongside] == ["LIT-003"]


def test_a_chain_of_siblings_alone_still_renders(tmp_path, monkeypatch):
    """Two papers that only compare themselves to each other are a
    comparison, which is the fact the field exists to record."""
    root = project(tmp_path, monkeypatch)
    note(root, 1, "One design", compared_against=["LIT-002"])
    note(root, 2, "The other", compared_against=["LIT-001"])
    line, = chains.walk()
    assert not line.spine
    assert {d.code for d in line.alongside} == {"LIT-001", "LIT-002"}


# --- the findings -----------------------------------------------------------

def test_a_cycle_is_a_finding(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    note(root, 1, "A", extends=["LIT-002"])
    note(root, 2, "B", extends=["LIT-001"])
    rows = chains.rows()
    assert len(rows) == 1 and "cycle" in rows[0]
    assert "LIT-001" in rows[0] and "LIT-002" in rows[0]


def test_a_cycle_does_not_crash_the_walk(tmp_path, monkeypatch):
    """A finding is not an excuse to render nothing (DP-15)."""
    root = project(tmp_path, monkeypatch)
    note(root, 1, "A", extends=["LIT-002"])
    note(root, 2, "B", extends=["LIT-001"])
    line, = chains.walk()
    assert {d.code for d in line.spine} == {"LIT-001", "LIT-002"}


def test_a_one_sided_relation_is_not_this_check_s_business(
        tmp_path, monkeypatch):
    """It moved to `relations.py` (#178), and a relation stated once is not
    one-sided at all (ADR-174): one side holding it is the intended shape.
    `broken-chains` keeps only what is about the sequence."""
    from luria import relations
    root = project(tmp_path, monkeypatch)
    note(root, 1, "One design")
    note(root, 2, "The other", compared_against=["LIT-001"])
    assert chains.rows() == []
    assert relations.rows() == []


def test_a_two_sided_comparison_is_clean(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    note(root, 1, "One design", compared_against=["LIT-002"])
    note(root, 2, "The other", compared_against=["LIT-001"])
    assert chains.rows() == []


def test_succession_is_not_expected_to_be_symmetric(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    note(root, 1, "The original")
    note(root, 2, "The replacement", extends=["LIT-001"])
    assert chains.rows() == []


def test_no_sibling_relation_declared_means_no_symmetry_finding(
        tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, merged(RELATIONS, """
                                                      chains:
                                                        lineage:
                                                          scheme: LIT
                                                          relation: extends
                                                          output: docs/lineage.md
                                                      """))
    note(root, 1, "One design")
    note(root, 2, "The other", compared_against=["LIT-001"])
    assert chains.rows() == []


# --- the view ---------------------------------------------------------------

def test_the_page_is_generated_and_stamped(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    note(root, 1, "The original")
    note(root, 2, "The replacement", extends=["LIT-001"])
    page = chains.outputs()[root / "docs/lineage.md"]
    assert page.startswith("<!-- GENERATED")
    assert "Lines of work" in page
    assert "The original" in page and "The replacement" in page


def test_the_page_shows_status_so_a_retired_step_reads_as_one(
        tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    note(root, 1, "The original", status="Superseded")
    note(root, 2, "The replacement", extends=["LIT-001"])
    page = chains.outputs()[root / "docs/lineage.md"]
    assert "Superseded" in page


def test_every_rendered_target_resolves(tmp_path, monkeypatch):
    """The first version linked into the scheme's *view* directory, which for
    an index-rendered scheme holds a README and tag pages and never a page
    per document — so every link on the page resolved to nothing, and no
    fixture noticed until a real corpus did."""
    import re
    root = project(tmp_path, monkeypatch)
    note(root, 1, "The original")
    note(root, 2, "The replacement", extends=["LIT-001"])
    page = chains.outputs()[root / "docs/lineage.md"]
    targets = re.findall(r"\]\(([^)]+)\)", page)
    assert targets
    for target in targets:
        assert (root / "docs" / target).resolve().exists(), target


def test_a_project_declaring_no_chains_renders_nothing(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, RELATIONS)
    note(root, 1, "The original")
    note(root, 2, "The replacement", extends=["LIT-001"])
    assert chains.outputs() == {}
    assert chains.rows() == []


def test_an_undeclared_relation_is_a_config_error(tmp_path, monkeypatch):
    """A chain over a field the scheme does not declare a reference would
    render nothing, and nothing is indistinguishable from current (DP-15)."""
    with pytest.raises(ValueError, match="extends"):
        project(tmp_path, monkeypatch, """
                                       chains:
                                         lineage:
                                           scheme: LIT
                                           relation: extends
                                           output: docs/lineage.md
                                       """)
        config.current()


def test_a_chain_over_an_undeclared_scheme_is_a_config_error(
        tmp_path, monkeypatch):
    with pytest.raises(ValueError, match="NOPE"):
        project(tmp_path, monkeypatch, merged(RELATIONS, """
                                                   chains:
                                                     lineage:
                                                       scheme: NOPE
                                                       relation: extends
                                                       output: docs/lineage.md
                                                   """))
        config.current()


def test_the_class_is_promotable_and_wired(tmp_path, monkeypatch):
    from luria import lint
    assert "broken-chains" in lint.FAILABLE
    root = project(tmp_path, monkeypatch)
    note(root, 1, "A", extends=["LIT-002"])
    note(root, 2, "B", extends=["LIT-001"])
    assert "broken-chains" in {n for n, _, _ in lint.status_sections()}


def test_the_page_is_part_of_the_generated_views(tmp_path, monkeypatch):
    """`luria index --check` has to compare it, or a stale chain page ships
    looking current."""
    from luria import adr_index
    root = project(tmp_path, monkeypatch)
    note(root, 1, "The original")
    note(root, 2, "The replacement", extends=["LIT-001"])
    assert root / "docs/lineage.md" in adr_index.outputs()


def test_only_the_status_value_is_rendered(tmp_path, monkeypatch):
    """`status`, `superseded_by` and `status_note` are three fields, and the
    composed display form is one reading of them. This page wants the value:
    the successor is the next line, and the note is the argument this view
    leaves on the document. Rendering the composed form also dragged a link
    authored in the source's frame onto a page that renders elsewhere."""
    import re
    root = project(tmp_path, monkeypatch)
    note(root, 1, "The original")
    write(root, "record/literature.d/LIT-002.md",
          "---\nstatus: 'Superseded'\nsuperseded_by:\n- LIT-001\n"
          "status_note: 'The original was replaced; [LIT-001](LIT-001.md) says why'\n"
          "title: 'The replacement'\ntags:\n- record\ndate: '2026-01-01'\n"
          "extends:\n- LIT-001\n---\n\n# LIT-002: The replacement\n\nBody.\n")
    page = chains.outputs()[root / "docs/lineage.md"]
    assert "*(Superseded)*" in page
    assert "The original was replaced" not in page, "the note is not this view's"
    for target in re.findall(r"\]\(([^)]+)\)", page):
        assert (root / "docs" / target).resolve().exists(), target


def test_the_page_is_not_a_citing_site(tmp_path, monkeypatch):
    """A chain's job is to show the line *including* its retired steps, so
    scanning it would report every superseded document in every chain — at a
    site the reader must not edit, in a file the next build overwrites."""
    root = project(tmp_path, monkeypatch)
    note(root, 1, "The original")
    note(root, 2, "The replacement", extends=["LIT-001"])
    assert config.current().is_generated(root / "docs/lineage.md")


def test_a_relation_naming_a_retired_step_is_not_a_citation(
        tmp_path, monkeypatch):
    """A successor's predecessor is superseded by construction. Reading
    `extends:` as a citation hands back one finding per retired step in every
    chain, at the field whose whole job is to name it."""
    from luria import ref_status
    root = project(tmp_path, monkeypatch)
    note(root, 1, "The original", status="Superseded")
    note(root, 2, "The replacement", extends=["LIT-001"])
    result = ref_status.scan()
    sites = [c.path.name for c in result.cited.get("LIT-001", [])]
    assert "LIT-002.md" not in sites, sites


def test_prose_naming_a_retired_step_is_still_a_citation(
        tmp_path, monkeypatch):
    """Only the field is exempt. A paragraph pointing at a retired document
    is the finding this record adopted the check to get."""
    from luria import ref_status
    root = project(tmp_path, monkeypatch)
    note(root, 1, "The original", status="Superseded")
    path = note(root, 2, "The replacement", extends=["LIT-001"])
    path.write_text(path.read_text() + "\nThis replaces LIT-001.\n")
    result = ref_status.scan()
    sites = [c.path.name for c in result.cited.get("LIT-001", [])]
    assert "LIT-002.md" in sites, sites


# --- Annotating a step with a declared field (#173) -------------------------
#
# A chain renders order, title and status. A record that carries a second axis
# — how far the *field* has converged, as against what this record asserts —
# has the fork/trunk distinction in its data and no way to show it: the page
# renders an agreed trunk and a disputed branch identically.

SHOWN = """
chains:
  lineage:
    scheme: LIT
    relation: extends
    sibling: compared_against
    output: docs/lineage.md
    title: Lines of work
    facet_by:
    - status
    - consensus
"""

VOCAB = """
vocabularies:
  consensus:
    unassessed:
      label: Not judged
    contested:
      label: In dispute
    converged:
      label: Agreed
schemes:
  LIT:
    fields:
      consensus:
        vocabulary: consensus
        default: unassessed
"""


def _showing(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, merged(RELATIONS, VOCAB, SHOWN))
    config.reset()
    return root


def _note(root, number, title, *, consensus=None, **kw):
    path = note(root, number, title, **kw)
    if consensus:
        t = path.read_text().replace("tags:", f"consensus: {consensus}\ntags:", 1)
        path.write_text(t)
    return path


def test_a_step_shows_each_named_field(tmp_path, monkeypatch):
    root = _showing(tmp_path, monkeypatch)
    _note(root, 1, "The trunk", consensus="converged")
    _note(root, 2, "The fork", consensus="contested", extends=["LIT-001"])
    page = chains.outputs()[root / "docs/lineage.md"]
    assert "converged" in page and "contested" in page


def test_the_default_is_shown_like_any_other_value(tmp_path, monkeypatch):
    """ADR-076: a field with a default is never absent, so a step that says
    nothing still has a value, and hiding it would make the page disagree
    with the record."""
    root = _showing(tmp_path, monkeypatch)
    _note(root, 1, "The trunk")
    _note(root, 2, "The fork", extends=["LIT-001"])
    page = chains.outputs()[root / "docs/lineage.md"]
    assert page.count("unassessed") == 2


def test_nothing_declared_renders_status_alone(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    note(root, 1, "The original")
    note(root, 2, "The replacement", extends=["LIT-001"])
    page = chains.outputs()[root / "docs/lineage.md"]
    assert "*(Active)*" in page


def test_showing_a_field_the_scheme_does_not_declare_is_a_config_error(
        tmp_path, monkeypatch):
    """Same reason a chain over an undeclared relation is: it would render
    nothing, and nothing looks exactly like correct (DP-15)."""
    with pytest.raises(ValueError, match="consensus"):
        project(tmp_path, monkeypatch, merged(RELATIONS, SHOWN))
        config.current()


def test_facet_by_names_every_axis_including_status(
        tmp_path, monkeypatch):
    """`status` has no privileged place on this page.

    It rendered implicitly before, with `facet_by` naming "the other one" —
    which made the chain the last thing still treating `status` as a
    built-in axis after #181 made it a declared vocabulary like any other.
    The chain names what it shows; `status` is in that list or it is not."""
    root = project(tmp_path, monkeypatch, merged(RELATIONS, VOCAB, """
                                                              chains:
                                                                lineage:
                                                                  scheme: LIT
                                                                  relation: extends
                                                                  output: docs/lineage.md
                                                                  facet_by:
                                                                  - consensus
                                                              """))
    write(root, "record/literature.d/consensus.yaml",
          "unassessed:\n  label: Not judged\ncontested:\n  label: In dispute\n")
    config.reset()
    _note(root, 1, "The trunk", consensus="contested")
    _note(root, 2, "The fork", extends=["LIT-001"])
    page = chains.outputs()[root / "docs/lineage.md"]
    assert "contested" in page
    assert "Active" not in page, page


def test_facet_by_defaults_to_status_alone(tmp_path, monkeypatch):
    """So a chain that says nothing renders what it always rendered."""
    root = project(tmp_path, monkeypatch)
    note(root, 1, "The original")
    note(root, 2, "The replacement", extends=["LIT-001"])
    assert config.current().chains["lineage"].facet_by == ("status",)
    page = chains.outputs()[root / "docs/lineage.md"]
    assert "*(Active)*" in page


def test_a_scalar_facet_by_still_reads(tmp_path, monkeypatch):
    """One field is a list of one, written the shorter way."""
    root = project(tmp_path, monkeypatch, merged(RELATIONS, """
                                                      chains:
                                                        lineage:
                                                          scheme: LIT
                                                          relation: extends
                                                          output: docs/lineage.md
                                                          facet_by: status
                                                      """))
    config.reset()
    assert config.current().chains["lineage"].facet_by == ("status",)


def test_a_facet_naming_nothing_is_refused(tmp_path, monkeypatch):
    with pytest.raises(ValueError, match="nowhere"):
        project(tmp_path, monkeypatch, merged(RELATIONS, """
                                                   chains:
                                                     lineage:
                                                       scheme: LIT
                                                       relation: extends
                                                       output: docs/lineage.md
                                                       facet_by:
                                                       - status
                                                       - nowhere
                                                   """))
        config.current()


# --- the rendered order says who descends from whom (#207) -------------------

def test_two_roots_in_one_group_each_keep_their_own_child(
        tmp_path, monkeypatch):
    """Two roots join one group through a shared descendant. The page
    indents by depth, so if the order is not anchored to each node's parent
    a child lands under whichever root happened to sort last — asserting a
    descent nobody declared."""
    root = project(tmp_path, monkeypatch)
    note(root, 1, "Root A")
    note(root, 2, "Child of A", extends=["LIT-001"])
    note(root, 9, "Root B")
    note(root, 3, "Child of both", extends=["LIT-002", "LIT-009"])
    line, = chains.walk()
    order = [d.code for d in line.spine]
    # LIT-002's parent is LIT-001, so it must follow it rather than trailing
    # the other root.
    assert order.index("LIT-002") == order.index("LIT-001") + 1, order


def test_a_child_follows_its_parent_not_its_parent_s_sibling(
        tmp_path, monkeypatch):
    """The shape that broke the anthology's Mamba line: two siblings at one
    depth, and the child of the *first* rendered under the second."""
    root = project(tmp_path, monkeypatch)
    note(root, 1, "The root")
    note(root, 2, "First sibling", extends=["LIT-001"])
    note(root, 3, "Second sibling", extends=["LIT-001"])
    note(root, 4, "Child of the first", extends=["LIT-002"])
    line, = chains.walk()
    order = [d.code for d in line.spine]
    assert order.index("LIT-004") == order.index("LIT-002") + 1, order


def test_a_second_parent_is_named_rather_than_dropped(tmp_path, monkeypatch):
    """A node renders under one parent. The other edge is true and must not
    vanish from the page just because the layout is a tree."""
    root = project(tmp_path, monkeypatch)
    note(root, 1, "Root A")
    note(root, 9, "Root B")
    note(root, 3, "Child of both", extends=["LIT-001", "LIT-009"])
    page = chains.outputs()[root / "docs/lineage.md"]
    assert "LIT-009" in page
    under = [ln for ln in page.splitlines() if "LIT-003" in ln]
    assert under and "also extends" in under[0].lower(), under


# --- a spine of more than one relation (#211) --------------------------------
#
# A record can carry succession with a sign: "builds on the parent" and
# "exists because the parent is broken" are both succession, and one relation
# renders them identically. Two relations say it, and they are one line.

SIGNED = """
schemes:
  LIT:
    references:
      extends:
        scheme: LIT
        required: false
        many: true
        converse: extended_by
      extended_by:
        scheme: LIT
        required: false
        many: true
        converse: extends
      corrects:
        scheme: LIT
        required: false
        many: true
        converse: corrected_by
      corrected_by:
        scheme: LIT
        required: false
        many: true
        converse: corrects
      compared_against:
        scheme: LIT
        required: false
        many: true
        converse: compared_against
"""

SIGNED_CHAIN = """
chains:
  lineage:
    scheme: LIT
    relation:
    - extends
    - corrects
    output: docs/lineage.md
    title: Lines of work
"""


def test_a_spine_of_two_relations_is_one_line(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, merged(SIGNED, SIGNED_CHAIN))
    note(root, 1, "Origin")
    note(root, 2, "Builds on it", extends=["LIT-001"])
    note(root, 3, "Fixes that", corrects=["LIT-002"])
    lines = chains.lines_of(config.current().chains["lineage"])
    assert len(lines) == 1
    assert [d.code for d in lines[0].spine] == ["LIT-001", "LIT-002",
                                                "LIT-003"]


def test_a_second_spine_relation_nests_like_the_first(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, merged(SIGNED, SIGNED_CHAIN))
    note(root, 1, "Origin")
    note(root, 2, "Fixes it", corrects=["LIT-001"])
    page = chains.outputs()[root / "docs/lineage.md"]
    assert page.index("LIT-001") < page.index("LIT-002")
    assert "  - [LIT-002]" in page


def test_a_scalar_relation_still_reads(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)          # relation = "extends"
    note(root, 1, "Origin")
    note(root, 2, "Builds on it", extends=["LIT-001"])
    lines = chains.lines_of(config.current().chains["lineage"])
    assert [d.code for d in lines[0].spine] == ["LIT-001", "LIT-002"]


def test_the_header_names_every_spine_relation(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, merged(SIGNED, SIGNED_CHAIN))
    note(root, 1, "Origin")
    note(root, 2, "Fixes it", corrects=["LIT-001"])
    page = chains.outputs()[root / "docs/lineage.md"]
    assert "`extends:`" in page and "`corrects:`" in page


def test_a_spine_relation_the_scheme_does_not_declare_is_refused(
        tmp_path, monkeypatch):
    project(tmp_path, monkeypatch, merged(SIGNED, """
                                            chains:
                                              lineage:
                                                scheme: LIT
                                                relation:
                                                - extends
                                                - supersedes
                                                output: docs/lineage.md
                                            """))
    with pytest.raises(ValueError, match="supersedes"):
        config.current()


def test_a_cycle_across_two_spine_relations_is_a_finding(
        tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, merged(SIGNED, SIGNED_CHAIN))
    note(root, 1, "One", extends=["LIT-002"])
    note(root, 2, "Two", corrects=["LIT-001"])
    found = chains.rows()
    assert found and "makes a cycle" in found[0]


# --- grouping by the invariant ---------------------------------------------

GROUPED = """
vocabularies:
  lit-tags:
    training-optimization:
      label: Training optimization
      blurb: optimizers and schedules
    data-pipeline:
      label: Data pipeline
      blurb: selection and preparation
    record:
      label: Record
      blurb: the default the fixtures use
schemes:
  LIT:
    fields:
      tags:
        vocabulary: lit-tags
        many: true
        closed: false
chains:
  lineage:
    scheme: LIT
    relation: extends
    sibling: compared_against
    invariant: tags
    output: docs/lineage.md
    title: Lines of work
"""


def test_lines_group_under_the_invariant_they_share(tmp_path, monkeypatch):
    """A chain that declares what its members hold in common can say so on
    the page: the value is the heading, and the lines that share it sit
    under it."""
    root = project(tmp_path, monkeypatch, extra=merged(RELATIONS, GROUPED))
    note(root, 1, "Optimizer root", tags=("training-optimization",))
    note(root, 2, "Optimizer step", tags=("training-optimization",),
         extends=["LIT-001"])
    note(root, 3, "Data root", tags=("data-pipeline",))
    note(root, 4, "Data step", tags=("data-pipeline",), extends=["LIT-003"])
    page = chains.outputs()[root / "docs/lineage.md"]
    assert "## data-pipeline" in page
    assert "## training-optimization" in page
    # The lines drop a level so the invariant can own the `##`.
    assert "### From Optimizer root" in page
    assert "### From Data root" in page
    # Sections are ordered so the page reads the same way twice.
    assert page.index("## data-pipeline") < page.index("## training-optimization")


def test_a_line_sharing_two_values_is_listed_under_both(tmp_path, monkeypatch):
    """The invariant is what the line is about, and a line can be about two
    things. Listing it once would make the second heading a lie by omission."""
    root = project(tmp_path, monkeypatch, extra=merged(RELATIONS, GROUPED))
    note(root, 1, "Both root", tags=("training-optimization", "data-pipeline"))
    note(root, 2, "Both step", tags=("training-optimization", "data-pipeline"),
         extends=["LIT-001"])
    page = chains.outputs()[root / "docs/lineage.md"]
    assert page.count("### From Both root") == 2
    assert "## data-pipeline" in page and "## training-optimization" in page


def test_a_line_sharing_nothing_gets_its_own_section(tmp_path, monkeypatch):
    """The unbound case is a report, not a failure (see invariants.py) — so
    it belongs on the page rather than only in the lint, where the reader
    meets the line itself."""
    root = project(tmp_path, monkeypatch, extra=merged(RELATIONS, GROUPED))
    note(root, 1, "One subject", tags=("training-optimization",))
    note(root, 2, "Another subject", tags=("data-pipeline",),
         extends=["LIT-001"])
    page = chains.outputs()[root / "docs/lineage.md"]
    assert "## Sharing no `tags`" in page
    assert "### From One subject" in page


def test_without_a_declared_invariant_the_page_is_ungrouped(tmp_path,
                                                            monkeypatch):
    """Grouping is opt-in through the same key that opts into the check. A
    project that declares no invariant gets exactly the page it had."""
    root = project(tmp_path, monkeypatch)
    note(root, 1, "The original")
    note(root, 2, "The replacement", extends=["LIT-001"])
    page = chains.outputs()[root / "docs/lineage.md"]
    assert "## From The original" in page
    assert "### From" not in page


# --- naming a second parent by the relation that holds it ---------------------
#
# A step with several parents nests under one and names the rest. The note
# used to say "also extends" whatever the chain walked, so a chain over
# `objects_to` or `supersedes` asserted a relation nobody declared.

def _signed(tmp_path, monkeypatch, labels: dict | None = None) -> Path:
    import yaml as _yaml
    relations = _yaml.safe_load(SIGNED)
    for field, label in (labels or {}).items():
        relations["schemes"]["LIT"]["references"][field]["label"] = label
    return project(tmp_path, monkeypatch, merged(relations, SIGNED_CHAIN))


def _line_of(page: str, code: str) -> str:
    return next(ln for ln in page.splitlines() if f"[{code}]" in ln)


def test_a_second_parent_is_named_by_the_relation_that_holds_it(
        tmp_path, monkeypatch):
    root = _signed(tmp_path, monkeypatch)
    note(root, 1, "Root A")
    note(root, 9, "Root B")
    note(root, 3, "Builds on A, corrects B",
         extends=["LIT-001"], corrects=["LIT-009"])
    line = _line_of(chains.outputs()[root / "docs/lineage.md"], "LIT-003")
    assert "also corrects LIT-009" in line, line
    assert "also extends" not in line, line


def test_a_declared_label_names_the_relation(tmp_path, monkeypatch):
    """`label` is what a view calls a relation (#254); the chain page is a
    view."""
    root = _signed(tmp_path, monkeypatch, {"corrects": "Shows wrong"})
    note(root, 1, "Root A")
    note(root, 9, "Root B")
    note(root, 3, "Builds on A, corrects B",
         extends=["LIT-001"], corrects=["LIT-009"])
    line = _line_of(chains.outputs()[root / "docs/lineage.md"], "LIT-003")
    assert "also shows wrong LIT-009" in line, line


def test_extra_parents_by_two_relations_are_each_named(tmp_path, monkeypatch):
    root = _signed(tmp_path, monkeypatch)
    note(root, 1, "Root A")
    note(root, 2, "Root B")
    note(root, 9, "Root C")
    note(root, 3, "Three parents",
         extends=["LIT-001", "LIT-002"], corrects=["LIT-009"])
    line = _line_of(chains.outputs()[root / "docs/lineage.md"], "LIT-003")
    assert "also extends" in line and "also corrects LIT-009" in line, line


# --- a chain whose page mantle writes (ADR-171) -------------------------------

NO_OUTPUT = """
chains:
  lineage:
    scheme: LIT
    relation: extends
    sibling: compared_against
    title: Lines of work
"""


def test_a_chain_needs_no_page_to_mean_something(tmp_path, monkeypatch):
    """A chain with no `output` is still walked and still checked: what it means is luria's, and where its page
    goes is a publication's (views.yaml `files:`)."""
    root = project(tmp_path, monkeypatch, merged(RELATIONS, NO_OUTPUT))
    note(root, 1, "The original")
    note(root, 2, "The replacement", extends=["LIT-001"])
    note(root, 3, "Loops", extends=["LIT-004"])
    note(root, 4, "Back", extends=["LIT-003"])
    assert config.current().chains["lineage"].output is None
    assert [d.code for d in chains.walk()[0].spine] == ["LIT-001", "LIT-002"]
    assert chains.outputs() == {}
    assert any("makes a cycle" in r for r in chains.rows())


def test_a_chain_page_the_publication_writes_is_not_scanned(tmp_path, monkeypatch):
    """A chain page holds every retired step of its line by design; luria's view of it was never scanned, and
    the file mantle writes in its place is not either."""
    root = project(tmp_path, monkeypatch, merged(RELATIONS, NO_OUTPUT))
    write(root, "views.yaml", "files:\n  lineage:\n    layout: chain\n    chain: lineage\n"
                              "    output: docs/lineage.md\n")
    config.reset()
    assert config.current().is_generated(root / "docs/lineage.md")
