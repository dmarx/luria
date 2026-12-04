# tests/test_view_edges.py
"""A template reads relations as every other reader does: `held/4`.

<!-- unresolved-ok-block: CLAIM-001 CLAIM-002 CLAIM-003 CLAIM-004 — fixture codes, not this record's -->
`logic/relations.lp` reads a declared relation from either side: C stands in
F to X when C's own field F names X, or when X names C in F's converse. The
chains, the patterns, the invariants and the reliance closure all read it.
A template reads it too: a reference attribute (`d.rests_on`), `inbound`,
`outbound` and `dependents` all see a relation stated only on its converse
side, before `luria link --fix` has written the other half.
"""

from __future__ import annotations

import pytest

from _config import merged
from luria import adr_index, config, views
from test_views import BASE, body_of, write

CONVERSE = """
reliance: [rests_on]
schemes:
  CLAIM:
    references:
      rests_on:
        scheme: CLAIM
        many: true
        required: false
        converse: rested_on_by
      rested_on_by:
        scheme: CLAIM
        many: true
        required: false
        converse: rests_on
views:
  boot:
    template: record/views.d/BOOT.md.j2
    output: BOOT.md
"""


def claim(n: int, **refs: list[str]) -> str:
    fields = "".join(f"{k}:\n" + "".join(f"- {c}\n" for c in v)
                     for k, v in refs.items())
    return (f"---\nstatus: Active\ntitle: 'Claim {n}'\nversion: 1\n"
            f"tags:\n- alpha\ndate: '2026-01-0{n}'\nwarrant: interpretive\n"
            + fields + f"---\n\n# CLAIM-00{n}: Claim {n}\n\nBody.\n")


@pytest.fixture
def record(tmp_path, monkeypatch):
    write(tmp_path, "luria.yaml", merged(BASE, CONVERSE))
    # 2 rests on 1, stated on 2. 3 rests on 2, stated on 2 only, as its
    # converse: 2 says it is rested on by 3. 4 rests on nothing.
    write(tmp_path, "record/claims.d/CLAIM-001.md", claim(1))
    write(tmp_path, "record/claims.d/CLAIM-002.md",
          claim(2, rests_on=["CLAIM-001"], rested_on_by=["CLAIM-003"]))
    write(tmp_path, "record/claims.d/CLAIM-003.md", claim(3))
    write(tmp_path, "record/claims.d/CLAIM-004.md", claim(4))
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    adr_index.forget_documents()
    yield tmp_path
    config.reset()


def render(root, template: str) -> str:
    write(root, "record/views.d/BOOT.md.j2", template)
    return body_of(views.outputs()[root / "BOOT.md"])


def test_an_attribute_reads_a_relation_stated_on_its_converse_side(record):
    # CLAIM-003's own file names nothing; CLAIM-002 names it in the converse.
    text = render(record, "{{ doc('CLAIM-003').rests_on | join(',') }}|"
                          "{{ doc('CLAIM-001').rested_on_by | join(',') }}\n")
    assert text == ("[CLAIM-002](record/claims.d/CLAIM-002.md)|"
                    "[CLAIM-002](record/claims.d/CLAIM-002.md)\n")


def test_an_attribute_keeps_the_stored_order_first(record):
    write(record, "record/claims.d/CLAIM-004.md",
          claim(4, rests_on=["CLAIM-003", "CLAIM-001"]))
    write(record, "record/claims.d/CLAIM-002.md",
          claim(2, rests_on=["CLAIM-001"],
                rested_on_by=["CLAIM-003", "CLAIM-004"]))
    adr_index.forget_documents()
    text = render(record, "{% for c in doc('CLAIM-004').rests_on %}"
                          "{{ c.title }};{% endfor %}")
    assert text == "Claim 3;Claim 1;Claim 2;"


def test_inbound_reads_both_sides(record):
    text = render(record, "{% for e in inbound(doc('CLAIM-002'), 'rests_on') %}"
                          "{{ e.doc.title }};{% endfor %}")
    assert text == "Claim 3;"


def test_outbound_reads_both_sides(record):
    text = render(record, "{% for e in outbound('CLAIM-003') %}"
                          "{{ e.relation }} {{ e.doc.title }};{% endfor %}")
    assert text == "rests_on Claim 2;"


def test_edges_filter_by_relation(record):
    text = render(record, "{{ inbound('CLAIM-001', 'rests_on') | length }}|"
                          "{{ inbound('CLAIM-001', 'rested_on_by') | length }}\n")
    assert text == "1|0\n"


def test_dependents_count_through_the_chain_and_the_converse(record):
    text = render(record, "{{ dependents(doc('CLAIM-001')) }}|"
                          "{{ dependents('CLAIM-002') }}|"
                          "{{ dependents('CLAIM-004') }}\n")
    assert text == "2|1|0\n"


def test_an_edit_is_seen_by_the_next_render(record):
    assert render(record, "{{ inbound('CLAIM-004') | length }}\n") == "0\n"
    write(record, "record/claims.d/CLAIM-001.md",
          claim(1, rests_on=["CLAIM-004"]))
    adr_index.forget_documents()
    assert render(record, "{{ inbound('CLAIM-004') | length }}\n") == "1\n"


def test_a_code_naming_no_document_is_refused(record):
    write(record, "record/views.d/BOOT.md.j2", "{{ inbound('CLAIM-099') }}")
    with pytest.raises(views.ViewError, match="CLAIM-099"):
        views.outputs()
