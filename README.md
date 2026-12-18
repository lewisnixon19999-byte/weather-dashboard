# Weather Dashboard

A command line tool that pulls hourly weather for any city from the free [Open-Meteo](https://open-meteo.com/) API, stores it in SQLite and shows how the weather is trending.

![London chart](docs/london.png)

## What it does

- Looks up a city's coordinates with the Open-Meteo geocoding API, then downloads up to 92 days of hourly temperature, humidity, rain and wind
- Saves everything to a local SQLite database. Fetching the same hours again overwrites the old rows instead of duplicating them
- Rolls the hourly data up into daily min/avg/max in SQL, then works out the trend with a least squares slope
- Draws a chart of the daily temperature range and rainfall with matplotlib
- Handles timeouts, connection drops, bad responses and unknown cities without crashing. If one city fails, the rest still get fetched

## Setup

Needs Python 3.10+.

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
```

## Usage

```bash
python main.py fetch London Manchester --days 30
python main.py summary
python main.py chart London
```

Example output:

```
London  (30 days)
  Average temp     8.5°C, warming up (+0.13°C/day)
  Last 7 days      9.4°C  (+0.3°C on the week before)
  Hottest          14.1°C on 2026-12-15
  Coldest          -0.1°C on 2026-12-12
  Wettest          13.3mm on 2026-12-02
  Total rain       58.9mm
```

## Tests

```bash
python -m unittest discover -s tests -v
```

The tests use an in-memory database and mock the HTTP calls, so they run offline.

## Project layout

```
main.py              command line entry point
weather/api.py       Open-Meteo requests and error handling
weather/database.py  SQLite schema and queries
weather/trends.py    trend maths
weather/charts.py    matplotlib chart
tests/               unit tests
```
