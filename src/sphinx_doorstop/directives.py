"""The ``doorstop:document`` directive, which includes a Doorstop document in a Sphinx page."""

import os
from pathlib import Path
from typing import TYPE_CHECKING, cast, override

import doorstop
from docutils import nodes
from docutils.parsers.rst import directives
from doorstop import build
from myst_parser.parsers.docutils_ import Parser
from myst_parser.parsers.sphinx_ import MystParser
from sphinx import addnodes
from sphinx.util import logging
from sphinx.util.docutils import SphinxDirective, new_document

from sphinx_doorstop.exceptions import SphinxDoorstopError
from sphinx_doorstop.models import SphinxDoorstopDocument, SphinxDoorstopItem
from sphinx_doorstop.utils import doorstop_target_name, get_document_title

if TYPE_CHECKING:
    from sphinx.environment import BuildEnvironment

    from sphinx_doorstop.domain import SphinxDoorstopDomain

logger = logging.getLogger(__name__)


class SphinxDoorstopDocumentDirective(SphinxDirective):
    """Include a Doorstop document, with all its active items, as a section in the current Sphinx page.

    The only argument is the prefix of the Doorstop document. With the ``numbered`` option, item titles start
    with the item level.
    """

    required_arguments = 1
    has_content = False

    option_spec = {  # noqa: RUF012
        "numbered": directives.flag,
    }

    @override
    def run(self) -> list[nodes.Node]:
        doorstop_root = (Path(self.env.srcdir) / self.config["doorstop_root"]).resolve()
        doc_name = self.arguments[0]

        # Try to build the doorstop tree, but raise an error on failure
        try:
            tree = build(root=doorstop_root)
        except doorstop.common.DoorstopError as e:
            raise SphinxDoorstopError(f"Failed to build doorstop tree in {doorstop_root}") from e

        # Try to find the specified document in the tree, but raise an error when it is not found
        try:
            doc = tree.find_document(doc_name)
        except doorstop.common.DoorstopError as e:
            raise SphinxDoorstopError(f"Doorstop document {doc_name} not found in {doorstop_root}") from e

        add_doorstop_files_to_sphinx_rebuild_dependencies(doc, self.env)

        # All UIDs and prefixes in the tree, used to recognise Markdown links to other items
        self.doorstop_targets = {document.prefix for document in tree} | {
            str(item.uid) for document in tree for item in document
        }

        sphinx_doorstop_document = SphinxDoorstopDocument(
            prefix=doc.prefix,
            sphinx_doc_name=self.env.current_document.docname,
            source=doc,
            sep=doc.sep,
        )

        # Use cast to get proper DoorstopDomain type
        domain = cast("SphinxDoorstopDomain", self.env.get_domain("doorstop"))
        domain.add_document(sphinx_doorstop_document)

        # Check if MyST is already being used as parser by the global Sphinx build. If so, use a Sphinx based parser
        # that knows about the included (MyST) extensions. If not, use the default docutils based parser.
        if hasattr(self.env, "myst_config"):
            markdown_parser = MystParser()
        else:
            markdown_parser = Parser()

        return [self.create_document_section(sphinx_doorstop_document, domain, markdown_parser)]

    @staticmethod
    def add_default_attributes_to_field_list(item: doorstop.Item, fields: nodes.field_list) -> nodes.field_list:
        """Add the default Doorstop attributes of an item (UID and review stamp) to a field list.

        Parameters
        ----------
        item
            Doorstop item to take the attributes from.
        fields
            Field list to add the attributes to. Attributes without a value are skipped.

        Returns
        -------
        fields
            The same field list, with the attributes added.
        """
        for name, value in [
            ("UID", item.uid),
            ("Reviewed", item.reviewed),
        ]:
            if value is not None:
                field = nodes.field()

                field += nodes.field_name(text=name)
                body = nodes.field_body()

                body += nodes.paragraph(text=str(value))

                field += body
                fields += field
        return fields

    @staticmethod
    def add_custom_attributes_to_field_list(
        item: doorstop.Item,
        fields: nodes.field_list,
        name_map: dict[str, str] | None,
    ) -> nodes.field_list:
        """Add the custom attributes that the Doorstop document publishes to a field list.

        Parameters
        ----------
        item
            Doorstop item to take the attributes from.
        fields
            Field list to add the attributes to. Attributes without a value are skipped.
        name_map
            Value of :confval:`doorstop_custom_attribute_name_map`, see :func:`format_custom_attribute_name`.

        Returns
        -------
        fields
            The same field list, with the attributes added.
        """
        if item.document._attribute_publish is not None:
            for name in item.document._attribute_publish:
                if (value := item.attribute(name)) is not None:
                    field = nodes.field()

                    formatted_name = format_custom_attribute_name(name, name_map)

                    field += nodes.field_name(text=formatted_name)
                    body = nodes.field_body()

                    body += nodes.paragraph(text=str(value))

                    field += body
                    fields += field
        return fields

    def convert_item_links_to_cross_references(self, docutils_doc: nodes.document) -> None:
        """Convert Markdown links to other Doorstop items or documents into ``doorstop`` cross-references.

        For example ``[REQ002](REQ002.md)``. The MyST docutils parser turns links without a URL scheme into
        references by name, which docutils can only resolve within the item itself. The MyST Sphinx parser creates
        cross-references itself, so this leaves those untouched. Links that do not point to a known UID or prefix
        are left as they are as well.

        Parameters
        ----------
        docutils_doc
            Docutils document that the text of one item was parsed into. Changed in place.
        """
        for reference in list(docutils_doc.findall(nodes.reference)):
            refname = reference.get("refname")
            if refname is None:
                continue
            target = doorstop_target_name(refname)
            if target not in self.doorstop_targets:
                continue

            cross_reference = addnodes.pending_xref(
                "",
                nodes.inline("", "", *(child.deepcopy() for child in reference.children)),
                refdomain="doorstop",
                reftype="ref",
                reftarget=target,
                refexplicit=True,
                refwarn=True,
                refdoc=self.env.current_document.docname,
            )
            reference.replace_self(cross_reference)

    def scope_item_ids_and_references(self, docutils_doc: nodes.document, anchor: str) -> None:
        """Prefix the ids generated while parsing item text with the item's anchor.

        Rewrite references in the same item text that point to those ids, so links to headings and targets in
        the item keep working.

        Parameters
        ----------
        docutils_doc
            Docutils document that the text of one item was parsed into. Changed in place.
        anchor
            Anchor of the item's section, e.g. ``doorstop-item-REQ001``.
        """
        id_map = {id_: f"{anchor}-{id_}" for node in docutils_doc.findall(nodes.Element) for id_ in node["ids"]}
        for node in docutils_doc.findall(nodes.Element):
            if node["ids"]:
                node["ids"] = [id_map[id_] for id_ in node["ids"]]
            if (refid := node.get("refid")) in id_map:
                node["refid"] = id_map[refid]
            if node.get("refuri", "").startswith("#"):
                fragment = node["refuri"][1:]
                if fragment in id_map:
                    node["refuri"] = f"#{id_map[fragment]}"
            if "backrefs" in node:
                node["backrefs"] = [id_map.get(id_, id_) for id_ in node["backrefs"]]

    def create_item_section(
        self,
        item: doorstop.Item,
        domain: "SphinxDoorstopDomain",
        markdown_parser: MystParser | Parser,
    ) -> nodes.section:
        """Create the section of one Doorstop item and register the item in the domain.

        The section holds the item title, its attributes as a field list, and its Markdown text.

        Parameters
        ----------
        item
            Doorstop item to create the section for.
        domain
            Doorstop domain to register the item in, so it can be referenced.
        markdown_parser
            Parser for the item text.

        Returns
        -------
        section
            The item section, without the sections of child items.
        """
        doorstop_item = SphinxDoorstopItem(
            uid=str(item.uid),
            sphinx_doc_name=self.env.current_document.docname,
            source=item,
        )
        domain.add_item(doorstop_item)
        section = nodes.section(ids=[doorstop_item.anchor], names=[item.header])

        # Add heading
        heading = item.header
        if "numbered" in self.options:
            heading = f"{item.level} {heading}"
        section += nodes.title(heading, heading)

        # Add default and custom attributes (if present) to section
        fields = nodes.field_list()

        fields = self.add_default_attributes_to_field_list(item, fields)
        fields = self.add_custom_attributes_to_field_list(
            item, fields, self.config["doorstop_custom_attribute_name_map"]
        )

        section += fields

        docutils_doc = new_document(
            "<doorstop-item>",
            settings=self.state.document.settings,
        )

        # Parse the item text below a synthetic level 1 heading, so MyST does not warn that the text starts
        # below H1. The item header is already the section title, so the synthetic heading is dropped below.
        markdown_parser.parse(f"# item\n\n{doorstop_item.source.text}", docutils_doc)
        self.convert_item_links_to_cross_references(docutils_doc)

        # Scope the ids generated while parsing the item text to this item, so headings with the same text in
        # different items do not produce duplicate HTML ids. References to those ids get the same prefix.
        self.scope_item_ids_and_references(docutils_doc, doorstop_item.anchor)

        # Drop the synthetic heading section and add all parsed nodes from the markdown contents directly to
        # the section. Keep sections after the synthetic section, e.g. from another level 1 heading.
        children = list(docutils_doc.children)
        if children and isinstance(children[0], nodes.section):
            children = list(children[0].children[1:]) + children[1:]
        for child in children:
            section += child

        # Update the URI for all included images that use the assets directory
        page_dir = self.env.doc2path(self.env.docname).parent
        for img in section.findall(nodes.image):
            img["uri"] = doorstop_document_relative_path_to_page_relative_path(img, Path(item.document.path), page_dir)

        return section

    def create_document_section(
        self,
        sphinx_doorstop_document: SphinxDoorstopDocument,
        domain: "SphinxDoorstopDomain",
        markdown_parser: MystParser | Parser,
    ) -> nodes.section:
        """Create the section of a Doorstop document, with the sections of its items nested by level.

        Parameters
        ----------
        sphinx_doorstop_document
            Doorstop document to create the section for, already registered in the domain.
        domain
            Doorstop domain to register the items in.
        markdown_parser
            Parser for the item text.

        Returns
        -------
        section
            The document section.
        """
        doc = sphinx_doorstop_document.source
        document_level_section = nodes.section(ids=[sphinx_doorstop_document.anchor], names=[doc.prefix])
        document_title = get_document_title(doc)
        title_node = nodes.title(document_title, document_title)

        document_level_section += title_node

        # Nest every active item (Doorstop does not return inactive items) in the closest preceding item with a
        # smaller depth, or in the document section if there is none. The stack holds the open sections by depth.
        open_sections: list[tuple[int, str, nodes.section]] = [(0, f"document {doc.prefix}", document_level_section)]
        previous_depth = 0
        for item in doc.items:
            item_section = self.create_item_section(item, domain, markdown_parser)

            while open_sections[-1][0] >= item.depth:
                open_sections.pop()
            _, parent_name, parent_section = open_sections[-1]

            if item.depth > previous_depth + 1:
                logger.info(
                    f"Doorstop item {item.uid} (level {item.level}) skips a level, it is nested in {parent_name} "
                    f"[{item.path}]"
                )

            parent_section += item_section
            open_sections.append((item.depth, f"item {item.uid}", item_section))
            previous_depth = item.depth

        return document_level_section


