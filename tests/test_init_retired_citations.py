# tests/test_init_retired_citations.py
"""A new project keeps the retired-citation check (ADR-167).

The check is no longer built in: a record that declares none has none. The
scaffold is a record like any other, so it declares the check in its own
configuration — and every scheme `--schemes` adds joins it, or a new family's
retired documents would be cited without a word.
"""
from _scheme import decision

from luria import config, init, pattern_report, ref_status


def scaffold(root, **kw):
    init.write(root, **kw)
    config.reset()
    return config.load(root)


def test_the_template_declares_the_check(tmp_path):
    cfg = scaffold(tmp_path)
    pattern = cfg.patterns["retired-citations"]
    assert pattern.report
    for prefix in ("ADR", "DP"):
        assert f"{prefix}" in pattern.match
        assert ("status", "citable") in {(g.field, g.name) for g in cfg.schemes[prefix].tag_groups}


def test_a_shorthand_scheme_joins_the_check(tmp_path):
    cfg = scaffold(tmp_path, schemes="RFC")
    assert "RFC" in cfg.patterns["retired-citations"].match
    assert ("status", "citable") in {(g.field, g.name) for g in cfg.schemes["RFC"].tag_groups}


def test_a_retired_citation_in_a_new_project_is_reported(tmp_path, monkeypatch):
    """Fired on a real case: a superseded decision cited from the docs."""
    init.run(into=str(tmp_path))
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    decision(tmp_path, 1, "Rejected")
    code = "ADR-001"
    (tmp_path / "docs" / "notes.md").write_text(f"We follow {code}.\n")
    config.reset()
    ref_status.forget_scan()
    rows = pattern_report.findings().rows.get("retired-citations", ())
    assert any(code in r and "docs/notes.md" in r for r in rows), rows
