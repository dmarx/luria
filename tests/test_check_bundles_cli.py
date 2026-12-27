# tests/test_check_bundles_cli.py
"""`luria lint --explain/--checks/--role` (ADR-tmpuydai)."""

import pytest

from _config import code_role, merged
from luria import bindings, config, lint


@pytest.fixture
def record(project):
    (project / "luria.yaml").write_text(
        merged((project / "luria.yaml").read_text(), code_role("src/*.py")))
    (project / "src").mkdir()
    (project / "src" / "a.py").write_text("# per ADR-777\n")
    (project / "README.md").write_text("See ADR-777.\n")
    config.reset()
    return project


def test_explain_names_the_roles_bundles_and_checks(record, capsys):
    lint.run(explain=str(record / "src" / "a.py"))
    out = capsys.readouterr().out
    assert "role code via code" in out
    assert "  split-codes" in out and "bare-references" not in out


def test_explain_says_when_no_role_names_a_file(record, capsys):
    (record / "elsewhere.txt").write_text("x\n")
    lint.run(explain=str(record / "elsewhere.txt"))
    assert "no role names it" in capsys.readouterr().out


def test_a_selection_narrows_what_a_check_reports(record):
    every = set(bindings.files("unresolved-codes"))
    assert record / "src" / "a.py" in every
    with bindings.selected(None, "sources"):
        assert record / "src" / "a.py" not in bindings.files("unresolved-codes")
        assert record / "src" / "a.py" in bindings.files(
            "unresolved-codes", whole=True), "the scan reads the whole corpus"
    with bindings.selected(frozenset({"wikilinks"})):
        assert bindings.files("unresolved-codes") == []


def test_an_unknown_selection_is_refused(record):
    with pytest.raises(SystemExit, match="neither a bundle"):
        lint.run(checks="nope")
    with pytest.raises(SystemExit, match="no such role"):
        lint.run(role="nope")


def test_the_selected_jobs_cover_the_full_lint(record, capsys):
    """The union of a job per role reports the sites one full lint does."""
    def found(**kw):
        try:
            lint.run(**kw)
        except SystemExit:
            pass
        err = capsys.readouterr().err
        return {name for name in ("README.md", "src/a.py")
                if f"{name}:1" in err}
    full = found()
    assert full, "the fixture cites a code naming nothing"
    assert found(role="code") | found(role="sources") == full
    assert found(role="code") != full
