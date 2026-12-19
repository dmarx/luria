"""Tests for the lint checks that guard a *kept* copy.

The `title:` check (ADR-013), the journal's path-vs-`created:` check
(ADR-020) and the `version:`-vs-`history:` check (ADR-019) are the same shape:
a fact recorded twice, where dropping one copy isn't available, so the remedy
is to guard that the two agree.

`title:` is the source of truth and the body's H1 repeats it, because someone
reading the file on its own needs a heading. Two copies of one string is the
drifting projection [DP-3](../docs/design-principles.md#dp-3) names, and the
remedy available here is rung 2 — keep the copy, guard the property that they
agree. So the guard needs firing, not just provisioning
([DP-6](../docs/design-principles.md#dp-6)).
"""
# unresolved-ok-file: ADR-777 — a fixture code naming no document: the dial
# tests need a finding that fails a build, and an unresolved code is one

# unresolved-ok-file: ADR-tmpabcde, ADR-tmpab12c — fixture temporary codes,
# deliberately naming no document: what is under test is the shape reaching a
# workflow file, and (#309) the shape reaching the branch-side check.
from _config import merged
import sys

import pytest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

from luria import lint, view_checks  # noqa: E402
from tests import _scheme  # noqa: E402


def _listed(raw: str) -> list[str]:
    """`'"a", "b"'` -> `["a", "b"]`.

    The fixtures built a TOML array by interpolating its innards. A YAML config
    takes the list itself, so the parsing that used to happen in the config
    parser happens here."""
    return [x.strip().strip('"\'') for x in raw.split(",") if x.strip()]


def errors_for(project) -> list[str]:
    found: list[str] = []
    lint.check_frontmatter(found)
    return found


def test_agreeing_title_and_heading_pass(project):
    _scheme.decision(project, 1, "Active", title="A decision")
    assert errors_for(project) == []


def test_a_drifted_heading_is_reported(project):
    """The failure this exists for: the title is corrected in one copy only."""
    path = _scheme.decision(project, 1, "Active", title="The corrected title")
    path.write_text(path.read_text().replace(
        "# ADR-001: The corrected title", "# ADR-001: The old title"))
    errors = errors_for(project)
    assert len(errors) == 1
    assert "disagree" in errors[0]
    # Both spellings are named — a diff the reader has to go and look up is
    # half a message (DP-1).
    assert "The corrected title" in errors[0] and "The old title" in errors[0]


def test_a_missing_title_is_reported(project):
    path = _scheme.decision(project, 1, "Active", title="A decision")
    path.write_text(path.read_text().replace("title: 'A decision'\n", ""))
    assert any("no `title:`" in e for e in errors_for(project))


def test_a_body_with_no_heading_is_not_a_disagreement(project):
    """Absence isn't drift. A fragment whose body opens with prose has nothing
    to contradict the frontmatter, and demanding a heading is a different rule
    from the one this check enforces."""
    path = _scheme.decision(project, 1, "Active", title="A decision")
    path.write_text(path.read_text().replace("# ADR-001: A decision\n", ""))
    assert errors_for(project) == []


def test_the_check_covers_every_scheme(project):
    """Not just decisions — a principle's title drifts the same way, and more
    often, because principles are expected to be reworded (ADR-012)."""
    (project / "luria.yaml").write_text(
        """
        issue_url: https://example.test/issues/{n}
        schemes:
          ADR:
            dir: docs/decisions
          VP:
            dir: docs/values
            render: document
            output: docs/values.md
            fields:
              status:
                vocabulary: vp-statuses
        vocabularies:
          vp-statuses:
            Active:
              blurb: in force
        """)
    path = project / "docs" / "values" / "VP-001.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    from luria import config
    config.reset()

    path.write_text("---\nstatus: Active\ntitle: 'A value'\ntags:\n- record\n"
                    "---\n\n# VP-001: A different value\n\nBody.\n")
    errors = errors_for(project)
    assert len(errors) == 1 and "VP-001.md" in errors[0]


# ── The journal's path agrees with its `created:` (ADR-020) ──────────────


