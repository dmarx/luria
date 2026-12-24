# tests/_record.py
"""A small record of claims for tests that need one: its config and two
documents, shared so each test file does not grow its own copy.

<!-- unresolved-ok-block: CLAIM-001, CLAIM-002 — fixture codes, not this record's -->
"""

from __future__ import annotations

from pathlib import Path


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


BASE = """
issue_url: https://example.test/issues/{n}
vocabularies:
  topics:
    label: Topics
    terms:
      alpha: {label: Alpha, blurb: the first}
      beta: {label: Beta, blurb: the second}
  voices:
    terms:
      thesis: {blurb: the record's own}
      objection: {blurb: against it}
schemes:
  CLAIM:
    dir: record/claims.d
    axis: tags
    fields:
      tags:
        vocabulary: topics
        many: true
      role:
        vocabulary: voices
        default: thesis
      warrant:
        required_when: {status: [Active]}
    references:
      rests_on:
        scheme: CLAIM
        many: true
        required: false
"""

CLAIM_1 = """---
status: Active
title: 'Constraints bind conduct'
version: 1
tags:
- alpha
date: '2026-01-01'
warrant: interpretive
rests_on:
- CLAIM-002
summary: Rests on [CLAIM-002](CLAIM-002.md).
---

# CLAIM-001: Constraints bind conduct

Intro paragraph, citing [CLAIM-002](CLAIM-002.md).

## The inference

From the case to the rule.

### A detail

Still part of the inference.

## Critical questions

Not for the reader.
"""

CLAIM_2 = """---
status: Proposed
status_note: pending a second case
title: 'Authority is separate'
version: 2
tags:
- beta
- alpha
date: '2026-01-02'
role: objection
---

# CLAIM-002: Authority is separate

Body two.
"""
