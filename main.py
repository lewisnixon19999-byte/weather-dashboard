"""
Weather dashboard: pull hourly weather into SQLite and look at the trends.

    python main.py fetch London Paris     grab the last 30 days for some cities
    python main.py summary                print trends for every saved city
    python main.py chart London           save a chart to charts/london.png
"""

import argparse
import sys

from weather.api import WeatherApiError, fetchHourlyWeather, findCity
from weather.charts import drawCityChart
from weather.database import WeatherDatabase
from weather.trends import analyseDays


def fetchCommand(database, cityNames, days):
    """Download and save weather for each city. Returns 1 if any city failed, otherwise 0."""
    failures = 0

    for cityName in cityNames:
        try:
            city = findCity(cityName)
            readings = fetchHourlyWeather(city, days)
        except WeatherApiError as error:
            # One bad city shouldn't stop the rest from being fetched
            print(f"  ✗ {cityName}: {error}")
            failures += 1
            continue

        cityId = database.saveCity(city)
        saved = database.saveReadings(cityId, readings)
        print(f"  ✓ {city['name']}, {city['country']}: saved {saved} hourly readings")

    if failures > 0:
        return 1
    return 0


def printSummary(cityName, stats):
    """Print the trend numbers for one city."""
    print()
    print(f"{cityName}  ({stats['days']} days)")
    print(f"  Average temp     {stats['averageTemp']:.1f}°C, {stats['trend']} ({stats['slopePerDay']:+.2f}°C/day)")

    lastWeekLine = f"  Last 7 days      {stats['lastWeekAvg']:.1f}°C"
    if stats["weekChange"] is not None:
        lastWeekLine += f"  ({stats['weekChange']:+.1f}°C on the week before)"
    print(lastWeekLine)

    print(f"  Hottest          {stats['hottestTemp']:.1f}°C on {stats['hottestDay']}")
    print(f"  Coldest          {stats['coldestTemp']:.1f}°C on {stats['coldestDay']}")
    print(f"  Wettest          {stats['wettestRain']:.1f}mm on {stats['wettestDay']}")
    print(f"  Total rain       {stats['totalRain']:.1f}mm")


def summaryCommand(database, days):
    """Print a summary for every city in the database."""
    cities = database.getCities()
    if not cities:
        print("Nothing saved yet, try: python main.py fetch London")
        return 1

    for city in cities:
        dailyRows = database.getDailySummary(city["id"], days)
        stats = analyseDays(dailyRows)
        if stats is not None:
            printSummary(city["name"], stats)

    return 0


def chartCommand(database, cityName, days):
    """Save a chart for one city that's already been fetched."""
    city = database.getCity(cityName)
    if city is None:
        print(f"No data for '{cityName}', fetch it first")
        return 1

    dailyRows = database.getDailySummary(city["id"], days)
    outputPath = drawCityChart(city["name"], dailyRows)
    print(f"Chart saved to {outputPath}")
    return 0


def buildParser():
    """Set up the command line options for fetch, summary and chart."""
    parser = argparse.ArgumentParser(description="Weather trends dashboard")
    parser.add_argument("--db", default="weather.db", help="path to the SQLite file")
    commands = parser.add_subparsers(dest="command", required=True)

    fetchParser = commands.add_parser("fetch", help="download weather for one or more cities")
    fetchParser.add_argument("cities", nargs="+")
    fetchParser.add_argument("--days", type=int, default=30, choices=range(1, 93), metavar="1-92")

    summaryParser = commands.add_parser("summary", help="print trends for saved cities")
    summaryParser.add_argument("--days", type=int, default=30)

    chartParser = commands.add_parser("chart", help="save a chart for a city")
    chartParser.add_argument("city")
    chartParser.add_argument("--days", type=int, default=30)

    return parser


def main():
    """Read the command line, run the chosen command and return its exit code."""
    # Older Windows consoles choke on the ✓/✗ symbols without this
    sys.stdout.reconfigure(encoding="utf-8")

    args = buildParser().parse_args()
    database = WeatherDatabase(args.db)

    try:
        if args.command == "fetch":
            return fetchCommand(database, args.cities, args.days)
        elif args.command == "summary":
            return summaryCommand(database, args.days)
        else:
            return chartCommand(database, args.city, args.days)
    finally:
        database.close()


if __name__ == "__main__":
    sys.exit(main())
