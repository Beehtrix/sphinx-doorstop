"""Including a Doorstop document: structure, titles and fields."""

import pytest
from docutils import nodes
from helpers import (
    document_anchor,
    doorstop_domain,
    duplicate_html_ids,
    find_section,
    item_anchor,
    section_fields,
    section_title,
)
from sphinx.testing.util import SphinxTestApp

pytestmark = pytest.mark.sphinx("html", testroot="basic", freshenv=True)


@pytest.fixture
def doctree(app: SphinxTestApp) -> nodes.document:
    app.build()
    return app.env.get_doctree("index")


def test_build_has_no_warnings(app: SphinxTestApp, warning) -> None:
    app.build()
    assert warning.getvalue() == ""


def test_document_title_from_doc_attributes(doctree) -> None:
    assert section_title(find_section(doctree, document_anchor("REQ"))) == "Requirements"


def test_numbered_item_titles(doctree) -> None:
    titles = [section_title(find_section(doctree, item_anchor(uid))) for uid in ("REQ001", "REQ002", "REQ003")]
    assert titles == ["1 First", "1.1 Second", "2 Third"]


def test_items_are_nested_by_level(doctree) -> None:
    document = find_section(doctree, document_anchor("REQ"))
    req001 = find_section(doctree, item_anchor("REQ001"))

    assert req001.parent is document
    assert find_section(doctree, item_anchor("REQ002")).parent is req001
    assert find_section(doctree, item_anchor("REQ003")).parent is document


def test_inactive_items_are_excluded(doctree) -> None:
    with pytest.raises(AssertionError):
        find_section(doctree, item_anchor("REQ004"))


def test_default_and_published_fields(doctree) -> None:
    assert section_fields(find_section(doctree, item_anchor("REQ001"))) == {
        "UID": "REQ001",
        "Reviewed": "False",
        "Verification method": "test",
    }


def test_missing_published_attribute_is_omitted(doctree) -> None:
    assert "Verification method" not in section_fields(find_section(doctree, item_anchor("REQ002")))


def test_items_and_documents_are_registered_in_domain(app: SphinxTestApp) -> None:
    app.build()
    domain = doorstop_domain(app)

    assert [doc.prefix for doc in domain.get_documents()] == ["REQ"]
    assert sorted(item.uid for item in domain.get_items()) == [
        "REQ001",
        "REQ002",
        "REQ003",
    ]


@pytest.mark.xfail(reason="#12: duplicate HTML IDs", raises=AssertionError, strict=False)
def test_html_ids_are_unique(app: SphinxTestApp) -> None:
    app.build()
    html = (app.outdir / "index.html").read_text(encoding="utf-8")
    assert duplicate_html_ids(html) == []
