# luria/fact_cache.py
"""Per-file facts, kept between runs and keyed by content (ADR-162).

    refs = fact_cache.memo("refs", path, text, lambda t: find_refs(t, path))

A *fact* is what a pure function of one file's path and text returns under
one configuration: the code-shaped spans it holds, its directives, the
candidates a repair would rewrite. Nothing that depends on another file is a
fact. Whether a code resolves, whether a directive excuses anything, is
worked out from the facts on every run, and that work is cheap. The scan that
produces a fact is not: on a large record, re-scanning prose that has not
changed was most of a lint.

The key is `(kind, path, digest of the text)`, inside a namespace made of
luria's own source, the config text the record was loaded from, and the
root. A changed file, config or luria is a different key, so a fact cannot be
served past the edit that invalidates it. This is the difference from the
run-scoped caches keyed on mtime that ADR-092 required: a content key
cannot outlive the content. The root is in the namespace because a fact can
carry an absolute path (a `Directive` does).

Facts live in `.luria/cache/scan.sqlite` under the record's root, one row per
`(kind, path)`, so the file holds one generation and does not grow with
history. It is a view of the sources, never one (DP-002): `.luria/` holds a
`.gitignore` of its own, so git ignores it in any record, and it is safe to
delete. A value is a pickle, written and read only by this
module, so the directory must be no more writable than the checkout.

Only markdown is cached. A code file's directives can depend on whether a
tree-sitter grammar is installed, and fetched (`luria.syntax`), which is not
a fact of the file; markdown never consults one.

`LURIA_NO_CACHE=1` computes every fact and touches no file: what a cached
run says must be exactly what this says.
"""
from __future__ import annotations

import atexit
import functools
import hashlib
import os
import pickle
import sqlite3
import sys
import threading
from pathlib import Path
from typing import Callable, TypeVar

from . import writes
from .config import current

T = TypeVar("T")

CACHE_DIR = Path(".luria") / "cache"
DB_NAME = "scan.sqlite"
# Pending writes are flushed in batches, and at exit.
_FLUSH_AT = 2000

_lock = threading.RLock()
_MISS = object()
# namespace-qualified key → value, for this process.
_memory: dict[tuple[str, str, str, str], object] = {}
# root → open connection, or None once opening it failed.
_dbs: dict[Path, sqlite3.Connection | None] = {}
# root → rows waiting to be written.
_pending: dict[Path, list[tuple[str, str, str, str, bytes]]] = {}


def enabled() -> bool:
    return os.environ.get("LURIA_NO_CACHE", "") in ("", "0")


