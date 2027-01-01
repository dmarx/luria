"""`luria init` never overwrites, and says something useful when it skips
the one file an agent reads first (ADR-037)."""
from pathlib import Path

from _config import merged
from luria import init


def test_existing_files_are_kept_verbatim(tmp_path, capsys):
    (tmp_path / "CLAUDE.md").write_text("mine, hands off\n")
    written, skipped, kept = init.write(tmp_path)
    assert (tmp_path / "CLAUDE.md").read_text() == "mine, hands off\n"
    assert any(p.name == "CLAUDE.md" for p in kept)
    assert skipped >= 1 and written >= 1


def test_a_kept_claude_md_gets_the_map_pointer(tmp_path, capsys):
    """The file isn't touched — the recommendation goes to stdout, where
    permission isn't needed."""
    (tmp_path / "CLAUDE.md").write_text("mine, hands off\n")
    assert init.run(into=str(tmp_path), dry_run=True) is None
    out = capsys.readouterr().out
    assert "left alone" in out and "luria --help" in out
    assert (tmp_path / "CLAUDE.md").read_text() == "mine, hands off\n"


# --- the scaffold is planned from configuration (ADR-048) ----------------

CUSTOM = """
issue_url: https://github.com/acme/team/issues/{n}
schemes:
  RFC:
    dir: record/rfcs.d
    allocate: filing
    fields:
      status:
        vocabulary: statuses
vocabularies:
  statuses:
    Active: {blurb: in force}
    Proposed: {blurb: not yet}
    Deferred: {blurb: parked}
    Superseded: {blurb: replaced}
    Rejected: {blurb: declined}
journals:
  incidents:
    dir: record/incidents.d
    output: docs/incidents
    granularity: year
    title: Incident log
checks:
  prose: [unresolved-codes, foreign-temp-codes, bare-references, wikilinks]
roles:
  sources: {sources: true, paths: [README.md], checks: prose}
"""


def repoint(tmp_path, monkeypatch):
    from luria import config
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()


def test_a_fresh_default_init_lints_clean(tmp_path, monkeypatch, capsys):
    """The three documented commands, run as documented. This exact loop
    caught two template defects the day it was first automated — a bare
    LU-ADR-048 and a bare DP-1, both invisible until scheme-driven reference
    detection existed — so it stays as the guard for that whole class."""
    from luria import ack, lint
    init.run(into=str(tmp_path))
    repoint(tmp_path, monkeypatch)
    lint.run()                            # raises SystemExit on any violation
    capsys.readouterr()
    ack.run()                             # the whole scan, workflows included
    assert "nothing to acknowledge" in capsys.readouterr().out, \
        "a scaffolded file cites luria's own decisions with the LU- prefix"


def test_init_config_scaffolds_the_declared_shape(tmp_path, monkeypatch):
    """`--config` installs the file and scaffolds what it declares — and
    nothing else: no decision directory for a project that declared no
    decision scheme."""
    from luria import lint, new
    src = tmp_path / "team.toml"
    src.write_text(CUSTOM)
    into = tmp_path / "proj"
    into.mkdir()
    init.run(into=str(into), config=str(src))

    assert (into / "luria.yaml").read_text() == CUSTOM
    assert (into / "record" / "rfcs.d" / "_template.md").exists()
    assert (into / "record" / "rfcs.d" / "README.stub").exists()
    assert (into / "record" / "incidents.d" / "_template.md").exists()
    assert not (into / "record" / "decisions.d").exists()
    assert not (into / "record" / "principles.d").exists()

    # The docs index is mantle's page now, bound beside the indexes it lists.
    assert not (into / "docs" / "README.md").exists()
    files = __import__("yaml").safe_load((into / "views.yaml").read_text())["files"]
    assert files["docs-index"] == {"output": "docs/README.md", "layout": "docs-index"}
    assert {"rfc-index", "incidents-books"} <= set(files)

    # And the scaffold is drivable: file an RFC from the generic template,
    # render, lint — the loop an adopter runs in their first five minutes.
    repoint(into, monkeypatch)
    path = new.new_entry("rfc", {"title": "Widgets speak JSON"}, None)
    assert path.name == "RFC-001.md"
    lint.run()


def test_init_config_refuses_a_project_that_already_has_one(tmp_path):
    """Scaffolding one config's shape while a different config governs the
    record would build directories the project's own machinery doesn't know
    about — an error, not a skip."""
    import pytest
    (tmp_path / "luria.yaml").write_text(merged("""
                                         issue_url: ''
                                         """))
    src = tmp_path / "other.toml"
    src.write_text(CUSTOM)
    with pytest.raises(SystemExit):
        init.run(into=str(tmp_path), config=str(src))


