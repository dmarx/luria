# luria/check_names.py
"""The text checks a record binds to its files (ADR-tmpuydai).

A text check reads a file's text whatever kind of file it is: the codes it
cites, the links it makes, the way it spells them. Which files each one
reads is the record's to say, in bundles (`checks:`) that roles name
(`roles.X.checks`). luria ships no bundle and no file set; this module is
only the vocabulary a bundle may use, read by the loader to refuse a name
it does not know, and by each check to ask which files are bound to it.

Record checks, which read documents as nodes rather than files as text
(relations, chains, statuses), are not here: their scope is the schemes
and relations they read.
"""

from __future__ import annotations

#: Every text check, by the name a bundle lists, with what it reports.
TEXT_CHECKS: dict[str, str] = {
    "unresolved-codes": "a code that names no document",
    "foreign-temp-codes": "a temporary code no document here mints",
    "hand-written-urls": "a URL written by hand where luria would build one",
    "legacy-spellings": "a code still spelled the way it was before it was "
                        "numbered or moved",
    "split-codes": "a code a line wrap split at its hyphen",
    "bare-references": "a code, principle or issue number that is not yet "
                       "a link",
    "wikilinks": "a `[[...]]` link luria has not resolved",
    "broken-targets": "a relative link target that resolves to nothing",
    "anchors": "a link fragment that answers only to a hand-written anchor, "
               "or to nothing",
    "workflow-temp-codes": "a temporary code cited from a workflow file",
}

#: The checks reported from the reference scan. The scan reads every file
#: bound to one of them, plus every role's files (ADR-167), and is also the
#: record's index of what cites what.
SCAN = ("unresolved-codes", "foreign-temp-codes", "hand-written-urls")

#: The checks `luria link --fix` and `repair`'s linking answer: they edit
#: only files bound to one of these.
LINKING = ("bare-references", "wikilinks", "broken-targets")