def journal_project(project) -> Path:
    (project / "luria.yaml").write_text(
        """
        issue_url: https://example.test/issues/{n}
        journals:
          devlog:
            dir: devlog.d
            output: docs/devlog
        """)
    from luria import config
    config.reset()
    return project / "devlog.d"


def entry(root: Path, at: str, created: str | None = "same",
          title: str = "An entry") -> Path:
    """`at` is where the file goes; `created` is what it claims — the two are
    separate arguments precisely so a test can disagree with itself."""
    path = root / f"{at}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    stamp = at.replace("/", "")
    iso = (f"{stamp[0:4]}-{stamp[4:6]}-{stamp[6:8]}T"
           f"{stamp[8:10]}:{stamp[10:12]}:{stamp[12:14]}"
           if created == "same" else created)
    front = [f"title: {title!r}"] if title else []
    if iso is not None:
        front.append(f"created: '{iso}'")
    path.write_text("---\n" + "\n".join(front) + "\n---\n\nBody.\n")
    return path


def journal_errors(project) -> list[str]:
    found: list[str] = []
    lint.check_journals(found)
    return found


def test_an_entry_at_its_own_timestamp_passes(project):
    entry(journal_project(project), "2026/08/03/211926")
    assert journal_errors(project) == []


def test_a_moved_entry_is_reported(project):
    """The failure this exists for: the ordering the scheme rests on says one
    thing and the frontmatter says another."""
    root = journal_project(project)
    entry(root, "2026/08/03/211926", created="2026-08-04T03:27:11")
    errors = journal_errors(project)
    assert len(errors) == 1
    # Says where it belongs, not just that it's wrong (DP-1).
    assert "devlog.d/2026/08/04/032711.md" in errors[0]


def test_an_entry_with_no_created_is_reported(project):
    """When the path implies the timestamp, the error names the remedy —
    `luria repair` populates the field from it (#33)."""
    entry(journal_project(project), "2026/08/03/211926", created=None)
    errors = journal_errors(project)
    assert any("no `created:`" in e for e in errors)
    assert any("`luria repair` populates it from the path" in e for e in errors)


def test_an_entry_no_witness_can_date_is_reported_as_such(project):
    """A path that implies nothing leaves no witness to populate from, so the
    error asks the author instead of promising a remedy that won't come."""
    root = journal_project(project)
    path = root / "notes.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("---\ntitle: 'Loose notes'\n---\n\nBody.\n")
    errors = journal_errors(project)
    assert any("the path doesn't imply one" in e for e in errors)


def test_an_untitled_entry_is_reported(project):
    """The title is what the book's contents list shows, so it isn't optional
    the way `tags:` is."""
    entry(journal_project(project), "2026/08/03/211926", title="")
    assert any("no `title:`" in e for e in journal_errors(project))


def test_the_template_is_exempt(project):
    root = journal_project(project)
    root.mkdir(parents=True, exist_ok=True)
    (root / "_template.md").write_text("---\ntitle: 'Shape'\n---\n\nShape.\n")
    assert journal_errors(project) == []


# ── `version:` agrees with `history:` (ADR-019) ──────────────────────────


def version_errors(project) -> list[str]:
    found: list[str] = []
    lint.check_version_history(found)
    return found


def versioned(project, version: int, history: str = "") -> Path:
    path = _scheme.decision(project, 1, "Active", title="A decision")
    path.write_text(path.read_text().replace(
        "status: Active\n", f"status: Active\nversion: {version}\n{history}"))
    return path


def test_version_one_needs_no_history(project):
    versioned(project, 1)
    assert version_errors(project) == []


def test_a_bumped_version_with_no_history_is_reported(project):
    """A silent revision wearing a version number — which is the thing
    ADR-019 permits corrections *because* it rules out."""
    versioned(project, 2)
    assert any("no `history:`" in e for e in version_errors(project))


def test_history_that_agrees_passes(project):
    versioned(project, 2, "history:\n- version: 2\n  changed: 'Reworded.'\n")
    assert version_errors(project) == []


