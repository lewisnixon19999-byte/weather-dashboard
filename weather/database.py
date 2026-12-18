"""SQLite storage for cities and their hourly readings."""

import sqlite3


class WeatherDatabase:

    def __init__(self, path="weather.db"):
        self.connection = sqlite3.connect(path)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.createTables()

    def createTables(self):
        self.connection.executescript("""
            CREATE TABLE IF NOT EXISTS cities (
                id        INTEGER PRIMARY KEY,
                name      TEXT NOT NULL UNIQUE,
                country   TEXT,
                latitude  REAL NOT NULL,
                longitude REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS readings (
                cityId        INTEGER NOT NULL REFERENCES cities(id),
                time          TEXT NOT NULL,
                temperature   REAL,
                humidity      REAL,
                precipitation REAL,
                windSpeed     REAL,
                PRIMARY KEY (cityId, time)
            );
        """)
        self.connection.commit()

    def saveCity(self, city):
        """Insert the city if it's new, and return its id either way."""
        self.connection.execute(
            "INSERT OR IGNORE INTO cities (name, country, latitude, longitude) VALUES (?, ?, ?, ?)",
            (city["name"], city["country"], city["latitude"], city["longitude"]),
        )
        self.connection.commit()

        row = self.connection.execute("SELECT id FROM cities WHERE name = ?", (city["name"],)).fetchone()
        return row["id"]

    def saveReadings(self, cityId, readings):
        """Store readings. Fetching the same hours again just overwrites them, so re-running is safe."""
        rows = [
            (cityId, r["time"], r["temperature"], r["humidity"], r["precipitation"], r["windSpeed"])
            for r in readings
        ]
        with self.connection:
            self.connection.executemany(
                "INSERT OR REPLACE INTO readings VALUES (?, ?, ?, ?, ?, ?)",
                rows,
            )
        return len(rows)

    def getCities(self):
        return self.connection.execute("SELECT * FROM cities ORDER BY name").fetchall()

    def getCity(self, cityName):
        return self.connection.execute(
            "SELECT * FROM cities WHERE name = ? COLLATE NOCASE", (cityName,)
        ).fetchone()

    def getDailySummary(self, cityId, days=30):
        """One row per day with min/avg/max temperature and total rain, oldest first."""
        return self.connection.execute("""
            SELECT substr(time, 1, 10)  AS day,
                   MIN(temperature)     AS minTemp,
                   AVG(temperature)     AS avgTemp,
                   MAX(temperature)     AS maxTemp,
                   SUM(precipitation)   AS totalRain,
                   AVG(windSpeed)       AS avgWind
            FROM readings
            WHERE cityId = ?
            GROUP BY day
            ORDER BY day DESC
            LIMIT ?
        """, (cityId, days)).fetchall()[::-1]

    def close(self):
        self.connection.close()
