# tests/test_promote_keep.py
"""`promote_vocabulary` with `keep_values: true`: the terms become
documents, and the vocabulary reads them back (`source:`).

The default promotion rewrites every value to a typed reference, which
changes every tagged entry, every template that reads the value, and every
view that iterates the vocabulary. Keeping the values leaves all of them as
they were: the only change to the record is the new documents and the
vocabulary now naming them as its source.
"""

from __future__ import annotations

import yaml

from luria import config, lint, migrate
from tests.test_promote_registry import _front, project

def keeping(tmp_path, monkeypatch, schemes: str = ""):
    root = project(tmp_path, monkeypatch, schemes=schemes)
    spec = root / "record/migrations.d/0001-areas.yaml"
    spec.write_text(spec.read_text() + "  keep_values: true\n")
    config.reset()
    return root


def test_the_vocabulary_reads_its_new_documents(tmp_path, monkeypatch):
    root = keeping(tmp_path, monkeypatch)
    migrate.run("0001")
    raw = yaml.safe_load((root / "luria.yaml").read_text())
    assert raw["vocabularies"]["area"] == {"source": "AREA"}
    assert raw["schemes"]["AREA"]["fields"]["slug"] == {"unique": True}
    config.reset()
    terms = config.current().vocabularies["area"]
    assert list(terms) == ["runtime", "storage"]
    assert terms["runtime"] == {"label": "Runtime", "code": "AREA-001"}


def test_fields_and_entries_are_untouched(tmp_path, monkeypatch):
    root = keeping(tmp_path, monkeypatch)
    migrate.run("0001")
    raw = yaml.safe_load((root / "luria.yaml").read_text())
    assert raw["fields"]["area"] == {"vocabulary": "area", "many": True}
    assert raw["schemes"]["RFC"]["use"] == ["area"]
    assert "relations" not in raw
    assert _front(root / "record/rfcs.d/RFC-001.md")["area"] == [
        "runtime", "storage"]
    config.reset()
    errors: list[str] = []
    lint.check_contracts(errors)
    assert errors == [], errors


def test_the_description_moves_to_the_scheme(tmp_path, monkeypatch):
    """The scheme is the set once its terms are documents: the vocabulary's
    label and blurb become the scheme's title and blurb, and are not kept
    beside `source` as a second account that could drift from the first.
    The vocabulary still reads as described, off the scheme."""
    root = keeping(tmp_path, monkeypatch)
    cfg = root / "luria.yaml"
    cfg.write_text(cfg.read_text().replace(
        "  area:\n    runtime:\n      label: Runtime\n    storage: {}\n",
        "  area:\n    label: Areas\n    alert: Closed, so an area is "
        "filed.\n    terms:\n"
        "      runtime: {label: Runtime}\n      storage: {}\n"))
    config.reset()
    migrate.run("0001")
    raw = yaml.safe_load(cfg.read_text())
    assert raw["vocabularies"]["area"] == {
        "alert": "Closed, so an area is filed.", "source": "AREA"}
    assert raw["schemes"]["AREA"]["title"] == "Areas"
    config.reset()
    assert config.current().vocabulary_meta["area"]["label"] == "Areas"


def test_a_value_that_is_no_slug_is_refused(tmp_path, monkeypatch):
    """Kept values are the documents' slugs, and an alias cannot spell a
    space — rewriting it would be the very sweep keeping values avoids."""
    root = keeping(tmp_path, monkeypatch)
    cfg = root / "luria.yaml"
    before = cfg.read_text().replace("    storage: {}\n",
                                     "    storage: {}\n    cold storage: {}\n")
    cfg.write_text(before)
    config.reset()
    import pytest
    with pytest.raises(SystemExit, match="cold storage"):
        migrate.run("0001")
    assert cfg.read_text() == before


def test_a_promoted_term_is_described_as_the_value_was(tmp_path, monkeypatch):
    """A value's blurb comes back as the term's. A value that had none still
    has none: the line saying where the document came from is not a meaning,
    and reading it as one would be worse than saying nothing."""
    root = keeping(tmp_path, monkeypatch)
    cfg = root / "luria.yaml"
    cfg.write_text(cfg.read_text().replace(
        "      label: Runtime\n",
        "      label: Runtime\n      blurb: the execution engine\n"))
    config.reset()
    migrate.run("0001")
    config.reset()
    terms = config.current().vocabularies["area"]
    assert terms["runtime"]["blurb"] == "the execution engine"
    assert "blurb" not in terms["storage"]
