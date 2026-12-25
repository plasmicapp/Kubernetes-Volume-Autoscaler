import os
import unittest
from unittest import mock

# helpers reads its configuration and connects to Kubernetes at import time
os.environ.setdefault("PROMETHEUS_URL", "http://localhost:9090")
with mock.patch("kubernetes.config.load_incluster_config"), mock.patch("kubernetes.config.load_kube_config"):
    from helpers import GIBIBYTE, calculateBytesToScaleTo

GB = 1000 ** 3
MAX_SIZE = 16000 * GB  # the default, which is not a whole number of GiB


class CalculateBytesToScaleToTest(unittest.TestCase):
    def scale(self, original, percent=20, min_incr=GB, max_incr=MAX_SIZE, max_size=MAX_SIZE):
        return calculateBytesToScaleTo(original, percent, min_incr, max_incr, max_size)

    def test_rounds_up_to_whole_gib(self):
        # 10Gi + 5% is 10.5Gi
        self.assertEqual(self.scale(10 * GIBIBYTE, percent=5), 11 * GIBIBYTE)

    def test_keeps_an_exact_gib_result(self):
        self.assertEqual(self.scale(10 * GIBIBYTE, percent=20), 12 * GIBIBYTE)

    def test_realigns_a_volume_that_is_not_on_a_gib_boundary(self):
        original = 10 * GIBIBYTE + 123456789  # left behind by an earlier unrounded resize
        self.assertEqual(self.scale(original, percent=10), 12 * GIBIBYTE)

    def test_minimum_increment_is_rounded_up(self):
        # 1Gi + 1% is under the 1G minimum, so 1Gi + 1G, rounded up
        self.assertEqual(self.scale(GIBIBYTE, percent=1), 2 * GIBIBYTE)

    def test_maximum_increment_is_rounded_up(self):
        self.assertEqual(self.scale(100 * GIBIBYTE, percent=50, max_incr=10 * GB), 110 * GIBIBYTE)

    def test_maximum_size_is_rounded_down(self):
        result = self.scale(14000 * GIBIBYTE, percent=20)
        self.assertEqual(result, (MAX_SIZE // GIBIBYTE) * GIBIBYTE)
        self.assertLessEqual(result, MAX_SIZE)

    def test_no_resize_when_already_at_maximum_size(self):
        at_max = (MAX_SIZE // GIBIBYTE) * GIBIBYTE
        self.assertFalse(self.scale(at_max))
        self.assertFalse(self.scale(MAX_SIZE))


if __name__ == "__main__":
    unittest.main()
