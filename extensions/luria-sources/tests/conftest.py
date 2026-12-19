# extensions/luria-sources/tests/conftest.py
"""Borrow luria's test fixtures: this package is tested against a luria
checkout, beside which it lives. `project` is luria's minimal record, and
`_config.merged` composes a luria.yaml from fragments."""
import importlib.util
import sys
from pathlib import Path

import pytest

LURIA_TESTS = Path(__file__).resolve().parents[3] / "tests"
sys.path.insert(0, str(LURIA_TESTS))

_spec = importlib.util.spec_from_file_location(
    "luria_test_fixtures", LURIA_TESTS / "conftest.py")
_fixtures = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_fixtures)

_repo_root = _fixtures._repo_root
project = _fixtures.project


@pytest.fixture(autouse=True)
def _fresh_run():
    """Each test is a new run: no breaker and no loaded extension carried
    over from the last one."""
    from luria import extensions
    from luria_sources import ask
    ask.forget_refusals()
    extensions.reset()
    yield
    extensions.reset()
