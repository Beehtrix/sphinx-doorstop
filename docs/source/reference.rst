Reference
=========

Configuration
-------------

.. confval:: doorstop_root
    :type: ``str | Path``

    The root directory of the Doorstop tree. Relative to Sphinx's 'conf.py'
    file. Default ``"."``.

.. confval:: doorstop_custom_attribute_name_map
    :type: ``dict[str, str] | None``

    A dictionary that maps custom attribute names to publish names. For example::

        doorstop_custom_attribute_name_map = {"invented-by": "Author"}

    If an attribute name is not present in the dictionary this is logged as a warning.

    If omitted or set to ``None``, a default formatter will be used that replaces separators with spaces and capitalizes
    the name. The used function is shown below.

    .. literalinclude:: ../../src/sphinx_doorstop/directives.py
        :pyobject: default_custom_attribute_formatter

    If it is set to ``{}``, the default formatter is not used, and missing attribute names are not logged as warning.

Directives
----------

.. rst:directive:: .. doorstop:document:: <prefix>

    Include all items from a document with ``<prefix>``.

    .. rst:directive:option:: numbered

        Add the `Doorstop item level`_ as heading number for every item in this
        document.

Roles
-----

.. rst:role:: doorstop:ref

    Reference a Doorstop item by its UID, or a Doorstop document by its prefix.
    The item or document must be included in the Sphinx project with
    :rst:dir:`doorstop:document`. For example:

    .. code-block:: rst

        See :doorstop:ref:`REQ001`, or all requirements in :doorstop:ref:`REQ`.

    The link text is the UID or prefix. To use another text, add the target in
    angle brackets:

    .. code-block:: rst

        See :doorstop:ref:`the first requirement <REQ001>`.

    Sphinx logs a warning if the item or document is not found.

    Sphinx's `any role`_ finds Doorstop items and documents as well.

Links between items
-------------------

In the text of an item, use a normal Markdown link to the file of another item.
These links also work in editors and on sites such as GitHub:

.. code-block:: markdown

    See [REQ002](REQ002.md), or [the test](../tests/TST001.md) in another document.

The link becomes a reference to the item in the Sphinx build, also if that item
is included on another page. As with :rst:role:`doorstop:ref`, the linked item
must be included in the Sphinx project.

.. _any role: https://www.sphinx-doc.org/en/master/usage/referencing.html#role-any
.. _Doorstop item level: https://doorstop.readthedocs.io/en/latest/reference/item.html#level
