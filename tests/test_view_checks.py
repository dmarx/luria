# tests/test_view_checks.py
"""`luria index --verify`: what only the rendered views can show.

Rendering and linting are independent (ADR-tmpuc5lo). The lint reads
sources and renders nothing, and the verify renders every view in memory,
writes nothing, and reports a template that fails, a hand-written file in a
view directory, a fragment link that reaches nothing, and the two status
classes the rendering finds, under the lint's `fail_on` and `baseline`.

<!-- unresolved-ok-block: CLAIM-002 — a fixture code, not this record's -->
"""
from __future__ import annotations

import pytest

from _config import merged
from luria import adr_index, config, lint, view_checks
from test_view_reads import RETIRING, SUPERSEDED
from test_views import BASE, CLAIM_1, VIEW, write

TRANSCLUDES = "{{ doc('CLAIM-002').body }}\n"


def _record(root, monkeypatch, *extra: str, template: str = TRANSCLUDES):
    write(root, "luria.yaml", merged(BASE, RETIRING, VIEW, *extra))
    write(root, "record/claims.d/CLAIM-001.md", CLAIM_1)
    write(root, "record/claims.d/CLAIM-002.md", SUPERSEDED)
    write(root, "record/views.d/BOOT.md.j2", template)
    monkeypatch.setenv("LURIA_ROOT", str(root))
    config.reset()


@pytest.fixture(autouse=True)
def _reset():
    yield
    config.reset()


def test_verify_reports_a_rendering_class(tmp_path, monkeypatch, capsys):
    _record(tmp_path, monkeypatch)
    adr_index.run(verify=True)
    err = capsys.readouterr().err
    assert "transclude a retired document" in err


def test_verify_writes_nothing(tmp_path, monkeypatch):
    _record(tmp_path, monkeypatch)
    adr_index.run(verify=True)
    assert not (tmp_path / "BOOT.md").exists()


def test_verify_enforces_fail_on_for_its_classes(tmp_path, monkeypatch, capsys):
    _record(tmp_path, monkeypatch,
            "lint:\n  fail_on: [retired-transclusions]\n")
    with pytest.raises(SystemExit):
        adr_index.run(verify=True)
    assert "failing: `fail_on` names 'retired-transclusions'" in \
        capsys.readouterr().err


def test_verify_fails_a_template_that_does_not_render(tmp_path, monkeypatch,
                                                      capsys):
    _record(tmp_path, monkeypatch, template="{{ doc('CLAIM-001').body }\n")
    with pytest.raises(SystemExit):
        adr_index.run(verify=True)
    assert "BOOT.md.j2" in capsys.readouterr().err


def test_the_lint_reports_no_rendering_class(tmp_path, monkeypatch):
    _record(tmp_path, monkeypatch)
    names = {n for n, _, _ in lint.status_sections()}
    assert not names & set(lint.RENDER_CLASSES)


def test_the_lint_does_not_call_a_rendering_class_clear(tmp_path, monkeypatch,
                                                        capsys):
    """A baseline on a class the lint never computes is not met by the
    lint's silence: only the verify can say it is clear."""
    _record(tmp_path, monkeypatch, template="nothing\n")
    write(tmp_path, "luria.yaml",
          merged(BASE, RETIRING, VIEW,
                 "lint:\n  baseline: {retired-transclusions: 3}\n"))
    config.reset()
    errors: list[str] = []
    lint.report_warnings(errors)
    assert "retired-transclusions: 0 against" not in capsys.readouterr().err
