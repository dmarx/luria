# tests/test_status_keys_gone.py
"""No status word has built-in meaning (ADR-167), so the keys that gave
one are refused, each with what to write instead.

`active`, `also_citable` and `retires_on` were read silently; a record
that still names one would otherwise lose the meaning without a word
(DP-001).
"""
from __future__ import annotations

import pytest

from _config import merged

from luria import config


@pytest.mark.parametrize("key, value, says", [
    ("active", "Active", "fields.status.groups"),
    ("also_citable", ["Proposed"], "retired-citations"),
    ("retires_on", "Superseded", "required_when"),
])
def test_each_key_is_refused_with_its_replacement(project, key, value, says):
    path = project / "luria.yaml"
    path.write_text(merged(path.read_text(),
                           {"schemes": {"ADR": {key: value}}}))
    config.reset()
    with pytest.raises(ValueError) as caught:
        config.current()
    message = str(caught.value)
    assert f"schemes.ADR.{key}" in message
    assert says in message
    assert "ADR-167" in message


def test_every_refused_key_is_named_in_one_message(project):
    """A record crossing the boundary fixes them all from one run: one key
    per run would be 36 runs on nucleation."""
    path = project / "luria.yaml"
    path.write_text(merged(path.read_text(), {"schemes": {"ADR": {
        "active": "Active", "retires_on": "Superseded",
        "also_citable": ["Deferred"]}}}))
    config.reset()
    with pytest.raises(ValueError) as caught:
        config.current()
    message = str(caught.value)
    for key in ("active", "retires_on", "also_citable"):
        assert f"schemes.ADR.{key}" in message
    assert message.count("luria.yaml:") == 1


def test_the_how_to_is_named_where_a_reader_can_open_it(project):
    """The path `docs/how-to/...` is luria's, not the record's, so the
    refusal links it."""
    path = project / "luria.yaml"
    path.write_text(merged(path.read_text(),
                           {"schemes": {"ADR": {"active": "Active"}}}))
    config.reset()
    with pytest.raises(ValueError, match=r"https://github\.com/dmarx/luria/"
                       r"blob/main/docs/how-to/declared-meanings\.md"):
        config.current()

