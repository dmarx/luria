#!/usr/bin/env python3
"""A number about the record, rendered as a badge in the README.

This is a library: `luria index` rewrites the region with everything else and
`luria lint` checks it. The `luria badges` command was retired (ADR-030) —
its normal use had become printing a warning that `luria index` is what you
meant (ADR-029). The module still runs standalone:

    python -m luria.badges            # print the markdown
    python -m luria.badges --write    # rewrite the region in README.md
    python -m luria.badges --check    # exit 1 if that region is stale

The count is a question a reader of the repository front page should be able
to answer without cloning it:

  **needs decision**  — documents that are `Proposed` or `Deferred`, across
                        every configured scheme. An open question stated is
                        fine; an open question nobody can see is how a decision
                        gets made in code and never written down.

A second badge once counted documents not in force that were cited without
an acknowledgement. Which citations are findings is a record's own reported
pattern to say now (ADR-167), so core has no such count to show.

Derived, not hand-written (ADR-018). The numbers are computed from frontmatter
and baked into static shields.io URLs, which `luria index` rewrites and
`luria lint` checks — so a badge cannot quietly disagree with the record it
describes, and reading it costs a reader no network round-trip to a service
that would need this repository's data anyway.

Only local schemes are counted. A remote's *status* is not knowable from a URL,
and fetching every foreign document to find out would make a documentation
badge depend on someone else's uptime — the same argument that keeps
`luria remotes --check` out of the lint.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from . import adr_pending, ci, readme as readme_mod
from .config import current
from . import writes

# The region's own machinery lives in `readme.py`, shared with every other
# marked region; these names stay because callers and tests address them here.
OPEN, CLOSE = readme_mod.markers("badges")

# The number is not a failure, so it never goes red. Green when nothing is
# outstanding, amber when something is — "look at this", not "you broke it".
GOOD, ATTENTION = "brightgreen", "orange"


def counts() -> int:
    """Documents that need a decision, across every local scheme. (A second
    badge counted retired documents cited; which citations are findings is
    a reported pattern's to say now — ADR-167.)"""
    return len(adr_pending.pending())


def badge(label: str, value: int, target: str | None) -> str:
    colour = GOOD if value == 0 else ATTENTION
    text = f"{label.replace(' ', '%20')}-{value}-{colour}"
    image = f"![{label}: {value}](https://img.shields.io/badge/{text})"
    return f"[{image}]({target})" if target else image


# The views.yaml `files:` binding whose page explains the count. luria
# writes no report since 3.0 (ADR-171); a record that binds one under this
# name gets a badge that lands on it, and one that binds none gets the
# number alone rather than a link to a page nothing writes.
PENDING_BINDING = "pending-decisions"


def report_link(binding: str) -> str | None:
    """Where a badge points: the page the publication binds as `binding`
    (#35), relative to the README, or None when it binds none.

    Read from the publication rather than restated — a default that spells
    out a configured path is a projection, and projections drift
    ([DP-3](../docs/design-principles.md#dp-3))."""
    cfg = current()
    for path, name in cfg.published.items():
        if name == binding:
            return cfg.rel(path)
    return None


def _inner() -> str:
    """The badges themselves, without the markers around them."""
    return badge("needs decision", counts(), report_link(PENDING_BINDING))


def region() -> str:
    return "\n".join([OPEN, _inner(), CLOSE])


def rewrite(text: str) -> str:
    """The README with its badge region refreshed.

    Returns the text unchanged when there is no region — a project that hasn\'t
    opted in isn\'t nagged, and `--write` says so rather than silently doing
    nothing (DP-1)."""
    return readme_mod.rewrite(text, "badges", _inner())


def readme() -> Path:
    return readme_mod.path()


def run(write: bool = False, check: bool = False) -> None:
    """Print the badge markdown; --write rewrites the README region,
    --check exits 1 when it is stale. `luria index` does this in normal use."""
    path = readme()
    if not write and not check:
        print(region())
        # Printing is the whole job here, but as a CI `- run:` step it is
        # indistinguishable from a write that landed — which is how an
        # adopter came to have a badges step in a workflow doing nothing
        # (ADR-029). Said on stderr so a `> file` redirect stays clean.
        print("luria badges: printed only — `--write` rewrites the region in "
              f"{current().rel(readme())}, `--check` fails when it is stale. "
              "In normal use `luria index` writes it with everything else.",
              file=sys.stderr)
        return

    if not path.exists() or OPEN not in path.read_text(encoding="utf-8"):
        print(f"luria badges: no {OPEN} region in "
              f"{current().rel(path)} — add one where the badges belong:\n\n"
              f"  {OPEN}\n  {CLOSE}\n", file=sys.stderr)
        return

    text = path.read_text(encoding="utf-8")
    fresh = rewrite(text)
    if check:
        if fresh != text:
            print(f"{current().rel(path)}: badge counts are stale — "
                  f"{ci.regenerate_remedy()}", file=sys.stderr)
            raise SystemExit(1)
        print("luria badges: current")
        return
    writes.write_text(path, fresh)
    print(f"badges: needs decision {counts()}")


if __name__ == "__main__":
    import fire
    fire.Fire(run)
