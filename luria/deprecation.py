# luria/deprecation.py
"""Saying that a command is deprecated, once per run.

luria renders no views (LU-ADR-171): each renderer keeps working through 3.x
and says, once in a run however often it is reached, what replaces it in
mantle. On stderr, so nothing a check compares changes."""
import sys

_said: set[str] = set()


def warn(what: str, instead: str) -> None:
    """Say once per run that `what` is deprecated, and `instead` replaces it."""
    if what in _said:
        return
    _said.add(what)
    print(f"luria: {what} is deprecated (LU-ADR-171): {instead}.", file=sys.stderr)


def reset() -> None:
    """Forget what was said, for a test."""
    _said.clear()
