import unittest
from unittest.mock import patch

import requests

from weather.api import WeatherApiError, findCity
from weather.database import WeatherDatabase
from weather.trends import analyseDays, linearSlope


class TrendTests(unittest.TestCase):

    def testSlopeOfRisingLine(self):
        self.assertAlmostEqual(linearSlope([1, 2, 3, 4]), 1.0)

    def testSlopeOfFlatLine(self):
        self.assertEqual(linearSlope([5, 5, 5]), 0.0)

    def testSlopeNeedsTwoPoints(self):
        self.assertEqual(linearSlope([3]), 0.0)

    def testAnalyseEmpty(self):
        self.assertIsNone(analyseDays([]))

    def testAnalyseFindsExtremes(self):
        rows = [
            {"day": "2026-01-01", "minTemp": 1, "avgTemp": 4, "maxTemp": 7, "totalRain": 0.0},
            {"day": "2026-01-02", "minTemp": -2, "avgTemp": 3, "maxTemp": 9, "totalRain": 5.5},
            {"day": "2026-01-03", "minTemp": 0, "avgTemp": 5, "maxTemp": 8, "totalRain": 1.0},
        ]
        stats = analyseDays(rows)

        self.assertEqual(stats["hottestDay"], "2026-01-02")
        self.assertEqual(stats["coldestDay"], "2026-01-02")
        self.assertEqual(stats["wettestDay"], "2026-01-02")
        self.assertAlmostEqual(stats["totalRain"], 6.5)
        self.assertAlmostEqual(stats["averageTemp"], 4.0)
        self.assertIsNone(stats["weekChange"])


class DatabaseTests(unittest.TestCase):

    def setUp(self):
        # In-memory database, so every test starts clean
        self.database = WeatherDatabase(":memory:")
        self.cityId = self.database.saveCity(
            {"name": "Testville", "country": "UK", "latitude": 1.0, "longitude": 2.0}
        )

    def tearDown(self):
        self.database.close()

    def makeReading(self, time, temperature):
        """Build a reading dict with sensible defaults for the fields we don't care about."""
        return {"time": time, "temperature": temperature, "humidity": 50, "precipitation": 0.5, "windSpeed": 10}

    def testSavingSameCityTwiceKeepsOneRow(self):
        again = self.database.saveCity({"name": "Testville", "country": "UK", "latitude": 1.0, "longitude": 2.0})
        self.assertEqual(again, self.cityId)
        self.assertEqual(len(self.database.getCities()), 1)

    def testDailySummaryGroupsByDay(self):
        self.database.saveReadings(self.cityId, [
            self.makeReading("2026-01-01T00:00", 2),
            self.makeReading("2026-01-01T12:00", 8),
            self.makeReading("2026-01-02T00:00", 4),
        ])
        rows = self.database.getDailySummary(self.cityId)

        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["day"], "2026-01-01")
        self.assertEqual(rows[0]["minTemp"], 2)
        self.assertEqual(rows[0]["maxTemp"], 8)
        self.assertAlmostEqual(rows[0]["totalRain"], 1.0)

    def testRefetchOverwritesInsteadOfDuplicating(self):
        self.database.saveReadings(self.cityId, [self.makeReading("2026-01-01T00:00", 2)])
        self.database.saveReadings(self.cityId, [self.makeReading("2026-01-01T00:00", 3)])
        rows = self.database.getDailySummary(self.cityId)

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["avgTemp"], 3)


class ApiErrorTests(unittest.TestCase):

    @patch("weather.api.requests.get", side_effect=requests.Timeout)
    def testTimeoutBecomesWeatherApiError(self, mockGet):
        with self.assertRaises(WeatherApiError):
            findCity("London")

    @patch("weather.api.requests.get")
    def testUnknownCity(self, mockGet):
        mockGet.return_value.json.return_value = {}
        with self.assertRaises(WeatherApiError):
            findCity("Nowhereville")


if __name__ == "__main__":
    unittest.main()
