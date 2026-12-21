"""HAOS launcher for the audited UniFi Network MCP tool set."""

import asyncio
import hashlib
import ipaddress
import json
import os
import re
import secrets
import shutil
import signal
import socket
import ssl
import sys
from importlib.metadata import distribution
from pathlib import Path

import httpx2 as httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from tool_catalog import NAME, classify

DATA = Path("/data")
PORT = 3000
# A gateway that restarts with the host, as after a power cut, takes minutes to answer.
GATEWAY_WAIT = 900
GATEWAY_RETRY = 10
DIST = distribution("unifi-network-mcp")
CATALOG = json.loads(
    DIST.read_text("tools_manifest.json")
    or DIST.locate_file("unifi_network_mcp/tools_manifest.json").read_text()
)
READS, WRITES, _ = classify(CATALOG)
DOMAIN = READS | WRITES
SUPERVISOR = "http://supervisor"
PRIVATE = [
    ipaddress.ip_network(x) for x in ("192.168.0.0/16", "10.0.0.0/8", "172.16.0.0/12")
]


class SetupError(Exception):
    pass


def hostname():
    # Supervisor sets Docker's hostname to the repository-qualified app DNS name.
    name = socket.gethostname().lower().replace("_", "-")
    if not re.fullmatch(r"(?:local|[a-f0-9]{8})-unifi-mcp", name):
        raise SetupError("Unexpected Supervisor hostname. Check the app slug.")
    return name


def can_write(opts):
    # Never reinterpret the old three-write opt-in as permission for every write.
    enabled = opts.get("write_access", False)
    if type(enabled) is not bool:
        raise SetupError("Write access must be a boolean.")
    if enabled and bool(opts.get("write_username", "").strip()) != bool(
        opts.get("write_password")
    ):
        raise SetupError("Set both optional write credentials or leave both blank.")
    return enabled


def validate(opts):
    try:
        host = ipaddress.IPv4Address(opts["gateway"].strip())
        if not any(host in n for n in PRIVATE):
            raise ValueError
    except (ValueError, KeyError):
        raise SetupError(
            "Enter the gateway's private IPv4 address without https:// or port."
        )
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", opts.get("site", "")):
        raise SetupError("Use the internal Network site name, normally default.")
    fp = opts.get("certificate_sha256", "").replace(":", "").replace(" ", "").lower()
    if fp and not re.fullmatch("[0-9a-f]{64}", fp):
        raise SetupError("Enter the 64 SHA-256 hex digits, optionally colon-separated.")
    return str(host), fp


async def certificate(host, port=443):
    # Certificate inspection only. No HTTP or authentication data on this connection.
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    _, writer = await asyncio.wait_for(asyncio.open_connection(host, port, ssl=ctx), 8)
    try:
        der = writer.get_extra_info("ssl_object").getpeercert(binary_form=True)
        return hashlib.sha256(der).hexdigest()
    finally:
        writer.close()


async def reach_gateway(host, wait):
    # Retry only the certificate read. No login is attempted until the pin matches.
    loop = asyncio.get_running_loop()
    deadline = loop.time() + wait
    waiting = False
    while True:
        try:
            presented = await certificate(host)
        except (OSError, TimeoutError):
            if loop.time() >= deadline:
                raise SetupError(
                    "Cannot reach gateway HTTPS. Check LAN IP, routing and port 443."
                )
            if not waiting:
                print(
                    f"Gateway not reachable yet. Retrying for up to {wait // 60} minutes.",
                    flush=True,
                )
                waiting = True
            await asyncio.sleep(GATEWAY_RETRY)
        else:
            if waiting:
                print("Gateway reachable. Continuing startup.", flush=True)
            return presented


def internal_token():
    path = DATA / "mcp.token"
    if not path.exists():
        with path.open("x") as out:
            out.write(secrets.token_urlsafe(48))
    token = path.read_text().strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{64}", token):
        raise SetupError(
            "Invalid internal token file. Restore the app data or reinstall."
        )
    return token


