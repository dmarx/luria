"""Shared fixtures.

Every test runs against *this* repo's record, because Luria's first consumer is
Luria ([ADR-009](../record/decisions.d/ADR-009.md)) — a
check that passes on a synthetic fixture and fails on a real corpus has told you
nothing. Tests that need a controlled tree build one and repoint the config at
it via `LURIA_ROOT`.
"""
import os
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from luria import config  # noqa: E402


@pytest.fixture(autouse=True)
def _repo_root(monkeypatch):
    """Pin the config to this repo unless a test overrides it."""
    monkeypatch.setenv("LURIA_ROOT", str(REPO))
    config.reset()
    yield
    config.reset()


@pytest.fixture
def project(tmp_path, monkeypatch):
    """A minimal but complete record, for tests that need a controlled tree."""
    (tmp_path / "docs" / "decisions").mkdir(parents=True)
    # `status:` is a field a scheme declares (#181), so a record that wants
    # its words checked says which vocabulary backs them — and since
    # ADR-098 the words themselves live in the config, named once, so
    # that two schemes can share them.
    (tmp_path / "record" / "decisions.d").mkdir(parents=True, exist_ok=True)
    (tmp_path / "luria.yaml").write_text(
        """
        issue_url: https://example.test/issues/{n}
        pending: undecided
        vocabularies:
          statuses:
            Active: {blurb: in force}
            Proposed: {blurb: not yet}
            Deferred: {blurb: parked}
            Superseded: {blurb: replaced}
            Rejected: {blurb: declined}
        schemes:
          ADR:
            dir: record/decisions.d
            allocate: filing
            axis: tags
            fields:
              status:
                vocabulary: statuses
                # What the pending report selects (ADR-167): no word
                # means undecided until the record says so.
                groups:
                  undecided: {tags: [Proposed, Deferred]}
              # Open, many, and named as the axis — which is all `tags` ever
              # was, said in the config instead of assumed by the code
              # (ADR-098).
              tags:
                many: true
            # Retirement and influence are relations like any other, so a
            # complete record declares them (the ADR on explicit relations).
            successor: superseded_by
            influence: influenced_by
            references:
              superseded_by:
                scheme: ADR
                many: true
                required: false
                required_when: {status: [Superseded]}
                forbidden_when: {status: [Active]}
              influenced_by:
                scheme: ADR
                many: true
                required: false
        checks:
          cited: [unresolved-codes, foreign-temp-codes, hand-written-urls]
          code: [cited, legacy-spellings, split-codes]
          prose: [code, bare-references, wikilinks, broken-targets, anchors]
        roles:
          sources:
            sources: true
            paths: [README.md, CLAUDE.md, AGENTS.md, CONTRIBUTING.md]
            checks: prose
        """
    )
    (tmp_path / "docs" / "design-principles.md").write_text(
        "# Design principles\n\n## 1. First value\n\nBody.\n"
    )
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    yield tmp_path
    config.reset()
