"""Exceptions raised by the extension."""

from sphinx.errors import SphinxError


class SphinxDoorstopError(SphinxError):
    """Error that aborts the Sphinx build, e.g. when the Doorstop tree or a document cannot be found."""

    category = "doorstop"
