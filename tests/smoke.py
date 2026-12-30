import asyncio
import os
import ssl
import subprocess
import sys
import tempfile
from pathlib import Path

from aiohttp import web

sys.path.insert(0, "../unifi_mcp")
import run
from tool_catalog import effect
from unifi_mcp_shared.tool_effect import tool_effect

# The release notes repeat upstream's effect rule. Stop if the two ever disagree.
for item in run.CATALOG["tools"]:
    upstream = tool_effect(
        item.get("annotations"), item.get("permission_action"), item.get("risk")
    )
    assert effect(item) == upstream, (item["name"], upstream)

changes = []
logins = []


async def handler(request):
    print("MOCK", request.method, request.path, flush=True)
    data = []
    if request.path == "/api/self/sites":
        raise web.HTTPNotFound()
    if request.path.endswith("/login"):
        logins.append((await request.json())["username"])
        response = web.json_response(
            {"unique_id": "abc", "username": "demo", "isSuperAdmin": False}
        )
        response.set_cookie("TOKEN", "demo")
        response.headers["X-CSRF-Token"] = "abc"
        return response
    if request.method in {
        "PUT",
        "PATCH",
        "DELETE",
        "POST",
    } and not request.path.endswith("/logout"):
        changes.append((request.method, request.path, await request.json()))
    if request.path.endswith(("/stat/sta", "/rest/user")):
        data = [
            {
                "_id": "c" * 24,
                "mac": "02:00:00:00:00:02",
                "name": "old client",
                "ip": "192.168.50.7",
            }
        ]
    if request.path.endswith("/stat/device"):
        data = [
            {
                "mac": "02:00:00:00:00:01",
                "name": "Lab-Switch",
                "type": "usw",
                "model": "US8",
                "state": 1,
                "_id": "a" * 24,
                "adopted": True,
                "ip": "192.168.50.2",
            }
        ]
    if request.path.endswith("/self/sites"):
        data = [{"name": "default", "desc": "Lab", "_id": "b" * 24, "role": "readonly"}]
    if request.path.endswith("/stat/sysinfo"):
        data = [{"version": "10.2.1", "name": "Lab", "hostname": "lab"}]
    return web.json_response({"meta": {"rc": "ok"}, "data": data})


