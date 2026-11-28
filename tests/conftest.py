from pathlib import Path

import pytest

pytest_plugins = ("sphinx.testing.fixtures",)


@pytest.fixture(scope="session")
def rootdir() -> Path:
    """Directory containing the test roots (``test-<name>`` sample projects) for ``@pytest.mark.sphinx``."""
    return Path(__file__).parent / "roots"
