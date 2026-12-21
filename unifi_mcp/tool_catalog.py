"""Read and write split of the upstream tool catalog.

The launcher and the release notes both use this, so the changelog describes
exactly what the app exposes. Standard library only.
"""

import re

NAME = re.compile(r"unifi_[a-z0-9_]+")


def classify(catalog):
    """Return the read, write and helper tool names of an upstream manifest.

    A Network operation is a read only when the manifest marks it twice: its
    permission action is "read" and its annotation says read-only. Every other
    operation is a write. Helpers sit outside the operation map, such as the
    generic execute and batch dispatchers.
    """
    domain = set(catalog["module_map"])
    reads = {
        item["name"]
        for item in catalog["tools"]
        if item["name"] in domain
        and item.get("permission_action") == "read"
        and item.get("annotations", {}).get("readOnlyHint") is True
    }
    helpers = {item["name"] for item in catalog["tools"]} - domain
    return reads, domain - reads, helpers
