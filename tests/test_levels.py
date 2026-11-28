"""Nesting of items whose levels skip one or more depths.

Expected behaviour: an item is nested in the closest preceding item (or the document) with a smaller depth.
"""

import pytest
from docutils import nodes
from helpers import document_anchor, find_section, item_anchor
from sphinx.testing.util import SphinxTestApp

pytestmark = pytest.mark.sphinx("html", testroot="levels", freshenv=True)


@pytest.fixture
def doctree(app: SphinxTestApp) -> nodes.document:
    app.build()
    return app.env.get_doctree("index")


@pytest.mark.parametrize("uid", ["GAP001", "GAP002", "GAP003", "DEEP001", "DEEP002"])
def test_item_section_is_nested_in_a_section(doctree, uid: str) -> None:
    assert isinstance(find_section(doctree, item_anchor(uid)).parent, nodes.section)


def test_skipped_level_nests_in_previous_item(doctree) -> None:
    assert find_section(doctree, item_anchor("GAP002")).parent is find_section(doctree, item_anchor("GAP001"))


def test_return_to_top_level_after_skipped_level(doctree) -> None:
    assert find_section(doctree, item_anchor("GAP003")).parent is find_section(doctree, document_anchor("GAP"))


@pytest.mark.parametrize("uid", ["DEEP001", "DEEP002"])
def test_document_starting_below_level_one_nests_in_document(doctree, uid: str) -> None:
    assert find_section(doctree, item_anchor(uid)).parent is find_section(doctree, document_anchor("DEEP"))


def test_skipped_levels_are_logged_but_not_warned(app: SphinxTestApp, status, warning) -> None:
    app.build()
    log = status.getvalue()

    assert "GAP002 (level 1.1.1) skips a level" in log
    assert "DEEP001 (level 1.1) skips a level" in log
    # Only the first item at a deeper level is reported, DEEP002 follows DEEP001 at the same depth
    assert "DEEP002" not in log
    assert warning.getvalue() == ""
