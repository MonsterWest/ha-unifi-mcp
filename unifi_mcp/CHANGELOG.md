## 0.4.2

- Updates UniFi Network MCP from 0.62.1 to [0.64.1](https://pypi.org/project/unifi-network-mcp/0.64.1/).
- Tool catalog: 105 read and 113 write operations.
  - Now disruptive, previously an ordinary change: `unifi_adopt_device`, `unifi_authorize_guest`, `unifi_create_ap_group`, `unifi_create_content_filter`, `unifi_create_dns_record`, `unifi_create_dynamic_dns`, `unifi_create_network`, `unifi_create_oon_policy`, `unifi_create_qos_rule`, `unifi_create_route`, `unifi_create_simple_qos_rule`, `unifi_create_traffic_route`, `unifi_create_voucher`, `unifi_create_wlan`, `unifi_set_client_fixed_ap`, `unifi_set_client_ip_settings`, `unifi_set_device_outdoor_mode`, `unifi_set_jumbo_frames`, `unifi_toggle_oon_policy`, `unifi_toggle_qos_rule_enabled` and 19 more
- Your Allow writes setting is retained and applies to newly added tools.
- [Upstream release notes](https://github.com/sirkirby/unifi-mcp/releases)

## 0.4.1

- Updates UniFi Network MCP from 0.60.2 to [0.62.1](https://pypi.org/project/unifi-network-mcp/0.62.1/).
- Tool catalog: 105 read and 113 write operations.
  - New helper tools, available while Allow writes is on: `unifi_change`, `unifi_disrupt`, `unifi_read`
  - Removed: `unifi_batch`, `unifi_batch_cancel`, `unifi_batch_status`, `unifi_execute`
- Your Allow writes setting is retained and applies to newly added tools.
- [Upstream release notes](https://github.com/sirkirby/unifi-mcp/releases)

## 0.4.0

- Waits up to 15 minutes for the gateway at startup. After a power cut the Home Assistant host often starts before the gateway, and the app used to stop at the first failed check. Turn on **Watchdog** too, so Home Assistant restarts the app if it stops with an error.
- Scheduled update checks take the newest upstream release only after three days with nothing newer. Upstream often replaces a release within hours. A manual workflow run still takes the newest release at once.
- Each update entry now lists added, removed and reclassified tools. They are read from the hash-verified upstream package without running it.
- No upstream change. This version packages UniFi Network MCP 0.60.2.

## 0.3.1

- Updates UniFi Network MCP from 0.60.0 to [0.60.2](https://pypi.org/project/unifi-network-mcp/0.60.2/).
- Uses the new upstream tool catalog. Your Allow writes setting is retained and applies to newly added tools.
- [Upstream release notes](https://github.com/sirkirby/unifi-mcp/releases)

## 0.3.0

- Packages sirkirby's UniFi Network MCP 0.60.0. No new upstream release is required for this wrapper change.
- One Allow writes switch, off by default. Off exposes the upstream read operations. On exposes all Network operations, including destructive actions and future additions.
- Preserves upstream preview confirmations. Optional separate write credentials and a Network API key are supported.
- Checks for stable Network MCP releases every four hours. Update from Home Assistant once the repository has been set up.
- Moving from a local install requires one migration. Older limited-write settings do not grant full access. Review Documentation before enabling writes.

## 0.2.0

- Adds a repository update channel with dependency audits and compatibility tests.
- Keeps the original 20 diagnostic tools. Optional writes allow renaming devices and clients and changing device LEDs with separate credentials.
- Uses the Supervisor hostname for discovery and Python's built-in JSON reader for aiounifi 95.
- First installation from the repository requires a one-time migration. See Documentation before switching.

## 0.1.0

- Local read-only preview.
