# tests/test_view_groups.py
"""`docs(prefix, group={field: name})` in a view: a scheme's documents whose
field holds a word of a group the scheme declares (ADR-167, phase 1
of #448).

A group asks for what the record says a set of words means, so a template
need neither spell the words nor rely on luria knowing which one is in
force; `in_force=`, which asked for the scheme's one special word, is
refused.
"""
from __future__ import annotations

import pytest

from _config import merged
from luria import adr_index, config
from test_views import (BASE, CLAIM_1, CLAIM_2, VIEW, body_of, render,
                        write)

GROUPS = """
vocabularies:
  statuses:
    Active: in force
    Proposed: not yet decided
    Deferred: set aside
    Superseded: replaced
    Rejected: decided against
schemes:
  CLAIM:
    fields:
      status:
        vocabulary: statuses
        groups:
          settled: {tags: [Active, Superseded, Rejected]}
          pending: {tags: [Proposed, Deferred]}
"""


@pytest.fixture
def grouped(tmp_path, monkeypatch):
    write(tmp_path, "luria.yaml", merged(BASE, GROUPS, VIEW))
    write(tmp_path, "record/claims.d/CLAIM-001.md", CLAIM_1)   # Active
    write(tmp_path, "record/claims.d/CLAIM-002.md", CLAIM_2)   # Proposed
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    adr_index.forget_documents()
    yield tmp_path
    config.reset()


CODES = "|map(attribute='code')|join(',') }}"


def test_a_group_selects_the_documents_holding_its_words(grouped):
    text = render(grouped,
                  "{{ docs('CLAIM', group={'status': 'settled'}) " + CODES
                  + "|{{ docs('CLAIM', group={'status': 'pending'}) "
                  + CODES + "\n")
    assert body_of(text) == ("[CLAIM-001](record/claims.d/CLAIM-001.md)|"
                             "[CLAIM-002](record/claims.d/CLAIM-002.md)\n")


def test_a_group_combines_with_a_field_filter(grouped):
    text = render(grouped,
                  "{{ docs('CLAIM', group={'status': 'pending'},"
                  " role='thesis') " + CODES + ".\n")
    assert body_of(text).strip() == "."


def test_an_undeclared_group_is_refused_in_the_render(grouped):
    with pytest.raises(Exception) as caught:
        render(grouped, "{{ docs('CLAIM', group={'status': 'gone'}) }}\n")
    message = str(caught.value)
    assert "declares no group `gone` on `status`" in message
    assert "pending, settled" in message
