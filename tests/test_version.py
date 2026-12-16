"""Version of the package."""

from importlib.metadata import version

from packaging.version import parse

from sphinx_doorstop._version import __version__


def test_version() -> None:
    """Test that the version dunder of the package equals the version in the package metadata.

    The metadata version is derived from the version in pyproject.toml when installing the package, and is a strict
    semantic version (so its string representation might differ slightly). Using `parse` from `packaging.version`
    makes sure that the versions are semantically equal.
    """
    assert parse(__version__) == parse(version(distribution_name="sphinx-doorstop"))