def test_history_that_lags_the_version_is_reported(project):
    versioned(project, 3, "history:\n- version: 2\n  changed: 'Reworded.'\n")
    errors = version_errors(project)
    assert len(errors) == 1 and "ends at version 2" in errors[0]


# ── A view directory holds only generated files (ADR-021) ────────────────


def generated_errors(project) -> list[str]:
    found: list[str] = []
    view_checks.check_view_dirs(found)
    return found


def test_a_hand_written_file_in_a_view_dir_is_a_violation(project):
    """The payoff of the read/write boundary: "don't hand-edit" is a checkable
    property, and its failure polarity points the right way — the stray file
    fails the build rather than quietly surviving beside the views."""
    from luria import config
    (project / "luria.yaml").write_text(
        """
        issue_url: https://example.test/issues/{n}
        schemes:
          ADR:
            dir: record/decisions.d
            output: docs/decisions
        """)
    config.reset()
    from tests import _scheme
    _scheme.decision(project, 1, "Active")
    from luria import adr_index as builder
    for path, text in builder.outputs().items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    assert generated_errors(project) == []

    (project / "docs" / "decisions" / "notes.md").write_text("# Stray\n")
    errors = generated_errors(project)
    assert len(errors) == 1
    assert "notes.md" in errors[0] and "generator" in errors[0]


def test_a_stale_view_is_not_the_lint_s_question(project):
    """A branch carries the default branch's views, and files entries they do
    not show; that is not staleness the branch can fix, and `luria lint` runs
    there as it is. `luria index --check` asks the question on the default
    branch (ADR-068)."""
    from luria import adr_index, config
    (project / "luria.yaml").write_text(
        """
        issue_url: https://example.test/issues/{n}
        schemes:
          ADR:
            dir: record/decisions.d
            output: docs/decisions
        """)
    config.reset()
    from tests import _scheme
    _scheme.decision(project, 1, "Active")
    (project / "docs" / "decisions" / "README.md").write_text("stale\n")
    assert generated_errors(project) == []
    with pytest.raises(SystemExit):
        adr_index.run(check=True)


def test_a_view_the_generator_no_longer_writes_is_not_a_stray(project):
    """A leftover that says it was generated is a stale view, not a
    hand-written one: main's copy of a tag page for a tag the branch
    dropped, say. `luria index` deletes it where views are committed."""
    from luria import config
    (project / "luria.yaml").write_text(
        """
        issue_url: https://example.test/issues/{n}
        schemes:
          ADR:
            dir: record/decisions.d
            output: docs/decisions
        """)
    config.reset()
    from tests import _scheme
    _scheme.decision(project, 1, "Active")
    (project / "docs" / "decisions" / "tags").mkdir(parents=True)
    (project / "docs" / "decisions" / "tags" / "gone.md").write_text(
        "<!-- GENERATED by `luria index` — do not edit. -->\n\n# gone\n")
    assert generated_errors(project) == []


# ── The enforcement dial (ADR-035) ───────────────────────────────────────


def dial_project(project, fail_on: str = "", mute: str = "",
                 baseline: dict | None = None) -> None:
    """A project with a code that names no document, cited from a docs
    page, and the dials set to `fail_on`, `mute` and `baseline` (the first
    two are list bodies, e.g. '"unresolved-codes"'; the third is a
    mapping). Any class would do: these test the dials, and the class that
    used to stand in for all of them, `retired-citations`, is a pattern a
    record declares now (ADR-167)."""
    _scheme.decision(project, 12, "Superseded")
    page = project / "docs" / "notes.md"
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text("Still leaning on ADR-777 here.\n")
    (project / "luria.yaml").write_text(
        merged("issue_url: https://example.test/issues/{n}\n",
               {"lint": {"fail_on": _listed(fail_on), "mute": _listed(mute),
                         "baseline": baseline or {}}}))
    from luria import config
    config.reset()


def dial_errors(capsys) -> tuple[list[str], str]:
    found: list[str] = []
    lint.report_warnings(found)
    return found, capsys.readouterr().err


def test_the_default_posture_is_warn_only(project, capsys):
    """Nothing configured, nothing fails — every argument for warn-first
    survives as the argument for warn-by-default (ADR-035)."""
    dial_project(project)
    errors, err = dial_errors(capsys)
    assert errors == []
    assert "resolve to no document" in err