def server_env(opts, host, fp, token):
    if not opts.get("username", "").strip() or not opts.get("password"):
        raise SetupError("Set the dedicated local UniFi username and password.")
    if not READS or not WRITES or not all(NAME.fullmatch(x) for x in DOMAIN):
        raise SetupError("Invalid upstream tool manifest.")
    enabled = can_write(opts)
    prefix = "write_" if enabled and opts.get("write_username", "").strip() else ""
    write_policy = str(enabled).lower()
    # Eager loads every operation, including new ones. In read-only mode omit indirect dispatchers.
    selection = {} if enabled else {"UNIFI_ENABLED_TOOLS": ",".join(sorted(READS))}
    if opts.get("network_api_key", "").strip():
        selection["UNIFI_NETWORK_API_KEY"] = opts["network_api_key"].strip()
    return dict(
        PATH=os.environ["PATH"],
        HOME="/tmp",
        PYTHONDONTWRITEBYTECODE="1",
        UNIFI_NETWORK_HOST=host,
        UNIFI_NETWORK_SITE=opts["site"],
        UNIFI_NETWORK_USERNAME=opts[prefix + "username"].strip(),
        UNIFI_NETWORK_PASSWORD=opts[prefix + "password"],
        UNIFI_NETWORK_PORT="443",
        UNIFI_NETWORK_VERIFY_SSL="true",
        UNIFI_NETWORK_SSL_FINGERPRINT=fp,
        UNIFI_NETWORK_CONTROLLER_TYPE="proxy",
        UNIFI_NETWORK_WEBSOCKET_ENABLED="false",
        UNIFI_DEFER_CONTROLLER_INIT="true",
        UNIFI_TOOL_REGISTRATION_MODE="eager",
        UNIFI_META_TOOLS_ENABLED=write_policy,
        **selection,
        UNIFI_NETWORK_REDACT_SENSITIVE_FIELDS="true",
        UNIFI_NETWORK_READ_ONLY="false" if enabled else "true",
        UNIFI_POLICY_NETWORK_CREATE=write_policy,
        UNIFI_POLICY_NETWORK_UPDATE=write_policy,
        UNIFI_POLICY_NETWORK_DELETE=write_policy,
        UNIFI_POLICY_NETWORK_DESTRUCTIVE=write_policy,
        UNIFI_TOOL_PERMISSION_MODE="confirm",
        UNIFI_PREVIEW_TOKEN_TTL_SECONDS="300",
        UNIFI_REQUIRE_PREVIEW_TOKEN="true",
        UNIFI_MCP_HOST="0.0.0.0",
        UNIFI_MCP_PORT=str(PORT),
        UNIFI_MCP_ALLOWED_HOSTS=f"127.0.0.1:{PORT},{hostname()}:{PORT}",
        UNIFI_MCP_HTTP_ENABLED="true",
        UNIFI_MCP_HTTP_FORCE="true",
        UNIFI_MCP_HTTP_TRANSPORT="streamable-http",
        UNIFI_MCP_STDIO_ENABLED="false",
        UNIFI_MCP_HTTP_AUTH_TOKEN=token,
        UNIFI_MCP_ENABLE_DNS_REBINDING_PROTECTION="true",
    )


def check_tools(result, writes):
    names = {t.name for t in result.tools}
    if (
        result.next_cursor
        or len(names) != len(result.tools)
        or (not writes and names != READS)
        or (writes and not DOMAIN <= names)
    ):
        raise SetupError(f"Unexpected MCP tool list ({len(names)} entries). Stopping.")
    for tool in result.tools:
        if tool.name not in DOMAIN:
            continue
        props = tool.input_schema.get("properties")
        if (
            not isinstance(props, dict)
            or not tool.annotations
            or tool.annotations.read_only_hint is not (tool.name in READS)
        ):
            raise SetupError(f"Unexpected classification for {tool.name}.")
        if tool.name in WRITES and not {"confirm", "preview_token"} <= props.keys():
            raise SetupError(f"Missing preview protection for {tool.name}.")


