# extensions/luria-sources/luria_sources/check.py
"""Does a document's identifier name the document's subject? (#166)

`unresolved-codes` asks whether a reference points *somewhere*. Nothing in
core asks whether it points *where it says*, and the gap is not theoretical:
53 of 139 `arxiv:` identifiers in one record resolved to real papers on
unrelated subjects and stayed green for two years. The check is a title
comparison against what the identifier's metadata host serves.

The answers live in the committed `remotes.lock.json`, under `titles`, so
CI, a train and a laptop answer the same way and the answer is reviewable in
a diff. `luria-sources resolve` is the one writer of that section, run where
merges serialize (ADR-112). The lint reads it, and under `network: auto` it
also asks about what the lockfile has no answer for.

Which fields hold identifiers: a frontmatter key equal to a recipe's remote
prefix, lowercased, so `arxiv:` belongs to the `ARXIV` recipe.
"""
from __future__ import annotations

import random
import time
from dataclasses import dataclass
from pathlib import Path

from luria import adr_index, directives, remotes
from luria.config import current

from .ask import CHECKPOINT_EVERY, COURTESY, PATIENCE, _REFUSING, ask
from .settings import current_settings
from .titles import normalize

SOURCE_OK = "source-ok"
SECTION = "titles"          # this package's section of remotes.lock.json


@dataclass(frozen=True)
class Identifier:
    path: Path
    code: str
    remote: str          # the remote's prefix, e.g. "ARXIV"
    uid: str             # the identifier itself, e.g. "2502.11089"
    recorded: str        # the document's own `title:`
    line: int            # where the identifier field sits, for the report

    @property
    def key(self) -> str:
        return f"{self.remote}/{self.uid}"


def _field_line(text: str, field: str) -> int:
    for n, line in enumerate(text.split("\n"), 1):
        if line.startswith(f"{field}:"):
            return n
    return 1


def identifiers() -> list[Identifier]:
    """Every document field that holds an identifier this record has a
    recipe for, with the title the document claims for it."""
    cfg = current()
    by_field = {prefix.lower(): prefix for prefix in current_settings().titles}
    found: list[Identifier] = []
    if not by_field:
        return found
    for scheme in cfg.schemes.values():
        for code, path in [*scheme.documents().items(),
                           *scheme.temp_documents().items()]:
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            meta, _ = adr_index.parse_frontmatter(text)
            title = str(meta.get("title") or "").strip()
            if not title:
                continue
            for field, prefix in by_field.items():
                value = meta.get(field)
                if not value or not isinstance(value, str):
                    continue
                found.append(Identifier(path, code, prefix, value.strip(),
                                        title, _field_line(text, field)))
    return found


# ── The writer: `luria-sources resolve` ───────────────────────────────────


def _queue(only: tuple[str, ...], known: dict) -> list["Identifier"]:
    """The identifiers to ask about, unsettled ones first.

    An identifier the lockfile has no entry for is one no run has ever
    settled — a new citation, or one a throttle cut a previous run off
    before. Asking those first is what makes an interrupted run make
    progress: the old order was the record's own, so a throttle partway
    through meant the same tail went unresolved run after run.

    Within each group the order is shuffled, so one identifier that always
    errors cannot sit at the head of the queue forever and spend the window
    on itself. That is also why the seed is not fixed.
    """
    picked: list["Identifier"] = []
    seen: set[str] = set()
    for ident in identifiers():
        if only and ident.remote not in only and ident.key not in only:
            continue
        if ident.key in seen:
            continue
        seen.add(ident.key)
        picked.append(ident)
    unsettled = [i for i in picked if i.key not in known]
    settled = [i for i in picked if i.key in known]
    random.shuffle(unsettled)
    random.shuffle(settled)
    return unsettled + settled


def resolve(only: tuple[str, ...] = ()) -> list[str]:
    """Fetch every identifier's title and record it in the lockfile.

    Returns one line per identifier that could not be settled. A `throttled`
    or `unreachable` answer is NOT written: an entry that says nothing is
    read later as agreement, so the absence has to stay an absence and be
    reported here instead.

    Three things make this survive a rate limit rather than be defeated by
    one (#250). Unsettled identifiers are asked first, so an interrupted run
    keeps the answers nobody had. What it learned is checkpointed as it goes,
    so a run that is throttled — or killed — keeps them. And a remote that
    keeps refusing ends there: the courtesy pause between requests is the
    floor on this command's cost, and paying it 200 more times against a host
    that is saying no is how an eleven-minute command became one nobody ran.
    It takes `PATIENCE` refusals in a row, since a host shedding load refuses
    most requests and answers some (ADR-tmp65mwg).
    """
    state_now = dict(state())
    problems: list[str] = []
    learned = 0
    for ident in _queue(only, state_now):
        got = ask(ident, PATIENCE)
        if got is None:
            continue                      # remote has not declared how to ask
        if got.status == "ok":
            state_now[ident.key] = {"title": got.title}
            learned += 1
        elif got.status == "absent":
            state_now[ident.key] = {"status": "absent", "detail": got.detail}
            learned += 1
        else:
            problems.append(f"{ident.key}: {got.status} — {got.detail}")
            if _REFUSING.get(ident.remote):
                # Everything else for this remote is now answered from the
                # breaker without a socket, so the loop finishes fast and the
                # report still names every identifier this run did not settle.
                continue
        # Checkpoint: the answers are the expensive part, and a run that dies
        # in the middle used to write nothing at all.
        if learned and learned % CHECKPOINT_EVERY == 0:
            remotes.write_lock(sections={SECTION: state_now})
        # After a refusal too, now that one is followed by another request.
        # Not after `unreachable`: no host was asked anything.
        if got.status != "unreachable":
            time.sleep(COURTESY)
    remotes.write_lock(sections={SECTION: state_now})
    return problems


