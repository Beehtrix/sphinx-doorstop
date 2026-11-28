"""Referencing Doorstop items and documents."""

import pytest
from helpers import document_anchor, item_anchor, link_anchors
from sphinx.testing.util import SphinxTestApp

pytestmark = pytest.mark.sphinx("html", testroot="references", freshenv=True)

# The extension parses item text with the MyST docutils parser, or with the MyST Sphinx parser when myst_parser is
# also loaded as a Sphinx extension. Both should resolve Markdown links between items.
PARSERS = [
    pytest.param("docutils", id="without-myst-extension"),
    pytest.param(
        "sphinx",
        id="with-myst-extension",
        marks=pytest.mark.sphinx(confoverrides={"extensions": ["sphinx_doorstop", "myst_parser"]}),
    ),
]


def test_domain_role_resolves_item(app: SphinxTestApp) -> None:
    app.build()
    assert f"requirements#{item_anchor('REQ001')}" in link_anchors(app, "usage")


def test_domain_role_resolves_document(app: SphinxTestApp) -> None:
    app.build()
    assert f"requirements#{document_anchor('REQ')}" in link_anchors(app, "usage")


def test_any_role_resolves_item(app: SphinxTestApp) -> None:
    app.build()
    assert f"requirements#{item_anchor('REQ002')}" in link_anchors(app, "usage")


@pytest.mark.parametrize("parser", PARSERS)
def test_markdown_link_between_items_resolves(app: SphinxTestApp, warning, parser: str) -> None:
    app.build()

    assert f"requirements#{item_anchor('REQ002')}" in link_anchors(app, "requirements")
    assert 'Unknown target name: "REQ002.md"' not in warning.getvalue()


@pytest.mark.sphinx(confoverrides={"extensions": ["sphinx_doorstop", "myst_parser"]})
def test_items_in_source_dir_are_not_read_as_sphinx_documents(app: SphinxTestApp, warning) -> None:
    """With myst_parser enabled, Sphinx would otherwise also read the Doorstop item files as Markdown pages."""
    app.build()

    assert not [docname for docname in app.env.found_docs if docname.startswith("design/")]
    assert "isn't included in any toctree" not in warning.getvalue()
