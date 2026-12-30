"""Prepare a candidate locally. The publisher independently reproduces its digest."""

import argparse
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import urllib.request
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / "unifi_mcp"
sys.path.insert(0, str(APP))
from tool_catalog import NAME, classify, effect  # noqa: E402

LOCK = APP / "requirements.txt"
CONFIG = APP / "config.yaml"
LOG = APP / "CHANGELOG.md"
PACKAGE = "unifi-network-mcp"
PYPI = "https://pypi.org/pypi/unifi-network-mcp"
FILES = "https://files.pythonhosted.org/"
MANIFEST = "unifi_network_mcp/tools_manifest.json"
MAX_BYTES = 20_000_000
MAX_LISTED = 20
SETTLE_DAYS = 1
EFFECTS = {
    "read": "a read for the helper tools",
    "change": "an ordinary change",
    "disrupt": "disruptive",
}
SEMVER = r"(?:0|[1-9][0-9]{0,5})\.(?:0|[1-9][0-9]{0,5})\.(?:0|[1-9][0-9]{0,5})"


def parts(value):
    if not re.fullmatch(SEMVER, value):
        raise ValueError("Only stable numeric releases are accepted")
    return tuple(map(int, value.split(".")))


def current():
    (pin,) = re.findall(r"^unifi-network-mcp==([\d.]+) ", LOCK.read_text(), re.M)
    parts(pin)
    return pin


def latest(min_age_days=0, now=None, max_behind_days=0):
    """Return the stable release to package next, or None while it is too soon.

    The newest release is taken once it has gone min_age_days with nothing newer,
    so one that upstream replaces within the window is never packaged. If upstream
    never pauses that long, the app would fall behind without limit, so once the
    oldest unpackaged release is max_behind_days old, the newest release that has
    stood for SETTLE_DAYS is taken instead.
    """
    with urllib.request.urlopen(PYPI + "/json", timeout=30) as r:
        info = json.load(r)
    if info["info"]["name"].lower().replace("_", "-") != PACKAGE:
        raise ValueError("Unexpected project")
    uploaded = {}
    for version, files in info["releases"].items():
        wheels = [
            f for f in files if not f["yanked"] and f["packagetype"] == "bdist_wheel"
        ]
        if re.fullmatch(SEMVER, version) and wheels:
            uploaded[version] = max(
                datetime.fromisoformat(f["upload_time_iso_8601"]) for f in wheels
            )
    now = now or datetime.now(timezone.utc)
    newest = max(uploaded, key=parts)
    if now - uploaded[newest] >= timedelta(days=min_age_days):
        return newest
    pinned = parts(current())
    waiting = {v: t for v, t in uploaded.items() if parts(v) > pinned}
    if (
        max_behind_days
        and waiting
        and now - min(waiting.values()) >= timedelta(days=max_behind_days)
    ):
        settled = [
            v for v, t in waiting.items() if now - t >= timedelta(days=SETTLE_DAYS)
        ]
        if settled:
            choice = max(settled, key=parts)
            print(
                f"Taking {choice}: the app is {max_behind_days} days behind and "
                f"{newest} is still too new.",
                file=sys.stderr,
            )
            return choice
    print(
        f"Holding back {newest}: published {(now - uploaded[newest]).days} days ago, "
        f"taken after {min_age_days} days with nothing newer.",
        file=sys.stderr,
    )
    return None


def resolve(target):
    parts(target)
    subprocess.run(
        [
            "uv",
            "pip",
            "compile",
            "-",
            "--only-binary=:all:",
            "--python-version",
            "3.13",
            "--python-platform",
            "x86_64-manylinux_2_36",
            "--no-header",
            "--no-annotate",
            "--generate-hashes",
            "--upgrade-package",
            PACKAGE,
            "--quiet",
            "-o",
            str(LOCK),
        ],
        input=f"{PACKAGE}=={target}\n",
        text=True,
        check=True,
    )
    # The currently affected aiounifi 95 wheel is adapted at installation.
    # New dependency versions go through the normal lock, audit and install path.
    lock = LOCK.read_text()
    if re.search(r"^aiounifi==95 ", lock, re.M):
        lock = re.sub(
            r"^orjson==[^\n]+\n(?:    --hash=[^\n]+\n)+", "", lock, flags=re.M
        )
        LOCK.write_text(lock)
    if current() != target:
        raise ValueError("Incorrect dependency lock")


def catalog(version):
    """Read the tool manifest of a locked release. The wheel is never installed or run."""
    parts(version)
    pin = re.search(
        rf"^{PACKAGE}=={re.escape(version)} \\\n((?:    --hash=sha256:[0-9a-f]{{64}}(?: \\)?\n)+)",
        LOCK.read_text(),
        re.M,
    )
    if not pin:
        raise ValueError("Release missing from the dependency lock")
    hashes = set(re.findall(r"sha256:([0-9a-f]{64})", pin.group(1)))
    with urllib.request.urlopen(f"{PYPI}/{version}/json", timeout=30) as r:
        files = json.load(r)["urls"]
    urls = [
        f["url"]
        for f in files
        if f["packagetype"] == "bdist_wheel" and f["digests"]["sha256"] in hashes
    ]
    if not urls or not urls[0].startswith(FILES):
        raise ValueError("No wheel matches the dependency lock")
    with urllib.request.urlopen(urls[0], timeout=60) as r:
        data = r.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES or hashlib.sha256(data).hexdigest() not in hashes:
        raise ValueError("Wheel does not match the dependency lock")
    with zipfile.ZipFile(io.BytesIO(data)) as wheel:
        if wheel.getinfo(MANIFEST).file_size > MAX_BYTES:
            raise ValueError("Unexpected manifest size")
        return json.loads(wheel.read(MANIFEST))


