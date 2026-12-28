# luria/bindings.py
"""Which files each text check reads: the record's roles and the bundles
they name (ADR-tmpuydai).

A role names files (`paths:`, `sources: true`) and the bundles they get
(`checks:`); a bundle resolves to checks. A check reads every file of every
role whose bundles reach it, in the order the config declares the roles.
Nothing here is built in: a record that binds nothing has no text check,
and `luria lint` says so (`violations`) rather than passing over nothing.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from .config import current


def _role_files() -> dict[str, list[Path]]:
    from . import read_pass
    cfg = current()
    return read_pass.shared(("role_files", str(cfg.root)),
                            cfg.globbed_role_files, every_write=True)


# What `luria lint --checks/--role` narrowed this run to: (checks, role),
# either None for all. It narrows what the text checks report, never what
# the reference scan reads: a corpus missing files would make an
# acknowledgement in one of them look stale (ADR-tmpuydai).
_selection: tuple[frozenset[str] | None, str | None] = (None, None)


@contextmanager
def selected(checks: frozenset[str] | None = None,
             role: str | None = None) -> Iterator[None]:
    global _selection
    held, _selection = _selection, (checks, role)
    try:
        yield
    finally:
        _selection = held


def files(*checks: str, whole: bool = False) -> list[Path]:
    """Every file bound to any of `checks`, once each, in role order;
    within `luria lint --checks/--role` only the selected ones, unless
    `whole` (the reference scan's corpus)."""
    cfg = current()
    found = _role_files()
    wanted = set(checks)
    only, role = (None, None) if whole else _selection
    if only is not None:
        wanted &= only
    out: dict[Path, None] = {}
    for name in cfg.roles:
        if role is not None and name != role:
            continue
        if name in found and cfg.role_checks(name) & wanted:
            out.update(dict.fromkeys(found[name]))
    return list(out)


def bound(check: str) -> frozenset[Path]:
    """`files(check)` as a set, for a check filtering what it found."""
    return frozenset(files(check))


def named_files() -> list[Path]:
    """Every file any role names, with checks or without: what
    `concretize` renumbers, since a temporary code left in any of them
    would dangle."""
    out: dict[Path, None] = {}
    for paths in _role_files().values():
        out.update(dict.fromkeys(paths))
    return list(out)


def explain(path: Path) -> list[tuple[str, tuple[str, ...], frozenset[str]]]:
    """(role, its bundles, the checks they resolve to) for each role whose
    files include `path`."""
    cfg = current()
    path = path.resolve()
    found = _role_files()
    return [(name, cfg.roles[name].checks, cfg.role_checks(name))
            for name in cfg.roles
            if path in {p.resolve() for p in found.get(name, ())}]


def violations() -> list[str]:
    """What the loader cannot see without the tree: a record that binds no
    check, a role with checks whose files are none, and a role whose
    `paths:` name a generated page (ADR-180)."""
    cfg = current()
    if not cfg.bound_checks():
        return ["luria.yaml: no role names a bundle of checks, so no text "
                "check reads any file — declare bundles under `checks:` and "
                "name them in roles (`luria upgrade check-bundles` writes "
                "what luria checked before; ADR-tmpuydai)"]
    out = []
    found = _role_files()
    for name, role in cfg.roles.items():
        if role.checks and not found.get(name):
            out.append(f"luria.yaml: roles.{name} names checks but matches no "
                       f"file, so they read nothing — fix its paths or "
                       f"delete the role")
        generated = sorted(cfg.rel(p) for g in role.paths
                           for p in cfg.root.glob(g)
                           if p.is_file() and cfg.is_generated(p))
        for rel in generated:
            out.append(f"luria.yaml: roles.{name}: {rel} is a page luria or "
                       f"mantle writes, which luria does not read (ADR-180) "
                       f"— narrow the role's paths")
    return out
