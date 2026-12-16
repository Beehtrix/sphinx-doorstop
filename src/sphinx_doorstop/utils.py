"""Helper functions for Doorstop names and attributes."""

import posixpath
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import doorstop


def doorstop_target_name(target: str) -> str:
    """Return the Doorstop UID or document prefix that ``target`` refers to.

    Parameters
    ----------
    target
        A plain UID or prefix, or a (relative) path to an item file as used in Markdown links between items, e.g.
        ``REQ002.md`` or ``../other/OTH001.md#anchor``.

    Returns
    -------
    name
        The UID or prefix, e.g. ``REQ002`` or ``OTH001``.
    """
    path = target.split("#", 1)[0]
    return posixpath.basename(path).removesuffix(".md").removesuffix(".MD")


def get_document_title(doc: "doorstop.Document") -> str:
    """Return the title of a Doorstop document.

    Parameters
    ----------
    doc
        The Doorstop document.

    Returns
    -------
    title
        The ``title`` from the ``doc`` attributes in the document's ``.doorstop.yml``, or the document prefix if
        it has none.
    """
    if doc._attribute_defaults:
        return doc._attribute_defaults.get("doc", {}).get("title", doc.prefix)
    return doc.prefix
