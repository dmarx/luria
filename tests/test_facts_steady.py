# tests/test_facts_steady.py
"""`facts.steady()` reads the record once for a block that writes nothing
outside the process, and still sees a write made through `luria.writes`."""
from __future__ import annotations

import pytest

from _record import BASE, CLAIM_1, CLAIM_2, write
from luria import adr_index, config, facts, writes


@pytest.fixture
def record(_repo_root, tmp_path, monkeypatch):
    # After conftest's `_repo_root`, which points the config at this repo:
    # requested by name, so it cannot run second and undo this one.
    write(tmp_path, "luria.yaml", BASE)
    write(tmp_path, "record/claims.d/CLAIM-001.md", CLAIM_1)
    write(tmp_path, "record/claims.d/CLAIM-002.md", CLAIM_2)
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    adr_index.forget_documents()
    yield tmp_path
    config.reset()


def test_a_steady_block_fingerprints_once(record, monkeypatch):
    calls = []
    real = facts._fingerprint
    monkeypatch.setattr(facts, "_fingerprint",
                        lambda cfg: calls.append(1) or real(cfg))
    with facts.steady():
        facts.fingerprint()
        facts.fingerprint()
    facts.fingerprint()
    assert len(calls) == 2, "once inside the block, once after it"


def test_a_steady_block_still_sees_this_process_write(record, monkeypatch):
    """`steady` promises nothing *outside* the process moves. A write
    through `luria.writes` bumps the generation, which is in the stamp, so
    the facts are read again."""
    built = []
    real = facts.document_facts
    monkeypatch.setattr(facts, "document_facts",
                        lambda cfg, wanted: built.append(1) or real(cfg, wanted))
    with facts.steady():
        facts.facts()
        facts.facts()
        path = record / "record/claims.d/CLAIM-002.md"
        writes.write_text(path, path.read_text() + "\nMore.\n")
        facts.facts()
    # Each build reads the documents once per family (documents, values,
    # graph): two builds, not three.
    assert len(built) == 2 * 3