def test_a_status_finding_names_its_sites(project, capsys):
    """The lint names where to look, not only how many: a count that sends
    the reader to `luria reports` is a rerun between the finding and the
    fix."""
    dial_project(project)
    (project / "docs" / "more.md").write_text("x\n\nAgain ADR-777.\n")
    _, err = dial_errors(capsys)
    assert "docs/notes.md:1" in err and "docs/more.md:3" in err


def test_sites_ride_on_their_row_so_counts_are_unchanged(project, capsys):
    """`baseline` and `fail_on` count rows — one per unresolved code — so
    the sites are continuation lines of the row, never rows themselves."""
    dial_project(project, '"unresolved-codes"')
    (project / "docs" / "more.md").write_text("Again ADR-777.\n")
    errors, _ = dial_errors(capsys)
    rows = [e for e in errors if e.startswith("ADR-777")]
    assert len(rows) == 1
    assert "docs/notes.md:1" in rows[0] and "docs/more.md:1" in rows[0]


def test_a_promoted_class_fails_instead_of_printing(project, capsys):
    dial_project(project, '"unresolved-codes"')
    errors, err = dial_errors(capsys)
    assert any("failing: `fail_on`" in e for e in errors)
    assert any("ADR-777" in e for e in errors), "the detail rows come along"
    assert "resolve to no document" not in err, \
        "promoted, not duplicated"


def test_every_emitted_class_is_nameable_in_the_dial(project, capsys):
    """A class the linter can emit must be one the dial accepts.

    `legacy-spellings` was reported by `status_sections` but missing from
    FAILABLE, so a project asking to enforce it was told the class did not
    exist — the dial rejecting a notch it was already printing (DP-1). The
    assertion is over the whole vocabulary, not the one that bit."""
    dial_project(project, '"legacy-spellings"')
    errors, _ = dial_errors(capsys)
    assert not any("is no warning class" in e for e in errors), errors


def test_an_acknowledged_row_never_fails(project, capsys):
    """The dial changes the consequence, not the accounting — `unresolved-ok:`
    is the escape hatch under enforcement too."""
    dial_project(project, '"unresolved-codes"')
    page = project / "docs" / "notes.md"
    page.write_text("<!-- unresolved-ok: ADR-777 — quoted deliberately -->\n"
                    "Still leaning on ADR-777 here.\n")
    errors, _ = dial_errors(capsys)
    assert errors == []


def test_a_wrong_notch_is_an_error(project, capsys):
    """A dial set to a notch that doesn't exist must not silently enforce
    nothing (DP-1)."""
    dial_project(project, '"retired-refs"')
    errors, _ = dial_errors(capsys)
    assert any("no warning class" in e and "unresolved-codes" in e
               for e in errors)


def test_pending_documents_can_be_promoted(project, capsys):
    _scheme.decision(project, 2, "Proposed")
    (project / "luria.yaml").write_text(
        """
        issue_url: https://example.test/issues/{n}
        lint:
          fail_on:
          - pending-documents
        """)
    from luria import config
    config.reset()
    errors, _ = dial_errors(capsys)
    assert any("undecided document(s)" in e and "failing" in e for e in errors)


# ── Temporary codes in workflow files ────────────────────────────────────


def workflow_project(project, text: str, fail_on: str = "") -> None:
    wf = project / ".github" / "workflows" / "docs.yml"
    wf.parent.mkdir(parents=True)
    wf.write_text(text)
    (project / "luria.yaml").write_text(
        merged("issue_url: https://example.test/issues/{n}\n",
               {"lint": {"fail_on": _listed(fail_on)}}))
    from luria import config
    config.reset()


def test_a_temporary_code_in_a_workflow_is_a_warning_class(project, capsys):
    """On the workflow's own token the generation job's push would be
    refused: `luria concretize` rewrites the code with everything else, and
    that token may not modify `.github/workflows/`. A job pushing with
    workflow write has no such problem — so a warning class, on the dial."""
    workflow_project(project, "# The shape (ADR-tmpabcde).\nname: Docs\n")
    errors, err = dial_errors(capsys)
    assert errors == []
    assert "temporary code(s) cited from a workflow file" in err
    assert "docs.yml:1: ADR-tmpabcde" in err


