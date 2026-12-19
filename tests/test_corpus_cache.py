# tests/test_corpus_cache.py
"""Whole-record results kept between processes, keyed by every input.

Rendering and linting are two processes (ADR-166), and each did the
same whole-record work: on nucleation the reference scan and the clingo
solves were rebuilt by `luria index --verify` and again by `luria lint`.
Both are pure functions of inputs that can be named exactly:

- a solve, of its program text and its facts;
- the scan, of every scanned file's and every scheme document's path and
  text, the config and luria (the cache's namespace), and the day, which
  decides whether a directive has expired.

So each is kept in the fact cache under a digest of those inputs, and the
second process reads what the first computed.
"""
import datetime as dt
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from luria import config, fact_cache, logic, ref_status  # noqa: E402
from luria.facts import Fact  # noqa: E402

RULES = "big(X) :- n(X), X > 1.\n#show big/1.\n"


@pytest.fixture
def cached(project, monkeypatch):
    monkeypatch.delenv("LURIA_NO_CACHE", raising=False)
    fact_cache.forget()
    ref_status.forget_scan()
    config.current()        # a command runs under its record's config
    yield project
    fact_cache.forget()


def _new_process():
    """What a second command starts with: nothing in memory."""
    fact_cache.forget()
    ref_status.forget_scan()


def _count(monkeypatch, module, name) -> list:
    calls = []
    real = getattr(module, name)
    monkeypatch.setattr(module, name,
                        lambda *a, **k: calls.append(1) or real(*a, **k))
    return calls


def _doc(root: Path, number: int, status: str = "Active",
         body: str = "Body.") -> Path:
    path = root / "record" / "decisions.d" / f"ADR-{number:03d}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"---\nstatus: {status}\ntitle: 'Decision {number}'\ntags:\n- t\n"
        f"date: '2026-01-01'\n---\n\n# ADR-{number:03d}: Decision {number}\n\n"
        f"{body}\n", encoding="utf-8")
    return path


# --- solves -----------------------------------------------------------------

def test_a_solve_is_served_to_the_next_process(cached, monkeypatch):
    facts = [Fact("n", (1,)), Fact("n", (2,))]
    first = logic.solve([RULES], facts)
    _new_process()
    ground = _count(monkeypatch, logic, "_ground_and_solve")
    assert logic.solve([RULES], facts) == first == {"big": {(2,)}}
    assert ground == []


def test_other_facts_are_solved_afresh(cached, monkeypatch):
    logic.solve([RULES], [Fact("n", (2,))])
    _new_process()
    ground = _count(monkeypatch, logic, "_ground_and_solve")
    assert logic.solve([RULES], [Fact("n", (3,))]) == {"big": {(3,)}}
    assert ground == [1]


def test_another_program_is_solved_afresh(cached, monkeypatch):
    facts = [Fact("n", (2,))]
    logic.solve([RULES], facts)
    ground = _count(monkeypatch, logic, "_ground_and_solve")
    other = RULES.replace("X > 1", "X > 5")
    assert logic.solve([other], facts) == {}
    assert ground == [1]


def test_switched_off_every_solve_runs(cached, monkeypatch):
    monkeypatch.setenv("LURIA_NO_CACHE", "1")
    facts = [Fact("n", (2,))]
    ground = _count(monkeypatch, logic, "_ground_and_solve")
    logic.solve([RULES], facts)
    logic.solve([RULES], facts)
    assert ground == [1, 1]


# --- the reference scan -------------------------------------------------------

def test_a_scan_is_served_to_the_next_process(cached, monkeypatch):
    _doc(cached, 1)
    _doc(cached, 2, body="Cites ADR-001 and ADR-009.")
    first = ref_status.scan()
    _new_process()
    scans = _count(monkeypatch, ref_status, "_scan")
    second = ref_status.scan()
    assert scans == []
    assert sorted(second.cited) == sorted(first.cited) == ["ADR-001"]
    assert sorted(second.dangling) == ["ADR-009"]


# pattern-ok-block: retired-citations ADR-007 — a fixture code: in the test's tree it names no document
def test_a_changed_file_is_scanned_afresh(cached, monkeypatch):
    _doc(cached, 1)
    path = _doc(cached, 2, body="Cites ADR-001.")
    ref_status.scan()
    _new_process()
    path.write_text(path.read_text().replace("ADR-001", "ADR-007"))
    assert sorted(ref_status.scan().dangling) == ["ADR-007"]


def test_a_cited_document_changing_status_is_seen(cached):
    """The citing file did not change; the document it names did. That is
    the hop the scan's key has to cover."""
    cited = _doc(cached, 1)
    _doc(cached, 2, body="Cites ADR-001.")
    docs = ref_status.load_docs()
    assert docs["ADR-001"].citable
    ref_status.scan()
    _new_process()
    cited.write_text(cited.read_text().replace("status: Active",
                                               "status: Rejected"))
    config.reset()
    assert not ref_status.load_docs()["ADR-001"].citable
    scan = ref_status.scan()
    assert scan.cited["ADR-001"], "still cited"
    from luria import retired_upgrade
    assert ("ADR-002", "ADR-001") in retired_upgrade.legacy_rows(), \
        "and now a retired citation"


def test_another_day_is_scanned_afresh(cached, monkeypatch):
    """A directive's `until:` expires with the calendar, not the file."""
    _doc(cached, 1)
    ref_status.scan()
    _new_process()
    scans = _count(monkeypatch, ref_status, "_scan")
    monkeypatch.setattr(ref_status, "_today", lambda: dt.date(2099, 1, 1))
    ref_status.scan()
    assert scans == [1]


def test_a_solve_with_no_record_loaded_loads_none(monkeypatch):
    """A solve over facts its caller built needs no record, and asking for
    a config would load whatever the working directory holds."""
    monkeypatch.delenv("LURIA_NO_CACHE", raising=False)
    config.reset()
    assert logic.solve([RULES], [Fact("n", (2,))]) == {"big": {(2,)}}
    assert config.current.cache_info().currsize == 0
