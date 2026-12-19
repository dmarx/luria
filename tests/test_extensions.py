# tests/test_extensions.py
"""A record opts into a component; luria core does not carry it.

The identifier check against arXiv and Crossref was the first thing baked
into core that most records never use and that opens a socket when it runs.
It now ships as its own package. These tests pin the contract core keeps
with any such package: a record names it under `extensions:`, core loads it
by entry point, and the classes it reports behave like core's classes:
they are reported, they can be failed and muted, and they count as stale
directives. Nothing here touches a real extension; a stand-in module plays one.
"""
import types

import pytest
from _config import merged

from luria import config, extensions, lint, remotes


def _stand_in(sections=(), stale=(), required=None, seen=None):
    module = types.ModuleType("stand_in")
    module.CLASSES = ("stand-in-finding",)

    def run(settings):
        if seen is not None:
            seen.append(settings)
        return extensions.Report(sections=list(sections), stale=list(stale),
                                 required=dict(required or {}))

    module.lint = run
    return module


@pytest.fixture
def installed(monkeypatch):
    """Pretend these modules are installed under these entry-point names."""
    table: dict = {}
    monkeypatch.setattr(extensions, "_installed", lambda: dict(table))
    extensions.reset()
    yield table
    extensions.reset()


def _with(project, block: str) -> None:
    path = project / "luria.yaml"
    path.write_text(merged(path.read_text(), block))
    config.reset()
    extensions.reset()


def test_a_record_that_names_no_extension_loads_none(project, installed):
    installed["stand-in"] = lambda: _stand_in(
        sections=[("stand-in-finding", "x", ["y"])])
    assert extensions.active() == []
    assert "stand-in-finding" not in lint.failable()
    assert all(name != "stand-in-finding" for name, _, _ in lint.status_sections())


def test_a_named_extension_reports_through_the_lint(project, installed):
    seen: list = []
    installed["stand-in"] = lambda: _stand_in(
        sections=[("stand-in-finding", "1 thing", ["a.md:1: thing"])],
        seen=seen)
    _with(project, "extensions:\n  stand-in:\n    knob: 3\n")
    sections = lint.status_sections()
    assert ("stand-in-finding", "1 thing", ["a.md:1: thing"]) in sections
    assert seen == [{"knob": 3}]           # its own settings, and only those
    assert "stand-in-finding" in lint.failable()
    assert "stand-in-finding" in lint.mutable()


def test_an_extension_class_can_fail_the_build(project, installed):
    installed["stand-in"] = lambda: _stand_in(
        sections=[("stand-in-finding", "1 thing", ["a.md:1: thing"])])
    _with(project, "extensions:\n  stand-in: {}\n"
                   "lint:\n  fail_on: [stand-in-finding]\n")
    errors: list[str] = []
    lint.report_warnings(errors)
    assert any("stand-in-finding" in e and "failing" in e for e in errors)
    assert "a.md:1: thing" in errors


def test_a_class_an_extension_requires_fails_and_names_its_setting(
        project, installed):
    """`network: require` used to be core's one class that failed without
    `fail_on`. That is now any extension's to say, with its own reason."""
    installed["stand-in"] = lambda: _stand_in(
        sections=[("stand-in-finding", "1 thing", ["a.md:1: thing"])],
        required={"stand-in-finding": "`extensions.stand-in.strict`"})
    _with(project, "extensions:\n  stand-in: {strict: true}\n")
    errors: list[str] = []
    lint.report_warnings(errors)
    assert any("`extensions.stand-in.strict`" in e for e in errors)


def test_an_extension_stale_directive_is_reported_as_one(project, installed):
    installed["stand-in"] = lambda: _stand_in(stale=["a.md:2: `x-ok: 1` stale"])
    _with(project, "extensions:\n  stand-in: {}\n")
    stale = dict((n, lines) for n, _, lines in lint.status_sections())
    assert "a.md:2: `x-ok: 1` stale" in stale["stale-directives"]


def test_an_extension_that_is_not_installed_is_an_error(project, installed):
    """No silent refusal: a record that asks for a check and does not get
    one must not pass as though the check had run clean."""
    _with(project, "extensions:\n  missing: {}\n")
    errors: list[str] = []
    lint.report_warnings(errors)
    assert any("`extensions.missing`" in e and "installed" in e for e in errors)


def test_extension_settings_must_be_a_mapping(project):
    _with(project, "extensions:\n  stand-in: 3\n")
    with pytest.raises(ValueError, match="extensions.stand-in"):
        config.current()


def test_the_old_network_dial_names_where_it_went(project):
    _with(project, "lint:\n  network: never\n")
    with pytest.raises(ValueError, match="extensions.sources.network"):
        config.current()


def test_the_old_title_recipe_names_where_it_went(project):
    _with(project, "remotes:\n  ARXIV:\n    uid: (\\d+)\n"
                   "    title_re: <title>(.*?)</title>\n")
    with pytest.raises(ValueError, match="extensions.sources.titles"):
        config.current()


def test_remotes_resolve_points_at_the_component(project, capsys):
    remotes.run(resolve=True)
    assert "luria-sources resolve" in capsys.readouterr().err


def test_core_no_longer_ships_the_title_check():
    import importlib.util
    assert importlib.util.find_spec("luria.sources") is None
    assert "source-mismatch" not in lint.FAILABLE


def test_the_lockfile_keeps_a_section_core_does_not_own(project):
    """`luria-sources` keeps its answers in `remotes.lock.json` under
    `titles`. A core write must not lose them, and theirs must not lose
    core's."""
    import json
    remotes.write_lock(sections={"titles": {"X/1": {"title": "T"}}})
    remotes.write_lock(found={"UP": {"ADR-001": "ADR-001.md"}})
    on_disk = json.loads((project / "remotes.lock.json").read_text())
    assert on_disk["titles"] == {"X/1": {"title": "T"}}
    remotes.write_lock(sections={"titles": {"X/2": {"title": "U"}}})
    on_disk = json.loads((project / "remotes.lock.json").read_text())
    assert on_disk["remotes"] == {"UP": {"ADR-001": "ADR-001.md"}}
    assert on_disk["titles"] == {"X/2": {"title": "U"}}
