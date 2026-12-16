"""The ``doorstop`` Sphinx domain, which keeps track of included Doorstop documents and items."""

from collections.abc import Set as AbstractSet
from typing import TYPE_CHECKING, Any, ClassVar, override

from docutils.parsers.rst import Directive
from sphinx.domains import Domain
from sphinx.roles import XRefRole
from sphinx.util.nodes import make_refnode

from sphinx_doorstop.directives import SphinxDoorstopDocumentDirective
from sphinx_doorstop.models import SphinxDoorstopDocument, SphinxDoorstopItem
from sphinx_doorstop.utils import doorstop_target_name

if TYPE_CHECKING:
    from sphinx.util.typing import RoleFunction


class SphinxDoorstopDomain(Domain):
    """Sphinx domain for Doorstop documents and items.

    Provides the ``doorstop:document`` directive and the ``doorstop:ref`` role, and resolves references to
    Doorstop UIDs and document prefixes.
    """

    name = "doorstop"
    label = "Doorstop"
    roles: ClassVar[dict[str, "RoleFunction"]] = {
        "ref": XRefRole(warn_dangling=True),
    }
    dangling_warnings: ClassVar[dict[str, str]] = {
        "ref": "Doorstop item or document %(target)s not found",
    }
    directives: ClassVar[dict[str, type[Directive]]] = {"document": SphinxDoorstopDocumentDirective}
    # indices: ClassVar[list[type[Index]]] = [ItemIndex]
    initial_data: ClassVar[dict[str, list[SphinxDoorstopItem] | list[SphinxDoorstopDocument]]] = {
        "items": [],  # object list
        "documents": [],  # object list
    }

    data_version = 0

    def find_targets(self, target: str) -> list[SphinxDoorstopDocument | SphinxDoorstopItem]:
        """Return the documents and items that ``target`` (a UID, prefix or path to an item file) refers to."""
        name = doorstop_target_name(target)
        return [doc for doc in self.get_documents() if doc.prefix == name] + [
            item for item in self.get_items() if item.uid == name
        ]

    @override
    def resolve_xref(self, env, fromdocname, builder, typ, target, node, contnode):
        matches = self.find_targets(target)
        if not matches:
            return None
        match = matches[0]
        return make_refnode(builder, fromdocname, match.sphinx_doc_name, match.anchor, contnode, target)

    @override
    def resolve_any_xref(self, env, fromdocname, builder, target, node, contnode):
        matches = self.find_targets(target)

        return [
            (
                "doorstop:ref",
                make_refnode(
                    builder,
                    fromdocname,
                    match.sphinx_doc_name,
                    match.anchor,
                    contnode,
                    target,
                ),
            )
            for match in matches
        ]

    def add_document(self, document: SphinxDoorstopDocument) -> None:
        """Register a Doorstop document included in a Sphinx page, so it can be referenced."""
        self.data["documents"].append(document)

    def add_item(self, item: SphinxDoorstopItem) -> None:
        """Register a Doorstop item included in a Sphinx page, so it can be referenced."""
        self.data["items"].append(item)

    def get_items(self) -> list[SphinxDoorstopItem]:
        """Return all registered Doorstop items."""
        return self.data["items"]

    def get_documents(self) -> list[SphinxDoorstopDocument]:
        """Return all registered Doorstop documents."""
        return self.data["documents"]

    @override
    def clear_doc(self, docname: str) -> None:
        self.data["items"] = [item for item in self.data["items"] if item.sphinx_doc_name != docname]
        self.data["documents"] = [doc for doc in self.data["documents"] if doc.sphinx_doc_name != docname]

    @override
    def merge_domaindata(self, docnames: AbstractSet[str], otherdata: dict[str, Any]) -> None:
        # The data of a parallel read process also holds the entries of pages read before; only take the new pages
        for key in ("items", "documents"):
            self.data[key].extend(entry for entry in otherdata[key] if entry.sphinx_doc_name in docnames)
