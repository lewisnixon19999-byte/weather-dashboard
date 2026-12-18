"""SQLite storage for cities and their hourly readings."""

import sqlite3


class WeatherDatabase:
    """Wraps the SQLite connection and the queries the dashboard needs."""

    def __init__(self, path="weather.db"):
        """Open (or create) the database file and make sure the tables exist."""
        self.connection = sqlite3.connect(path)

        # Lets us read columns by name, e.g. row["name"]
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.createTables()

    def createTables(self):
        """Create the cities and readings tables if they aren't there yet."""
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
        """Store readings and return how many were saved.

        The same hour fetched again overwrites the old row, so re-running a fetch is safe.
        """
        for reading in readings:
            self.connection.execute(
                "INSERT OR REPLACE INTO readings VALUES (?, ?, ?, ?, ?, ?)",
                (
                    cityId,
                    reading["time"],
                    reading["temperature"],
                    reading["humidity"],
                    reading["precipitation"],
                    reading["windSpeed"],
                ),
            )

        # One commit at the end is much faster than committing every row
        self.connection.commit()
        return len(readings)

    def getCities(self):
        """Return every saved city, sorted by name."""
        return self.connection.execute("SELECT * FROM cities ORDER BY name").fetchall()

    def getCity(self, cityName):
        """Find a city by name, ignoring case. Returns None if it isn't saved."""
        return self.connection.execute(
            "SELECT * FROM cities WHERE name = ? COLLATE NOCASE", (cityName,)
        ).fetchone()

    def getDailySummary(self, cityId, days=30):
        """Return one row per day with min/avg/max temperature and total rain, oldest first."""
        # Newest first so LIMIT keeps the most recent days. TOTAL is like SUM but gives 0 instead of NULL
        rows = self.connection.execute("""
            SELECT substr(time, 1, 10)   AS day,
                   MIN(temperature)      AS minTemp,
                   AVG(temperature)      AS avgTemp,
                   MAX(temperature)      AS maxTemp,
                   TOTAL(precipitation)  AS totalRain,
                   AVG(windSpeed)        AS avgWind
            FROM readings
            WHERE cityId = ?
            GROUP BY day
            ORDER BY day DESC
            LIMIT ?
        """, (cityId, days)).fetchall()

        # Flip back to oldest first, which is what the trends and chart expect
        rows.reverse()
        return rows

    def close(self):
        """Close the database connection."""
        self.connection.close()
