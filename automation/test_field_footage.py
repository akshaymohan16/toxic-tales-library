"""Small offline regression fixtures. No network, publications or external media."""
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest

from field_footage import extract_clip


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires ffmpeg and ffprobe")
class FieldFootageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.file = cls.root / "sample with audio.mp4"
        cls.gap = cls.root / "gap.mp4"
        for video, filters in [(cls.file, "null"), (cls.gap, "setpts='if(gte(N,12),PTS+12,PTS)'")]:
            subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                            "testsrc2=s=160x90:r=24:d=2", "-f", "lavfi", "-i",
                            "sine=d=2", "-vf", filters, "-vsync", "0", "-threads", "1",
                            "-c:v", "mpeg4", "-c:a", "aac", video], check=True)

    def decode(self, file=None, metadata=None, **options):
        file = file or self.file
        asset = {"id": "test", "creator": "local test", "license": "test", "changes": "sample",
                 "source_page": "fixture", "license_url": "fixture",
                 "sha256": hashlib.sha256(file.read_bytes()).hexdigest(), **(metadata or {})}
        return extract_clip(file, self.root, asset, **{"origin": "study", "start": 0,
                                                       "count": 24, **options})

    def test_exact_native_and_repeatable(self):
        frames, receipt = self.decode(start=1)
        self.assertEqual(len(frames), 24)
        self.assertEqual(receipt["source_frame_indices"], list(range(24, 48)))
        self.assertEqual(receipt["source_seconds_from_first_frame"], [1, 2])
        self.assertEqual(struct.unpack(">II", frames[0].read_bytes()[16:24]), (160, 90))
        self.assertFalse(receipt["audio"])
        self.assertEqual(receipt, json.loads((frames[0].parent / "receipt.json").read_text()))
        self.assertEqual(receipt, self.decode(start=1)[1])

    def test_disclosed_slow_replay_and_exact_crop(self):
        frames, receipt = self.decode(start=.25, speed=.5, crop=(11, 5, 65, 81),
                                      replay=True, origin="reference")
        self.assertEqual(receipt["disclosure"], "Reference footage · Replay · 0.5× source speed")
        self.assertEqual(receipt["source_frame_indices"], [i for i in range(6, 18) for _ in range(2)])
        self.assertEqual(struct.unpack(">II", frames[-1].read_bytes()[16:24]), (65, 81))
        self.assertEqual(len(set(frames)), 12)

    def test_overshoot_and_gaps_rejected(self):
        with self.assertRaisesRegex(ValueError, "exceeds"):
            self.decode(start=1, count=25)
        with self.assertRaisesRegex(ValueError, "Gap"):
            self.decode(file=self.gap)

    def test_fail_closed(self):
        for args in ({"metadata": {"sha256": "0"*64}}, {"metadata": {"license_url": ""}},
                     {"origin": "generic"}, {"speed": float("nan")}, {"speed": 0},
                     {"count": 289}, {"start": -1}, {"replay": "true"}, {"count": True},
                     {"crop": (40, 0, 140, 90)}, {"crop": (0, 0, "20", 20)}):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.decode(**args)


if __name__ == "__main__":
    unittest.main()