def state() -> dict[str, dict[str, str]]:
    """What the committed lockfile says each identifier resolves to."""
    return remotes._read_lockfile().get(SECTION, {})


# ── The reader: what the lint reports ─────────────────────────────────────


def mismatch_lines() -> tuple[list[str], list[str], list[str]]:
    """Identifiers that disagree with upstream, identifiers nothing has
    checked, and `source-ok:` directives that no longer acknowledge anything.

    The lockfile is a **cache with an endorsement in it**, not the boundary of
    what may be known. An identifier it has no answer for is the interesting
    case, not the exempt one: a citation is never more likely to be wrong than
    in the minutes after it is typed, and the first version of this check
    passed exactly then, because nothing had resolved it yet.

    So under `network: auto` the lint asks about what it does
    not already know — normally the one citation a contribution added — and
    falls back to reporting it unchecked when it cannot. "never" answers only
    from the lockfile, for a hermetic build. "require" makes not being able to
    ask a finding, so a green CI run means the references were verified rather
    than remembered.
    """
    cfg = current()
    known = dict(state())
    policy = current_settings().network
    flagged: list[str] = []
    unchecked: list[str] = []
    stale: list[str] = []

    by_path: dict = {}
    for ident in identifiers():
        by_path.setdefault(ident.path, []).append(ident)

    for path, idents in sorted(by_path.items(), key=lambda kv: str(kv[0])):
        text = path.read_text(encoding="utf-8")
        found = directives.find(path, text, {SOURCE_OK})
        used: set[tuple[int, str]] = set()
        for ident in idents:
            entry = known.get(ident.key)
            if entry is None and policy != "never":
                got = ask(ident)
                if got is None:
                    continue              # remote declares no way to ask
                if got.status == "ok":
                    entry = {"title": got.title}
                elif got.status == "absent":
                    entry = {"status": "absent", "detail": got.detail}
                else:
                    entry = None
                    reason = f"{got.status} — {got.detail}"
                if entry is not None:
                    known[ident.key] = entry
            ack = next((d for d in found
                        if d.covers(ident.line)
                        and (ident.uid in d.args or ident.key in d.args)), None)

            if entry is None:
                if policy == "never":
                    continue              # answering only from the lockfile
                if ack is not None:
                    used.add((ack.line, ident.uid))
                    continue
                site = (f"{cfg.rel(path)}:{ident.line}: `{ident.remote.lower()}: "
                        f"{ident.uid}`")
                unchecked.append(f"{site} could not be checked — {reason}")
                continue

            if entry.get("status") == "absent":
                problem = (f"names nothing upstream ({entry.get('detail', '')})")
            elif normalize(entry.get("title", "")) == normalize(ident.recorded):
                continue
            else:
                problem = (f"resolves to \u201c{entry['title']}\u201d, not "
                           f"\u201c{ident.recorded}\u201d")
            if ack is not None:
                used.add((ack.line, ident.uid))
                continue
            flagged.append(f"{cfg.rel(path)}:{ident.line}: "
                           f"`{ident.remote.lower()}: {ident.uid}` {problem}")

        for d in found:
            problem = directives.problems(d)
            for arg in d.args:
                if (d.line, arg) not in used:
                    problem = problem or (f"`{SOURCE_OK}: {arg}` matches no "
                                          "identifier that disagrees")
                    stale.append(f"{cfg.rel(path)}:{d.line}: {problem}")
                    break

    # What the lint learned is NOT written here, and the instinct to write it
    # was right about everything except where. Keeping the answer is worth
    # doing — the next run goes offline, and the diff shows a reviewer what
    # upstream said and when. But the lint runs on every branch, so persisting
    # it here made `remotes.lock.json` a file every contribution rewrites:
    # DP-002's lock, reintroduced through a *check* rather than a generator,
    # which is why it went unnoticed. `luria-sources resolve` keeps the
    # answer, at the serialization point, where one writer holds the pen
    # (ADR-112). Reading and asking stay here; only the write moved.
    return flagged, unchecked, stale
