"""No downloads: check gesture bounds, provenance checks and cache failure."""

import hashlib
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

import sample
from voxwink import demo
from voxwink.protocol import CHANNELS


class SampleChecks(unittest.TestCase):
    def test_loop(self):
        for n in range(int(demo.PERIOD * 120)):
            label, values = demo.sample(n / 120)
            self.assertTrue(label)
            self.assertEqual(set(values), set(CHANNELS))
            self.assertTrue(all(0 <= v <= 1 for v in values.values()))
        self.assertEqual(demo.sample(0), demo.sample(demo.PERIOD))

    def test_verified_cache(self):
        good = b"verified"
        assets = {"Test/data": (len(good), hashlib.sha256(good).hexdigest())}
        with (
            TemporaryDirectory() as root,
            patch.object(sample, "ASSETS", assets),
            patch.object(sample, "urlopen") as fetch,
        ):
            folder = Path(root)
            with self.assertRaises(ValueError):
                sample.prepare(folder)
            fetch.assert_not_called()
            fetch.return_value = BytesIO(good)
            (path,) = sample.prepare(folder, download=True)
            self.assertEqual(path.read_bytes(), good)
            self.assertEqual(sample.prepare(folder, download=True), [path])
            self.assertEqual(fetch.call_count, 1)

    def test_reject_changed_file(self):
        with (
            TemporaryDirectory() as root,
            patch.object(sample, "urlopen", return_value=BytesIO(b"bad")),
        ):
            with self.assertRaises(ValueError):
                sample.prepare(Path(root), download=True)
            self.assertFalse(list(Path(root).iterdir()))
