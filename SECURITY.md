# Security and privacy

## Report a vulnerability privately

Use **Report a vulnerability** on the [Security advisories page](https://github.com/MonsterWest/ha-unifi-mcp/security/advisories) when available. If the button is missing, open an issue asking the maintainer to enable private reporting. Omit the vulnerability details from that public request.

Include affected versions, the expected and observed behavior, and a minimal reproduction using fictional devices. Never include passwords, API keys, OAuth tokens, webhooks, backup files, your public HA address or unredacted logs. If a credential was shared accidentally, revoke or rotate it immediately. Deleting a post cannot invalidate a leaked key.

## What to protect

- **Home Assistant** stores app options and persistent data. Protect access to the host, administrators and backups. The app creates an internal bearer token and supplies it to the MCP Client via Supervisor discovery. The MCP child runs without the Supervisor token.
- **The console connection** uses HTTPS on port 443 and a pinned SHA-256 certificate fingerprint. The initial inspection obtains the presented certificate without sending credentials. Verify the console independently before trusting it. Investigate unexpected certificate changes.
- **The internal MCP connection** uses bearer-authenticated HTTP on the Supervisor network. Keep port 3000 private. Use the authenticated Home Assistant HTTPS endpoint for remote clients. Review which clients use the shared Main URL before changing its filters.
- **The AI client** receives tool results. Names, identifiers, network topology and traffic details can leave your home when you use a cloud provider. Asking it to omit fields from a reply cannot prevent the provider from receiving the underlying tool response. Treat device names and other network-provided text as untrusted data.
- **Write access** enables the entire upstream Network catalog, including indirect execution and destructive operations. Keep the main account View Only. Limit separate write credentials and any API key independently. A preview token does not prove that a person authorized a change.
- **Updates** can add tools. Review the changelog and upstream release, especially with writes enabled. Automated tests use simulated hardware. They cannot verify every firmware or guarantee safety.

## If something goes wrong

Stop the app to halt new requests. Revoke affected UniFi keys and credentials, disconnect untrusted AI clients and revoke affected Home Assistant sessions. Review UniFi changes from a trusted device. Restore a known-good network configuration if needed. Reconnect in read-only mode and verify a live device query first.
