import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import model_manager as mm
from identity_tracks import IdentityTracks


class Integrity(unittest.TestCase):
    def test_corrupt_file_replaced(self):
        with tempfile.TemporaryDirectory() as t:
            src = Path(t) / "asset"
            src.write_bytes(b"expected")
            hashes = {
                "fixture": (src.as_uri(), hashlib.sha256(b"expected").hexdigest())
            }
            with patch.object(mm, "CACHE", Path(t)), patch.object(mm, "FILES", hashes):
                path = Path(t) / "fixture"
                path.write_bytes(b"bad")
                self.assertEqual(mm.ensure("fixture").read_bytes(), b"expected")
                src.unlink()
                self.assertEqual(mm.ensure("fixture"), path)

    def test_wrong_digest_never_installed(self):
        with tempfile.TemporaryDirectory() as t:
            src = Path(t) / "asset"
            src.write_bytes(b"wrong")
            with (
                patch.object(mm, "CACHE", Path(t)),
                patch.object(mm, "FILES", {"fixture": (src.as_uri(), "0" * 64)}),
                patch.object(mm.time, "sleep"),
            ):
                with self.assertRaises(ValueError):
                    mm.ensure("fixture")
                self.assertFalse((Path(t) / "fixture").exists())


class Continuity(unittest.TestCase):
    def setUp(self):
        self.track = IdentityTracks(10, 0.60)
        self.frame = np.zeros((100, 150, 3), np.uint8)
        self.box = [10, 10, 80, 80, 0.98]
        for _ in range(2):
            self.assertEqual(self.step(0.8), [True])

    def step(self, score, boxes=None):
        boxes = [self.box] if boxes is None else boxes
        return self.track.update(
            self.frame,
            boxes,
            [np.array([score])] * len(boxes),
            [np.array([1.0, 0.0])] * len(boxes),
        )

    def test_short_hold_expires(self):
        self.assertEqual([self.step(0.45)[0] for _ in range(9)], [True] * 8 + [False])

    def test_missing_face(self):
        self.step(0.4, [])
        self.assertEqual(self.step(0.45), [False])

    def test_cut(self):
        self.frame[:] = 230
        self.assertEqual(self.step(0.45), [False])

    def test_ambiguous_overlap(self):
        self.assertEqual(
            self.step(0.45, [self.box, [25, 10, 95, 80, 0.99]]), [False, False]
        )

    def test_unrelated_face(self):
        self.assertEqual(self.step(0.1), [False])


if __name__ == "__main__":
    unittest.main()
