"""Parallel builds: the extension declares itself parallel read safe, so the domain must support merging."""

import copy

import pytest
from helpers import doorstop_domain, item_anchor, link_anchors
from sphinx.testing.util import SphinxTestApp
from sphinx.util.parallel import parallel_available

pytestmark = pytest.mark.sphinx("html", testroot="references", freshenv=True)


def test_domain_data_can_be_merged_when_parallel_read_is_allowed(
    app: SphinxTestApp,
) -> None:
    """Platform independent check: Sphinx calls ``merge_domaindata`` after every parallel read."""
    app.build()
    if not app.is_parallel_allowed("read"):
        pytest.skip("Extension does not declare parallel read safety")

    domain = doorstop_domain(app)
    uids = sorted(item.uid for item in domain.get_items())
    prefixes = sorted(doc.prefix for doc in domain.get_documents())
    assert "REQ001" in uids  # the 'requirements' page contributes entries, so the merge has something to restore

    # Simulate the data a sub process would return after reading the 'requirements' page: it also holds the
    # entries of the other pages, which must not be merged again
    subprocess_data = {key: copy.copy(value) for key, value in domain.data.items()}
    domain.clear_doc("requirements")

    domain.merge_domaindata({"requirements"}, subprocess_data)

    assert sorted(item.uid for item in domain.get_items()) == uids
    assert sorted(doc.prefix for doc in domain.get_documents()) == prefixes


@pytest.mark.skipif(not parallel_available, reason="Sphinx only reads in parallel on POSIX")
@pytest.mark.sphinx(parallel=2)
def test_parallel_build_resolves_references(app: SphinxTestApp, warning) -> None:
    app.build()

    assert "WARNING" not in warning.getvalue()
    assert f"requirements#{item_anchor('REQ002')}" in link_anchors(app, "usage")
