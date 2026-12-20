# tests/test_release_workflow.py
"""A published release collects the changelog under its version and leads
its notes with that section (#464), in this repository's CI and in the
workflow `luria init` scaffolds alike."""
from __future__ import annotations

import pytest

from test_workflow_dispatch import WORKFLOWS, load


@pytest.fixture(params=WORKFLOWS, ids=lambda p: p.name)
def workflow(request) -> dict:
    return load(request.param)


def test_a_published_release_triggers_the_workflow(workflow):
    assert workflow["on"]["release"]["types"] == ["published"]


def test_the_release_job_runs_on_a_release_alone(workflow):
    job = workflow["jobs"]["release-notes"]
    assert job["if"] == "github.event_name == 'release'"
    assert job["permissions"]["contents"] == "write"


def test_it_collects_the_tag_and_edits_the_release(workflow):
    steps = workflow["jobs"]["release-notes"]["steps"]
    checkout = steps[0]["with"]
    assert checkout["fetch-depth"] == 0
    assert "default_branch" in checkout["ref"]
    runs = "\n".join(str(s.get("run", "")) for s in steps)
    assert ('luria collect --version "$TAG" --at "$TAG" --date '
            '"${PUBLISHED%%T*}" --commit') in runs
    assert "luria release-notes \"$TAG\" --body body.md" in runs
    assert 'gh release edit "$TAG" --notes-file notes.md' in runs


@pytest.mark.parametrize("job", ["docs-generate", "docs-lint", "collect"])
def test_no_other_docs_job_runs_on_a_release(workflow, job):
    assert "'release'" not in workflow["jobs"][job]["if"]
