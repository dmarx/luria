# luria/read_pass.py
"""A pass: a stretch of one process that reads the record and writes none
of it, so what one reader loaded is what the next would load.

`luria lint` and `luria index` read every scheme many times over — each
check, report and view page loaded the schemes it needed for itself, 178
loads and 194,000 document objects for one lint of nucleation. Inside a
pass a scheme is loaded once (`adr_index.load_scheme`) and a document is
built once (`adr_index.document`); outside one, every call loads afresh,
as it always did.

What a pass shares is keyed on `writes.generation()` as well, so a write
this process makes to a document inside the block is still seen — the
promise `facts.steady` makes, and the pass holds that too. Nests: only the
outermost block starts and ends it. The render pool reads from several
threads at once, so a build happens under a lock — re-entrant, because
building a document can load another scheme.
"""
from __future__ import annotations

import contextlib
import threading
from collections.abc import Callable
from typing import Any

_PASS: dict | None = None
_lock = threading.RLock()


@contextlib.contextmanager
def one_pass():
    """Share what is read across the block; see the module docstring."""
    from .facts import steady
    global _PASS
    with _lock:
        outer = _PASS is not None
        if not outer:
            _PASS = {}
    try:
        with steady():
            yield
    finally:
        if not outer:
            with _lock:
                _PASS = None


def active() -> bool:
    return _PASS is not None


def shared(key: tuple, build: Callable[[], Any], every_write: bool = False) -> Any:
    """`build()`'s value, once per pass and write generation for `key`;
    built fresh on every call outside a pass. `every_write` keys it on every
    write this process makes, not only a scheme document's: for what lists
    or stats the whole corpus (`doc_refs.doc_files`, `ref_status`)."""
    from . import writes
    held = _PASS
    if held is None:
        return build()
    key = (("w", writes.count()) if every_write else writes.generation(), *key)
    with _lock:
        if key not in held:
            held[key] = build()
        return held[key]


def offer(key: tuple, value: Any) -> None:
    """Hold `value` for `key` unless something already is: a document its
    scheme's load built answers a later lookup of that document."""
    from . import writes
    held = _PASS
    if held is not None:
        with _lock:
            held.setdefault((writes.generation(), *key), value)
