"""Unit tests with no package installs or network requests."""

import hashlib
import io
import json
import shutil
import tempfile
import unittest
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from scripts import update

NOW = datetime(2026, 12, 21, tzinfo=timezone.utc)


def manifest(reads=(), writes=(), helpers=()):
    """Build an upstream-style manifest from tool names."""
    tools = [
        {
            "name": name,
            "permission_action": "read",
            "annotations": {"readOnlyHint": True},
        }
        for name in reads
    ]
    tools += [
        {
            "name": name,
            "permission_action": "update",
            "annotations": {"readOnlyHint": False},
        }
        for name in writes
    ]
    tools += [
        {"name": name, "annotations": {"readOnlyHint": False}} for name in helpers
    ]
    return {"module_map": {name: "x" for name in (*reads, *writes)}, "tools": tools}


BASE = manifest(
    reads=["unifi_list_devices", "unifi_list_clients"],
    writes=["unifi_rename_device"],
    helpers=["unifi_execute"],
)


def responses(*bodies):
    """Serve one prepared body for each urlopen call, in order."""
    return patch(
        "urllib.request.urlopen", side_effect=[io.BytesIO(body) for body in bodies]
    )


class UpdateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        for var in ("LOCK", "CONFIG", "LOG"):
            dest = base / getattr(update, var).name
            shutil.copyfile(getattr(update, var), dest)
            self.enterContext(patch.object(update, var, dest))
        self.catalog = self.enterContext(
            patch.object(update, "catalog", return_value=BASE)
        )
        self.before = update.digest()
        self.old = update.current()
        a, b, c = update.parts(self.old)
        self.new = f"{a}.{b}.{c + 1}"

    def test_unchanged_and_downgrade(self):
        self.assertFalse(update.prepare(self.old))
        self.assertFalse(update.prepare("0.0.0"))
        self.assertEqual(self.before, update.digest())
        self.catalog.assert_not_called()

    def test_invalid_version(self):
        for bad in ("0.61.0rc1", "1.2.3\nhello", "0.60.1;run", "../../1", "latest", ""):
            with self.assertRaises(ValueError):
                update.prepare(bad)
        self.assertEqual(self.before, update.digest())

    def test_release_selection(self):
        wheel = {
            "yanked": False,
            "packagetype": "bdist_wheel",
            "upload_time_iso_8601": "2026-12-01T00:00:00.000000Z",
        }
        payload = {
            "info": {"name": update.PACKAGE},
            "releases": {
                "0.9.0": [wheel],
                "0.10.0": [wheel],
                "0.11.0rc1": [wheel],
                "0.12.0": [dict(wheel, yanked=True)],
                "0.13.0": [dict(wheel, packagetype="sdist")],
            },
        }
        with responses(json.dumps(payload).encode()):
            self.assertEqual(update.latest(), "0.10.0")

    def test_newest_release_must_age(self):
        def wheel(day):
            return {
                "yanked": False,
                "packagetype": "bdist_wheel",
                "upload_time_iso_8601": f"2026-12-{day:02d}T12:00:00.000000Z",
            }

        payload = json.dumps(
            {
                "info": {"name": update.PACKAGE},
                # The second wheel of the newest release was uploaded a day later.
                "releases": {"0.9.0": [wheel(1)], "0.10.0": [wheel(17), wheel(18)]},
            }
        ).encode()
        # An aged older release is never taken in place of a newer one that is too young.
        for days, expected in ((0, "0.10.0"), (2, "0.10.0"), (3, None), (30, None)):
            with responses(payload):
                self.assertEqual(update.latest(days, NOW), expected)

    def test_cap_on_falling_behind(self):
        a, b, c = update.parts(self.old)
        first, second, third = (f"{a}.{b}.{c + n}" for n in (1, 2, 3))

        def payload(*days_ago):
            releases = {self.old: 40, first: days_ago[0], second: days_ago[1]}
            if len(days_ago) > 2:
                releases[third] = days_ago[2]
            return json.dumps(
                {
                    "info": {"name": update.PACKAGE},
                    "releases": {
                        version: [
                            {
                                "yanked": False,
                                "packagetype": "bdist_wheel",
                                "upload_time_iso_8601": (
                                    NOW - timedelta(days=age)
                                ).isoformat(),
                            }
                        ]
                        for version, age in releases.items()
                    },
                }
            ).encode()

        def pick(body, cap):
            with responses(body):
                return update.latest(3, NOW, max_behind_days=cap)

        # Upstream keeps releasing: the newest is two hours old, the oldest unpackaged eight days.
        busy = payload(8, 2, 2 / 24)
        self.assertIsNone(pick(busy, 0))
        # Past the cap, the newest release that has stood for a day is taken, not the newest.
        self.assertEqual(pick(busy, 7), second)
        # Six days behind is still within the cap.
        self.assertIsNone(pick(payload(6, 2, 2 / 24), 7))
        # Releases from the last day are skipped: only the first has stood long enough.
        self.assertEqual(pick(payload(8, 0.5, 2 / 24), 7), first)
        # A quiet newest release wins over the cap.
        self.assertEqual(pick(payload(8, 4), 7), second)
        # Already on the newest release, which is too young: nothing to wait for.
        with responses(
            json.dumps(
                {
                    "info": {"name": update.PACKAGE},
                    "releases": {
                        self.old: [
                            {
                                "yanked": False,
                                "packagetype": "bdist_wheel",
                                "upload_time_iso_8601": NOW.isoformat(),
                            }
                        ]
                    },
                }
            ).encode()
        ):
            self.assertIsNone(update.latest(3, NOW, max_behind_days=7))

    def test_too_young_release_changes_nothing(self):
        with (
            patch.object(update, "latest", return_value=None),
            patch("sys.argv", ["update.py", "--latest", "--min-age-days", "3"]),
            patch("sys.stdout", io.StringIO()) as out,
            patch.dict("os.environ", clear=True),
        ):
            update.main()
        self.assertIn("changed=false", out.getvalue())
        self.assertEqual(self.before, update.digest())

    def test_bump_preserves_options(self):
        before = update.CONFIG.read_text()
        previous_log = update.LOG.read_text()
        with patch.object(update, "resolve") as resolve:
            self.assertTrue(update.prepare(self.new))
            resolve.assert_called_once_with(self.new)
        changed = [
            (a, b)
            for a, b in zip(
                before.splitlines(), update.CONFIG.read_text().splitlines(), strict=True
            )
            if a != b
        ]
        self.assertEqual(len(changed), 1)
        self.assertTrue(changed[0][0].startswith("version:"))
        self.assertTrue(update.LOG.read_text().endswith(previous_log))
        self.assertIn(self.new, update.LOG.read_text())
        self.assertNotEqual(self.before, update.digest())

    def test_changelog_lists_catalog_changes(self):
        after = manifest(
            reads=["unifi_list_devices", "unifi_list_clients"],
            writes=["unifi_rename_device", "unifi_delete_network"],
            helpers=["unifi_execute"],
        )
        self.catalog.side_effect = [BASE, after]
        with patch.object(update, "resolve"):
            self.assertTrue(update.prepare(self.new))
        self.assertEqual(
            [c.args for c in self.catalog.call_args_list], [(self.old,), (self.new,)]
        )
        entry = update.LOG.read_text().split("\n## ")[0]
        self.assertIn("- Tool catalog: 2 read and 2 write operations.\n", entry)
        self.assertIn(
            "  - New write operations, live while Allow writes is on: `unifi_delete_network`\n",
            entry,
        )

    def test_wrong_digest_stops_publication(self):
        with (
            patch.object(update, "resolve"),
            patch(
                "sys.argv", ["update.py", "--target", self.new, "--expect", self.before]
            ),
        ):
            with self.assertRaisesRegex(SystemExit, "blocked"):
                update.main()


