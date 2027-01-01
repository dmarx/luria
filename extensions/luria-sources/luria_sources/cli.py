# extensions/luria-sources/luria_sources/cli.py
"""`luria-sources resolve [REMOTE-OR-KEY ...]`: ask each identifier's
metadata host what it is, and record the answer in `remotes.lock.json`."""
from __future__ import annotations

import sys

import fire

from luria.config import current

from .settings import NAME


def resolve(*only: str) -> None:
    """Record what each identifier's title is. Narrow it with remote prefixes
    (`ARXIV`) or keys (`ARXIV/2305.10755`)."""
    from .check import resolve as run, state
    cfg = current()
    if NAME not in cfg.extensions:
        # No silent refusal: a record that never named the extension has no
        # recipes, and an empty run would read like a clean one.
        print(f"luria-sources: luria.yaml does not name `extensions.{NAME}`, "
              "so there is nothing to resolve", file=sys.stderr)
        sys.exit(1)
    problems = run(tuple(o.upper() for o in only))
    print(f"luria-sources resolve: {len(state())} identifier(s) recorded in "
          f"{cfg.rel(cfg.remotes_lock)}")
    for line in problems:
        print(f"  unresolved: {line}", file=sys.stderr)


def main() -> None:
    fire.Fire({"resolve": resolve})
