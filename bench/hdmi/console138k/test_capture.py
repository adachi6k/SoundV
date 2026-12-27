import unittest

import numpy as np

from check_capture import selected_rows


class CaptureTest(unittest.TestCase):
    def test_mix_text_does_not_override_highlight(self):
        video = np.zeros((5, 120, 180, 3), dtype=np.uint8)
        for row in range(5):
            y = 30 + row * 10
            video[row, y:y + 10, 26:154, 1] = 68
        video[:, 71:79, 145:151, 1] = 110
        np.testing.assert_array_equal(selected_rows(video), np.arange(5))

    def test_rejects_bars(self):
        video = np.zeros((5, 120, 180, 3), dtype=np.uint8)
        video[:, :, ::2] = 255
        with self.assertRaisesRegex(SystemExit, "No highlight"):
            selected_rows(video)
