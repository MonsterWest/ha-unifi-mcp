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


def effect(item):
    """Return what upstream lets a tool do: "read", "change" or "disrupt".

    Upstream's helpers run a tool only under its own effect: unifi_change refuses
    a disruptive tool and unifi_disrupt refuses an ordinary change. This repeats
    upstream's rule (unifi_mcp_shared.tool_effect) so the release notes can apply
    it to a manifest read from a wheel that is never installed. The smoke test
    compares the two on the installed package.
    """
    hints = item.get("annotations") or {}
    action = item.get("permission_action")
    destructive = hints.get("destructiveHint")
    if hints.get("readOnlyHint") is True and action in (None, "read"):
        return "read"
    if (
        action == "delete"
        or destructive is True
        or item.get("risk") not in (None, "none")
    ):
        return "disrupt"
    return "change" if destructive is False or action is not None else "disrupt"
