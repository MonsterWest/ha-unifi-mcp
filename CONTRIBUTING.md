# Help improve the app

The most useful first reports are clean installations on different consoles and CPU architectures. Tell us which setup step worked or failed and whether a **live read** succeeded. A startup PASS alone checks the app and the advertised tools.

## Support and suggestions

1. Check the [setup guide](unifi_mcp/DOCS.md#troubleshooting) and [existing issues](https://github.com/MonsterWest/ha-unifi-mcp/issues).
2. For installation, discovery, certificate handling, access controls and update problems, open a report here. For a tool behavior reproducible in the original server, check [sirkirby's project](https://github.com/sirkirby/unifi-mcp) and link any existing issue.
3. Use fictional examples. Remove credentials, fingerprints, addresses, device identifiers, screenshots of settings, URLs and tokens. Follow [private reporting](SECURITY.md) for security concerns.

## Pull requests

- Keep the change focused. Explain the user problem and how you verified it. Update both the app documentation and repository links if setup changes.
- Preserve the read-only default, single full-write switch, fingerprint check, bearer authentication and preview protocol. Never place device information in fixtures.
- Run `python -m unittest discover -s tests -p 'test_*.py'` for the updater. Follow [test instructions](tests/README.md) for the full integration checks. Distinguish simulated results from real-device testing.
- For documentation changes, check the add-repository link, relative links, app labels and phone layout. Keep the app version unchanged for documentation-only edits. Discuss packaging or access changes before release.
