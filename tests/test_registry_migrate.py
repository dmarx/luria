# tests/test_registry_migrate.py
"""`luria upgrade relation-registry`: a per-scheme config rewritten to use
`relations:` and `fields:`, written only when the result loads to the same
declarations the original did."""
from __future__ import annotations

from pathlib import Path

import yaml

from luria import config, registry_migrate

CONFIG = """\
issue_url: https://example.test/issues/{n}
# the shared words
vocabularies:
  topics:
    alpha: {label: Alpha, blurb: a}
schemes:
  CLAIM:
    dir: record/claims.d
    fields:
      # the record's topics
      tags: {vocabulary: topics, closed: true, many: true, required: true}
    references:
      superseded_by:
        scheme: [CLAIM, ARG]
        converse: supersedes
        many: true
        required: false
        label: Superseded by
      supersedes:
        scheme: CLAIM
        converse: superseded_by
        derived: true
        many: true
        required: false
        label: Supersedes
  ARG:
    dir: record/arguments.d
    fields:
      tags: {vocabulary: topics, closed: true, many: true, required: true}
    references:
      supersedes:
        scheme: CLAIM
        converse: superseded_by
        derived: true
        many: true
        required: false
        label: Supersedes
  TERM:
    dir: record/terms.d
    references:
      superseded_by:
        scheme: TERM
        converse: supersedes
        many: true
        required: false
        label: Superseded by
        required_when: {status: [Superseded]}
      supersedes:
        scheme: TERM
        converse: superseded_by
        derived: true
        many: true
        required: false
        label: Supersedes
      cites:
        scheme: CLAIM
        many: true
        required: false
"""


def project(tmp_path: Path, monkeypatch, text: str = CONFIG) -> Path:
    (tmp_path / "luria.yaml").write_text(text)
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    return tmp_path


def test_the_rewrite_registers_shared_relations_and_fields(
        tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    registry_migrate.run(root, dry_run=False)
    new = yaml.safe_load((root / "luria.yaml").read_text())
    rel = new["relations"]["superseded_by"]
    assert rel["converse"] == "supersedes" and rel["derived"] == "converse"
    assert {k: sorted(v) if isinstance(v, list) else [v]
            for k, v in rel["between"].items()} == {
                "CLAIM": ["ARG", "CLAIM"], "TERM": ["TERM"]}
    assert new["fields"]["tags"]["vocabulary"] == "topics"
    assert new["schemes"]["CLAIM"]["use"] == ["tags"]
    assert "tags" not in (new["schemes"]["CLAIM"].get("fields") or {})


def test_a_narrowing_stays_on_its_scheme(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    registry_migrate.run(root, dry_run=False)
    new = yaml.safe_load((root / "luria.yaml").read_text())
    term = new["schemes"]["TERM"]["references"]
    assert term["superseded_by"] == {"required_when": {"status": ["Superseded"]}}
    assert "supersedes" not in term


def test_a_relation_used_once_without_a_converse_is_left_alone(
        tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    registry_migrate.run(root, dry_run=False)
    new = yaml.safe_load((root / "luria.yaml").read_text())
    assert "cites" in new["schemes"]["TERM"]["references"]
    assert "cites" not in new["relations"]


def test_the_result_loads_to_the_same_declarations(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    before = registry_migrate.signature(config.load(root))
    registry_migrate.run(root, dry_run=False)
    config.reset()
    assert registry_migrate.signature(config.load(root)) == before


def test_comments_survive_or_are_printed(tmp_path, monkeypatch, capsys):
    root = project(tmp_path, monkeypatch)
    registry_migrate.run(root, dry_run=False)
    text = (root / "luria.yaml").read_text()
    assert "# the shared words" in text
    # This one sat on an entry the registry replaced: it is printed, so it
    # can be put back by hand, rather than lost in silence.
    assert "# the record's topics" not in text
    assert "the record's topics" in capsys.readouterr().out


def test_dry_run_writes_nothing(tmp_path, monkeypatch, capsys):
    root = project(tmp_path, monkeypatch)
    registry_migrate.run(root, dry_run=True)
    assert (root / "luria.yaml").read_text() == CONFIG
    assert "superseded_by" in capsys.readouterr().out


def test_divergent_declarations_are_reported_and_registered_apart(
        tmp_path, monkeypatch, capsys):
    text = CONFIG.replace("""      superseded_by:
        scheme: TERM
        converse: supersedes""", """      superseded_by:
        scheme: TERM""").replace("""      supersedes:
        scheme: TERM
        converse: superseded_by
        derived: true
        many: true
        required: false
        label: Supersedes
""", "")
    root = project(tmp_path, monkeypatch, text)
    before = registry_migrate.signature(config.load(root))
    registry_migrate.run(root, dry_run=False)
    out = capsys.readouterr().out
    assert "superseded_by" in out and "differ" in out
    config.reset()
    assert registry_migrate.signature(config.load(root)) == before


def test_a_config_with_a_registry_already_is_left_alone(
        tmp_path, monkeypatch, capsys):
    root = project(tmp_path, monkeypatch)
    registry_migrate.run(root, dry_run=False)
    once = (root / "luria.yaml").read_text()
    config.reset()
    registry_migrate.run(root, dry_run=False)
    assert (root / "luria.yaml").read_text() == once
