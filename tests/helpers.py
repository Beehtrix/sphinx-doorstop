"""Helpers to inspect the result of a Sphinx test build."""

import posixpath
import re
from collections import Counter
from typing import cast

from docutils import nodes
from sphinx.testing.util import SphinxTestApp

from sphinx_doorstop.domain import SphinxDoorstopDomain


def doorstop_domain(app: SphinxTestApp) -> SphinxDoorstopDomain:
    return cast("SphinxDoorstopDomain", app.env.get_domain("doorstop"))


def item_anchor(uid: str) -> str:
    return f"doorstop-item-{uid}"


def heading_anchor(uid: str, slug: str) -> str:
    """Anchor of a heading inside the text of item ``uid``, ``slug`` being the GitHub style heading slug."""
    return f"{item_anchor(uid)}-{slug}"


def document_anchor(prefix: str) -> str:
    return f"doorstop-doc-{prefix}"


def find_section(doctree: nodes.Node, anchor: str) -> nodes.section:
    """Return the section with ``anchor`` in its ids."""
    for section in doctree.findall(nodes.section):
        if anchor in section["ids"]:
            return section
    msg = f"No section with id {anchor!r} found"
    raise AssertionError(msg)


def section_title(section: nodes.section) -> str:
    title = section.next_node(nodes.title)
    assert title is not None, f"Section {section['ids']} has no title"
    return title.astext()


def section_fields(section: nodes.section) -> dict[str, str]:
    """Return the field list directly below ``section`` as a dict."""
    for child in section.children:
        if isinstance(child, nodes.field_list):
            return {field[0].astext(): field[1].astext() for field in child.children}
    return {}


def link_anchors(app: SphinxTestApp, docname: str) -> set[str]:
    """Return the anchors of all resolved references in ``docname``, prefixed with the target page."""
    doctree = app.env.get_and_resolve_doctree(docname, app.builder, tags=app.tags)
    anchors = set()
    for reference in doctree.findall(nodes.reference):
        if "refid" in reference:
            anchors.add(f"{docname}#{reference['refid']}")
        elif "#" in reference.get("refuri", ""):
            page, anchor = reference["refuri"].split("#", 1)
            anchors.add(f"{posixpath.splitext(page)[0]}#{anchor}")
    return anchors


def duplicate_html_ids(html: str) -> list[str]:
    counts = Counter(re.findall(r'\bid="([^"]+)"', html))
    return sorted(id_ for id_, count in counts.items() if count > 1)
