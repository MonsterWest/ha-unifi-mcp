"""Build-time compatibility patch for aiounifi 95. Preserve its license and RECORD."""

import base64
import csv
import hashlib
import io
import sys
import zipfile
from pathlib import Path


def prepare(folder):
    wheel = folder / "aiounifi-95-py3-none-any.whl"
    if not wheel.exists():
        return
    if list(folder.glob("orjson-*.whl")):
        raise RuntimeError("Unexpected native JSON package. Review the lock.")
    with zipfile.ZipFile(wheel) as src:
        files = {name: src.read(name) for name in src.namelist()}
    (metadata,) = (name for name in files if name.endswith(".dist-info/METADATA"))
    if b"Requires-Dist: orjson" not in files[metadata]:
        return
    # Replace only the three verified imports. No change to the Network MCP server.
    paths = {
        name
        for name, data in files.items()
        if name.endswith(".py") and b"orjson" in data
    }
    if paths != {
        "aiounifi/interfaces/connectivity.py",
        "aiounifi/interfaces/messages.py",
        "aiounifi/models/api.py",
    }:
        raise RuntimeError("Unexpected JSON code in aiounifi")
    for name in paths:
        data = files[name]
        if data.count(b"import orjson\n") != 1:
            raise RuntimeError("Unexpected import")
        files[name] = data.replace(b"import orjson\n", b"import json as orjson\n")
    requires = b"Requires-Dist: orjson>3.9\n"
    if files[metadata].count(requires) != 1:
        raise RuntimeError("Unexpected dependency metadata")
    files[metadata] = files[metadata].replace(requires, b"")
    record = metadata.removesuffix("METADATA") + "RECORD"
    del files[record]
    rows = io.StringIO()
    writer = csv.writer(rows)
    for name, content in files.items():
        digest = (
            base64.urlsafe_b64encode(hashlib.sha256(content).digest())
            .rstrip(b"=")
            .decode()
        )
        writer.writerow([name, "sha256=" + digest, len(content)])
    writer.writerow([record, "", ""])
    files[record] = rows.getvalue().encode()
    target = wheel.with_suffix(".tmp")
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as out:
        for name, data in files.items():
            out.writestr(name, data)
    target.replace(wheel)


if __name__ == "__main__":
    prepare(Path(sys.argv[1]))