def test_a_project_on_the_workflow_token_fails_on_it(project, capsys):
    workflow_project(project, "# The shape (ADR-tmpabcde).\nname: Docs\n",
                     '"workflow-temp-codes"')
    errors, _ = dial_errors(capsys)
    assert any("failing: `fail_on`" in e for e in errors)
    assert any("docs.yml:1: ADR-tmpabcde" in e for e in errors)


def test_a_numbered_code_in_a_workflow_is_fine(project):
    workflow_project(project, "# The shape (ADR-029).\nname: Docs\n")
    assert lint.workflow_temp_code_lines() == []


# ── The form's words in a document ───────────────────────────────────────


def formed_project(project, template_summary: str) -> None:
    from luria import config
    (project / "luria.yaml").write_text(
        """
        issue_url: https://example.test/issues/{n}
        schemes:
          ADR:
            dir: record/decisions.d
            output: docs/decisions
        """)
    config.reset()
    d = project / "record" / "decisions.d"
    d.mkdir(parents=True, exist_ok=True)
    (d / "_template.md").write_text(
        f"---\nstatus: Proposed\ntitle: 'Title'\ntags:\n- record\n"
        f"summary: >-\n  {template_summary}\n---\n\n# ADR-000: Title\n")


def form_text_errors() -> list[str]:
    found: list[str] = []
    lint.check_form_text(found)
    return found


def test_a_summary_still_saying_what_the_form_says_is_reported(project):
    """Two Proposed decisions reached the published index saying
    "One-paragraph description of the decision" — the template's own
    instruction, filed as if it were the summary."""
    formed_project(project, "One-paragraph description of the decision.")
    from tests import _scheme
    _scheme.decision(project, 1, "Proposed",
                     summary="One-paragraph  description of the decision.")
    errors = form_text_errors()
    assert len(errors) == 1
    assert "ADR-001.md" in errors[0] and "`summary:`" in errors[0]
    assert "falls back to the title" in errors[0]


def test_a_summary_of_the_document_s_own_passes(project):
    formed_project(project, "One-paragraph description of the decision.")
    from tests import _scheme
    _scheme.decision(project, 1, "Active", summary="We chose the thing.")
    _scheme.decision(project, 2, "Active")
    assert form_text_errors() == []


def test_a_scheme_with_no_form_has_nothing_to_compare(project):
    from tests import _scheme
    _scheme.decision(project, 1, "Active", summary="Whatever the form said.")
    assert form_text_errors() == []


# ── The mute dial ────────────────────────────────────────────────────────


def test_a_muted_class_is_not_reported(project, capsys):
    """`mute` removes a class from the report entirely.

    Distinct from `fail_on`, which changes a finding's consequence. A project
    that has decided a whole check is not useful to it has nowhere to put an
    acknowledgement — the directives carry a reason at a *site*, and this
    kind of finding has none."""
    dial_project(project, mute='"unresolved-codes"')
    errors, err = dial_errors(capsys)
    assert errors == []
    assert "resolve to no document" not in err
    assert "ADR-777" not in err, "the detail rows go with the headline"


def test_muting_one_class_leaves_the_others(project, capsys):
    """A mute is per-class, not a global off switch."""
    dial_project(project, mute='"inert-status"')
    errors, err = dial_errors(capsys)
    assert errors == []
    assert "resolve to no document" in err


def test_mute_rejects_a_class_that_does_not_exist(project, capsys):
    """Same rule as `fail_on`: a dial set to a notch that does not exist must
    say so rather than silently suppress nothing (DP-1)."""
    dial_project(project, mute='"no-such-check"')
    errors, _ = dial_errors(capsys)
    assert any("`mute` names 'no-such-check'" in e for e in errors), errors


