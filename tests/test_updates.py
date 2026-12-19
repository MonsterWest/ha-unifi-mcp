"""Unit tests with no package installs or network requests."""

import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import update


class UpdateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        for var in ("LOCK", "CONFIG", "LOG"):
            dest = base / getattr(update, var).name
            shutil.copyfile(getattr(update, var), dest)
            self.enterContext(patch.object(update, var, dest))
        self.before = update.digest()
        self.old = update.current()
        a, b, c = update.parts(self.old)
        self.new = f"{a}.{b}.{c + 1}"

    def test_unchanged_and_downgrade(self):
        self.assertFalse(update.prepare(self.old))
        self.assertFalse(update.prepare("0.0.0"))
        self.assertEqual(self.before, update.digest())

    def test_invalid_version(self):
        for bad in ("0.61.0rc1", "1.2.3\nhello", "0.60.1;run", "../../1", "latest", ""):
            with self.assertRaises(ValueError):
                update.prepare(bad)
        self.assertEqual(self.before, update.digest())

    def test_release_selection(self):
        wheel = [{"yanked": False, "packagetype": "bdist_wheel"}]
        payload = {
            "info": {"name": update.PACKAGE},
            "releases": {
                "0.9.0": wheel,
                "0.10.0": wheel,
                "0.11.0rc1": wheel,
                "0.12.0": [dict(wheel[0], yanked=True)],
                "0.13.0": [dict(wheel[0], packagetype="sdist")],
            },
        }
        with patch(
            "urllib.request.urlopen",
            return_value=io.BytesIO(json.dumps(payload).encode()),
        ):
            self.assertEqual(update.latest(), "0.10.0")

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

    def test_wrong_digest_stops_publication(self):
        with (
            patch.object(update, "resolve"),
            patch(
                "sys.argv", ["update.py", "--target", self.new, "--expect", self.before]
            ),
        ):
            with self.assertRaisesRegex(SystemExit, "blocked"):
                update.main()


if __name__ == "__main__":
    unittest.main()
