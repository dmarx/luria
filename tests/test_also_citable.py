# tests/test_also_citable.py
"""`also_citable` names statuses besides `active` that a citation may lean on.

The citation check asked one question of a cited document: is its status the
scheme's `active` word? Anything else was retired, and every citation of it
wanted an `inactive-ok`. That conflates two things. A question that is
`Answered`, a lead that is `Done`, a reading that is `Skimmed` are not in force
the way an `Active` decision is, but nothing has replaced them and a citation
of one is sound. A record whose schemes end in states like these annotated
thousands of sound citations, and an excuse written for every citation stops
being read for the ones that need it.

`active` keeps its one meaning, in force; `also_citable` widens only what the
citation check accepts. `active` is implied and is not listed twice, and the
`retires_on` word can never be citable, since retired is what the check is
for.

Core no longer runs the citation check (ADR-167); the key is read by the
upgrade that declares the check as the record's own pattern, which is what
these tests pin, until P6 retires the key with the rest.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from _config import merged
from _scheme import decision

from luria import config, ref_status, retired_upgrade


def declare(project: Path, **scheme) -> None:
    (project / "luria.yaml").write_text(
        merged((project / "luria.yaml").read_text(),
               {"schemes": {"ADR": scheme}}))
    config.reset()


def cite(project: Path, body: str, name: str = "docs/notes.md") -> Path:
    path = project / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body)
    ref_status.forget_scan()
    return path


def flagged_codes() -> list[str]:
    """What the built-in check reported, which is what `luria upgrade
    retired-citations` writes the declared pattern to report."""
    ref_status.forget_scan()
    return sorted({code for _, code in retired_upgrade.legacy_rows()})


# ── what it lets through ─────────────────────────────────────────────────


def test_a_citable_status_is_not_flagged(project):
    declare(project, also_citable=["Deferred"])
    decision(project, 1, "Deferred")
    decision(project, 2, "Rejected")
    cite(project, "See `ADR-001` and `ADR-002`.\n")
    assert flagged_codes() == ["ADR-002"]


def test_without_the_key_every_status_but_active_is_flagged(project):
    """The default is unchanged: a record that declares nothing sees what it
    saw before."""
    decision(project, 1, "Deferred")
    cite(project, "See `ADR-001`.\n")
    assert flagged_codes() == ["ADR-001"]


def test_citable_is_not_active(project):
    """Only the citation check widens. A document whose status is merely
    citable is still not in force, so everything else that asks "in force?"
    keeps its answer."""
    declare(project, also_citable=["Deferred"])
    decision(project, 1, "Deferred")
    doc = ref_status.load_docs()["ADR-001"]
    assert doc.citable and not doc.active


# ── what it refuses ──────────────────────────────────────────────────────


@pytest.mark.parametrize("words, message", [
    (["Gone"], r"ADR\.also_citable: names 'Gone', which ADR's status "
               r"vocabulary does not hold"),
    (["Active"], r"ADR\.also_citable: names 'Active', which is ADR's "
                 r"`active` word"),
    (["Superseded"], r"ADR\.also_citable: names 'Superseded', which is "
                     r"ADR's `retires_on` word"),
])
def test_a_word_that_cannot_be_citable_is_refused(project, words, message):
    declare(project, also_citable=words)
    with pytest.raises(ValueError, match=message):
        config.current()


def test_a_bare_word_is_read_as_a_list(project):
    declare(project, also_citable="Deferred")
    assert config.current().schemes["ADR"].also_citable == ("Deferred",)
