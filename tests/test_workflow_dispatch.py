# tests/test_workflow_dispatch.py
"""A run started by hand can do what a push or the schedule does.

On 2026-12-07 a GitHub Actions outage stranded the push run of a merge to
main. GitHub would neither start nor cancel it, and a run started by hand
could only test and collect: the docs jobs ran on a push alone, so the
merge's codes stayed temporary and its views stale until the next push.

Both workflows take two inputs when started by hand. `docs` runs the push
jobs (repair, regenerate, concretize, lint) and defaults on. `collect` runs
the weekly collection and defaults off, so a manual run commits nothing
beyond what a push would unless asked. The docs jobs run by hand only on the
default branch, where codes are concretized (ADR-049). Collection waits for
docs-generate and checks out the branch tip, so that the two bot pushes
cannot race.
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = [ROOT / ".github" / "workflows" / "ci.yml",
             ROOT / "template" / ".github" / "workflows" / "docs.yml"]


def load(path: Path) -> dict:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    # YAML 1.1 reads the bare key `on` as True.
    data["on"] = data.pop(True, data.get("on"))
    return data


@pytest.fixture(params=WORKFLOWS, ids=lambda p: p.name)
def workflow(request) -> dict:
    return load(request.param)


def test_a_manual_run_takes_docs_and_collect(workflow):
    inputs = workflow["on"]["workflow_dispatch"]["inputs"]
    assert inputs["docs"]["type"] == "boolean"
    assert inputs["docs"]["default"] is True
    assert inputs["collect"]["type"] == "boolean"
    assert inputs["collect"]["default"] is False


@pytest.mark.parametrize("job", ["docs-generate", "docs-lint"])
def test_the_docs_jobs_run_by_hand_on_the_default_branch(workflow, job):
    cond = workflow["jobs"][job]["if"]
    assert "github.event_name == 'push'" in cond
    assert "github.event_name == 'workflow_dispatch'" in cond
    assert "inputs.docs" in cond
    assert "github.event.repository.default_branch" in cond


def test_collect_runs_by_hand_only_when_asked(workflow):
    job = workflow["jobs"]["collect"]
    assert "inputs.collect" in job["if"]
    assert "github.event_name == 'schedule'" in job["if"]
    assert "!cancelled()" in job["if"]


def test_collect_follows_docs_generate_onto_the_branch_tip(workflow):
    job = workflow["jobs"]["collect"]
    assert job["needs"] == "docs-generate"
    checkout = next(s for s in job["steps"]
                    if str(s.get("uses", "")).startswith("actions/checkout"))
    assert checkout["with"]["ref"] == "${{ github.ref_name }}"
