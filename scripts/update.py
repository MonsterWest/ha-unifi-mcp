"""Prepare a candidate locally. The publisher independently reproduces its digest."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import urllib.request
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / "unifi_mcp"
LOCK = APP / "requirements.txt"
CONFIG = APP / "config.yaml"
LOG = APP / "CHANGELOG.md"
PACKAGE = "unifi-network-mcp"
SEMVER = r"(?:0|[1-9][0-9]{0,5})\.(?:0|[1-9][0-9]{0,5})\.(?:0|[1-9][0-9]{0,5})"


def parts(value):
    if not re.fullmatch(SEMVER, value):
        raise ValueError("Only stable numeric releases are accepted")
    return tuple(map(int, value.split(".")))


def current():
    (pin,) = re.findall(r"^unifi-network-mcp==([\d.]+) ", LOCK.read_text(), re.M)
    parts(pin)
    return pin


def latest():
    with urllib.request.urlopen(
        "https://pypi.org/pypi/unifi-network-mcp/json", timeout=30
    ) as r:
        info = json.load(r)
    if info["info"]["name"].lower().replace("_", "-") != PACKAGE:
        raise ValueError("Unexpected project")
    candidates = [
        version
        for version, files in info["releases"].items()
        if re.fullmatch(SEMVER, version)
        and any(not f["yanked"] and f["packagetype"] == "bdist_wheel" for f in files)
    ]
    return max(candidates, key=parts)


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


def prepare(target):
    old = current()
    if parts(target) <= parts(old):
        return False
    config = CONFIG.read_text()
    (version,) = re.findall(r'^version: "([\d.]+)"$', config, re.M)
    major, minor, patch = parts(version)
    next_app = f"{major}.{minor}.{patch + 1}"
    resolve(target)
    CONFIG.write_text(config.replace(f'version: "{version}"', f'version: "{next_app}"'))
    LOG.write_text(
        f"## {next_app}\n\n"
        f"- Updates UniFi Network MCP from {old} to [{target}](https://pypi.org/project/{PACKAGE}/{target}/).\n"
        "- Uses the new upstream tool catalog. Your Allow writes setting is retained and applies to newly added tools.\n"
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
    parser.add_argument("--expect")
    args = parser.parse_args()
    target = latest() if args.latest else (args.target or current())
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
