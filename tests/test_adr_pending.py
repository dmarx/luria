"""Undecided decisions, aged
([ADR-035](../record/decisions.d/ADR-035.md)).

Age is the whole point of this report, so the clock is injected: `--as-of` (and
the `today` argument these tests pass) keeps it from being a test that fails on
a Tuesday in November.
"""
import datetime as dt
import sys
from pathlib import Path

from _config import code_role, merged
from _scheme import decision

from luria import adr_pending as pending
from tests._publication import bind_documents  # noqa: E402

TODAY = dt.date(2026, 8, 3)


def row(number=1, status="Proposed", title="t", date=dt.date(2026, 1, 1),
        cites=0):
    return pending.Pending(f"ADR-{number:03d}", number, status, title, date, cites,
                           Path(f"ADR-{number:03d}.md"))


def test_only_open_statuses_are_pending(project):
    """The fixture's `undecided` group names `Proposed` and `Deferred` as the
    two "not decided" states. `Rejected` and `Superseded` are decisions."""
    for n, status in ((1, "Active"), (2, "Proposed"), (3, "Deferred"),
                      (4, "Rejected"), (5, "Superseded")):
        decision(project, n, status)
    assert {r.number for r in pending.pending()} == {2, 3}


def test_oldest_first_and_undated_last():
    rows = [row(1, date=dt.date(2026, 7, 1)), row(2, date=None),
            row(3, date=dt.date(2026, 1, 1))]
    ordered = sorted(rows, key=lambda r: (r.date is None, r.date, -r.cites))
    assert [r.number for r in ordered] == [3, 1, 2]


def test_age_and_staleness():
    r = row(date=dt.date(2026, 5, 5))
    assert r.age(TODAY) == 90
    assert r.is_stale(TODAY, 90) and not r.is_stale(TODAY, 91)


def test_undated_decision_is_reported_not_dropped():
    """A decision with no `date:` can't be aged — which is itself a finding, so
    it is listed with `?` rather than quietly skipped."""
    r = row(date=None)
    assert r.age(TODAY) is None and not r.is_stale(TODAY, 1)
    assert "?" in " ".join(pending.table([r], TODAY, 90))
    assert "1 undated" in pending.headline([r], TODAY, 90)


def test_headline_counts_are_real():
    rows = [row(1, date=dt.date(2025, 1, 1)), row(2, date=dt.date(2026, 8, 1))]
    line = pending.headline(rows, TODAY, 90)
    assert "2 undecided document(s)" in line
    assert f"oldest {(TODAY - dt.date(2025, 1, 1)).days} days" in line
    assert "1 over 90 days" in line


def test_empty_corpus_says_so():
    assert pending.headline([], TODAY, 90).endswith("every document is decided")
    assert pending.table([], TODAY, 90) == []


def test_citation_counts_come_from_the_reference_scan(project):
    """The second axis: an old proposal nothing cites is a stalled idea; one the
    codebase cites everywhere is a decision already made in code."""
    decision(project, 2, "Proposed")
    (project / "notes.md").write_text("we follow ADR-002 here\n")
    path = project / "luria.yaml"
    path.write_text(merged(path.read_text(), code_role("notes.md")))
    from luria import config
    config.reset()
    r, = pending.pending()
    assert r.cites == 1


def test_report_never_fails_the_build():
    assert pending.run(as_of=TODAY.isoformat()) is None


def test_every_scheme_is_covered(project):
    """A `Proposed` principle is an open question exactly as a decision is, and
    a report covering one scheme goes blind the day a second is configured."""
    from _scheme import decision
    (project / "luria.yaml").write_text(
        merged("""
        issue_url: https://example.test/issues/{n}
        pending: undecided
        vocabularies:
          statuses: {Active: {}, Proposed: {}, Deferred: {}}
        schemes:
          ADR:
            dir: docs/decisions
            fields:
              status:
                vocabulary: statuses
                groups: {undecided: {tags: [Proposed]}}
          VP:
            dir: docs/values
            render: document
            output: docs/values.md
            fields:
              status:
                vocabulary: statuses
                groups: {undecided: {tags: [Deferred]}}
        """))
    bind_documents(project)
    from luria import config
    config.reset()
    decision(project, 1, "Proposed", "An open decision")
    values = project / "docs" / "values"
    values.mkdir(parents=True, exist_ok=True)
    (values / "VP-002.md").write_text(
        "---\nstatus: Deferred\ntitle: 'An open value'\ntags:\n- record\n"
        "date: '2026-01-01'\n---\n\n# VP-002: An open value\n")

    assert {r.code for r in pending.pending()} == {"ADR-001", "VP-002"}
