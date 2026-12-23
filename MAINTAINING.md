# Maintaining the Home Assistant package

[User installation](README.md#install) · [Workflow](.github/workflows/updates.yml) · [Updater](scripts/update.py) · [Test instructions](tests/README.md)

Keep the repository URL and the app slug stable. Home Assistant derives the app identity from them. Changing either can strand existing installations. Check that discovery, the install badge, the app links and the upstream attribution still work after any rename or fork. Never upload app data, local options, backup archives or credentials.

For a new repository, keep `repository.yaml` at the root beside `unifi_mcp/`, `scripts/`, `tests/` and `.github/workflows/`. Update project links for the fork. A normal user needs only the published repository URL. Keep Actions enabled and review who can modify the default branch and its workflows. The publishing job uses GitHub's temporary job token. If branch protection prevents its push, review and merge the candidate separately.

## How releases work

- GitHub Actions checks every four hours, at minute 23 UTC. Scheduling and HA repository refresh can add delay. It checks the stable Python distribution of the Network server on PyPI. It excludes pre-releases, yanked files and releases without wheels. A scheduled run takes the newest release only after three days with nothing newer (`MIN_AGE_DAYS` in the workflow). It never falls back to an older release, so one that upstream replaces within the window is never packaged. A long run of upstream releases would otherwise leave the app behind without limit, so once the oldest unpackaged release is seven days old (`MAX_BEHIND_DAYS`), the run takes the newest release that has stood for a day. It does not follow Git commits, other UniFi projects or GitHub tags lacking a published package.
- When there is no upgrade, it checks the existing runtime lock for known vulnerabilities and verifies wheel availability. A security finding stops the job and needs maintainer review. Check GitHub Actions notifications for failures. A dependency advisory alone does not trigger a new HA version.
- For a newer release, a read-only job resolves pinned wheel hashes, increments the app patch version, writes release notes and runs the checks in [tests](tests/README.md). The release notes list added, removed and reclassified tools. They come from the tool manifests inside the old and new wheels, downloaded and checked against the lock hashes without being installed or run, and use the same read and write split as the launcher (`unifi_mcp/tool_catalog.py`). The HA app version and Python package version are separate. The app changelog links to the exact upstream version. No manually maintained tool list or new wrapper release from the developer is needed for compatible packages. Pushes and pull requests test the committed version only.
- On success a separate runner independently regenerates the candidate from the same source commit. It must match the tested digest. It pushes only the app configuration, dependency lock and changelog, with no force push. It does not install the candidate packages in the publishing job. If a build fails, metadata changes, or the branch moves, check Actions and rerun after resolving the cause.
- Home Assistant reads the version from `unifi_mcp/config.yaml`. Review the changelog, take a backup and install from **Settings → System → Updates**. This builds locally from source. Routine updates retain the same repository ID, app options and data. If write mode was on, expect it to remain on. Turn it off before upgrading if desired.
- To check now, use **Actions → UniFi MCP checks and updates → Run workflow** on the default branch. A manual run skips the three-day wait and can publish the newest tested version at once, for example for an upstream security fix. With no newer release it runs the full checks without publishing. Scheduled workflows can be disabled after 60 days of inactivity in a public repo. Re-enable the workflow in Actions if needed.

## Security and maintenance

Keep write access to this GitHub repository tightly controlled. Anyone able to change its code can influence future installations. Tests and pinned hashes do not establish the trustworthiness of newly published upstream code. Keep app auto-update off and review the diff before installing. No HA credentials are used in CI. The Python base image receives upstream fixes on rebuild.

The current app uses a small build-time patch to aiounifi 95. It uses Python's standard JSON decoder for its three affected imports and removes the runtime dependency on orjson following PYSEC-2026-4403 through 4406. The hash-verified wheel is adapted locally, its license retained and its RECORD regenerated. Subsequent aiounifi versions use their own dependencies and must pass the audit and build checks. The patch applies only to the app. It leaves HA Core and the upstream Network MCP package unchanged.

References: [HA repositories](https://contributors.home-assistant.io/apps/guides/repository/) · [HA updates](https://www.home-assistant.io/common-tasks/os/) · [MCP server](https://www.home-assistant.io/integrations/mcp_server/) · [MCP client](https://www.home-assistant.io/integrations/mcp/) · [GitHub schedules](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)

## Before a public release

1. Verify the exact commit in Actions. Check the catalog diff, dependency changes, supported architectures and release notes. A passing simulated gateway test cannot establish that a user's live controller is compatible.
2. Try a clean install and an upgrade on a test system. Verify the first certificate check, discovery, OAuth, a live inventory read and the return to read-only mode. Keep real credentials outside GitHub.
3. Check the app version and changelog before tagging. The updater commits versions to the default branch. It does not create GitHub Releases. Never point a release tag at an unrelated dependency update.
4. Enable private vulnerability reporting, monitor new issues and failed schedules, and remove any exposed credentials from reports. Advise reporters to revoke leaked secrets immediately.
