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
    assert f"schemes.ADR.{key} is not a key" in message
    assert says in message
    assert "ADR-167" in message

