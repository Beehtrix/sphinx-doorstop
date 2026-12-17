"""Headings inside item text, and references to them with an anchor.

Expected behaviour:

* Heading anchors are scoped per item: ``doorstop-item-<UID>-<slug>``.
* The slug is generated the way GitHub and VS Code previews do (lower case, spaces to dashes, punctuation dropped, a
  ``-1``, ``-2``, ... suffix for repeated headings within an item), so anchors written in an editor work.
* Markdown links (``[text](REQ002.md#rationale)``) and the domain role (``:doorstop:ref:`REQ002#rationale```) resolve
  to the heading.
* A reference with an anchor that does not exist warns, and links to the item instead.
"""

import pytest
from docutils import nodes
from helpers import (
    duplicate_html_ids,
    find_section,
    heading_anchor,
    item_anchor,
    link_anchors,
    section_title,
)
from sphinx.testing.util import SphinxTestApp

pytestmark = pytest.mark.sphinx("html", testroot="anchors", freshenv=True)

FUTURE = pytest.mark.future(reason="references to headings in items with anchors")

PARSERS = [
    pytest.param("docutils", id="without-myst-extension"),
    pytest.param(
        "sphinx",
        id="with-myst-extension",
        marks=pytest.mark.sphinx(confoverrides={"extensions": ["sphinx_doorstop", "myst_parser"]}),
    ),
]

# Headings in item text: page, item, slug, title and the slug of the parent heading (None: the item itself)
HEADINGS = [
    pytest.param("requirements", "REQ002", "rationale", "Rationale", None, id="heading"),
    pytest.param(
        "requirements",
        "REQ002",
        "deeper-details",
        "Deeper details",
        "rationale",
        id="nested-heading",
    ),
    pytest.param("requirements", "REQ002", "whats-new", "What's new?", None, id="punctuation"),
    pytest.param("requirements", "REQ002", "notes", "Notes", None, id="repeated-heading-first"),
    pytest.param("requirements", "REQ002", "notes-1", "Notes", None, id="repeated-heading-second"),
    pytest.param(
        "requirements",
        "REQ003",
        "rationale",
        "Rationale",
        None,
        id="same-text-in-other-item",
    ),
    pytest.param("other", "OTH001", "rationale", "Rationale", None, id="other-page"),
]

# Markdown links in the text of REQ001, and the page and anchor they should resolve to
LINKS = [
    pytest.param("requirements", "REQ002", "rationale", id="heading"),
    pytest.param("requirements", "REQ003", "rationale", id="same-text-in-other-item"),
    pytest.param("requirements", "REQ002", "deeper-details", id="nested-heading"),
    pytest.param("requirements", "REQ002", "whats-new", id="punctuation"),
    pytest.param("requirements", "REQ002", "notes-1", id="repeated-heading"),
    pytest.param("other", "OTH001", "rationale", id="other-page"),
]

# Domain roles in usage.rst, and the page and anchor they should resolve to
ROLES = [
    pytest.param("requirements", "REQ002", "rationale", id="heading"),
    pytest.param("other", "OTH001", "rationale", id="other-page"),
]


@FUTURE
@pytest.mark.parametrize(("docname", "uid", "slug", "title", "parent_slug"), HEADINGS)
def test_heading_anchor_is_scoped_to_item(
    app: SphinxTestApp,
    docname: str,
    uid: str,
    slug: str,
    title: str,
    parent_slug: str | None,
) -> None:
    app.build()
    doctree: nodes.document = app.env.get_doctree(docname)
    parent_anchor = item_anchor(uid) if parent_slug is None else heading_anchor(uid, parent_slug)

    section = find_section(doctree, heading_anchor(uid, slug))

    assert section_title(section) == title
    assert section.parent is find_section(doctree, parent_anchor)


def test_html_ids_are_unique_with_repeated_headings(app: SphinxTestApp) -> None:
    app.build()
    html = (app.outdir / "requirements.html").read_text(encoding="utf-8")
    assert [id_ for id_ in duplicate_html_ids(html) if "rationale" in id_ or "notes" in id_] == []


def test_headings_in_item_text_do_not_warn(app: SphinxTestApp, warning) -> None:
    """Item text is parsed separately, MyST should not warn that its first heading is not a level 1 heading."""
    app.build()
    assert "myst.header" not in warning.getvalue()


@pytest.mark.parametrize("parser", PARSERS)
def test_level_one_heading_in_item_does_not_leave_synthetic_heading(app: SphinxTestApp, parser: str) -> None:
    """A second level 1 heading in item text does not leave the synthetic ``item`` section on the page."""
    app.build()
    doctree: nodes.document = app.env.get_doctree("requirements")
    item_section = find_section(doctree, item_anchor("REQ004"))

    assert "item" not in [section_title(section) for section in item_section.findall(nodes.section)]
    assert (
        section_title(find_section(doctree, heading_anchor("REQ004", "another-top-heading"))) == "Another top heading"
    )
    assert "More text." in item_section.astext()


@pytest.mark.parametrize("parser", PARSERS)
def test_link_to_target_in_same_item_uses_scoped_anchor(app: SphinxTestApp, parser: str) -> None:
    """A link to an explicit target in the same item resolves to the scoped target id."""
    app.build()
    html = (app.outdir / "requirements.html").read_text(encoding="utf-8")

    assert f'id="{item_anchor("REQ005")}-my-target"' in html
    assert f'href="#{item_anchor("REQ005")}-my-target"' in html
    assert 'href="#my-target"' not in html


@FUTURE
@pytest.mark.parametrize(("docname", "uid", "slug"), LINKS)
@pytest.mark.parametrize("parser", PARSERS)
def test_markdown_link_with_anchor_resolves_to_heading(
    app: SphinxTestApp, parser: str, docname: str, uid: str, slug: str
) -> None:
    app.build()
    assert f"{docname}#{heading_anchor(uid, slug)}" in link_anchors(app, "requirements")


@FUTURE
@pytest.mark.parametrize("parser", PARSERS)
def test_markdown_link_with_unknown_anchor_warns_and_links_to_item(app: SphinxTestApp, warning, parser: str) -> None:
    app.build()

    assert "no-such-heading" in warning.getvalue()
    assert f"requirements#{item_anchor('REQ002')}" in link_anchors(app, "requirements")


@FUTURE
@pytest.mark.parametrize(("docname", "uid", "slug"), ROLES)
def test_domain_role_with_anchor_resolves_to_heading(app: SphinxTestApp, docname: str, uid: str, slug: str) -> None:
    app.build()
    assert f"{docname}#{heading_anchor(uid, slug)}" in link_anchors(app, "usage")


@FUTURE
def test_domain_role_with_unknown_anchor_warns_and_links_to_item(app: SphinxTestApp, warning) -> None:
    app.build()

    assert "no-such-role-heading" in warning.getvalue()
    assert f"requirements#{item_anchor('REQ003')}" in link_anchors(app, "usage")
