# tests/test_rendering_refused.py
"""luria writes no scheme index, value page, chain page, journal book or
declared view: mantle's publication does (ADR-171, removed at parity). A
record that still asks luria for one is refused at load, with the binding
that writes it now, rather than left with a page nothing writes (DP-001,
DP-015)."""

from __future__ import annotations

import pytest

from luria import config

SCHEME = """
schemes:
  CLAIM:
    dir: record/claims.d
"""


def load(tmp_path, text: str):
    (tmp_path / "luria.yaml").write_text(text, encoding="utf-8")
    config.reset()
    try:
        return config.load(tmp_path)
    finally:
        config.reset()


def refusal(tmp_path, text: str) -> str:
    with pytest.raises(ValueError) as caught:
        load(tmp_path, text)
    return str(caught.value)


def test_a_record_that_asks_for_no_rendering_loads(tmp_path):
    cfg = load(tmp_path, SCHEME)
    assert cfg.schemes["CLAIM"].render == ""


def test_render_index_is_refused_with_its_binding(tmp_path):
    said = refusal(tmp_path, SCHEME + "    output: docs/claims\n    render: index\n")
    assert "schemes.CLAIM.render" in said
    assert "layout: scheme-index" in said and "docs/claims/README.md" in said
    assert "luria upgrade publication" in said


def test_an_index_schemes_output_is_refused_too(tmp_path):
    """`render` was `index` by default, so `output` alone asked for one."""
    said = refusal(tmp_path, SCHEME + "    output: docs/claims\n")
    assert "schemes.CLAIM.output" in said and "layout: scheme-index" in said


def test_render_document_is_refused_until_a_binding_writes_its_page(tmp_path):
    """`render: document` still says the scheme is read as one page at
    `output` (a `cite: view` code links into it), so the keys stay; what
    writes the page is a views.yaml binding, and without one nothing would."""
    text = SCHEME + "    output: docs/claims.md\n    render: document\n"
    said = refusal(tmp_path, text)
    assert "schemes.CLAIM.render" in said
    assert "layout: scheme-document" in said and "docs/claims.md" in said
    (tmp_path / "views.yaml").write_text(
        "files:\n  claims:\n    layout: scheme-document\n    scheme: CLAIM\n"
        "    output: docs/claims.md\n", encoding="utf-8")
    cfg = load(tmp_path, text)
    assert cfg.schemes["CLAIM"].render == "document"


def test_a_chain_page_is_refused_with_its_binding(tmp_path):
    said = refusal(tmp_path, SCHEME + """    references:
      extends: {scheme: CLAIM, many: true}
chains:
  lineage:
    scheme: CLAIM
    relation: extends
    output: docs/lineage.md
""")
    assert "chains.lineage.output" in said
    assert "layout: chain" in said and "docs/lineage.md" in said


def test_declared_views_are_refused_with_their_bindings(tmp_path):
    said = refusal(tmp_path, SCHEME + """views:
  claim-status:
    template: luria:scheme-value.md.j2
    each: CLAIM.status
    output: docs/claims/status/{term}.md
  custom:
    template: record/views.d/custom.md.j2
    output: docs/custom.md
""")
    assert "views.claim-status" in said and "layout: value-page" in said
    assert "views.custom" in said and "by hand" in said


def test_every_refusal_is_named_in_one_message(tmp_path):
    said = refusal(tmp_path, SCHEME + "    output: docs/claims\nviews:\n  x:\n"
                   "    template: luria:scheme-value.md.j2\n    each: CLAIM.tags\n"
                   "    output: docs/claims/tags/{term}.md\n")
    assert "schemes.CLAIM.output" in said and "views.x" in said


def test_a_pattern_page_is_refused_with_its_outline(tmp_path):
    """Patterns sharing an output shared one page: one outline binding."""
    said = refusal(tmp_path, SCHEME + """    references:
      extends: {scheme: CLAIM, many: true}
patterns:
  first:
    match: "(a:CLAIM)-[:extends]->(b:CLAIM)"
    output: docs/outline.md
  second:
    match: "(a:CLAIM)<-[:extends]-(b:CLAIM)"
    output: docs/outline.md
""")
    assert "patterns.first.output" in said and "patterns.second.output" in said
    assert "files.first: {layout: outline, patterns: [first, second], output: docs/outline.md}" in said


def test_paths_reports_is_refused_with_what_replaces_each_report(tmp_path):
    """luria writes no status report since 3.0: pending decisions is a
    composition the record lays out, the other two are the lint's rows."""
    said = refusal(tmp_path, SCHEME + "paths:\n  reports: docs/reports\n")
    assert "paths.reports" in said
    assert "pending-decisions" in said and "composition" in said
    assert "luria lint" in said


def test_paths_docs_is_refused_naming_views_yaml(tmp_path):
    """luria writes no page, so the directory it wrote two of them into
    names nothing (ADR-180, item 4)."""
    said = refusal(tmp_path, SCHEME + "paths:\n  docs: docs\n")
    assert "paths.docs" in said and "views.yaml binding" in said
    assert "luria upgrade publication" in said


def test_site_is_refused_with_mantle_s_site_in_its_place(tmp_path):
    """luria builds no site since 3.0, so `site:` asks for what nothing does."""
    said = refusal(tmp_path, SCHEME + "site:\n  title: Widgets\n")
    assert "- site: luria builds no site since 3.0" in said
    assert "mantle's site action" in said and "views.yaml `title`" in said
