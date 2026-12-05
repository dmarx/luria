# tests/test_registry.py
"""The relation registry and reusable fields (#423): a relation declared
once, with both ends, and a field definition shared by name. Both expand
into per-scheme declarations at load, so everything downstream reads the
same Reference and field tables a hand-written config gives."""
from __future__ import annotations

from pathlib import Path

import pytest

from _config import merged

from luria import config

BASE = """
issue_url: https://example.test/issues/{n}
vocabularies:
  topics:
    alpha: {label: Alpha, blurb: a}
    beta: {label: Beta, blurb: b}
schemes:
  CLAIM: {dir: record/claims.d}
  ARG: {dir: record/arguments.d}
  TERM: {dir: record/terms.d}
  LIT: {dir: record/literature.d}
"""


def load(tmp_path: Path, monkeypatch, extra: str):
    (tmp_path / "luria.yaml").write_text(merged(BASE, extra))
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    return config.current()


def ref(cfg, prefix: str, field: str):
    found = [r for r in cfg.schemes[prefix].references if r.field == field]
    return found[0] if found else None


SUPERSESSION = """
relations:
  supersession:
    field: superseded_by
    converse: supersedes
    derived: converse
    many: true
    required: false
    label: Superseded by
    converse_label: Supersedes
    between:
      CLAIM: [CLAIM, ARG]
      TERM: TERM
"""


def test_a_relation_declares_its_field_on_each_source(tmp_path, monkeypatch):
    cfg = load(tmp_path, monkeypatch, SUPERSESSION)
    r = ref(cfg, "CLAIM", "superseded_by")
    assert set(r.scheme) == {"CLAIM", "ARG"}
    assert r.converse == "supersedes" and not r.derived
    assert r.many and not r.required and r.label == "Superseded by"
    assert set(ref(cfg, "TERM", "superseded_by").scheme) == {"TERM"}
    assert ref(cfg, "LIT", "superseded_by") is None


def test_its_converse_lands_on_every_target_naming_every_source(
        tmp_path, monkeypatch):
    cfg = load(tmp_path, monkeypatch, SUPERSESSION)
    c = ref(cfg, "CLAIM", "supersedes")
    assert set(c.scheme) == {"CLAIM"} and c.converse == "superseded_by"
    assert c.derived and c.many and not c.required
    assert c.label == "Supersedes"
    assert set(ref(cfg, "ARG", "supersedes").scheme) == {"CLAIM"}
    assert set(ref(cfg, "TERM", "supersedes").scheme) == {"TERM"}


def test_the_expansion_equals_the_hand_written_declarations(
        tmp_path, monkeypatch):
    registered = load(tmp_path, monkeypatch, SUPERSESSION)
    by_hand = load(tmp_path, monkeypatch, """
        schemes:
          CLAIM:
            references:
              superseded_by: {scheme: [CLAIM, ARG], converse: supersedes,
                              many: true, required: false,
                              label: Superseded by}
              supersedes: {scheme: CLAIM, converse: superseded_by,
                           derived: true, many: true, required: false,
                           label: Supersedes}
          ARG:
            references:
              supersedes: {scheme: CLAIM, converse: superseded_by,
                           derived: true, many: true, required: false,
                           label: Supersedes}
          TERM:
            references:
              superseded_by: {scheme: TERM, converse: supersedes,
                              many: true, required: false,
                              label: Superseded by}
              supersedes: {scheme: TERM, converse: superseded_by,
                           derived: true, many: true, required: false,
                           label: Supersedes}
        """)
    for prefix in ("CLAIM", "ARG", "TERM", "LIT"):
        got = {r.field: r for r in registered.schemes[prefix].references}
        want = {r.field: r for r in by_hand.schemes[prefix].references}
        assert got.keys() == want.keys(), prefix
        for f in got:
            assert (set(got[f].scheme), got[f].converse, got[f].derived,
                    got[f].many, got[f].required, got[f].label) == (
                set(want[f].scheme), want[f].converse, want[f].derived,
                want[f].many, want[f].required, want[f].label), (prefix, f)


def test_a_self_converse_relation_reads_both_ways(tmp_path, monkeypatch):
    cfg = load(tmp_path, monkeypatch, """
        relations:
          rivalry:
            field: rivals
            converse: rivals
            many: true
            required: false
            between:
              LIT: LIT
              TERM: [TERM, LIT]
        """)
    assert set(ref(cfg, "LIT", "rivals").scheme) == {"LIT", "TERM"}
    assert set(ref(cfg, "TERM", "rivals").scheme) == {"TERM", "LIT"}
    assert ref(cfg, "LIT", "rivals").converse == "rivals"


