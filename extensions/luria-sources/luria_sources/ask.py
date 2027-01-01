# extensions/luria-sources/luria_sources/ask.py
"""The one place this package opens a socket: asking a metadata host what
one identifier's title is.

A throttle is an answer, not a failure to retry (ADR-096, ADR-114, #250),
and the outcomes stay distinct, because "upstream has no such identifier"
and "upstream would not talk to me" are opposite findings.
"""
from __future__ import annotations

import html
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import TYPE_CHECKING

from luria.config import current
from luria.fetch import request

from .settings import current_settings

if TYPE_CHECKING:
    from .check import Identifier


def _title_url(remote, url: str, uid: str) -> str:
    """The metadata URL for one identifier: the recipe's `url` over `{uid}`
    and the remote's uid capture groups by position."""
    values = {"uid": uid, "0": uid}
    if remote.uid:
        if m := re.fullmatch(remote.uid, uid):
            for i, group in enumerate(m.groups(), 1):
                values[str(i)] = group or ""
    return re.sub(r"\{([0-9a-z_]+)\}",
                  lambda m: values.get(m.group(1), m.group(0)), url)


# Metadata APIs are a courtesy, and the ones worth asking say so: arXiv's
# terms ask for a pause between requests. The pause is only half the job —
# the other half is telling a throttle apart from an answer, which HTTP
# already does and the first version of this did not.
COURTESY = 3.0

# A throttle is an answer: it says "not now", and asking again in three seconds
# is asking the same host the same question it just declined. The retries this
# replaces cost 9 seconds per identifier and changed the outcome in none of the
# cases that motivated them, because a rate limit is a property of the window,
# not of the request (ADR-096, #250). `Retry-After` is the one exception — when a host
# says how long, waiting that long is the request it asked for — and it is
# honoured up to `RETRY_AFTER_CAP`, beyond which the run stops rather than
# blocks for minutes on a courtesy API.
RETRY_AFTER_CAP = 10.0

# How often `luria-sources resolve` flushes what it has learned. A run that is killed or
# throttled used to write nothing at all, so the whole window was wasted.
CHECKPOINT_EVERY = 10

# Which remotes are not asked again during THIS run, and why: once a remote is
# refusing, the rest of its identifiers are reported unasked instead of each
# paying its own round trip. Per-process, and deliberately not persisted — the
# next run is a new window.
_REFUSING: dict[str, str] = {}

# How many times in a row each remote has refused this run.
_STREAK: dict[str, int] = {}

# How many refusals in a row `resolve` takes before it believes them
# (ADR-tmp65mwg). arXiv sheds load by refusing about nine requests in ten at
# random, so one refusal says little about the next request, and stopping at
# the first settled nothing. Twenty in a row costs a minute at the courtesy
# pace against a host that is down.
PATIENCE = 20


def forget_refusals() -> None:
    """Clear the per-run circuit breaker. For tests, and for a caller that
    runs more than one pass in one process."""
    _REFUSING.clear()
    _STREAK.clear()

# What came back, as a fact rather than as an absence. The distinction this
# type exists for: "upstream has no such identifier" and "upstream would not
# talk to me" are opposite findings, and collapsing them into `None` makes a
# rate limit indistinguishable from the wrong-paper answer the check hunts.
#   ok         — a title
#   absent     — upstream says this identifier names nothing (404/410)
#   throttled  — rate-limited or unavailable (429/503), after the retries
#   unreachable— DNS, TLS, timeout, refused
#   unparsed   — a 200 whose body the recipe's `pattern` did not match
@dataclass(frozen=True)
class Fetched:
    status: str
    title: str = ""
    detail: str = ""
    # Seconds the host asked us to wait, when it said. Was parsed and then
    # spent only on the message string, so the one piece of scheduling
    # information a throttle carries was formatted and thrown away (#250).
    retry_after: float | None = None

    @property
    def known(self) -> bool:
        return self.status in ("ok", "absent")


