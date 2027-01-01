# tests/test_config_shape.py
"""A `luria.yaml` of the wrong shape is refused by name (#330)."""
import pytest

from luria import config
from luria.config import ConfigError


def _load(tmp_path, text: str):
    return config.load(tmp_path, text=text)


WRONG = {
    "schemes: {ADR: {}}": ("schemes.ADR: has no `dir:`", "directory"),
    "schemes: {ADR: }": ("schemes.ADR: is empty", "`dir:`"),
    "schemes: {ADR: {dir: 3}}": ("schemes.ADR.dir: is a number", "path"),
    "schemes: {ADR: {dir: ''}}": ("schemes.ADR.dir: is empty", "path"),
    "schemes: {ADR: {dir: x, fields: [a]}}": ("schemes.ADR.fields: is a list",),
    "schemes: {ADR: {dir: x, references: [a]}}":
        ("schemes.ADR.references: is a list",),
    "schemes: [ADR]": ("schemes: is a list",),
    "journals: {log: {dir: x}}": ("journals.log: has no `output:`", "books"),
    "journals: {log: }": ("journals.log: is empty", "`dir:` and `output:`"),
    "fragments: [x]": ("fragments: is a list",),
    "fragments: {x: }": ("fragments.x: is empty", "file"),
    "chains: {c: }": ("chains.c: is empty",),
    "remotes: {X: a/b}": ("remotes.X: is text",),
    "vocabularies: {v: [a]}": ("vocabularies.v: is a list",),
    "relations: [a]": ("relations: is a list",),
    "fields: [a]": ("fields: is a list",),
    "paths: x": ("paths: is text",),
    "just text": ("the file is text",),
    "- a": ("the file is a list",),
}


@pytest.mark.parametrize("text", WRONG)
def test_a_wrong_shape_is_refused_by_name(tmp_path, text):
    with pytest.raises(ConfigError) as stop:
        _load(tmp_path, text)
    for said in ("luria.yaml: ", *WRONG[text]):
        assert said in str(stop.value)


@pytest.mark.parametrize("family", ["schemes", "fragments", "journals",
                                    "remotes", "chains"])
def test_a_family_with_nothing_under_it_declares_none(tmp_path, family):
    assert getattr(_load(tmp_path, f"{family}:\n"), family) == {}


@pytest.mark.parametrize("text", ["lint:", "paths:", "code:", "luria:", ""])
def test_a_settings_table_with_nothing_under_it_sets_nothing(tmp_path, text):
    assert _load(tmp_path, text).schemes == _load(tmp_path, "{}").schemes


def test_a_facet_nothing_declares_is_refused_at_load(tmp_path):
    """The other half of #330, already so: pinned, since nothing tested it
    at the loader."""
    with pytest.raises(ConfigError, match="facet_by"):
        _load(tmp_path, "chains: {c: {scheme: ADR, relation: influenced_by, "
                        "facet_by: [bogus]}}")