def default_custom_attribute_formatter(name: str) -> str:
    """Format a custom attribute name by replacing ``_`` and ``-`` by spaces and capitalizing it.

    Parameters
    ----------
    name
        Attribute name as used in the Doorstop item files, e.g. ``invented-by``.

    Returns
    -------
    formatted_name
        The formatted name, e.g. ``Invented by``.
    """
    return name.replace("_", " ").replace("-", " ").capitalize()


def format_custom_attribute_name(name: str, name_map: dict[str, str] | None) -> str:
    """Format a custom attribute name for publishing in the Sphinx build.

    Parameters
    ----------
    name
        Attribute name as used in the Doorstop item files.
    name_map
        Value of :confval:`doorstop_custom_attribute_name_map`. ``None`` uses
        :func:`default_custom_attribute_formatter`, ``{}`` keeps the name as is, and a dictionary maps names to
        published names (falling back to the default formatter, with a warning, for names it does not contain).

    Returns
    -------
    formatted_name
        The name to publish.
    """
    if name_map is None:
        return default_custom_attribute_formatter(name)
    if isinstance(name_map, dict):
        if name_map == {}:
            return name
        if name in name_map:
            return name_map[name]
        logger.warning(
            f"Custom attribute name formatter is a dict but has no entry for {name}, using the default formatter."
        )
        return default_custom_attribute_formatter(name)
    else:
        logger.warning("Invalid custom attribute formatter, using the default formatter.")
        return default_custom_attribute_formatter(name)


