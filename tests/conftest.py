import copy
from collections.abc import Iterator
from pathlib import Path

import pytest
from sphinx.config import Config

pytest_plugins = ("sphinx.testing.fixtures",)


@pytest.fixture(scope="session")
def rootdir() -> Path:
    """Directory containing the test roots (``test-<name>`` sample projects) for ``@pytest.mark.sphinx``."""
    return Path(__file__).parent / "roots"


@pytest.fixture(autouse=True)
def _restore_sphinx_config_defaults() -> Iterator[None]:
    """
    Restore mutable Sphinx configuration defaults after every test.

    Sphinx shares the default values between applications, and some extensions change them in place. For example,
    myst_parser adds ``.md`` to the default ``source_suffix``, so every later test application would expect a
    Markdown parser.
    """
    mutable_defaults = {
        name: (option.default, copy.deepcopy(option.default))
        for name, option in Config.config_values.items()
        if isinstance(option.default, dict | list | set)
    }
    yield
    for default, original in mutable_defaults.values():
        default.clear()
        if isinstance(default, dict):
            default.update(original)
        elif isinstance(default, list):
            default.extend(original)
        else:
            default.update(original)
