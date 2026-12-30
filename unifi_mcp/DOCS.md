# UniFi Network MCP setup

Home Assistant OS keeps the MCP server running when you close your laptop. Enable **Start on boot** and **Watchdog** after setup so it returns when the host restarts. Home Assistant's **MCP Client** connects to the app internally. Home Assistant's **Model Context Protocol** server gives your AI client an authenticated URL. A separate HA-MCP add-on is optional.

## Check your installation

On your phone or computer, open **Settings → System → Repairs → ⋮ → System information**. Check these three fields in the Home Assistant Core section before installing.

| Field | Required value |
| --- | --- |
| Installation type | Home Assistant OS (Home Assistant Operating System) |
| Core version | 2026.12.0 or newer. The separate OS version has its own numbering. |
| CPU architecture | `amd64` for 64-bit Intel or AMD, or `aarch64` for 64-bit ARM |

The app runs on the Home Assistant host. Your phone, tablet or laptop is just the client. Examples include a Green, Yellow, Raspberry Pi 4 or 5 running 64-bit HAOS, an x86-64 mini PC running HAOS directly, or an HAOS virtual machine. Keep the host and any VM awake for continuous access. ARM64 dependencies have been checked, and physical ARM testing is pending.

**On a NAS or home server**, check how you deployed Home Assistant. An HAOS virtual machine includes Supervisor and the Apps page. A Home Assistant Container installation managed through Docker or Compose lacks those features. Container users can host [sirkirby's server](https://github.com/sirkirby/unifi-mcp) separately. This wrapper does not target legacy Core-only or Supervised installations, or 32-bit systems.

[Check system information](https://www.home-assistant.io/more-info/system-information/) · [Compare installation types](https://www.home-assistant.io/installation/)

## Check your UniFi console

This package expects UniFi OS with the Network application on HTTPS port 443. A standalone Network Server on port 8443, a cloud Site Manager URL or a DNS name will not work in the gateway field.

If you already have the local preview, read **Moving from a local install** below before starting.

## 1. Install the app

In **Settings → Apps → Install app → ⋮ → Repositories**, add the following address and confirm. You can also [open the repository dialog directly](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FMonsterWest%2Fha-unifi-mcp).

```text
https://github.com/MonsterWest/ha-unifi-mcp
```

Install **UniFi Network MCP** from the new repository. Allow time for the local build. Keep automatic updates off while evaluating it.

## 2. Verify the console before signing in

1. In the app's **Configuration** tab, enter the **UniFi gateway** as a private IPv4 address, for example `192.168.1.1`. Omit `https://`, the port and any path. Set **Network site ID** to the internal site name, usually `default`.
2. Leave the fingerprint, credentials and key blank. Leave **Allow writes** off. Save and start the app.
3. Open **Log**. The app prints `Certificate inspection only` and a SHA-256 fingerprint, then exits. No login occurs.
4. On a trusted device, inspect the certificate for the same console on port 443 using an independently trusted connection or compare it with a known-good certificate record. In the certificate viewer, open the leaf certificate and find its SHA-256 fingerprint. Match **all 64 hexadecimal characters**. Spaces, colons and letter case do not matter. Do not rely on the log alone. Stop if the identity is uncertain or the values differ.
5. Enter the verified value under **Gateway SHA-256 certificate fingerprint**. Keep the same gateway address.

## 3. Give the app read access

In UniFi Network, open **Admins** and add a dedicated local account. Restrict it to local access and grant **Network → View Only**. Remove unrelated application permissions where available. Use a unique password. [UniFi admin guide](https://help.ui.com/hc/en-us/articles/28692158912279-Adding-Admins-in-UniFi)

In **Configuration**, enter the local account under **UniFi username** and **UniFi password**. Leave the two write fields and the API key empty for the first test. Save and start the app.

Look for **PASS**, **writes disabled** and **Discovery sent** in **Log**. PASS verifies the app's internal authentication and tool list. Your first live query tests the UniFi account. Once setup succeeds, enable **Start on boot** and **Watchdog**.

## 4. Connect Home Assistant

1. In **Settings → Devices & services**, confirm the discovered **Model Context Protocol Client** for `unifi-network-mcp`. Discovery supplies the internal URL and bearer token automatically. Keep port 3000 internal.
2. Open **Settings → System → AI**. If the **Model Context Protocol** card offers **Enable**, select it. Find `unifi-network-mcp` under **Individual URLs**. If you just enabled the server, review the Main URL settings now. By default it may expose all available toolsets to authorized administrators. Restrict it to the sets you intend to share.
3. Choose one route below. Copy the URL for that route. Use the external HTTPS address for a cloud client, for example the remote address supplied by Home Assistant Cloud. A cloud client cannot reach `homeassistant.local` or a private LAN IP directly.

**If you already use the Main URL for other tools**, copy the **Individual URL** beside `unifi-network-mcp` for a separate connector. Leave the existing Main URL settings alone. The individual URL requires an administrator account and ignores the Main URL filters, including Read-only. Keep **Allow writes** off in the app. Copy the URL from your own installation because its suffix depends on the repository.

**If the Main URL is dedicated to UniFi**, open its gear. Turn **Expose all AI tools** off. Select only `unifi-network-mcp`. Turn **Require an administrator account** and **Read-only** on. Submit and copy the **Main URL** ending in `/api/mcp`. These choices affect every client using that URL. A separate HA-MCP webhook can keep its existing configuration.

The URL selects a toolset. It does not limit the underlying Home Assistant account's other permissions. Only authorize clients you trust. [Home Assistant MCP URL and access options](https://www.home-assistant.io/integrations/mcp_server/)

## 5. Connect Claude and test a live read

1. In Claude on the web, open **Connectors → Add → Add custom connector**. Name it **UniFi Network** and paste the Home Assistant HTTPS URL you just chose. Select **Add**.
2. If prompted, select **Sign in now** and **Use Claude's published identity**. Add the connector, select **Connect** and sign in through Home Assistant. Enter UniFi credentials only in the app configuration. Keep approval prompts enabled.
3. In a fresh chat, enable just this connector and ask the following.

> Use the UniFi Network connector to call unifi_list_devices now. Return model, status and firmware for adopted devices. Omit MAC addresses, serial numbers and IPs. If the call fails, tell me which step failed. Make no changes.

Expand the tool call. A client may add a prefix to its name. Compare one model and status with UniFi Network. A response from memory or a list of available tools does not verify connectivity. If you use another assistant, follow [Home Assistant's client instructions](https://www.home-assistant.io/integrations/mcp_server/) with the same URL and test.

## Optional Network API key

Basic device inventory works with the local account. Some tools, including DPI application lookups and certain firewall zone changes, also use the Network Integration API.

1. Open **UniFi Network → Integrations** on the target console. On some versions, look under **Settings → Control Plane → Integrations** or **Settings → API Keys**. Select **Create New API Key**. Use a dedicated key with the least access available. [UniFi local API guidance](https://help.ui.com/hc/en-us/articles/31228198640023-External-Hotspot-API-for-Authorization-Clients)
2. Copy the key privately to **Settings → Apps → UniFi Network MCP → Configuration → UniFi Network API key (optional)**. Retain the local username, password and verified fingerprint. Save and restart.
3. With writes still off, ask the assistant to call `unifi_list_dpi_categories` with a limit of 3. Inspect the actual result for success. This tests an API-key-only operation. Device inventory alone cannot validate the key.

The configured key is passed to the server in both modes and can have privileges independent of the local login. Revoke unused keys. Never send one to a chat, issue, workflow or webhook.

## Optional write access

**One switch exposes the entire upstream Network catalog.** This includes firewall edits, VLAN changes, deletes, reboots and operations that could disconnect you. The app has no per-operation allowlist in this mode. Make backups and ensure you have another way to manage the network before enabling it.

1. Keep the primary account View Only. Add a separate local account under **Write username** and **Write password**, with only the Network permissions you intend to grant. Fill both or leave both blank. With both blank, the app reuses the main account. A View Only login cannot perform session writes. API key permissions are separate.
2. Require human approval for every action in your AI client, including general execution and batch helpers. If your client cannot enforce this, keep writes off. A five-minute single-use preview token ties a confirmation to the tool and arguments. An assistant can request and submit that token itself.
3. If using a UniFi-only **Main URL**, clear Home Assistant's **Read-only** filter once to let the app switch control write availability. Keep the administrator requirement on. Avoid changing a shared Main URL. Individual URLs already ignore this filter.
4. Under **Settings → Apps → UniFi Network MCP → Configuration**, turn on **Allow writes**, save and restart. Check the log for the active mode. Reload the MCP Client entry and refresh the assistant's connector if needed.
5. First test a preview only. Substitute the name of a test device in the prompt below. Check in UniFi that its name stays unchanged.

> Preview renaming my test device to Lab Switch. Use confirm=false. Show the proposed change, omit the token and stop. Do not confirm, execute a batch or change anything.

To return to read-only, **turn Allow writes off, save and restart**. Confirm the log says **writes disabled**, refresh the client and restore the Main URL's Read-only filter if desired. If anything unexpected happens, stop the app immediately and revoke the relevant account access and API key.

## Updates and recovery

In **Settings → System → Updates**, read the changelog and back up the app and data before installing. Each entry lists the tools an update adds, removes or reclassifies. That includes writes that move between an ordinary change and a disruptive one: `unifi_change` refuses a tool that became disruptive and `unifi_disrupt` runs it, so a client that asks or allows per tool treats it differently. Repository updates retain settings, including write mode. New tools follow that mode. Turn writes off and restart before upgrading if you want to inspect changes first. After the update, check the log and repeat the live inventory test.

The app version differs from the upstream Python package version. The repository checks for stable PyPI releases every four hours. It takes the newest one after three days with nothing newer, because upstream often replaces a release within hours. If upstream never pauses that long, it stops waiting once the app is seven days behind and takes the newest release that is at least a day old. A release may also be delayed by failed checks or repository refresh timing. [Check build status](https://github.com/MonsterWest/ha-unifi-mcp/actions/workflows/updates.yml). To roll back a failed update, stop the app, restore the previous app and data from a trusted backup, then recheck credentials and write mode.

After a power cut the Home Assistant host usually starts before the gateway. A configured app keeps checking the gateway for up to 15 minutes before it stops, and **Log** shows it waiting. No login is attempted until the certificate fingerprint matches. With **Watchdog** on, Home Assistant restarts the app if it stops with an error.

## Moving from a local install

Back up Home Assistant and keep the recovery key safe. Privately retain your gateway, site, verified fingerprint and credentials. The repository installation has a different internal hostname and its own app data.

1. Stop the local preview, turn off its **Start on boot** and disable only its MCP Client entry. Keep both available temporarily for rollback.
2. Install and configure the repository app as above. Select its new toolset on a dedicated Main URL or recopy the new Individual URL. An old URL containing `mcp-local_unifi_mcp` points to the local app.
3. Verify a live read through the new connector. Test any existing HA-MCP connector separately. Then remove the old local app and its old MCP Client entry. Keep the shared MCP Client integration and other entries. Stop Samba if it was only needed for the original file transfer.
4. If migration fails, stop the new app, disable its entry, restart the old app and re-enable its entry. Restore the previous URL or tool selection in read-only mode.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| No app in the store | Check the repository URL, Core version, OS type and CPU architecture. Refresh the store. |
| App stops immediately | A blank fingerprint triggers inspection only. For a mismatch, verify the new certificate independently before saving anything. |
| Cannot reach gateway | A configured app retries for 15 minutes first. Check private IPv4 routing and TCP 443 from the HA host, including VLAN firewall rules. |
| One 401 before PASS | The startup test deliberately tries an unauthenticated request. Repeated errors after startup need investigation. |
| PASS but no discovery | Look in Devices & services for an existing, ignored or disabled MCP Client entry. Check for Discovery sent and review Supervisor logs locally. |
| Login fails on first query | Verify the local credentials, site ID, Network role and selected console. Stop repeated attempts while troubleshooting. |
| Claude shows other tools or no UniFi tools | Check the URL and tool selection, reload the correct MCP Client entry and reconnect in a fresh chat. Test with only the UniFi connector enabled. |
| Inventory works but DPI fails | Check the local Network key, scope, firmware and application version. Test the key separately. |
| Writes missing or denied | Check the running mode, Main URL filter, cached tools, account permissions and any required API key. |
| OAuth sign-in fails | Check external HTTPS reachability and the exact URL. Follow Home Assistant's OAuth guidance before retrying. |

[Report a problem](https://github.com/MonsterWest/ha-unifi-mcp/issues/new/choose) with versions, architecture and a short redacted error. Never attach full logs, private URLs, configuration exports or credentials. For security concerns, see the [security policy](https://github.com/MonsterWest/ha-unifi-mcp/blob/main/SECURITY.md).
