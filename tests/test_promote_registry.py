# tests/test_promote_registry.py
"""`promote_vocabulary` over a field declared once, under `fields:`.

A field taken with `use:` lives in the registry, not on the scheme, so a
planner that reads only each scheme's own `fields:` never sees it: the
promotion would file the documents, remove the vocabulary, and leave every
document's values unrewritten and every scheme pointing at a vocabulary
that is gone. Promoted, a shared field becomes a registered relation — one
declaration, as it was — and each scheme's narrowing rides along as a
narrowing of that relation.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from luria import adr_index as builder, config, lint, migrate
from _value_views import value_pages, with_value_views

CONFIG = """\
issue_url: https://example.test/issues/{n}
vocabularies:
  statuses:
    Active: {}
    Superseded: {}
  area:
    runtime:
      label: Runtime
    storage: {}
fields:
  # Where a change lands.
  area:
    vocabulary: area
    many: true
%s
schemes:
  RFC:
    dir: record/rfcs.d
    output: docs/rfcs
    active: Active
    render: index
    axis: area
    use: [area]
    fields:
      status: {vocabulary: statuses}
  NOTE:
    dir: record/notes.d
    output: docs/notes
    active: Active
    render: index
    use:
    - area
    fields:
      status: {vocabulary: statuses}
      area: {required: true}
%s
"""

SPEC = """\
title: Areas become a scheme
operations:
- op: promote_vocabulary
  vocabulary: area
  to: AREA
"""


def _doc(path: Path, code: str, front: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\nstatus: Active\ntitle: '{code}'\nversion: 1\n"
                    f"{front}date: '2026-01-01'\n---\n\n# {code}: {code}\n")


def project(tmp_path, monkeypatch, *, shared: str = "",
            schemes: str = "") -> Path:
    (tmp_path / "luria.yaml").write_text(CONFIG % (shared, schemes))
    _doc(tmp_path / "record/rfcs.d/RFC-001.md", "RFC-001",
         "area:\n- runtime\n- storage\n")
    _doc(tmp_path / "record/notes.d/NOTE-001.md", "NOTE-001",
         "area: [storage]\n")
    mig = tmp_path / "record/migrations.d"
    mig.mkdir(parents=True)
    (mig / "0001-areas.yaml").write_text(SPEC)
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    return tmp_path


def _front(path: Path) -> dict:
    return yaml.safe_load(path.read_text().split("---\n")[1])


def test_a_shared_field_becomes_a_registered_relation(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    migrate.run("0001")
    raw = yaml.safe_load((root / "luria.yaml").read_text())
    assert "area" not in (raw.get("fields") or {})
    assert raw["relations"]["area"] == {
        "field": "area", "between": {"NOTE": "AREA", "RFC": "AREA"},
        "many": True, "required": False, "group": True}
    # No scheme takes the field it no longer is.
    assert "use" not in raw["schemes"]["RFC"]
    assert "use" not in raw["schemes"]["NOTE"]


def test_a_schemes_narrowing_rides_as_a_reference_narrowing(
        tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    migrate.run("0001")
    note = yaml.safe_load((root / "luria.yaml").read_text())["schemes"]["NOTE"]
    assert "area" not in note["fields"]
    assert note["references"]["area"] == {"required": True}


def test_documents_using_a_shared_field_are_rewritten(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    migrate.run("0001")
    assert _front(root / "record/rfcs.d/RFC-001.md")["area"] == [
        "AREA-runtime", "AREA-storage"]
    assert _front(root / "record/notes.d/NOTE-001.md")["area"] == [
        "AREA-storage"]


def test_the_promoted_record_lints_and_keeps_its_views(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    with_value_views(root)
    migrate.run("0001")
    config.reset()
    errors: list[str] = []
    lint.check_contracts(errors)
    assert errors == [], errors
    rfc = config.current().schemes["RFC"]
    ref = next(r for r in rfc.references if r.field == "area")
    assert ref.group and ref.scheme == ("AREA",)
    page = builder.outputs()[root / "docs/rfcs/area/AREA-001.md"]
    assert "RFC-001" in page


def test_other_shared_fields_are_kept(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, shared="  note: {}\n")
    migrate.run("0001")
    raw = yaml.safe_load((root / "luria.yaml").read_text())
    assert raw["fields"] == {"note": {}}


def test_a_scheme_that_redefines_the_shared_field_is_refused(
        tmp_path, monkeypatch):
    """A relation can be narrowed per scheme, not redefined: a scheme whose
    own `many` differs would not be the one relation the promotion writes."""
    root = project(tmp_path, monkeypatch)
    cfg = root / "luria.yaml"
    before = cfg.read_text().replace("area: {required: true}",
                                     "area: {many: false}")
    cfg.write_text(before)
    config.reset()
    with pytest.raises(SystemExit, match="NOTE.area"):
        migrate.run("0001")
    assert cfg.read_text() == before


def test_a_relation_already_named_like_the_field_is_refused(
        tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, schemes="""\
relations:
  area:
    field: about
    between: {RFC: NOTE}
""")
    before = (root / "luria.yaml").read_text()
    with pytest.raises(SystemExit, match="relations.area"):
        migrate.run("0001")
    assert (root / "luria.yaml").read_text() == before
