# UniFi Network MCP

Your Home Assistant host is already on. Use it to keep UniFi MCP available while your laptop sleeps.

**Requires 64-bit Home Assistant OS** with Core 2026.12.0 or newer. Designed for Green, Yellow, Raspberry Pi 4 or 5, x86-64 PCs and HAOS virtual machines. Home Assistant Container lacks the Supervisor features this app needs. See **Documentation** for the compatibility check.

Ask Claude or another MCP client about your UniFi access points, switches, clients and network health. Home Assistant OS runs [sirkirby's Network server](https://github.com/sirkirby/unifi-mcp) and discovers it through the MCP Client integration.

**Start with a dedicated local Network View Only account.** Leave **Allow writes** off. Turning it on exposes the full upstream Network tool catalog, including destructive operations. Results sent to a cloud assistant can contain private network information.

Open **Documentation** before starting. Enter the gateway's private IPv4 address and leave the fingerprint blank. The first start prints the certificate fingerprint in **Log** and stops. Verify it independently before entering credentials.

[Full guide](https://github.com/MonsterWest/ha-unifi-mcp/blob/main/unifi_mcp/DOCS.md) · [Security](https://github.com/MonsterWest/ha-unifi-mcp/blob/main/SECURITY.md) · [Support](https://github.com/MonsterWest/ha-unifi-mcp/issues)