async def simulate(writes):
    changes.clear()
    logins.clear()
    name = "abcd1234-unifi-mcp" if writes else "local-unifi-mcp"
    run.socket.gethostname = lambda: name
    with tempfile.TemporaryDirectory() as tmp:
        run.DATA = Path(tmp)
        subprocess.run(
            [
                "openssl",
                "req",
                "-x509",
                "-newkey",
                "rsa:2048",
                "-nodes",
                "-subj",
                "/CN=localhost",
                "-days",
                "1",
                "-keyout",
                tmp + "/key",
                "-out",
                tmp + "/crt",
            ],
            stderr=subprocess.DEVNULL,
            check=True,
        )
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(tmp + "/crt", tmp + "/key")
        app = web.Application()
        app.router.add_route("*", "/{path:.*}", handler)
        runner = web.AppRunner(app)
        await runner.setup()
        await web.TCPSite(runner, "127.0.0.1", 15443, ssl_context=ctx).start()
        fp = await run.certificate("127.0.0.1", 15443)
        run.PORT = 13337
        import json
        import unittest.mock as mock

        opts = dict(
            gateway="192.168.50.1", username="demo", password="mock", site="default"
        )
        for bad_mode in ("false", "yes", 1, None):
            try:
                run.can_write(dict(opts, write_access=bad_mode))
            except run.SetupError:
                continue
            raise AssertionError("invalid mode accepted")
        assert not run.can_write(opts)
        assert not run.can_write(dict(opts, enable_writes=True))
        assert run.can_write(dict(opts, write_access=True))
        assert (
            run.server_env(
                dict(opts, write_access=True, network_api_key="dummy"),
                "127.0.0.1",
                fp,
                "mock",
            )["UNIFI_NETWORK_API_KEY"]
            == "dummy"
        )
        opts.update(
            write_access=writes, write_username="editor", write_password="edit-test"
        )
        assert run.validate(opts) == ("192.168.50.1", "")
        for bad in ("8.8.8.8", "127.0.0.1", "https://10.0.0.1", "10.0.0.1/path"):
            try:
                run.validate(dict(opts, gateway=bad))
            except run.SetupError:
                continue
            raise AssertionError("invalid gateway accepted")
        attempts = []

        async def starting(host, port=443):
            # A gateway that restarted with the host refuses, times out, then answers.
            attempts.append(host)
            if len(attempts) == 1:
                raise ConnectionRefusedError
            if len(attempts) == 2:
                raise TimeoutError
            return fp

        with (
            mock.patch.object(run, "certificate", starting),
            mock.patch.object(run, "GATEWAY_RETRY", 0),
        ):
            assert await run.reach_gateway("192.168.50.1", 60) == fp
            assert attempts == ["192.168.50.1"] * 3
            # With no wait allowed, one failed attempt ends startup.
            attempts.clear()
            try:
                await run.reach_gateway("192.168.50.1", 0)
            except run.SetupError as e:
                assert "Cannot reach gateway" in str(e)
            else:
                raise AssertionError("unreachable gateway accepted")
            assert len(attempts) == 1
        waits = []

        async def record(host, wait):
            waits.append(wait)
            return fp

        # Only a configured app waits. First-time inspection fails fast.
        for pin, expected in (("", 0), ("0" * 64, run.GATEWAY_WAIT)):
            (run.DATA / "options.json").write_text(
                json.dumps(dict(opts, certificate_sha256=pin))
            )
            with mock.patch.object(run, "reach_gateway", record):
                try:
                    await run.main()
                except run.SetupError as e:
                    assert pin and "No login attempted" in str(e)
            assert waits.pop() == expected
        (run.DATA / "options.json").write_text(
            json.dumps(dict(opts, certificate_sha256="0" * 64))
        )
        with mock.patch.object(run, "certificate", mock.AsyncMock(return_value=fp)):
            try:
                await run.main()
            except run.SetupError as e:
                assert "No login attempted" in str(e)
            else:
                raise AssertionError("wrong pin accepted")
        token = run.internal_token()
        assert token == run.internal_token()
        run.SUPERVISOR = "http://127.0.0.1:15444"
        registered = asyncio.Event()

        async def discovery(request):
            payload = await request.json()
            assert request.headers["Authorization"] == "Bearer fakeSupervisor"
            assert payload == {
                "service": "mcp",
                "config": {"url": f"http://{name}:13337/mcp", "token": token},
            }
            registered.set()
            return web.json_response({"result": "ok", "data": {"uuid": "mock"}})

        sup = web.Application()
        sup.router.add_post("/discovery", discovery)
        sr = web.AppRunner(sup)
        await sr.setup()
        await web.TCPSite(sr, "127.0.0.1", 15444).start()
        real_spawn = asyncio.create_subprocess_exec

        async def local_spawn(*args, **kwargs):
            # The test process runs unprivileged. Restrict test traffic to loopback.
            for key in ("user", "group", "extra_groups"):
                kwargs.pop(key, None)
            assert "SUPERVISOR_TOKEN" not in kwargs["env"]
            assert kwargs["env"]["UNIFI_NETWORK_USERNAME"] == (
                "editor" if writes else "demo"
            )
            assert kwargs["env"]["UNIFI_NETWORK_PASSWORD"] == (
                "edit-test" if writes else "mock"
            )
            assert kwargs["env"]["UNIFI_NETWORK_READ_ONLY"] == str(not writes).lower()
            for action in ("CREATE", "UPDATE", "DELETE", "DESTRUCTIVE"):
                assert (
                    kwargs["env"]["UNIFI_POLICY_NETWORK_" + action]
                    == str(writes).lower()
                )
            assert ("UNIFI_ENABLED_TOOLS" in kwargs["env"]) is not writes
            assert f"{name}:13337" in kwargs["env"]["UNIFI_MCP_ALLOWED_HOSTS"]
            kwargs["env"].update(UNIFI_MCP_HOST="127.0.0.1", UNIFI_NETWORK_PORT="15443")
            return await real_spawn(*args, **kwargs)

        with mock.patch.object(asyncio, "create_subprocess_exec", local_spawn):
            task = asyncio.create_task(
                run.serve(opts, "127.0.0.1", fp, token, "fakeSupervisor")
            )
            try:
                ready = asyncio.create_task(registered.wait())
                await asyncio.wait(
                    [ready, task], timeout=60, return_when=asyncio.FIRST_COMPLETED
                )
                if task.done():
                    await task
                assert registered.is_set()
                async with run.httpx.AsyncClient(trust_env=False) as http:
                    res = await http.post(
                        "http://127.0.0.1:13337/mcp",
                        headers={"Authorization": "Bearer invalid"},
                        json={},
                    )
                    assert res.status_code == 401
                cli = await real_spawn(
                    os.environ["HA_PYTHON"],
                    "ha_client.py",
                    env={
                        "PATH": os.environ["PATH"],
                        "TEST_TOKEN": token,
                        "READ_SET": ",".join(sorted(run.READS)),
                        "WRITE_SET": ",".join(sorted(run.WRITES)),
                        "WRITES": "1" if writes else "0",
                    },
                )
                assert await asyncio.wait_for(cli.wait(), 45) == 0
                assert logins and set(logins) == ({"editor"} if writes else {"demo"})
                endpoint = "/proxy/network/api/s/default/rest/device/" + "a" * 24
                expected = [
                    ("PUT", endpoint, {"name": "New name"}),
                    ("PUT", endpoint, {"led_override": "off"}),
                ]
                expected.append(
                    (
                        "PUT",
                        "/proxy/network/api/s/default/rest/user/" + "c" * 24,
                        {"name": "New client"},
                    )
                )
                assert changes == (expected if writes else []), changes
            finally:
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
                await runner.cleanup()
                await sr.cleanup()
    print(
        "PASS: gateway validation, pin rejection, auth, mock discovery, tool list, mock read and write exclusions"
    )


for mode in (False, True, False):
    asyncio.run(simulate(mode))
