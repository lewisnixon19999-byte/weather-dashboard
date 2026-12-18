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
