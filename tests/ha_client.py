import asyncio
import os
import re
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from homeassistant.components.mcp import _namespaced_tool
from homeassistant.components.mcp.coordinator import (
    ModelContextProtocolTool,
    _tool_annotations,
    mcp_client,
    static_token_manager,
)
from homeassistant.components.mcp_server.server import (
    _format_tool,
    async_get_api_instance,
)
from homeassistant.core import Context
from homeassistant.helpers import llm
from probatio import from_openapi


async def test():
    async with mcp_client(
        None,
        "http://127.0.0.1:13337/mcp",
        static_token_manager(os.environ["TEST_TOKEN"]),
    ) as (s, info):
        tools = (await s.list_tools()).tools
        writes = os.environ["WRITES"] == "1"
        reads = set(os.environ["READ_SET"].split(","))
        selected = set(os.environ["WRITE_SET"].split(","))
        names = {t.name for t in tools}
        if writes:
            assert selected | reads <= names
        else:
            assert names == reads
        errors = []
        for t in tools:
            try:
                from_openapi(t.input_schema)
            except Exception as ex:
                errors.append((t.name, str(ex)[:90]))
        assert not errors, errors
        mapped = {}
        for t in tools:
            tool = ModelContextProtocolTool(
                t.name,
                t.title,
                t.description,
                from_openapi(t.input_schema),
                "http://127.0.0.1:13337/mcp",
                SimpleNamespace(source="hassio"),
                static_token_manager(os.environ["TEST_TOKEN"]),
                _tool_annotations(t.annotations),
            )
            mapped[t.name] = _namespaced_tool("unifi-network-mcp", tool)
            final = _format_tool(mapped[t.name], None)
            if t.name in selected | reads:
                assert final.annotations.read_only_hint is (t.name in reads)
            assert "properties" in final.input_schema
            if t.name in selected:
                assert {"confirm", "preview_token"} <= set(
                    final.input_schema["properties"]
                )
        for read_only in (True, False):
            instance = SimpleNamespace(tools=list(mapped.values()))
            with patch.object(llm, "async_get_api", AsyncMock(return_value=instance)):
                seen = await async_get_api_instance(None, "unifi", None, read_only)
                if read_only:
                    assert not {mapped[x].name for x in selected & names} & {
                        t.name for t in seen.tools
                    }
                else:
                    assert len(seen.tools) == len(tools)
        print("HA schema and read-only filter checks passed", len(tools))

        async def invoke(name, /, **args):
            item = mapped[name]
            response = await item.async_call(
                None,
                llm.ToolInput(item.name, args),
                llm.LLMContext(
                    "mcp_server", Context(user_id="a" * 32), "en", "assist", None
                ),
            )
            return str(response.data)

        assert "Lab-Switch" in await invoke("unifi_list_devices")
        if writes:
            assert {
                "unifi_reboot_device",
                "unifi_update_device_radio",
                "unifi_create_network",
                "unifi_delete_network",
            } <= names
            # Shared 0.7.0 replaced the run-anything helpers with one helper per effect.
            typed = {"unifi_read", "unifi_change", "unifi_disrupt"}
            assert typed <= names or {"unifi_execute", "unifi_batch"} <= names
            if typed <= names:
                assert not {"unifi_execute", "unifi_batch"} & names
                for name in typed:
                    hint = _format_tool(mapped[name], None).annotations.read_only_hint
                    assert hint is (name == "unifi_read"), name
                assert "Lab-Switch" in await invoke(
                    "unifi_read", tool="unifi_list_devices"
                )
                # A helper refuses any tool of another effect before it reaches the gateway.
                reboot = {
                    "tool": "unifi_reboot_device",
                    "arguments": {"mac_address": "02:00:00:00:00:01", "confirm": True},
                }
                rename = {
                    "tool": "unifi_rename_device",
                    "arguments": {
                        "mac_address": "02:00:00:00:00:01",
                        "name": "Never applied",
                        "confirm": True,
                    },
                }
                for helper, call in (
                    ("unifi_read", reboot),
                    ("unifi_read", rename),
                    ("unifi_change", reboot),
                    ("unifi_disrupt", rename),
                ):
                    refused = await invoke(helper, **call)
                    assert "wrong_tool" in refused, (helper, refused)
                    assert "Nothing was sent" in refused, (helper, refused)
                # The right helper still demands a preview first.
                assert "preview_required" in await invoke("unifi_change", **rename)
                print("HA typed helper checks passed")
            for name, change in (
                ("unifi_rename_device", {"name": "New name"}),
                ("unifi_set_device_led", {"led_state": "off"}),
                ("unifi_rename_client", {"name": "New client"}),
            ):
                args = dict(
                    mac_address="02:00:00:00:00:02"
                    if name == "unifi_rename_client"
                    else "02:00:00:00:00:01",
                    **change,
                )
                denied = await invoke(name, **args, confirm=True)
                assert "preview_required" in denied, denied
                preview = await invoke(name, **args)
                token = re.search(
                    r"""preview_token['"\ ]*:\s*['"\ ]*([A-Za-z0-9_-]+)""", preview
                )
                assert token, preview
                approved = dict(args, confirm=True, preview_token=token[1])
                altered = {**approved, "mac_address": "02:00:00:00:00:09"}
                assert "preview_required" in await invoke(name, **altered)
                preview = await invoke(name, **args)
                approved["preview_token"] = re.search(token.re, preview)[1]
                result = await invoke(name, **approved)
                assert "successfully" in result, result
                assert "preview_required" in await invoke(name, **approved)
            print("HA preview, confirmation and replay checks passed")
        else:
            for name in [
                "unifi_rename_device",
                "unifi_reboot_device",
                "unifi_execute",
                "unifi_batch",
                "unifi_read",
                "unifi_change",
                "unifi_disrupt",
                "unifi_create_network",
                "unifi_delete_network",
            ]:
                arguments = (
                    {
                        "tool": "unifi_reboot_device",
                        "arguments": {
                            "mac_address": "02:00:00:00:00:01",
                            "confirm": True,
                        },
                    }
                    if name in ("unifi_execute", "unifi_change", "unifi_disrupt")
                    else {}
                )
                denied = await s.call_tool(name, arguments)
                assert denied.is_error and "Unknown tool" in str(denied), (name, denied)
        print("PASS: write switch and upstream catalog")


asyncio.run(test())
