# tests/test_view_edges.py
"""A template reads a document's edges both ways, and what rests on it.

<!-- unresolved-ok-block: CLAIM-001 CLAIM-002 CLAIM-003 — fixture codes, not this record's -->
`inbound`, `outbound` and `dependents` read the typed edge graph and the
reliance closure luria already derives, so a view that maps part of the
record (a line, a manuscript) need not scan every document's fields for the
relations that land on its members.
"""

from __future__ import annotations

import pytest

from _config import merged
from luria import adr_index, config, views
from test_views import BASE, body_of, write

RELIANCE = """
reliance: [rests_on]
views:
  boot:
    template: record/views.d/BOOT.md.j2
    output: BOOT.md
"""


def claim(n: int, rests_on: list[str] = ()) -> str:
    rests = "".join(f"- {c}\n" for c in rests_on)
    return (f"---\nstatus: Active\ntitle: 'Claim {n}'\nversion: 1\n"
            f"tags:\n- alpha\ndate: '2026-01-0{n}'\nwarrant: interpretive\n"
            + (f"rests_on:\n{rests}" if rests else "")
            + f"---\n\n# CLAIM-00{n}: Claim {n}\n\nBody.\n")


@pytest.fixture
def record(tmp_path, monkeypatch):
    write(tmp_path, "luria.yaml", merged(BASE, RELIANCE))
    # 3 rests on 2, which rests on 1: 1 has two dependents through the chain.
    write(tmp_path, "record/claims.d/CLAIM-001.md", claim(1))
    write(tmp_path, "record/claims.d/CLAIM-002.md", claim(2, ["CLAIM-001"]))
    write(tmp_path, "record/claims.d/CLAIM-003.md", claim(3, ["CLAIM-002"]))
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    adr_index.forget_documents()
    yield tmp_path
    config.reset()


def render(root, template: str) -> str:
    write(root, "record/views.d/BOOT.md.j2", template)
    return body_of(views.outputs()[root / "BOOT.md"])


def test_inbound_gives_each_edge_landing_on_a_document(record):
    text = render(record, "{% for e in inbound(doc('CLAIM-001')) %}"
                          "{{ e.relation }} {{ e.doc.title }}\n{% endfor %}")
    assert text == "rests_on Claim 2\n"


def test_outbound_gives_each_edge_leaving_a_document(record):
    text = render(record, "{% for e in outbound('CLAIM-002') %}"
                          "{{ e.relation }} {{ e.doc.title }}\n{% endfor %}")
    assert text == "rests_on Claim 1\n"


def test_edges_filter_by_relation(record):
    text = render(record, "{{ inbound('CLAIM-001', 'rests_on') | length }}|"
                          "{{ inbound('CLAIM-001', 'uses') | length }}\n")
    assert text == "1|0\n"


def test_dependents_count_through_the_chain(record):
    text = render(record, "{{ dependents(doc('CLAIM-001')) }}|"
                          "{{ dependents('CLAIM-002') }}|"
                          "{{ dependents('CLAIM-003') }}\n")
    assert text == "2|1|0\n"


def test_an_edit_is_seen_by_the_next_render(record):
    assert render(record, "{{ inbound('CLAIM-002') | length }}\n") == "1\n"
    write(record, "record/claims.d/CLAIM-001.md", claim(1, ["CLAIM-002"]))
    adr_index.forget_documents()
    assert render(record, "{{ inbound('CLAIM-002') | length }}\n") == "2\n"


def test_a_code_naming_no_document_is_refused(record):
    write(record, "record/views.d/BOOT.md.j2", "{{ inbound('CLAIM-099') }}")
    with pytest.raises(views.ViewError, match="CLAIM-099"):
        views.outputs()
