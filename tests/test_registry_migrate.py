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


def test_a_comment_on_a_registered_field_moves_with_it(tmp_path, monkeypatch,
                                                      capsys):
    root = project(tmp_path, monkeypatch)
    registry_migrate.run(root, dry_run=False)
    text = (root / "luria.yaml").read_text()
    assert "# the shared words" in text
    # It sat above CLAIM's `tags`, which is now `fields.tags`: it goes there.
    assert _above(text, "fields", "tags") == ["# the record's topics"]
    assert "put back" not in capsys.readouterr().out


# Comments as people write them: each above the key it explains. ruamel files
# a comment under the key BEFORE it, so moving that key used to take its
# neighbour's comment along, and keeping it left a moved key's comment behind.
COMMENTED = """\
issue_url: https://example.test/issues/{n}
schemes:
  CLAIM:
    dir: record/claims.d
    fields:
      # why tags are closed
      tags: {vocabulary: topics, closed: true, many: true, required: true}
      # why claims have a stance
      stance: {vocabulary: stances}
      # why claims are dated from their source
      published: {type: integer}
      # why claims have a confidence
      confidence: {vocabulary: stances}
    references:
      # why a claim can be superseded
      superseded_by:
        scheme: CLAIM
        converse: supersedes
        many: true
        explain: cited  # why it must be explained
        required: false
      # why a claim names what it rebuts
      rebuts:
        scheme: CLAIM
        many: true
        required: false
      supersedes:
        scheme: CLAIM
        converse: superseded_by
        derived: true
        many: true
        required: false
  ARG:
    dir: record/arguments.d
    fields:
      # why tags are closed
      tags: {vocabulary: topics, closed: true, many: true, required: true}
      # arguments are dated by their source too
      published: {type: integer}
    references:
      superseded_by:
        scheme: ARG
        converse: supersedes
        many: true
        explain: cited
        required: false
      supersedes:
        scheme: ARG
        converse: superseded_by
        derived: true
        many: true
        required: false
vocabularies:
  topics:
    alpha: {label: Alpha, blurb: a}
  stances:
    for: {label: For, blurb: f}
"""


def _above(text: str, *path: str) -> list[str]:
    """The comment lines directly above the key at `path`, in order."""
    from luria import yaml_edit
    line = next(ln for p, ln, _ in yaml_edit.keys(yaml_edit.load(text))
                if p == path)
    lines, out = text.splitlines(), []
    while line > 0 and lines[line - 1].strip().startswith("#"):
        line -= 1
        out.insert(0, lines[line].strip())
    return out


def _migrated(tmp_path, monkeypatch) -> str:
    root = project(tmp_path, monkeypatch, COMMENTED)
    registry_migrate.run(root, dry_run=False)
    return (root / "luria.yaml").read_text()


def test_a_kept_key_keeps_its_comment_when_the_key_above_it_moves(
        tmp_path, monkeypatch):
    text = _migrated(tmp_path, monkeypatch)
    assert _above(text, "schemes", "CLAIM", "fields", "stance") == [
        "# why claims have a stance"]
    assert _above(text, "schemes", "CLAIM", "references", "rebuts") == [
        "# why a claim names what it rebuts"]


def test_a_moved_key_does_not_leave_its_comment_on_a_neighbour(
        tmp_path, monkeypatch):
    text = _migrated(tmp_path, monkeypatch)
    assert _above(text, "schemes", "CLAIM", "fields", "confidence") == [
        "# why claims have a confidence"]


def test_a_moved_key_takes_its_comments_to_the_registry_once_each(
        tmp_path, monkeypatch):
    text = _migrated(tmp_path, monkeypatch)
    # The same words on two schemes are one comment; different words are both.
    assert _above(text, "fields", "tags") == ["# why tags are closed"]
    assert _above(text, "fields", "published") == [
        "# why claims are dated from their source", "#",
        "# arguments are dated by their source too"]
    assert _above(text, "relations", "superseded_by") == [
        "# why a claim can be superseded"]
    assert text.count("# why tags are closed") == 1


def test_an_inline_comment_moves_with_its_key(tmp_path, monkeypatch):
    text = _migrated(tmp_path, monkeypatch)
    line = next(ln for ln in text.splitlines() if "why it must be explained" in ln)
    assert line.strip() == "explain: cited  # why it must be explained"
    assert _above(text, "relations", "superseded_by") == [
        "# why a claim can be superseded"]


def test_no_comment_is_lost(tmp_path, monkeypatch, capsys):
    text = _migrated(tmp_path, monkeypatch)
    for line in COMMENTED.splitlines():
        if "#" in line and "{n}" not in line:
            assert line[line.index("#"):] in text
    assert "put back" not in capsys.readouterr().out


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
