# luria/extensions.py
"""Components a record opts into, loaded by name (ADR-tmplgpbp).

Core luria answers from the record and the committed lockfile, and never
asks a third party what something is. A check that does have to ask, like
the arXiv and Crossref title check that now ships as `luria-sources`, lives in
its own package. A record turns it on by naming it:

    extensions:
      sources:
        network: auto

The key is an entry-point name in the `luria.extensions` group, and the
mapping under it is the extension's own settings, which core does not read.
A package becomes an extension by exposing a module with two names:

    CLASSES: tuple[str, ...]          # the finding classes it reports
    def lint(settings: dict) -> Report

Its classes then behave like core's. They are reported, `fail_on`,
`baseline` and `mute` may name them, and its stale directives join
`stale-directives`. Installing a package turns nothing on, because the
configuration says what the record is (DP-019). A record that names an
extension nothing provides is an error, not a skip: the check it asked for
did not run, and silence would read as a pass (DP-001).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from importlib import metadata
from types import ModuleType

from .config import current

GROUP = "luria.extensions"


@dataclass(frozen=True)
class Report:
    """What one extension found in one lint run."""
    # (class, headline, detail lines), the shape of every status section.
    sections: list[tuple[str, str, list[str]]] = field(default_factory=list)
    # Its acknowledgement directives that no longer acknowledge anything.
    stale: list[str] = field(default_factory=list)
    # Classes that fail without `fail_on`, each with the setting that made
    # it so, which is what the failure message names.
    required: dict[str, str] = field(default_factory=dict)


def _installed() -> dict:
    """Entry-point name → a loader for it. Its own function so a test can
    stand a module in without installing a package."""
    return {ep.name: ep.load for ep in metadata.entry_points(group=GROUP)}


# One answer per loaded config: the lint asks for classes, sections and
# requirements separately, and an extension's run may cost a network round
# trip, so it must not run once per question.
_memo: dict[int, tuple[object, list, list[str], list[Report] | None]] = {}


def reset() -> None:
    _memo.clear()


def _state() -> tuple[list, list[str]]:
    cfg = current()
    held = _memo.get(id(cfg))
    if held is not None and held[0] is cfg:
        return held[1], held[2]
    loaded: list[tuple[str, ModuleType, dict]] = []
    missing: list[str] = []
    table = _installed()
    for name, settings in cfg.extensions.items():
        if name not in table:
            have = ", ".join(sorted(table)) or "none"
            missing.append(
                f"luria.yaml: `extensions.{name}` names an extension no "
                f"installed package provides (installed: {have}). Install "
                "the package that ships it, or remove the key")
            continue
        loaded.append((name, table[name](), settings))
    _memo[id(cfg)] = (cfg, loaded, missing, None)
    return loaded, missing


def active() -> list[tuple[str, ModuleType, dict]]:
    """(name, module, settings) for every extension this record names and
    this environment provides."""
    return _state()[0]


def missing() -> list[str]:
    """One error line per extension the record names that is not installed."""
    return _state()[1]


def classes() -> tuple[str, ...]:
    return tuple(c for _, module, _ in active()
                 for c in getattr(module, "CLASSES", ()))


def reports() -> list[Report]:
    """Each active extension's findings, computed once per loaded config."""
    loaded, _ = _state()
    cfg = current()
    held = _memo[id(cfg)]
    if held[3] is None:
        _memo[id(cfg)] = (*held[:3], [module.lint(dict(settings))
                                      for _, module, settings in loaded])
    return _memo[id(cfg)][3]
