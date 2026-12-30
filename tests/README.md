# Verification

The 0.3.0 test run used the pinned UniFi Network MCP 0.60.0 release on Linux x86-64 with Python 3.13.5. A second Python 3.14.11 environment used Home Assistant Core 2026.12.2 and MCP 2.3.0. Tests use generated TLS certificates, synthetic gateway data and a mock Supervisor. No home credentials or external gateway are required.

- The clean runtime install from 52 hash-pinned wheel packages passed pip check. The build adapts aiounifi 95 to Python JSON. The native orjson distribution is absent in the app. The separate test fixture runs HA Core with its own dependencies.
- pip-audit 2.10.1 reported no known vulnerabilities for the app runtime lock during development. This scan excludes the OS, base image, HA Core and CI tooling. It does not guarantee safety.
- Checked wheel resolution for both supported architectures, validated the Actions YAML with actionlint and verified five updater tests. Simulating a previous 0.59.0 pin produced a 0.60.0 lock and an app patch bump. A second run reproduced the same digest. That synthetic bump is excluded from this release.
- The live Python MCP process on loopback passed three starts with 105, 224 and 105 tools. Tests exercise local and repository hostname discovery, authentication, TLS fingerprint mismatch, account switching and malformed write options. HA's client translates the schemas, its native filter hides the 113 Network write operations and its MCP client reads a simulated switch.
- Three representative writes (device rename, client rename and device LED) passed with exact expected HTTP methods, paths and bodies against the fake controller. Confirmation without a preview, changed arguments and replay were refused. The tests verify that generic dispatch, reboots, network creation and deletion are available only in write mode. The write catalog includes all 218 Network operations and six helpers in eager mode. The seventh helper from the upstream manifest, load_tools, is lazy-mode only. All 113 write schemas retain confirmation and preview-token fields. No real infrastructure changes were made.

The 0.4.0 test run used UniFi Network MCP 0.60.2 with Python 3.13.18, and Home Assistant Core 2026.12.2 with Python 3.14.6 and MCP 2.3.0.

- Sixteen updater tests passed without network access. They cover the three-day wait, the catalog comparison and the refusal of a wheel the lock does not pin.
- The smoke test passed three starts with the shared read and write split. It now covers the startup wait: a gateway that refuses, times out and then answers, the single attempt of a first-time inspection and the 15-minute allowance of a configured app. A separate check against real sockets saw refused, reset and non-TLS connections before the certificate was read.
- Simulating a 0.60.3 update twice from clean copies produced the same digest and a changelog entry reporting 105 read and 113 write operations with no tool changes. This used uv 0.11.32 instead of the pinned 0.13.15. That synthetic bump is excluded from this release.
- Both architectures resolved and pip-audit 2.10.1 reported no known vulnerabilities. The Docker image was not built in this run, and a real power cut was not tested.

A later run covered the seven-day cap and upstream's move from `unifi_execute` and `unifi_batch` to `unifi_read`, `unifi_change` and `unifi_disrupt` in unifi-mcp-shared 0.7.0.

- Seventeen updater tests passed without network access.
- The smoke test passed three starts on UniFi Network MCP 0.60.2 and again on 0.62.1, installed from a rehearsed lock. On 0.62.1 it checked that each helper refuses a tool of another effect before anything reaches the gateway. The previous test failed on 0.62.1, as expected.
- The Docker image was not built in this run.

A later run covered writes that move between an ordinary change and a disruptive one, on UniFi Network MCP 0.64.1 with Python 3.13.18, and Home Assistant's client on Python 3.14.6.

- Twenty updater tests passed without network access.
- The smoke test passed three starts. It now compares the copied effect rule with the installed package on all 224 tools. The copy also matched the ten rule cases upstream ships in `tool_effect_cases.json`.
- Given the 0.62.1 and 0.64.1 manifests, the updater listed 39 writes that became disruptive. The published 0.4.2 entry had reported no reclassified tools and is corrected.
- Wheel resolution for both architectures, pip-audit and the Docker image were not run here. The dependency lock is unchanged.

From a clean checkout on Linux with Python 3.13, uv, Docker and OpenSSL use `bash scripts/check.sh`. The read-only audit subset is `AUDIT_ONLY=1 bash scripts/check.sh`. Tests bind loopback ports 13337, 15443 and 15444. They skip UID changes for the local test server.

The [initial GitHub verification job](https://github.com/MonsterWest/ha-unifi-mcp/actions/runs/50451611979) passed, including the Docker build and import check. An actual automated upgrade, ARM runtime, OAuth and live gateway operations require separate deployment verification. The Actions workflow runs the Docker build before publishing a candidate.