async def audit(token, writes):
    url = f"http://127.0.0.1:{PORT}/mcp"
    async with httpx.AsyncClient(trust_env=False, timeout=8) as client:
        if (await client.post(url, json={})).status_code != 401:
            raise SetupError("Internal MCP authentication check failed.")
        client.headers["Authorization"] = "Bearer " + token
        async with (
            streamable_http_client(url, http_client=client) as (r, w, *_),
            ClientSession(r, w) as session,
        ):
            await session.initialize()
            result = await session.list_tools()
            check_tools(result, writes)


async def discover(token, supervisor_token):
    body = {
        "service": "mcp",
        "config": {"url": f"http://{hostname()}:{PORT}/mcp", "token": token},
    }
    async with httpx.AsyncClient(trust_env=False, timeout=10) as client:
        for attempt in range(6):
            try:
                res = await client.post(
                    SUPERVISOR + "/discovery",
                    json=body,
                    headers={"Authorization": "Bearer " + supervisor_token},
                )
                if res.is_success and res.json().get("result") == "ok":
                    return
            except (httpx.HTTPError, ValueError):
                pass
            if attempt < 5:
                await asyncio.sleep(5)
    raise SetupError(
        "Supervisor discovery failed. Check Supervisor logs and the app's discovery permission."
    )


async def serve(opts, host, fp, token, supervisor_token):
    env = server_env(opts, host, fp, token)
    # Drop privileges for the MCP server. It receives no Supervisor credential.
    child = await asyncio.create_subprocess_exec(
        shutil.which("unifi-network-mcp"),
        env=env,
        user=65534,
        group=65534,
        extra_groups=[],
        cwd="/tmp",
    )
    try:
        for _ in range(120):
            if child.returncode is not None:
                raise SetupError("UniFi MCP exited during startup. Check the app log.")
            try:
                _, writer = await asyncio.open_connection("127.0.0.1", PORT)
                writer.close()
                break
            except OSError:
                await asyncio.sleep(0.5)
        else:
            raise SetupError("Timed out waiting for the MCP process.")
        writes = can_write(opts)
        await asyncio.wait_for(audit(token, writes), 25)
        extra = (
            f"{len(WRITES)} write operations enabled, including destructive operations"
            if writes
            else "writes disabled"
        )
        print(
            f"PASS: Network MCP {DIST.version}, authentication required, {len(READS)} read operations, {extra}.",
            flush=True,
        )
        await discover(token, supervisor_token)
        print(
            "Discovery sent. Confirm MCP Client in Devices & services. Test gateway login with list_devices.",
            flush=True,
        )
        await child.wait()
        raise SetupError("The MCP process stopped.")
    finally:
        if child.returncode is None:
            child.terminate()
            try:
                await asyncio.wait_for(child.wait(), 8)
            except TimeoutError:
                child.kill()
                await child.wait()


async def main():
    os.umask(0o077)
    asyncio.get_running_loop().add_signal_handler(
        signal.SIGTERM, asyncio.current_task().cancel
    )
    opts = json.loads((DATA / "options.json").read_text())
    host, fp = validate(opts)
    # A configured app waits for a gateway that is still starting. First-time inspection fails fast.
    presented = await reach_gateway(host, GATEWAY_WAIT if fp else 0)
    if not fp:
        print(
            "Certificate inspection only. No login attempted. SHA-256 =",
            presented,
            flush=True,
        )
        print(
            "Verify independently, save fingerprint and local credentials, then restart.",
            flush=True,
        )
        return
    if not secrets.compare_digest(fp, presented):
        raise SetupError(
            "Gateway certificate changed or incorrect. No login attempted. Verify independently."
        )
    await serve(opts, host, fp, internal_token(), os.environ["SUPERVISOR_TOKEN"])


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except asyncio.CancelledError:
        pass
    except SetupError as exc:
        sys.exit(str(exc))
    except Exception as exc:
        sys.exit(
            f"App startup failed ({type(exc).__name__}). Check versions and configuration."
        )
