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