class CatalogTests(unittest.TestCase):
    def test_unchanged_catalog(self):
        self.assertEqual(
            update.catalog_notes(BASE, BASE),
            [
                "- Tool catalog: 2 read and 1 write operations."
                " No tools added, removed or reclassified."
            ],
        )

    def test_every_kind_of_change(self):
        after = manifest(
            reads=["unifi_list_devices", "unifi_get_health", "unifi_rename_device"],
            writes=["unifi_list_clients", "unifi_delete_network", "unifi_block_client"],
            helpers=["unifi_batch"],
        )
        self.assertEqual(
            update.catalog_notes(BASE, after),
            [
                "- Tool catalog: 3 read and 3 write operations.",
                "  - New write operations, live while Allow writes is on:"
                " `unifi_block_client`, `unifi_delete_network`",
                "  - New read operations: `unifi_get_health`",
                "  - New helper tools, available while Allow writes is on: `unifi_batch`",
                "  - Removed: `unifi_execute`",
                "  - Now a write, previously a read: `unifi_list_clients`",
                "  - Now a read, previously a write: `unifi_rename_device`",
            ],
        )

    def test_long_lists_are_shortened(self):
        names = [f"unifi_new_{i:02d}" for i in range(update.MAX_LISTED + 5)]
        after = manifest(
            reads=["unifi_list_devices", "unifi_list_clients"],
            writes=["unifi_rename_device", *names],
            helpers=["unifi_execute"],
        )
        (summary, line) = update.catalog_notes(BASE, after)
        self.assertEqual(line.count("`") // 2, update.MAX_LISTED)
        self.assertIn("`unifi_new_00`, `unifi_new_01`", line)
        self.assertTrue(line.endswith("`unifi_new_19` and 5 more"))

    def test_read_needs_both_marks(self):
        # A read action without the read-only annotation counts as a write.
        after = json.loads(json.dumps(BASE))
        after["tools"][0]["annotations"] = {}
        self.assertIn(
            "  - Now a write, previously a read: `unifi_list_devices`",
            update.catalog_notes(BASE, after),
        )

    def test_lists_writes_that_change_effect(self):
        # The same write, now marked destructive, moves from unifi_change to unifi_disrupt.
        after = json.loads(json.dumps(BASE))
        after["tools"][2]["annotations"]["destructiveHint"] = True
        self.assertEqual(
            update.catalog_notes(BASE, after),
            [
                "- Tool catalog: 2 read and 1 write operations.",
                "  - Now disruptive, previously an ordinary change: `unifi_rename_device`",
            ],
        )
        self.assertEqual(
            update.catalog_notes(after, BASE),
            [
                "- Tool catalog: 2 read and 1 write operations.",
                "  - Now an ordinary change, previously disruptive: `unifi_rename_device`",
            ],
        )

    def test_effect_change_is_not_listed_for_a_moved_tool_or_a_helper(self):
        # A read that became a destructive write is listed once, as a write.
        after = json.loads(json.dumps(BASE))
        after["tools"][0] = {
            "name": "unifi_list_devices",
            "permission_action": "delete",
            "annotations": {"readOnlyHint": False, "destructiveHint": True},
        }
        after["tools"][3]["annotations"]["destructiveHint"] = True
        self.assertEqual(
            update.catalog_notes(BASE, after),
            [
                "- Tool catalog: 1 read and 2 write operations.",
                "  - Now a write, previously a read: `unifi_list_devices`",
            ],
        )

    def test_effect_rule(self):
        plain = {"readOnlyHint": False, "destructiveHint": False}
        cases = [
            ("read", {"readOnlyHint": True}, "read", None),
            ("read", {"readOnlyHint": True}, None, None),
            ("change", plain, "update", "none"),
            ("change", plain, None, None),
            ("change", {"readOnlyHint": False}, "create", None),
            ("change", {"readOnlyHint": True}, "update", "none"),
            ("disrupt", {"readOnlyHint": False, "destructiveHint": True}, "update", "none"),
            ("disrupt", plain, "delete", "none"),
            ("disrupt", plain, "update", "reachability"),
            ("disrupt", None, None, None),
        ]
        for expected, annotations, action, risk in cases:
            item = {"annotations": annotations, "permission_action": action, "risk": risk}
            self.assertEqual(update.effect(item), expected, item)
        self.assertEqual(update.effect({}), "disrupt")

    def test_rejects_unexpected_names(self):
        for bad in ("unifi_x`\n- injected", "UNIFI_LIST", "list_devices", "unifi_a b"):
            with self.assertRaises(ValueError):
                update.catalog_notes(BASE, manifest(reads=[bad], writes=["unifi_w"]))


class LockedWheelTests(unittest.TestCase):
    def setUp(self):
        wheel = io.BytesIO()
        with zipfile.ZipFile(wheel, "w") as out:
            out.writestr(update.MANIFEST, json.dumps(BASE))
        self.wheel = wheel.getvalue()
        self.sha = hashlib.sha256(self.wheel).hexdigest()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.lock = Path(tmp.name) / "requirements.txt"
        self.enterContext(patch.object(update, "LOCK", self.lock))
        self.pin(self.sha)

    def pin(self, sha):
        self.lock.write_text(
            "aiounifi==95 \\\n"
            f"    --hash=sha256:{'1' * 64}\n"
            "unifi-network-mcp==0.60.0 \\\n"
            f"    --hash=sha256:{'0' * 64} \\\n"
            f"    --hash=sha256:{sha}\n"
            "uvicorn==0.58.0 \\\n"
            f"    --hash=sha256:{'2' * 64}\n"
        )

    def index(self, sha=None, url=None):
        entry = {
            "packagetype": "bdist_wheel",
            "digests": {"sha256": sha or self.sha},
            "url": url or update.FILES + "packages/unifi_network_mcp-0.60.0.whl",
        }
        sdist = dict(entry, packagetype="sdist", digests={"sha256": "0" * 64})
        return json.dumps({"urls": [sdist, entry]}).encode()

    def test_reads_manifest_from_locked_wheel(self):
        with responses(self.index(), self.wheel) as urlopen:
            self.assertEqual(update.catalog("0.60.0"), BASE)
        self.assertEqual(
            [c.args[0] for c in urlopen.call_args_list],
            [
                update.PYPI + "/0.60.0/json",
                update.FILES + "packages/unifi_network_mcp-0.60.0.whl",
            ],
        )

    def test_rejects_what_the_lock_does_not_pin(self):
        with self.assertRaisesRegex(ValueError, "missing from the dependency lock"):
            update.catalog("0.60.1")
        # The index offers only a wheel the lock does not list.
        with responses(self.index(sha="3" * 64)):
            with self.assertRaisesRegex(ValueError, "No wheel matches"):
                update.catalog("0.60.0")
        # The index points somewhere other than the package file host.
        with responses(self.index(url="https://example.com/unifi.whl")):
            with self.assertRaisesRegex(ValueError, "No wheel matches"):
                update.catalog("0.60.0")
        # The index names the locked digest, but the download is something else.
        with responses(self.index(), self.wheel + b"x"):
            with self.assertRaisesRegex(ValueError, "does not match"):
                update.catalog("0.60.0")

    def test_reads_the_committed_lock(self):
        # The pattern must keep matching the lock format uv writes.
        self.enterContext(patch.object(update, "LOCK", update.APP / "requirements.txt"))
        with responses(self.index(sha="3" * 64)):
            with self.assertRaisesRegex(ValueError, "No wheel matches"):
                update.catalog(update.current())


if __name__ == "__main__":
    unittest.main()
