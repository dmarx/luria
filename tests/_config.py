# tests/_config.py
"""Compose a test config out of fragments.

Config was TOML, and TOML tables concatenate: a fixture built its document by
gluing a base and an extra table together with an f-string. YAML mappings do
not concatenate — two fragments both declaring `schemes:` is a duplicate key,
not a merge — so composition became structural instead of textual when the
config moved (ADR-098).

That is the better shape anyway: a test that says which keys it is adding is
saying something a reader can check, where `BASE + extra` said only that some
text arrived.
"""
from __future__ import annotations

import copy

import yaml


def _deep(into: dict, extra: dict) -> dict:
    for key, value in extra.items():
        if isinstance(value, dict) and isinstance(into.get(key), dict):
            _deep(into[key], value)
        else:
            into[key] = value
    return into


# What a record checks, as `luria init` and `luria upgrade check-bundles`
# write it (ADR-tmpuydai): luria builds no file set in, so a fixture that
# wants its sources linted says so. `merged` starts from this unless asked
# not to; a fixture about the bindings themselves passes `bindings=False`.
BINDINGS = {
    "checks": {
        "cited": ["unresolved-codes", "foreign-temp-codes",
                  "hand-written-urls"],
        "code": ["cited", "legacy-spellings", "split-codes"],
        "prose": ["code", "bare-references", "wikilinks", "broken-targets",
                  "anchors"],
    },
    "roles": {
        "sources": {"sources": True,
                    "paths": ["README.md", "CLAUDE.md", "AGENTS.md",
                              "CONTRIBUTING.md"],
                    "checks": "prose"},
    },
}


def code_role(*globs: str) -> dict:
    """A role for code that cites the record: what `code.globs` was."""
    return {"roles": {"code": {"paths": list(globs), "checks": "code"}}}


def merged(*parts: str | dict, bindings: bool = True) -> str:
    """One YAML document from several fragments, later parts winning."""
    out: dict = copy.deepcopy(BINDINGS) if bindings else {}
    for part in parts:
        if not part:
            continue
        # A dict fragment is copied: merging it by reference let one test's
        # extra keys leak into a module-level fragment the next test reused.
        loaded = (yaml.safe_load(part) if isinstance(part, str)
                  else copy.deepcopy(part))
        if loaded is None:
            continue
        if not isinstance(loaded, dict):
            raise TypeError(
                f"a config fragment has to be a mapping, not "
                f"{type(loaded).__name__}: {part!r}")
        _deep(out, loaded)
    return yaml.dump(out, sort_keys=False, allow_unicode=True, width=200)


def successor(prefix: str, field: str = "superseded_by",
              retires_on: str = "Superseded", active: str = "Active",
              targets: list[str] | None = None) -> dict:
    """The scheme fragment that declares retirement: the role, and the
    reference it points at with the statuses that demand and forbid it —
    the shape `luria init` writes. Merge it under `schemes.<PREFIX>`."""
    from luria.init import successor_reference
    words = (active, retires_on)
    return {"successor": field,
            "references": {field: successor_reference(
                targets or [prefix], active, retires_on, words)}}


# What a record declares for the pending report to select (ADR-167): luria
# knows no word that means undecided, so a fixture that wants documents
# pending says which statuses are. Merge PENDING at the top level and
# `undecided_status(vocabulary)` as a scheme's `fields.status`.
PENDING = {"pending": "undecided"}


def undecided_status(vocabulary: str = "statuses",
                     words: tuple[str, ...] = ("Proposed", "Deferred")) -> dict:
    return {"vocabulary": vocabulary,
            "groups": {"undecided": {"tags": list(words)}}}