def test_a_class_cannot_be_both_enforced_and_hidden(project, capsys):
    """Not a precedence question. Guessing which the project meant would make
    one of the two settings a lie, so it is a configuration error."""
    dial_project(project, fail_on='"unresolved-codes"',
                 mute='"unresolved-codes"')
    errors, _ = dial_errors(capsys)
    assert any("both `fail_on` and `mute`" in e for e in errors), errors


def test_enforcement_still_wins_over_a_conflicting_mute(project, capsys):
    """The conflict is reported AND the class still fails — a misconfigured
    mute must not be able to hide a check the same file asked to enforce."""
    dial_project(project, fail_on='"unresolved-codes"',
                 mute='"unresolved-codes"')
    errors, _ = dial_errors(capsys)
    assert any("failing: `fail_on`" in e for e in errors), errors


def test_acknowledged_uniformity_is_mutable(project, capsys):
    """It is not failable — a project cannot promote its own acknowledgement
    to a failure — but it is exactly the standing note a project may not want
    repeated on every run, so the two vocabularies are not the same list."""
    dial_project(project, mute='"acknowledged-uniformity"')
    errors, _ = dial_errors(capsys)
    assert not any("is no mutable warning class" in e for e in errors), errors


# ── The baseline dial (#307) ─────────────────────────────────────────────


def test_a_class_at_its_baseline_reports_as_usual(project, capsys):
    """The standing residue is what the dial exists to tolerate, so meeting it
    is not an event: the class prints exactly as it would with no baseline."""
    dial_project(project, baseline={"unresolved-codes": 1})
    errors, err = dial_errors(capsys)
    assert errors == []
    assert "resolve to no document" in err
    assert "ADR-777" in err, "the detail rows still print"


def test_a_class_over_its_baseline_is_a_violation(project, capsys):
    """The whole point: a count that has grown is the regression the exit code
    could not previously carry."""
    dial_project(project, baseline={"unresolved-codes": 0})
    errors, _ = dial_errors(capsys)
    assert any("1 found against a `baseline` of 0" in e for e in errors), errors
    assert any("1 over" in e for e in errors), errors


def test_the_rows_print_with_the_violation(project, capsys):
    """Which rows are new is not knowable from a count, so the reader needs
    the whole list to find out."""
    dial_project(project, baseline={"unresolved-codes": 0})
    errors, _ = dial_errors(capsys)
    assert any("ADR-777" in e for e in errors), errors


def test_a_class_under_its_baseline_says_so(project, capsys):
    """Good news, and the only place it will ever be said — a baseline nobody
    lowers is a ratchet pointing the wrong way."""
    dial_project(project, baseline={"unresolved-codes": 5})
    errors, err = dial_errors(capsys)
    assert errors == []
    assert "against a `baseline` of 5 — lower it" in err


def test_a_cleared_class_still_reports_its_stale_baseline(project, capsys):
    """A class with no findings yields no section, so the one state where the
    number is certainly stale is the one nothing would otherwise report."""
    dial_project(project, baseline={"narrow-titles": 3})
    errors, err = dial_errors(capsys)
    assert errors == []
    assert "narrow-titles: 0 against a `baseline` of 3" in err
    assert "remove it" in err


def test_baseline_rejects_a_class_that_does_not_exist(project, capsys):
    """Same rule as `fail_on` and `mute`: a dial set to a notch that does not
    exist must say so rather than silently hold no line (DP-1)."""
    dial_project(project, baseline={"no-such-check": 2})
    errors, _ = dial_errors(capsys)
    assert any("`baseline` names 'no-such-check'" in e for e in errors), errors


def test_baseline_rejects_a_negative_count(project, capsys):
    dial_project(project, baseline={"unresolved-codes": -1})
    errors, _ = dial_errors(capsys)
    assert any("cannot be negative" in e for e in errors), errors


def test_an_invalid_baseline_does_not_also_gate_the_class(project, capsys):
    """One actionable message, not that plus every row of the class it
    mis-describes."""
    dial_project(project, baseline={"unresolved-codes": -1})
    errors, _ = dial_errors(capsys)
    assert not any("found against a `baseline`" in e for e in errors), errors