def _retry_after(error) -> float | None:
    """Seconds a 429/503 asked us to wait, when it said."""
    value = (getattr(error, "headers", None) or {}).get("Retry-After")
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _once(url: str, pattern: str) -> Fetched:
    try:
        with urllib.request.urlopen(request(url), timeout=60) as response:
            body = response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        if error.code in (404, 410):
            return Fetched("absent", detail=f"HTTP {error.code}")
        # 406 is here on evidence rather than on the RFC, which reads it as
        # content negotiation. arXiv returns 406 and 429 interchangeably for
        # the same identifier seconds apart when it is shedding load, and a
        # negotiation failure cannot be intermittent. It cannot be OUR
        # negotiation failure either: every request here is built from a
        # record's own `url` recipe and sends no Accept header to
        # argue about, so there is nothing for a server to refuse. A remote
        # that really does mean 406 the orthodox way now reports a throttle
        # that never clears, which is louder than the `unreachable` it used
        # to get (ADR-114).
        if error.code in (406, 429, 503):
            wait = _retry_after(error)
            return Fetched("throttled",
                           detail=f"HTTP {error.code}"
                                  + (f", retry after {wait:g}s" if wait else ""),
                           retry_after=wait)
        return Fetched("unreachable", detail=f"HTTP {error.code}")
    except (urllib.error.URLError, OSError, ValueError) as error:
        return Fetched("unreachable", detail=str(error)[:80])
    if m := re.search(pattern, body, re.S):
        # Metadata APIs serve XML and JSON, so a title arrives escaped: arXiv's
        # Atom feed returns "Better &amp; Faster". Comparing that against a
        # title a person typed reports a mismatch on the escaping, which is a
        # false positive — and a check that cries wolf is a check nobody reads.
        return Fetched("ok", title=" ".join(html.unescape(m.group(1)).split()))
    return Fetched("unparsed", detail="200, but the `pattern` matched nothing")


def _fetch(url: str, pattern: str) -> Fetched:
    """Ask once, and wait only when the host said how long to wait.

    A 404 is an answer. A 429 is not an answer, and the previous version
    treated "not an answer" as "ask again soon" — three attempts, 3s then 6s.
    Under a sustained rate limit that is 9 seconds per identifier to arrive at
    the same `throttled` it already had after the first, and the caller pays it
    once per identifier (#250).

    `Retry-After` is different: a host that says when to come back has told us
    the request that will succeed, so a short one is honoured. A long one is
    not slept through — a build that blocks for two minutes on a metadata
    courtesy API is worse than a build that reports what it could not check.
    """
    got = _once(url, pattern)
    if got.known or got.status == "unparsed" or got.status == "unreachable":
        return got
    wait = got.retry_after
    if wait is not None and 0 < wait <= RETRY_AFTER_CAP:
        time.sleep(wait)
        return _once(url, pattern)
    return got


def ask(ident: "Identifier", patience: int = 1) -> Fetched | None:
    """Ask upstream what one identifier is, or None when the record declares
    no recipe for its remote.

    A remote that has already refused during this run is not asked again:
    the breaker is here rather than in `resolve` so that every caller
    inherits it, including the lint's per-identifier check, where a sustained
    throttle otherwise costs a round trip for each unknown citation.

    `patience` is how many refusals in a row it takes. One, for a caller that
    wants an answer now; `resolve` has time and takes `PATIENCE`. A refusal
    that says when to come back is believed at once, whatever the patience.
    """
    recipe = current_settings().titles.get(ident.remote)
    remote = current().remotes.get(ident.remote)
    if recipe is None or remote is None:
        return None
    if (why := _REFUSING.get(ident.remote)) is not None:
        return Fetched("throttled", detail=f"{why}; not asked again "
                                           f"this run")
    got = _fetch(_title_url(remote, recipe.url, ident.uid), recipe.pattern)
    if got.status != "throttled":
        _STREAK.pop(ident.remote, None)
        return got
    _STREAK[ident.remote] = refused = _STREAK.get(ident.remote, 0) + 1
    if got.retry_after is not None or refused >= patience:
        _REFUSING[ident.remote] = got.detail + (
            f", {refused} times in a row" if refused > 1 else "")
    return got
