#!/usr/bin/env python3
"""`luria upgrade` — carry a record across a version boundary (#181).

    luria upgrade                     # list them, with what each waits on
    luria upgrade relation-registry   # run one
    luria upgrade relation-registry --dry-run

**Every command in here is temporary by construction.** An upgrade exists to
move records that predate a change onto it, and once they have moved it is
dead code that still has to be read, tested and explained. `SUNSET` below
says, for each one, what has to be true before it is deleted — and `luria
lint` reports an upgrade this record no longer needs, so the question comes
up on its own rather than waiting to be remembered. That is the same posture
`stale-directives` takes: a guard that no longer guards anything is worse
than no guard, because it reads like one. An `optional` upgrade is not a
version boundary, so it is never reported as spent.

**A deleted upgrade is run from the luria that last shipped it.** 3.0
removed `yaml`, `statuses`, `explicit-relations` and `value-views`, whose
sunset was 1.0.0, along with the `retired-citations`, `retired-premises`
and `declared-meanings` upgrades 2.2.0 carried. A record that has not run
one installs the `2.2.x` branch (`pip install 'luria @ git+https://github.com/dmarx/luria@2.2.x'`), runs it
there, and comes back. That branch is 2.2.0 with a `retired-citations`
fix that no PyPI release carries; PyPI's 2.2.2 was built from `main` and
has none of these upgrades (docs/how-to/declared-meanings.md).

Nothing here goes through `config.load()`. The config an upgrade repairs is
the config the new version refuses to load, so a command that needed it
would be unrunnable in exactly the situation it exists for.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from .config import find_root


@dataclass(frozen=True)
class Upgrade:
    """One version boundary, and what has to be true before it is deleted.
    `pending(root)` says whether a record still has something for it to
    write; an `optional` upgrade has none, since no version makes a record
    take it, and is never reported as spent."""
    summary: str
    sunset: str
    optional: bool = False
    pending: Callable[[Path], bool] | None = None


SUNSET = {
    "publication": Upgrade(
        summary="bind in views.yaml each page luria wrote and no longer does "
                "(a scheme index, a value page, a chain or pattern page, a "
                "journal's books), and delete the keys that asked for them "
                "(ADR-171)",
        sunset="when every record luria knows of loads on 3.x: luria's own "
               "examples, nucleation (luria#487) and mantle's record.",
        pending=lambda root: __import__("luria.publication_upgrade",
                                        fromlist=["pending"]).pending(root),
    ),
    "check-bundles": Upgrade(
        summary="write the file sets luria read until this release as roles "
                "and the bundles of checks they name, and delete "
                "`code.globs` (ADR-tmpuydai)",
        sunset="when every record luria knows of binds its checks: luria's "
               "own examples, nucleation and mantle's record.",
        pending=lambda root: __import__("luria.bundles_upgrade",
                                        fromlist=["pending"]).pending(root),
    ),
    "docs-scan": Upgrade(
        summary="list each hand-written page under `paths.docs`, which luria "
                "no longer reads (ADR-180); writes nothing",
        sunset="when every record luria knows of loads on the release that "
               "retires `paths.docs`: a record upgrading to it still has a "
               "`docs/` to list, and the key's old value says where.",
        pending=lambda root: __import__("luria.docs_scan",
                                        fromlist=["pending"]).pending(root),
    ),
    "relation-registry": Upgrade(
        summary="declare each relation once under `relations:`, and each "
                "repeated field once under `fields:`, from the per-scheme "
                "declarations; writes only if the result loads to the same "
                "declarations (#423)",
        sunset="optional: per-scheme declarations still load, so this stays "
               "while a record wants to move and is not a version boundary.",
        optional=True,
    ),
}


def spent(root: Path) -> list[tuple[str, Upgrade]]:
    """The version-boundary upgrades with nothing left to write at `root`."""
    return [(name, up) for name, up in SUNSET.items()
            if not up.optional and up.pending and not up.pending(root)]


def run(name: str = "", *, dry_run: bool = False, root: str = "") -> None:
    """Write what a new version requires into a record that predates it.

    NAME is the upgrade to run; with none, the available ones are listed
    with what each is waiting on before it can be deleted."""
    where = Path(root).resolve() if root else find_root()
    if not name:
        print("temporary — each is deleted once every record has run it:\n")
        for key, up in SUNSET.items():
            print(f"  luria upgrade {key}\n      {up.summary}"
                  f"\n      remove when: {up.sunset}\n")
        print("An upgrade deleted from luria runs from the release that last "
              "shipped it; CHANGELOG.md's version sections name it.")
        return
    if name not in SUNSET:
        raise SystemExit(
            f"luria upgrade: no upgrade named {name!r} (have: "
            f"{', '.join(SUNSET) or 'none'}). An upgrade luria has deleted "
            f"runs from the luria that last shipped it — the `2.2.x` "
            f"branch for `yaml`, `statuses`, `explicit-relations`, "
            f"`value-views`, `retired-citations`, `retired-premises` and "
            f"`declared-meanings`: pip install 'luria @ git+https://github.com/dmarx/luria@2.2.x'")
    if name == "publication":
        from . import publication_upgrade
        return publication_upgrade.run(where, dry_run)
    if name == "check-bundles":
        from . import bundles_upgrade
        return bundles_upgrade.run(where, dry_run)
    if name == "docs-scan":
        from . import docs_scan
        return docs_scan.run(where, dry_run)
    if name == "relation-registry":
        from . import registry_migrate
        return registry_migrate.run(where, dry_run)


if __name__ == "__main__":
    import fire
    fire.Fire(run)