def catalog_notes(before, after):
    """Changelog lines for what an update adds to, removes from or moves within the tools."""

    def kinds(manifest):
        found = {}
        for kind, names in zip(("read", "write", "helper"), classify(manifest)):
            for name in names:
                if not NAME.fullmatch(name):
                    raise ValueError("Unexpected tool name")
                found[name] = kind
        return found

    old, new = kinds(before), kinds(after)
    counts = list(new.values())
    summary = f"- Tool catalog: {counts.count('read')} read and {counts.count('write')} write operations."
    changes = []

    def listed(label, names):
        if names:
            shown = [f"`{n}`" for n in sorted(names)[:MAX_LISTED]]
            more = len(names) - len(shown)
            changes.append(
                f"  - {label}: "
                + ", ".join(shown)
                + (f" and {more} more" if more else "")
            )

    added = new.keys() - old.keys()
    listed(
        "New write operations, live while Allow writes is on",
        {n for n in added if new[n] == "write"},
    )
    listed("New read operations", {n for n in added if new[n] == "read"})
    listed(
        "New helper tools, available while Allow writes is on",
        {n for n in added if new[n] == "helper"},
    )
    listed("Removed", old.keys() - new.keys())
    moved = {n for n in old.keys() & new.keys() if old[n] != new[n]}
    for was, to in sorted({(old[n], new[n]) for n in moved}):
        listed(
            f"Now a {to}, previously a {was}",
            {n for n in moved if (old[n], new[n]) == (was, to)},
        )
    # A write that changes effect moves between unifi_change and unifi_disrupt.
    was_effect = {item["name"]: effect(item) for item in before["tools"]}
    now_effect = {item["name"]: effect(item) for item in after["tools"]}
    shifted = {
        n
        for n in old.keys() & new.keys()
        if old[n] == new[n] == "write" and was_effect[n] != now_effect[n]
    }
    for was, to in sorted({(was_effect[n], now_effect[n]) for n in shifted}):
        listed(
            f"Now {EFFECTS[to]}, previously {EFFECTS[was]}",
            {n for n in shifted if (was_effect[n], now_effect[n]) == (was, to)},
        )
    if not changes:
        return [summary + " No tools added, removed or reclassified."]
    return [summary, *changes]


def prepare(target):
    old = current()
    if parts(target) <= parts(old):
        return False
    before = catalog(old)
    config = CONFIG.read_text()
    (version,) = re.findall(r'^version: "([\d.]+)"$', config, re.M)
    major, minor, patch = parts(version)
    next_app = f"{major}.{minor}.{patch + 1}"
    resolve(target)
    notes = "\n".join(catalog_notes(before, catalog(target)))
    CONFIG.write_text(config.replace(f'version: "{version}"', f'version: "{next_app}"'))
    LOG.write_text(
        f"## {next_app}\n\n"
        f"- Updates UniFi Network MCP from {old} to [{target}](https://pypi.org/project/{PACKAGE}/{target}/).\n"
        f"{notes}\n"
        "- Your Allow writes setting is retained and applies to newly added tools.\n"
        "- [Upstream release notes](https://github.com/sirkirby/unifi-mcp/releases)\n\n"
        + LOG.read_text()
    )
    return True


def digest():
    value = hashlib.sha256()
    for path in (CONFIG, LOG, LOCK):
        value.update(hashlib.sha256(path.read_bytes()).digest())
    return value.hexdigest()


def main():
    parser = argparse.ArgumentParser()
    choices = parser.add_mutually_exclusive_group()
    choices.add_argument("--latest", action="store_true")
    choices.add_argument("--target")
    parser.add_argument("--min-age-days", type=int, default=0)
    parser.add_argument("--max-behind-days", type=int, default=0)
    parser.add_argument("--expect")
    args = parser.parse_args()
    if args.min_age_days < 0 or args.max_behind_days < 0:
        parser.error("--min-age-days and --max-behind-days cannot be negative")
    target = (
        latest(args.min_age_days, max_behind_days=args.max_behind_days)
        if args.latest
        else args.target
    ) or current()
    changed = prepare(target)
    checksum = digest()
    if args.expect is not None and (not changed or args.expect != checksum):
        raise SystemExit("Publication blocked. The candidate changed or is stale.")
    report = f"target={current()}\nchanged={str(changed).lower()}\ndigest={checksum}\n"
    print(report, end="")
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(report)


if __name__ == "__main__":
    main()
