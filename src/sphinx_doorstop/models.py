"""Records of the Doorstop documents and items included in Sphinx pages, as stored in the domain data."""

from dataclasses import dataclass

import doorstop


@dataclass
class SphinxDoorstopItem:
    """A Doorstop item included in a Sphinx page.

    Attributes
    ----------
    uid
        UID of the Doorstop item, e.g. ``REQ001``.
    sphinx_doc_name
        Name of the Sphinx page that includes the item, e.g. ``sub/page``.
    source
        The Doorstop item itself.
    """

    uid: str
    sphinx_doc_name: str
    source: doorstop.Item
    priority: int = 0

    @property
    def anchor(self) -> str:
        """ID of the item section in the Sphinx page, used as the target of references."""
        return f"doorstop-item-{self.uid}"


@dataclass
class SphinxDoorstopDocument:
    """A Doorstop document included in a Sphinx page.

    Attributes
    ----------
    prefix
        Prefix of the Doorstop document, e.g. ``REQ``.
    sphinx_doc_name
        Name of the Sphinx page that includes the document, e.g. ``sub/page``.
    source
        The Doorstop document itself.
    """

    prefix: str
    sphinx_doc_name: str
    source: doorstop.Document
    sep: str | None = None
    priority: int = 0

    @property
    def anchor(self) -> str:
        """ID of the document section in the Sphinx page, used as the target of references."""
        return f"doorstop-doc-{self.prefix}"