@functools.lru_cache(maxsize=1)
def _luria_digest() -> str:
    """Every file of the installed package: a fact computed by other code is
    a different fact. Read once per process, in a few milliseconds."""
    h = hashlib.blake2b(digest_size=16)
    package = Path(__file__).resolve().parent
    for path in sorted(package.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts:
            h.update(str(path.relative_to(package)).encode())
            h.update(path.read_bytes())
    return h.hexdigest()


def _digest(text: str) -> str:
    return hashlib.blake2b(text.encode("utf-8", "surrogatepass"),
                           digest_size=16).hexdigest()


def _db(root: Path) -> sqlite3.Connection | None:
    if root in _dbs:
        return _dbs[root]
    conn = None
    try:
        where = root / CACHE_DIR
        where.mkdir(parents=True, exist_ok=True)
        # The directory ignores itself, so no record has to remember to: CI
        # runs `git add -A` after a repair, and would commit it otherwise.
        ignore = where.parent / ".gitignore"
        if not ignore.exists():
            writes.write_text(
                ignore, "# Written by luria: a cache, never a source.\n*\n")
        conn = sqlite3.connect(where / DB_NAME, check_same_thread=False,
                               isolation_level=None)
        conn.execute("pragma journal_mode=wal")
        conn.execute("create table if not exists facts ("
                     "kind text, path text, namespace text, digest text, "
                     "value blob, primary key (kind, path))")
    except (OSError, sqlite3.Error) as err:
        print(f"luria: the fact cache under {root / CACHE_DIR} cannot be "
              f"used ({err}); every file is scanned this run",
              file=sys.stderr)
        conn = None
    _dbs[root] = conn
    return conn


# (root, path) → the path as stored: relative to the root where it can be.
# Resolved once per process; `Path.resolve` makes system calls, and a lint
# asks for tens of thousands of facts.
_rel_paths: dict[tuple[Path, Path], str] = {}
# stored path → (length, Python's hash of the text, digest). Python caches a
# string's hash on the object, so a text asked about again — every directive
# lookup on one file — is not hashed again; new text is digested afresh.
_digests: dict[str, tuple[int, int, str]] = {}


@functools.lru_cache(maxsize=None)
def _resolved(root: Path) -> Path:
    return root.resolve()


def _rel(root: Path, path: Path) -> str:
    key = (root, path)
    rel = _rel_paths.get(key)
    if rel is None:
        resolved, base = Path(path).resolve(), _resolved(root)
        try:
            rel = str(resolved.relative_to(base))
        except ValueError:
            rel = str(resolved)
        _rel_paths[key] = rel
    return rel


def _text_digest(rel: str, text: str) -> str:
    fingerprint = (len(text), hash(text))
    known = _digests.get(rel)
    if known is not None and known[:2] == fingerprint:
        return known[2]
    digest = _digest(text)
    _digests[rel] = (*fingerprint, digest)
    return digest


def memo(kind: str, path: Path, text: str,
         compute: Callable[[str], T]) -> T:
    """`compute(text)`, from the cache when this file's text, the config and
    luria are unchanged since it was last computed. `compute` must read
    nothing but `text`, `path` and the config: that is what makes its result
    a fact. The value returned may be shared, so callers must not mutate it."""
    if not enabled() or Path(path).suffix != ".md":
        return compute(text)
    cfg = current()
    root = cfg.root
    rel = _rel(root, path)
    namespace = f"{_luria_digest()}:{cfg.source_digest}:{_resolved(root)}"
    digest = _text_digest(rel, text)
    key = (namespace, kind, rel, digest)
    hit = _memory.get(key, _MISS)
    if hit is not _MISS:
        return hit  # type: ignore[return-value]
    root = _resolved(root)
    with _lock:
        if key in _memory:
            return _memory[key]  # type: ignore[return-value]
        conn = _db(root)
        if conn is not None:
            row = conn.execute(
                "select value from facts where kind=? and path=? "
                "and namespace=? and digest=?",
                (kind, rel, namespace, digest)).fetchone()
            if row is not None:
                try:
                    value = pickle.loads(row[0])
                except Exception:
                    value = None   # unreadable: recompute and overwrite
                else:
                    _memory[key] = value
                    return value
    value = compute(text)
    with _lock:
        _memory[key] = value
        if _db(root) is not None:
            pending = _pending.setdefault(root, [])
            pending.append((kind, rel, namespace, digest,
                            pickle.dumps(value, pickle.HIGHEST_PROTOCOL)))
            if len(pending) >= _FLUSH_AT:
                _flush(root)
    return value


def corpus_memo(kind: str, label: str, inputs: str,
                compute: Callable[[], T]) -> T:
    """`compute()`, from the cache when `inputs` — a digest the caller
    builds from everything the value reads — is unchanged since it was last
    computed, in this process or an earlier one.

    For whole-record work two commands both do: the reference scan, a
    clingo solve. One row per `(kind, label)`, so the file holds the latest
    generation of each. As with `memo`, the namespace adds luria's source,
    the config and the root, and the value may be shared, so callers must
    not mutate it."""
    # Only under a config already loaded. Asking for one would load
    # whatever record the working directory holds, for a caller — a solve
    # over facts it built itself — that never needed one (as `writes`).
    if not enabled() or current.cache_info().currsize == 0:
        return compute()
    cfg = current()
    root = _resolved(cfg.root)
    namespace = f"{_luria_digest()}:{cfg.source_digest}:{root}"
    key = (namespace, kind, label, inputs)
    hit = _memory.get(key, _MISS)
    if hit is not _MISS:
        return hit  # type: ignore[return-value]
    with _lock:
        conn = _db(root)
        if conn is not None:
            row = conn.execute(
                "select value from facts where kind=? and path=? "
                "and namespace=? and digest=?",
                (kind, label, namespace, inputs)).fetchone()
            if row is not None:
                try:
                    value = pickle.loads(row[0])
                except Exception:
                    pass   # unreadable: recompute and overwrite
                else:
                    _memory[key] = value
                    return value
    value = compute()
    with _lock:
        _memory[key] = value
        if _db(root) is not None:
            _pending.setdefault(root, []).append(
                (kind, label, namespace, inputs,
                 pickle.dumps(value, pickle.HIGHEST_PROTOCOL)))
    return value


def digest_of(*parts: str) -> str:
    """One digest over several texts, each length-prefixed so no two
    different sequences of parts can collide by concatenation."""
    h = hashlib.blake2b(digest_size=16)
    for part in parts:
        data = part.encode("utf-8", "surrogatepass")
        h.update(len(data).to_bytes(8, "little"))
        h.update(data)
    return h.hexdigest()


def _flush(root: Path) -> None:
    rows = _pending.pop(root, [])
    conn = _dbs.get(root)
    if not rows or conn is None:
        return
    try:
        conn.execute("begin")
        conn.executemany("insert or replace into facts values (?, ?, ?, ?, ?)",
                         rows)
        conn.execute("commit")
    except sqlite3.Error as err:
        print(f"luria: could not write the fact cache ({err})",
              file=sys.stderr)


def flush() -> None:
    """Write every pending fact. Runs at exit; tests call it to stand in for
    the end of a process."""
    with _lock:
        for root in list(_pending):
            _flush(root)


def forget() -> None:
    """Flush, close and drop everything held in memory, as a new process
    would start."""
    with _lock:
        flush()
        for conn in _dbs.values():
            if conn is not None:
                conn.close()
        _dbs.clear()
        _memory.clear()
        _rel_paths.clear()
        _digests.clear()
        _resolved.cache_clear()


atexit.register(flush)
