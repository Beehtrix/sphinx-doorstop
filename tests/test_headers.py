"""Titles of items without a Markdown header, mirroring ``doorstop publish``.

* Heading items (level ``x.0``) use the first line of their text.
* Other items use their UID.
"""

import pytest
from docutils import nodes
from helpers import find_section, item_anchor, section_title
from sphinx.testing.util import SphinxTestApp

pytestmark = pytest.mark.sphinx("html", testroot="headers", freshenv=True)


@pytest.fixture
def doctree(app: SphinxTestApp) -> nodes.document:
    app.build()
    return app.env.get_doctree("index")


@pytest.mark.xfail(reason="#13: empty title without a Markdown header", raises=AssertionError, strict=False)
def test_heading_item_without_header_uses_first_line(doctree) -> None:
    assert section_title(find_section(doctree, item_anchor("REQ001"))) == "Scope"


@pytest.mark.xfail(reason="#13: empty title without a Markdown header", raises=AssertionError, strict=False)
def test_normative_item_without_header_uses_uid(doctree) -> None:
    assert section_title(find_section(doctree, item_anchor("REQ002"))) == "REQ002"
