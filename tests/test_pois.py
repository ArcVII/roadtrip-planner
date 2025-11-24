import os
import unittest
from unittest.mock import patch

from app.apis import pois
from app.models import Coordinate


class DummyResponse:
    def __init__(self, status_code, data):
        self.status_code = status_code
        self._data = data
        self.text = ""

    def json(self):
        return self._data


class PoiTests(unittest.TestCase):
    @patch.dict(os.environ, {"OPENTRIPMAP_API_KEY": "test-key"})
    @patch("app.apis.pois.requests.get")
    def test_get_pois_near_returns_results(self, mock_get):
        radius_data = {
            "features": [
                {
                    "properties": {"name": "Test POI", "kinds": "cultural", "xid": "X1"},
                    "geometry": {"coordinates": [1.0, 2.0]},
                }
            ]
        }
        detail_data = {"wikipedia_extracts": {"text": "A place"}}
        mock_get.side_effect = [
            DummyResponse(200, radius_data),
            DummyResponse(200, detail_data),
        ]

        results = pois.get_pois_near(Coordinate(0, 0), kinds="cultural", radius_m=1000, limit=1)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].name, "Test POI")
        self.assertEqual(results[0].short_desc, "A place")


if __name__ == "__main__":
    unittest.main()
