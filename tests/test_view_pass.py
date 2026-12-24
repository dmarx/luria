# tests/test_view_pass.py
"""A pass over the views does each piece of shared work once.

Rendering nucleation's 94 view pages took 82 s, and most of it was the same
work repeated for every page. Each `docs()` call rebuilt a whole scheme,
each page compiled its templates again, each wrapper copied frontmatter it
never read, and each relation lookup stat'ed every document. A pass renders
its pages back to back and writes no source between them, so that work is
now shared across the pass (22 s, byte-identical output). These tests pin
the sharing, and that it ends with the pass.
"""
from __future__ import annotations

from test_views import record, render, write  # noqa: F401  (fixture)

from luria import adr_index, facts, read_pass, views, writes

TWO_PAGES = """
views:
  one:
    template: record/views.d/ONE.md.j2
    output: ONE.md
  two:
    template: record/views.d/TWO.md.j2
    output: TWO.md
"""

LISTING = ("{% for d in docs('CLAIM') %}{{ d.title }}\n{% endfor %}"
           "{{ docs('CLAIM') | length }}\n")


def _two_views(root):
    from _config import merged
    from test_views import BASE
    from luria import config
    write(root, "luria.yaml", merged(BASE, TWO_PAGES))
    write(root, "record/views.d/ONE.md.j2", LISTING)
    write(root, "record/views.d/TWO.md.j2", LISTING)
    config.reset()


def test_a_pass_loads_each_scheme_once(record, monkeypatch):
    _two_views(record)
    calls = []
    real = adr_index._read_scheme
    monkeypatch.setattr(adr_index, "_read_scheme",
                        lambda s: calls.append(s.prefix) or real(s))
    out = views.outputs()
    assert "Constraints bind conduct" in out[record / "ONE.md"]
    assert out[record / "ONE.md"] == out[record / "TWO.md"].replace(
        "TWO.md.j2", "ONE.md.j2")
    assert calls == ["CLAIM"], "four `docs()` calls, two pages, one load"


def test_the_pass_ends_with_the_block(record):
    """What a pass loaded must not answer for the next one, which may come
    after an edit: `luria repair` and the fixers write between renders."""
    _two_views(record)
    first = views.outputs()[record / "ONE.md"]
    assert not read_pass.active()
    path = record / "record/claims.d/CLAIM-002.md"
    path.write_text(path.read_text().replace(
        "title: 'Authority is separate'", "title: 'Authority is distinct'"))
    second = views.outputs()[record / "ONE.md"]
    assert "Authority is separate" in first
    assert "Authority is distinct" in second


def test_a_template_edited_between_passes_is_compiled_afresh(record):
    assert render(record, "first\n").endswith("first\n")
    assert render(record, "second\n").endswith("second\n")


def test_a_wrapper_reads_a_body_only_when_asked(record, monkeypatch):
    """Most documents a page touches are named, not quoted, and a page per
    term touches a whole scheme: reading and splitting every body up front
    was paid for each one."""
    read = []
    real = adr_index.read_body
    monkeypatch.setattr(adr_index, "read_body",
                        lambda p: read.append(p.name) or real(p))
    render(record, "{% for d in docs('CLAIM') %}{{ d.title }}\n{% endfor %}")
    assert read == []
    text = render(record, "{{ doc('CLAIM-002').body }}\n")
    assert "Body two." in text and read == ["CLAIM-002.md"]


def test_a_steady_block_fingerprints_once(record, monkeypatch):
    calls = []
    real = facts._fingerprint
    monkeypatch.setattr(facts, "_fingerprint",
                        lambda cfg: calls.append(1) or real(cfg))
    with facts.steady():
        facts.fingerprint()
        facts.fingerprint()
    facts.fingerprint()
    assert len(calls) == 2, "once inside the block, once after it"


def test_a_steady_block_still_sees_this_process_write(record, monkeypatch):
    """`steady` promises nothing *outside* the process moves. A write
    through `luria.writes` bumps the generation, which is in the stamp, so
    the facts are read again."""
    built = []
    real = facts.document_facts
    monkeypatch.setattr(facts, "document_facts",
                        lambda cfg, wanted: built.append(1) or real(cfg, wanted))
    with facts.steady():
        facts.facts()
        facts.facts()
        path = record / "record/claims.d/CLAIM-002.md"
        writes.write_text(path, path.read_text() + "\nMore.\n")
        facts.facts()
    # Each build reads the documents once per family (documents, values,
    # graph): two builds, not three.
    assert len(built) == 2 * 3
