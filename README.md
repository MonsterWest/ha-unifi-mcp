# UniFi Network MCP for Home Assistant OS

**Keep UniFi MCP available when your laptop is asleep.** Ask Claude or another compatible AI assistant which switch ports are running at 100 Mbps or whether an access point is online.

[![Add this repository to Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FMonsterWest%2Fha-unifi-mcp)

[Setup guide](unifi_mcp/DOCS.md) · [Example prompts](#try-it) · [Security](SECURITY.md) · [Changelog](unifi_mcp/CHANGELOG.md) · [Report a problem](https://github.com/MonsterWest/ha-unifi-mcp/issues/new/choose)

## Why we built it

We wanted to check our network from a phone without leaving a MacBook running all day. Home Assistant OS was already running around the clock, so we used it to host the MCP server. With **Start on boot** enabled, the server also comes back after a host restart. For remote use, Home Assistant and your gateway need to be online and your AI client needs a secure route to Home Assistant.

This community app packages [sirkirby's UniFi Network MCP server](https://github.com/sirkirby/unifi-mcp). MCP stands for Model Context Protocol. The upstream project provides the network tools. This repository handles installation, certificate checks, discovery, access settings and updates on Home Assistant OS. It covers **UniFi Network** only.

## Will it run on my Home Assistant?

This app is designed for **Home Assistant Operating System (HAOS)** with **Home Assistant Core 2026.12.0 or newer**. It relies on the Supervisor included with HAOS for installation, discovery and updates. Check the installation type first, even if you recognize your device below.

| Where Home Assistant runs | Can I use this app? |
| --- | --- |
| Home Assistant Green or Yellow | Yes, with 64-bit HAOS. |
| Raspberry Pi 4 or 5 | Yes, with the 64-bit HAOS image. |
| Intel or AMD mini PC, NUC or home server | Yes, with x86-64 HAOS installed directly. |
| Virtual machine on a server, PC or NAS | Yes, if the guest runs 64-bit HAOS. Keep the host and VM running. |
| Home Assistant Container (Docker or Compose) | No. Container lacks the Supervisor app store. You can run the [upstream MCP server](https://github.com/sirkirby/unifi-mcp) separately. |
| Legacy standalone Core, Supervised or 32-bit installations | Outside this project's support scope. |

**Check your system** under **Settings → System → Repairs → ⋮ → System information**. Look for Home Assistant OS, Core 2026.12.0 or newer and either `amd64` (x86-64) or `aarch64` (64-bit ARM). The minimum version refers to Core, separate from the OS version.

These examples describe platform compatibility. We tested the app on x86-64 with a simulated gateway and checked ARM64 dependency availability. Testing on physical ARM devices is still pending. [Home Assistant installation types](https://www.home-assistant.io/installation/) · [Find system information](https://www.home-assistant.io/more-info/system-information/)

## What else do I need?

- **Internet access during installation** for the local build.
- **A UniFi OS console** reachable from Home Assistant at a private IPv4 address over HTTPS on port 443. Start with a dedicated local account with Network **View Only** access. A separate API key is optional.
- **An AI client** that can use Home Assistant's MCP server. Cloud clients need a reachable HTTPS URL, for example through Home Assistant Cloud. Tool results may include private network data that goes to the AI provider.

Install this Home Assistant **app** (formerly called an add-on) from the Apps page. No HACS, Samba, GitHub account or separate computer is required.

## Install

1. Use the badge above and confirm **Add**. Alternatively, open **Settings → Apps → Install app → ⋮ → Repositories** and add `https://github.com/MonsterWest/ha-unifi-mcp`.
2. Find **UniFi Network MCP** in the store and select **Install**. Leave **Allow writes** off.
3. Follow the [setup guide](unifi_mcp/DOCS.md) to verify the gateway certificate, enter local credentials, accept discovery and connect your client. **The first start stops after printing the certificate fingerprint.** This is expected.

Already using the local preview? Read [Moving from a local install](unifi_mcp/DOCS.md#moving-from-a-local-install) first.

## Try it

Use a fresh chat with just the UniFi connector enabled. Expand the tool call and check one result against UniFi Network.

> Use the live UniFi tools to list adopted devices by model, status and firmware. Omit IP addresses, MAC addresses and serial numbers. Make no changes.

| What to check | Ask your assistant |
| --- | --- |
| Wired links | Show active switch ports negotiating below 1 Gbps. Include the reported speed. Skip disconnected ports. |
| Wi-Fi | Count wireless clients per access point. Omit client names and identifiers. |
| Network health | Summarize the current network health and identify any missing data. Separate reported issues from guesses. |

## Can it change my network?

**Allow writes is off by default.** The app registers only upstream operations marked for reading and omits indirect execution helpers. Keep a View Only account for an independent permission boundary.

Turning on the single switch exposes the full upstream Network catalog, including deletes, firewall changes and reboots. Actual access depends on your credentials, API key and controller. An AI client can complete both preview and confirmation. Keep human approval enabled and review the [write access instructions](unifi_mcp/DOCS.md#optional-write-access) first.

## Updates and support

The repository checks for stable releases of [unifi-network-mcp on PyPI](https://pypi.org/project/unifi-network-mcp/) every four hours and takes the newest one after three days with nothing newer. If upstream never pauses that long, it stops waiting once the app is seven days behind. Passing candidates get a new app version. Review and install it in **Settings → System → Updates**. Check the [changelog](unifi_mcp/CHANGELOG.md) for the exact upstream version and any added, removed or reclassified tools. Scheduling, build failures and repository refreshes can delay availability.

[Common problems](unifi_mcp/DOCS.md#troubleshooting) · [Test coverage](tests/README.md) · [Contributing](CONTRIBUTING.md) · [Release process](MAINTAINING.md) · [Workflow runs](https://github.com/MonsterWest/ha-unifi-mcp/actions/workflows/updates.yml)

Independent community project maintained by [MonsterWest](https://github.com/MonsterWest). The [MIT license](LICENSE) covers this wrapper. Upstream software and dependencies retain their own licenses. The project has no official affiliation with Ubiquiti, Home Assistant, Anthropic or the upstream maintainers.
