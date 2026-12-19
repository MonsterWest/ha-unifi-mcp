# Installation, migration and access

## Moving from local 0.1.0

Home Assistant treats the repository installation as a new app because the repository changes its ID and internal hostname. Keep your Git URL stable for future updates.

1. Make a Home Assistant backup and retain its recovery key. Save the existing gateway IPv4 address, site ID, verified fingerprint and View Only account details privately. Replace any password previously exposed in chat or a screenshot. Never paste the password or a webhook into a repository or support request.
2. Stop the old local **UniFi Network MCP (read-only)** app and disable its start on boot. Keep it installed for rollback. Disable its **Model Context Protocol Client** entry under **Settings → Devices & services** to avoid duplicate names. Leave the separate HA-MCP server, its webhook and other MCP clients alone.
3. Install the new repository app as described in the repository README. Re-enter the saved settings in its Configuration tab. Keep **Allow writes** off. Save and start. Wait for the read-only startup check and discovery messages.
4. Accept the newly discovered **Model Context Protocol Client** in Devices & services. Under **Settings → System → AI → Model Context Protocol → Main URL → gear**, keep **Expose all AI tools** off and select only the new UniFi entry. Keep **Require an administrator account** and **Read-only** on. Recheck this selection after migration because the internal toolset ID changes.
5. Keep your existing Claude UniFi connector pointing at the external Nabu Casa HTTPS address ending in `/api/mcp`. Refresh the connector and start a fresh chat. Ask Claude to use only UniFi Network to list adopted devices by model and status. Compare one device to UniFi Network. A startup check alone does not verify your login.
6. Test the existing HA-MCP connector separately. When satisfied remove the obsolete local entry and app. Disable Samba if you used it solely to install 0.1.0.

## First setup without 0.1.0

Use the private IPv4 address of the UniFi OS console, HTTPS port 443 and the internal Network site ID, usually `default`. With the fingerprint empty, starting the app prints the certificate SHA-256 then stops without logging in. Verify the entire fingerprint independently against the trusted console certificate. Enter it along with a dedicated local-only account with **Network View Only**. Remove unrelated app permissions such as InnerSpace management. Save and start, then follow steps 4 and 5. If needed, add a custom Claude connector using the external HA main URL and Home Assistant OAuth. Keep port 3000 internal. No router forwarding is needed.

## One write switch

**Settings → Apps → UniFi Network MCP → Configuration → Allow writes** is the only access switch in the app. Save and restart the app after changing it. The new policy applies once it restarts. Reload its MCP Client entry and refresh the connector if you still see cached tools.

- **Off by default** — only the read operations from the installed Network MCP manifest are registered. Indirect execution and batch helpers are omitted. The upstream read-only policy is also active.
- **On** — every Network operation in the upstream eager catalog is registered, including create, update, delete and destructive operations. This includes firewall and VLAN edits, radio and port changes, reboots and operations that can erase data or disconnect you. The upstream preview and confirmation protocol remains active. Enabling access does not itself issue a device command.
- **After updates** — new operations follow the current switch. With writes on, newly published write tools can become available immediately after installation. Review changes before updating. The older 0.2.0 limited-write preference never turns on full writes automatically.

### One-time connection setup

1. The main UniFi username and password remain required. Your existing View Only account can stay here. For writes, you can provide a separate local account with the necessary Network permissions in the optional write fields. If left blank, the app uses the main account in both modes. View Only credentials cannot make changes. Use a dedicated account with only the needed permissions.
2. The optional Network API key is for operations that require UniFi's Integration API, including certain firewall zone changes. It is available in both modes when configured. Protect it like a password. The switch gates the app's operations, not the account's intrinsic controller permissions. Features also depend on gateway hardware and firmware.
3. Once the app is in read-only mode, configure the native HA Main URL for only this UniFi toolset. Keep **Expose all AI tools** off and **Require an administrator account** on. Clear HA's own **Read-only** option once if you want the app switch to control writes. Leaving that filter on blocks writes on the main URL even when the app permits them. This choice affects every client of that main URL. The separate HA-MCP webhook stays unchanged. Individual toolset URLs ignore the Main URL options.
4. In Claude keep per-call approval enabled for actions, especially execution and batch helpers. The server requires a preview and a matching single-use token within five minutes for Network changes. A token proves a preview was generated. Claude can request and submit the token itself, so keep human review enabled in your client.
5. Start by requesting only a preview of a device rename. Instruct Claude to stop before confirmation. Verify the name stays unchanged in UniFi. For emergency shutoff, stop the app and disable or revoke the write credentials. For routine use, turn **Allow writes** off, save and restart.

### Updates

Check **Settings → System → Updates**. The GitHub workflow checks stable releases of sirkirby's Network server every four hours. Once tests pass it publishes the new app version to your repository. Select it in HA, read the upstream version in the release notes, back up and install. Keep the same repository URL and app slug. Settings and the internal token stay under Supervisor's app data. No routine ZIP transfer, new OAuth connector or running laptop is required.

## Recovery

- If the certificate changes, independently confirm the replacement before updating the fingerprint. Never disable TLS checks.
- For failed discovery, verify the app starts, the repository folder is named `unifi_mcp`, discovery was accepted and the old client is disabled. The app gets its internal hostname from Supervisor.
- If the first migration fails, stop the new app, disable its client, start the old one, enable its client and reselect the original toolset with Read-only on. Restore the backup if needed.
- For a later failed upgrade, stop the app and restore the previous app and data from your backup. Check write mode and permissions before reconnecting.