def test_init_scaffolds_from_the_projects_own_config(tmp_path):
    """A project that already has a `luria.yaml` gets that config's shape,
    not the template's. This was the old wart: init used to copy the fixed
    tree regardless, scaffolding decision directories for a record whose
    config declared none."""
    (tmp_path / "luria.yaml").write_text(CUSTOM)
    init.run(into=str(tmp_path))
    assert (tmp_path / "record" / "rfcs.d" / "_template.md").exists()
    assert not (tmp_path / "record" / "decisions.d").exists()


def test_generic_template_matches_new_entrys_contract(tmp_path, monkeypatch):
    """The `{PREFIX}-NNN` placeholder is `luria new`'s substitution target
    (ADR-036); a scaffolded template that misspelled it would copy the
    placeholder into every real document."""
    from luria import new
    (tmp_path / "luria.yaml").write_text(CUSTOM)
    init.run(into=str(tmp_path))
    repoint(tmp_path, monkeypatch)
    text = new.new_entry("rfc", {}, None).read_text()
    assert "RFC-NNN" not in text
    assert "# RFC-001:" in text


def test_generated_stub_placeholders_are_single_braced(tmp_path):
    """A scaffolded stub is substituted by `str.replace`, not `str.format`, so
    `{{categories}}` is not an escape — it is a literal brace wrapped around
    the placeholder, and the index generator renders the pair verbatim.

    The hand-shipped decisions stub uses single braces and was always right;
    this pins the generated ones to the same spelling.
    """
    (tmp_path / "luria.yaml").write_text(CUSTOM)
    init.run(into=str(tmp_path))
    stub = (tmp_path / "record" / "rfcs.d" / "README.stub").read_text()
    assert "{categories}" in stub and "{table}" in stub
    assert "{{" not in stub and "}}" not in stub


# --- the defaults arrive as text, not as behaviour (#183) --------------------

def test_init_writes_the_status_vocabulary(tmp_path, monkeypatch):
    """The binding constraint on turning built-ins into defaults.

    `template-drift` and `inert-status` both came from a capability that was
    live but invisible: nobody used it because nothing showed it. A default
    inherited from code is that trap again — the project cannot read what it
    is getting, so it never occurs to anyone that it is theirs to change. So
    `luria init` writes the vocabulary down."""
    from luria import config, statuses
    init.run(into=str(tmp_path))
    repoint(tmp_path, monkeypatch)
    for scheme in config.current().schemes.values():
        if scheme.render != "index":
            continue
        # The words are in the config now, named once and shared, rather
        # than a statuses.yaml per scheme (ADR-098).
        assert scheme.statuses_vocab, scheme.prefix
        assert tuple(statuses.declared(scheme)) == statuses.DEFAULT_STATUSES


def test_the_written_vocabulary_is_the_one_in_force(tmp_path, monkeypatch):
    """Written, not decorative: editing the file changes what lints."""
    from luria import config, lint, statuses
    init.run(into=str(tmp_path))
    repoint(tmp_path, monkeypatch)
    path = tmp_path / "luria.yaml"
    import yaml as _yaml
    raw = _yaml.safe_load(path.read_text()) or {}
    raw["vocabularies"]["statuses"] = {
        "Active": {"blurb": "in force"},
        "Withdrawn": {"blurb": "taken back"}}
    # Dropping `Superseded` drops retirement with it: the scaffold's roles
    # and successor reference name that word, and a declaration naming a
    # word the vocabulary lacks is a config error, not a silent no-op.
    for spec in raw["schemes"].values():
        for role in ("retires_on", "successor"):
            spec.pop(role, None)
        spec.get("references", {}).pop("superseded_by", None)
    path.write_text(_yaml.dump(raw, sort_keys=False))
    config.reset()
    values = next(v for v in config.current().schemes["ADR"].vocabularies
                  if v.field == "status")
    from luria import vocabularies
    assert tuple(vocabularies.declared(values.values_by_name)) == (
        "Active", "Withdrawn")


def test_a_docs_index_the_project_wrote_is_not_bound(tmp_path):
    """mantle would overwrite it, and it is the project's own prose (DP-014)."""
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "README.md").write_text("# Our docs\n")
    init.run(into=str(tmp_path))
    files = __import__("yaml").safe_load((tmp_path / "views.yaml").read_text())["files"]
    assert "docs-index" not in files
    assert (tmp_path / "docs" / "README.md").read_text() == "# Our docs\n"
