# tests/test_site_grouped_backlinks.py
"""A document's site page does not list the backlinks a view already lists.

Only when a view renders the field's pages (ADR-147): without one there is
no page to count into, and the backlinks are listed as any relation's.

A field the source scheme groups by — an axis, a grouped reference, a
vocabulary sourced from this document's scheme — has a page per value, and
that page (luria's template or the project's own, ADR-147) is where its
members are listed and decided how. The document's page says how many, and
links there, rather than printing every one: a busy term would otherwise
carry thousands of backlinks the project has no say over.
"""

from __future__ import annotations

from pathlib import Path

from luria import config, edges, site_page

CONFIG = """\
issue_url: https://example.test/issues/{n}
vocabularies:
  statuses:
    Active: {}
schemes:
  AREA:
    dir: record/areas.d
    output: docs/areas
    active: Active
    render: index
    fields:
      status: {vocabulary: statuses}
  RFC:
    dir: record/rfcs.d
    output: docs/rfcs
    active: Active
    render: index
    fields:
      status: {vocabulary: statuses}
    references:
      area: {scheme: AREA, many: true, required: false, group: true}
      cites: {scheme: AREA, many: true, required: false}
views:
  rfc-area:
    template: luria:scheme-value.md.j2
    each: RFC.area
    output: docs/rfcs/area/{term}.md
"""


def _doc(path: Path, front: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\nstatus: Active\nversion: 1\n{front}"
                    f"date: '2026-01-01'\n---\n\n# {path.stem}\n")


def test_a_grouped_field_is_counted_and_linked_to_its_page(tmp_path,
                                                         monkeypatch):
    (tmp_path / "luria.yaml").write_text(CONFIG)
    area = tmp_path / "record/areas.d/AREA-001.md"
    _doc(area, "title: Runtime\n")
    for n in (1, 2, 3):
        _doc(tmp_path / f"record/rfcs.d/RFC-00{n}.md",
             f"title: R{n}\narea: [AREA-001]\n"
             + ("cites: [AREA-001]\n" if n == 1 else ""))
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    graph = edges.graph()
    props, _ = site_page.properties(
        {"status": "Active", "title": "Runtime"}, area,
        outbound=graph.outbound("AREA-001"),
        inbound=graph.inbound("AREA-001"), known={})
    grouped = props["Cited as “area” by"]
    assert isinstance(grouped, str)
    assert "|3 RFC documents]]" in grouped
    assert "[[docs/rfcs/area/AREA-001|" in grouped
    # A relation no view lists is still listed here, one link per document.
    assert "RFC-001" in str(props["Cited as “cites” by"])


def test_without_a_view_the_backlinks_are_listed(tmp_path, monkeypatch):
    (tmp_path / "luria.yaml").write_text(CONFIG.split("views:")[0])
    area = tmp_path / "record/areas.d/AREA-001.md"
    _doc(area, "title: Runtime\n")
    _doc(tmp_path / "record/rfcs.d/RFC-001.md", "title: R1\narea: [AREA-001]\n")
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    graph = edges.graph()
    props, _ = site_page.properties(
        {"status": "Active", "title": "Runtime"}, area,
        outbound=graph.outbound("AREA-001"),
        inbound=graph.inbound("AREA-001"), known={})
    assert "RFC-001" in str(props["Cited as “area” by"])
    assert "documents]]" not in str(props["Cited as “area” by"])
