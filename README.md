# UniFi Network MCP for Home Assistant OS

Version 0.3.0 · Community app · amd64 and aarch64 · Home Assistant Core 2026.12 or newer

This repository packages [sirkirby/unifi-mcp](https://github.com/sirkirby/unifi-mcp) for Home Assistant OS. It runs the original Network MCP Python package. One **Allow writes** switch selects either the read catalog or the full Network catalog. New operations follow this setting on updates. See [setup and migration](unifi_mcp/DOCS.md). No UniFi or Home Assistant secrets belong in this repository.

## First installation from the ZIP

1. Create a dedicated GitHub repository with a stable URL. Home Assistant must be able to clone it. A public repository containing only these source files is the simplest option. Adding a README when creating the repository gives it a default branch.
2. Extract the ZIP at the repository root. Include the hidden folder `.github/workflows/`. Check that `repository.yaml` sits beside `unifi_mcp/`, with no extra enclosing directory. Uploading only the ZIP or copying the folder through Samba will not activate repository updates.
3. Commit these files to your default branch. A mobile option is to open a GitHub Codespace in Safari on the new repository, upload the ZIP into the workspace using the Explorer menu and run the commands below from its root. The unzip command replaces the starter README. Use only a new repository. Check the staged filenames before pushing.

```sh
unzip -o UniFi-MCP-HAOS-0.3.0.zip
git add -- .github/workflows/updates.yml .gitignore README.md repository.yaml scripts tests unifi_mcp
git diff --cached --name-only
git commit -m "Install UniFi Network MCP for HAOS 0.3.0"
git push
```

4. In GitHub Actions, check that **UniFi MCP checks and updates** passes for the first commit. The workflow must be enabled and the publishing job must be permitted to push to the default branch. It uses GitHub's temporary job token. No personal token, gateway address, HA password or webhook is needed. Respect repository protections. If direct pushes are blocked, a maintainer must review and merge the files separately.
5. In HA go to **Settings → Apps → Install app → ⋮ → Repositories**, add the repository URL, then install **UniFi Network MCP** from this repository. Follow [the migration and setup guide](unifi_mcp/DOCS.md) before starting it. Keep automatic installation off.

## How releases work

- GitHub Actions checks every four hours, at minute 23 UTC. Scheduling and HA repository refresh can add delay. It checks the stable Python distribution of the Network server on PyPI. It excludes pre-releases, yanked files and releases without wheels. It does not follow Git commits, other UniFi projects or GitHub tags lacking a published package.
- When there is no upgrade, it checks the existing runtime lock for known vulnerabilities and verifies wheel availability. A security finding stops the job and needs maintainer review. Check GitHub Actions notifications for failures. A dependency advisory alone does not trigger a new HA version.
- For a newer release, a read-only job resolves pinned wheel hashes, increments the app patch version, writes release notes and runs the checks in [tests](tests/README.md). The HA app version and Python package version are separate. The app changelog links to the exact upstream version. No manually maintained tool list or new wrapper release from the developer is needed for compatible packages. Pushes and pull requests test the committed version only.
- On success a separate runner independently regenerates the candidate from the same source commit. It must match the tested digest. It pushes only the app configuration, dependency lock and changelog, with no force push. It does not install the candidate packages in the publishing job. If a build fails, metadata changes, or the branch moves, check Actions and rerun after resolving the cause.
- Home Assistant reads the version from `unifi_mcp/config.yaml`. Review the changelog, take a backup and install from **Settings → System → Updates**. This builds locally from source. Routine updates retain the same repository ID, app options and data. If write mode was on, expect it to remain on. Turn it off before upgrading if desired.
- To check now, use **Actions → UniFi MCP checks and updates → Run workflow** on the default branch. A manual run can publish a tested newer version. With no newer release it runs the full checks without publishing. Scheduled workflows can be disabled after 60 days of inactivity in a public repo. Re-enable the workflow in Actions if needed.

## Security and maintenance

Keep write access to this GitHub repository tightly controlled. Anyone able to change its code can influence future installations. Tests and pinned hashes do not establish the trustworthiness of newly published upstream code. Keep app auto-update off and review the diff before installing. No HA credentials are used in CI. The Python base image receives upstream fixes on rebuild.

The current app uses a small build-time patch to aiounifi 95. It uses Python's standard JSON decoder for its three affected imports and removes the runtime dependency on orjson following PYSEC-2026-4403 through 4406. The hash-verified wheel is adapted locally, its license retained and its RECORD regenerated. Subsequent aiounifi versions use their own dependencies and must pass the audit and build checks. The patch applies only to the app. It leaves HA Core and the upstream Network MCP package unchanged.

References: [HA repositories](https://contributors.home-assistant.io/apps/guides/repository/) · [HA updates](https://www.home-assistant.io/common-tasks/os/) · [MCP server](https://www.home-assistant.io/integrations/mcp_server/) · [MCP client](https://www.home-assistant.io/integrations/mcp/) · [GitHub schedules](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)
