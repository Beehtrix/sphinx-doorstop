"""Images from the Doorstop item assets, included from pages at different directory depths."""

import re

import pytest
from helpers import item_anchor
from sphinx.testing.util import SphinxTestApp

pytestmark = pytest.mark.sphinx("html", testroot="images", freshenv=True)

PAGES = [
    pytest.param("index", "top.png", "_images/top.png", id="top-level-page"),
    pytest.param("sub/page", "sub.png", "../_images/sub.png", id="sub-directory-page"),
]


def test_images_are_readable(app: SphinxTestApp, warning) -> None:
    app.build()
    assert "image file not readable" not in warning.getvalue()


# Items in different Doorstop documents that all reference ``./assets/same.png``, each with different image content
SAME_FILE_NAME = [
    pytest.param("index", "TOP002", "top", id="top-level-page"),
    pytest.param("index", "SIDE001", "side", id="other-document-on-same-page"),
    pytest.param("sub/page", "SUB002", "sub", id="sub-directory-page"),
]


def item_image_src(html: str, uid: str) -> str:
    """Return the ``src`` of the first image in the section of item ``uid``."""
    match = re.search(rf'<section id="{item_anchor(uid)}">.*?<img [^>]*\bsrc="([^"]+)"', html, re.DOTALL)
    assert match, f"No image found for {uid}"
    return match.group(1)


@pytest.mark.parametrize(("docname", "uid", "document_dir"), SAME_FILE_NAME)
def test_images_with_same_file_name_in_different_documents(
    app: SphinxTestApp, docname: str, uid: str, document_dir: str
) -> None:
    app.build()
    page = app.outdir / f"{docname}.html"
    src = item_image_src(page.read_text(encoding="utf-8"), uid)

    published_image = (page.parent / src).resolve()
    source_image = app.srcdir / "design" / document_dir / "assets" / "same.png"

    assert published_image.is_file(), f"{src} does not exist in the build output"
    assert published_image.read_bytes() == source_image.read_bytes(), f"{src} is not the image of {uid}"


@pytest.mark.parametrize(("docname", "image", "src"), PAGES)
def test_image_is_copied_and_referenced(app: SphinxTestApp, docname: str, image: str, src: str) -> None:
    app.build()
    html = (app.outdir / f"{docname}.html").read_text(encoding="utf-8")

    assert (app.outdir / "_images" / image).is_file()
    assert f'src="{src}"' in html
