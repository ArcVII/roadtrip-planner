import unittest

from app.logic.segmentation import allocate_day_labels
from app.models import Coordinate, Stop


class SegmentationTests(unittest.TestCase):
    def test_allocate_day_labels_includes_rest(self):
        stops = [
            Stop(name="A", country="ES", coord=Coordinate(0, 0)),
            Stop(name="B", country="ES", coord=Coordinate(1, 1)),
            Stop(name="C", country="ES", coord=Coordinate(2, 2)),
        ]
        labels = allocate_day_labels(total_days=5, stops=stops, exploration_level=0.8)
        self.assertEqual(labels.count("drive"), len(stops) - 1)
        self.assertEqual(len(labels), 5)
        self.assertIn("rest", labels)
        # Extra days should be split into rest/drive_local
        self.assertGreaterEqual(labels.count("rest") + labels.count("drive_local"), 2)


if __name__ == "__main__":
    unittest.main()