def add_doorstop_files_to_sphinx_rebuild_dependencies(doc: doorstop.Document, env: "BuildEnvironment"):
    """Make Sphinx rebuild the current page when the Doorstop document config or one of its item files changes.

    Parameters
    ----------
    doc
        Doorstop document included in the current page.
    env
        Sphinx build environment, of which the current page is the page being read.
    """
    env.note_dependency(doc.config)

    # Also add all items to the document dependencies. Use `_iter()` instead of `items` to also include inactive items.
    # If these change, we also want to rebuild to pick up if they changed to active.
    for item in doc._iter():
        env.note_dependency(item.path)


def doorstop_document_relative_path_to_page_relative_path(img: nodes.image, doc_dir: Path, page_dir: Path) -> str:
    """Convert an image URI relative to the Doorstop document into a URI relative to the current page.

    Sphinx resolves relative image URIs against the directory of the page that contains them. URLs and ``data:``
    URIs are returned unchanged. If no relative path exists (the Doorstop tree is on another Windows drive), the
    absolute path is returned, which Sphinx also accepts.

    Parameters
    ----------
    img
        Image node parsed from the text of a Doorstop item, in the docutils document that the item text was
        parsed into. Its ``uri`` is the image path exactly as written in the item text, relative to the Doorstop
        document directory (for example ``./assets/diagram.png``).
    doc_dir
        Directory of the Doorstop document the item belongs to, i.e. the directory that holds the document's
        ``.doorstop.yml`` and its ``assets`` directory (``doorstop.Document.path``).
    page_dir
        Directory of the Sphinx page (source file, e.g. ``sub/page.rst``) that contains the ``doorstop``
        directive and so the image.

    Returns
    -------
    uri
        The new image URI: relative to ``page_dir``, absolute if no relative path exists, or the original URI for
        URLs and ``data:`` URIs.
    """
    asset_uri = img["uri"]

    if "://" in asset_uri or asset_uri.startswith("data:"):
        return asset_uri
    absolute_asset_path = (doc_dir / Path(asset_uri)).resolve()
    try:
        return Path(os.path.relpath(absolute_asset_path, page_dir.resolve())).as_posix()
    except ValueError:
        return absolute_asset_path.as_posix()