def test_a_scheme_may_narrow_a_registered_field(tmp_path, monkeypatch):
    cfg = load(tmp_path, monkeypatch, SUPERSESSION + """
schemes:
  TERM:
    references:
      superseded_by:
        required_when: {status: [Superseded]}
        blurb: the term that replaced this one
""")
    r = ref(cfg, "TERM", "superseded_by")
    assert r.converse == "supersedes"
    assert r.required_when is not None
    assert r.blurb == "the term that replaced this one"


@pytest.mark.parametrize("local", [
    "{converse: replaces}", "{derived: true}", "{scheme: LIT}",
    "{invariant: line}"])
def test_a_local_declaration_may_not_redefine_it(tmp_path, monkeypatch,
                                                  local):
    with pytest.raises(ValueError, match="registered"):
        load(tmp_path, monkeypatch, SUPERSESSION + f"""
schemes:
  TERM:
    references:
      superseded_by: {local}
""")


def test_a_local_declaration_restating_it_is_accepted(tmp_path, monkeypatch):
    cfg = load(tmp_path, monkeypatch, SUPERSESSION + """
schemes:
  TERM:
    references:
      superseded_by: {converse: supersedes, scheme: TERM}
""")
    assert ref(cfg, "TERM", "superseded_by").converse == "supersedes"


@pytest.mark.parametrize("bad, says", [
    ("between: {NOPE: CLAIM}", "NOPE"),
    ("between: {CLAIM: NOPE}", "NOPE"),
    ("derived: sideways", "derived"),
    ("derived: converse", "converse"),           # with no converse
    ("between: {}", "between"),
    ("colour: red", "colour"),
])
def test_a_malformed_relation_is_refused(tmp_path, monkeypatch, bad, says):
    body = {"field": "cites", "many": True, "required": False,
            "between": {"CLAIM": "LIT"}}
    import yaml
    body.update(yaml.safe_load(bad))
    with pytest.raises(ValueError, match=says):
        load(tmp_path, monkeypatch, {"relations": {"citing": body}})


def test_two_relations_may_not_claim_one_field_on_a_scheme(
        tmp_path, monkeypatch):
    with pytest.raises(ValueError, match="cites"):
        load(tmp_path, monkeypatch, """
            relations:
              a: {field: cites, between: {CLAIM: LIT}}
              b: {field: cites, between: {CLAIM: TERM}}
            """)


# Reusable fields.

def vocab(cfg, prefix: str, field: str):
    return next(v for v in cfg.schemes[prefix].vocabularies if v.field == field)

FIELDS = """
fields:
  tags: {vocabulary: topics, closed: true, many: true, required: true}
schemes:
  CLAIM: {use: [tags]}
  TERM:
    use: [tags]
    fields:
      tags: {required: false}
"""


def test_a_scheme_takes_a_shared_field_by_name(tmp_path, monkeypatch):
    cfg = load(tmp_path, monkeypatch, FIELDS)
    by_hand = merged(BASE, """
        schemes:
          CLAIM:
            fields:
              tags: {vocabulary: topics, closed: true, many: true,
                     required: true}
        """)
    (tmp_path / "luria.yaml").write_text(by_hand)
    config.reset()
    want = config.current()
    assert cfg.schemes["CLAIM"].vocabularies == want.schemes["CLAIM"].vocabularies
    assert vocab(cfg, "CLAIM", "tags").required


def test_a_local_field_narrows_the_shared_one(tmp_path, monkeypatch):
    cfg = load(tmp_path, monkeypatch, FIELDS)
    assert not vocab(cfg, "TERM", "tags").required
    assert vocab(cfg, "TERM", "tags").many
    assert vocab(cfg, "CLAIM", "tags").required


def test_using_an_unknown_field_is_refused(tmp_path, monkeypatch):
    with pytest.raises(ValueError, match="nope"):
        load(tmp_path, monkeypatch, """
            schemes:
              CLAIM: {use: [nope]}
            """)


def test_a_remote_target_takes_no_converse(tmp_path, monkeypatch):
    cfg = load(tmp_path, monkeypatch, """
        remotes:
          ANTH: {name: anthology, repo: dmarx/anthology, dir: record/literature.d}
        relations:
          supersession:
            field: superseded_by
            converse: supersedes
            derived: converse
            many: true
            required: false
            between:
              LIT: [LIT, ANTH]
        """)
    assert set(ref(cfg, "LIT", "superseded_by").scheme) == {"LIT", "ANTH"}
    assert set(ref(cfg, "LIT", "supersedes").scheme) == {"LIT"}