def test_a_class_cannot_be_both_held_to_a_count_and_hidden(project, capsys):
    """A held line nobody is allowed to see cannot be checked by the person the
    report is for, and the number would decay unread."""
    dial_project(project, mute='"unresolved-codes"',
                 baseline={"unresolved-codes": 1})
    errors, _ = dial_errors(capsys)
    assert any("both `baseline` and `mute`" in e for e in errors), errors


def test_baseline_and_fail_on_together_are_a_configuration_error(project, capsys):
    """`fail_on` is a baseline of 0 said another way. Both set is not a
    precedence question: one of the two numbers is a lie."""
    dial_project(project, fail_on='"unresolved-codes"',
                 baseline={"unresolved-codes": 3})
    errors, _ = dial_errors(capsys)
    assert any("both `baseline` and `fail_on`" in e for e in errors), errors


def test_enforcement_still_wins_over_a_conflicting_baseline(project, capsys):
    """The conflict is reported AND the class still fails — a baseline must not
    be able to soften a check the same file asked to enforce."""
    dial_project(project, fail_on='"unresolved-codes"',
                 baseline={"unresolved-codes": 3})
    errors, _ = dial_errors(capsys)
    assert any("failing: `fail_on`" in e for e in errors), errors


def test_baselines_are_per_class(project, capsys):
    """Holding one class to a number leaves the others reporting."""
    dial_project(project, baseline={"inert-status": 0})
    errors, err = dial_errors(capsys)
    assert "resolve to no document" in err


# ── foreign-temp-codes rides the same ladder (#309) ──────────────────────


def test_a_foreign_temp_code_is_a_class_of_its_own(project, capsys):
    """Warn-first like everything else (ADR-035), and separately named so a
    project can put it in `fail_on` — which is the case #309 makes for it:
    unlike a retired citation or an illustrative number, a temporary code
    nobody here mints has no legitimate reading, and the window in which the
    citation still resolves closes the moment the other branch merges."""
    dial_project(project)
    (project / "docs" / "notes.md").write_text(
        "Still leaning on ADR-012, and on ADR-tmpab12c.\n")
    errors, err = dial_errors(capsys)
    assert errors == []
    assert "ADR-tmpab12c is not minted here" in err
    assert "temporary code(s) no document here mints" in err


def test_foreign_temp_codes_is_promotable(project, capsys):
    dial_project(project, fail_on='"foreign-temp-codes"')
    (project / "docs" / "notes.md").write_text("Per ADR-tmpab12c.\n")
    errors, _ = dial_errors(capsys)
    assert any("not minted here" in e for e in errors)


# A `formerly:` list records the addresses a document used to have, so it can
# never name the document's own code. The way it comes to (dmarx/nucleation's
# pull request 757): a merge that rewrites temporary codes to their concrete
# ones across a branch also rewrites the `formerly:` entry that recorded the
# temporary code, leaving the document listing itself and its old address
# lost. Nothing else notices: the entry still parses, and an alias to oneself
# resolves.

def _with_formerly(path: Path, *codes: str) -> None:
    text = path.read_text()
    block = "formerly:\n" + "".join(f"- {c}\n" for c in codes)
    path.write_text(text.replace("status: ", block + "status: ", 1))


def test_a_formerly_list_naming_the_document_itself_is_reported(project):
    path = _scheme.decision(project, 1, "Active", title="A decision")
    _with_formerly(path, "ADR-001")
    errors = errors_for(project)
    assert len(errors) == 1
    assert "formerly" in errors[0] and "ADR-001" in errors[0]


def test_a_self_reference_beside_the_old_code_is_still_reported(project):
    """The half-damaged case: the temporary code survived beside the
    self-reference, which is still wrong and still names nothing it was."""
    path = _scheme.decision(project, 1, "Active", title="A decision")
    _with_formerly(path, "ADR-tmpabcde", "ADR-001")
    errors = errors_for(project)
    assert len(errors) == 1
    assert "ADR-001" in errors[0]


def test_a_formerly_list_of_past_codes_passes(project):
    path = _scheme.decision(project, 1, "Active", title="A decision")
    _with_formerly(path, "ADR-tmpabcde")
    assert errors_for(project) == []
