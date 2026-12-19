# tests/test_long_prefixes.py
"""A scheme prefix may be any length, and every reader of a code reads it.

`schemes:` takes a prefix of any length, and the per-scheme pattern finds its
citations. Five generic readers capped a prefix at ten letters, so a code like
`DISTINCTION-005` (eleven) was a citation, but not an acknowledgement's
argument, a canonical spelling, an alias, or a remote's file. On nucleation,
113 `inactive-ok` directives named such a code and never excused anything.
The readers now share one prefix shape (`config.PREFIX`).

<!-- unresolved-ok-file: DISTINCTION-005, DISTINCTION-012 — fixture codes -->
"""
from __future__ import annotations

import re

from luria import aliases, config, ref_status, remotes
from luria.config import PREFIX

CONFIG = """
schemes:
  DISTINCTION:
    dir: record/distinctions.d
    output: docs/distinctions
"""


def test_one_shape_with_no_upper_bound():
    assert re.fullmatch(PREFIX, "DISTINCTION")
    assert re.fullmatch(PREFIX, "SUPERCALIFRAGILISTIC")
    assert not re.fullmatch(PREFIX, "D")


def test_a_directive_argument_reads_a_long_prefix(tmp_path, monkeypatch):
    # The reader asks the record for remote references first, so it reads
    # this record's, not whichever another test left loaded.
    (tmp_path / "luria.yaml").write_text(CONFIG)
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    codes, _ = ref_status._codes("DISTINCTION-005, DISTINCTION-12")
    assert codes == {"DISTINCTION-005", "DISTINCTION-012"}


def test_a_long_prefix_has_a_canonical_spelling():
    assert aliases.canon("distinction 5") == "DISTINCTION-005"


def test_a_long_prefix_takes_an_alias():
    m = aliases.ALIAS_RE.match("DISTINCTION-scope")
    assert m and m.group(1) == "DISTINCTION"


def test_a_remote_file_with_a_long_prefix_is_discovered():
    found = remotes._from_names(["DISTINCTION-012-scope.md", "ADR-001.md"])
    assert set(found) == {"DISTINCTION-012", "ADR-001"}


def test_a_remote_tail_reads_a_long_prefix():
    assert re.fullmatch(remotes.DEFAULT_TAIL, "DISTINCTION-005")
