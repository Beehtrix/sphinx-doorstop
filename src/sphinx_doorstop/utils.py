import posixpath
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import doorstop


def doorstop_target_name(target: str) -> str:
    """
    Return the Doorstop UID or document prefix that ``target`` refers to.

    Accepts a plain UID or prefix, or a (relative) path to an item file as used in Markdown links between items, e.g.
    ``REQ002.md`` or ``../other/OTH001.md#anchor``.
    """
    path = target.split("#", 1)[0]
    return posixpath.basename(path).removesuffix(".md").removesuffix(".MD")


def get_document_title(doc: "doorstop.Document") -> str:
    """Return title from the doorstop document."""
    if doc._attribute_defaults:
        return doc._attribute_defaults.get("doc", {}).get("title", doc.prefix)
    return doc.prefix
