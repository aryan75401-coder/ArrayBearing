import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np

from bearing import angle_error, estimate, read_wav, simulate


class TestBearing(unittest.TestCase):
    def test_wrap(self):
        self.assertEqual(angle_error(359, 1), 2)

    def test_quadrants(self):
        for a in (0, 90, 180, 270, 359):
            for m in ("xcorr", "phat"):
                with self.subTest(angle=a, method=m):
                    x = simulate(a, 15, np.random.default_rng(11))
                    self.assertLess(angle_error(estimate(x, method=m)["angle_deg"], a), 5)

    def test_bad_data(self):
        for x in [np.ones((2, 1024)), np.ones((3, 512)), np.full((3, 512), np.nan)]:
            with self.assertRaises(ValueError):
                estimate(x)

    def test_synchronous(self):
        with self.assertRaisesRegex(ValueError, "resolvable"):
            estimate(np.tile(np.arange(512), (3, 1)))

    def test_pcm_round_trip(self):
        x = simulate(125, 15, np.random.default_rng(1))
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "sample.wav"
            with wave.open(str(path), "wb") as f:
                f.setparams((3, 2, 48000, 0, "NONE", ""))
                f.writeframes((x.T * 3000).astype("<i2").tobytes())
            self.assertLess(angle_error(estimate(*read_wav(path))["angle_deg"], 125), 1)
