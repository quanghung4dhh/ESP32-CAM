"""Tests for the motion detector (run: python -m unittest test_detector -v)."""

import unittest

import cv2
import numpy as np

from detector import MotionDetector


def jpeg(width, height, box=None, brightness=40):
    """A dark scene, optionally with a bright rectangle box=(x, y, w, h)."""
    img = np.full((height, width, 3), 60, np.uint8)

    if box:
        x, y, w, h = box
        img[y : y + h, x : x + w] = 60 + brightness

    ok, data = cv2.imencode(".jpg", img)
    assert ok
    return data.tobytes()


def detects(detector, width, height, box, brightness=40):
    """Feed a static scene, then the scene with an object; True if motion."""
    for _ in range(15):  # background warm-up
        detector.process(jpeg(width, height))

    found = False

    for _ in range(3):
        result, _ = detector.process(jpeg(width, height, box, brightness))
        found = found or result.motion

    return found


class MotionDetectorTest(unittest.TestCase):
    def test_static_scene_has_no_motion(self):
        detector = MotionDetector()

        for _ in range(30):
            result, _ = detector.process(jpeg(320, 240))
            self.assertFalse(result.motion)

    def test_large_object_is_detected(self):
        self.assertTrue(detects(MotionDetector(), 320, 240, (100, 80, 60, 60)))

    def test_higher_sensitivity_detects_smaller_objects(self):
        small = (100, 80, 12, 12)  # ~144 px: below the default min area

        self.assertFalse(
            detects(MotionDetector(sensitivity=1), 320, 240, small)
        )
        self.assertTrue(
            detects(MotionDetector(sensitivity=10), 320, 240, small)
        )

    def test_higher_sensitivity_detects_fainter_changes(self):
        big, faint = (100, 80, 60, 60), 15  # +15 grey levels: below threshold 25

        self.assertFalse(
            detects(MotionDetector(sensitivity=1), 320, 240, big, faint)
        )
        self.assertTrue(
            detects(MotionDetector(sensitivity=10), 320, 240, big, faint)
        )

    def test_sensitivity_is_clamped(self):
        detector = MotionDetector()

        self.assertEqual(detector.set_sensitivity(0), 1)
        self.assertEqual(detector.set_sensitivity(99), 10)

    def test_default_sensitivity_keeps_configured_values(self):
        detector = MotionDetector(min_area=600, threshold=25, sensitivity=5)

        self.assertEqual((detector.min_area, detector.threshold), (600, 25))

    def test_same_object_gives_same_result_at_any_resolution(self):
        # The same scene at 2x the resolution: min_area must scale with it.
        mid = MotionDetector(sensitivity=5)
        near_limit = (100, 80, 30, 30)  # 900 px at QVGA: above 600

        self.assertTrue(detects(mid, 320, 240, near_limit))
        self.assertTrue(
            detects(MotionDetector(sensitivity=5), 640, 480, (200, 160, 60, 60))
        )

        tiny_qvga = (100, 80, 12, 12)
        tiny_vga = (200, 160, 24, 24)  # same object, 2x the pixels per side
        self.assertFalse(
            detects(MotionDetector(sensitivity=5), 320, 240, tiny_qvga)
        )
        self.assertFalse(
            detects(MotionDetector(sensitivity=5), 640, 480, tiny_vga)
        )


if __name__ == "__main__":
    unittest.main()
