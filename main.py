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


def fetchCommand(database, args):
    failures = 0

    for cityName in args.cities:
        try:
            city = findCity(cityName)
            readings = fetchHourlyWeather(city, pastDays=args.days)
        except WeatherApiError as error:
            # One bad city shouldn't stop the rest from being fetched
            print(f"  ✗ {cityName}: {error}")
            failures += 1
            continue

        cityId = database.saveCity(city)
        saved = database.saveReadings(cityId, readings)
        print(f"  ✓ {city['name']}, {city['country']}: saved {saved} hourly readings")

    return 1 if failures else 0


def printSummary(cityName, stats):
    print(f"\n{cityName}  ({stats['days']} days)")
    print(f"  Average temp     {stats['averageTemp']:.1f}°C, {stats['trend']} ({stats['slopePerDay']:+.2f}°C/day)")
    print(f"  Last 7 days      {stats['lastWeekAvg']:.1f}°C", end="")

    if stats["weekChange"] is not None:
        print(f"  ({stats['weekChange']:+.1f}°C on the week before)")
    else:
        print()

    print(f"  Hottest          {stats['hottestDay'][1]:.1f}°C on {stats['hottestDay'][0]}")
    print(f"  Coldest          {stats['coldestDay'][1]:.1f}°C on {stats['coldestDay'][0]}")
    print(f"  Wettest          {stats['wettestDay'][1]:.1f}mm on {stats['wettestDay'][0]}")
    print(f"  Total rain       {stats['totalRain']:.1f}mm")


def summaryCommand(database, args):
    cities = database.getCities()
    if not cities:
        print("Nothing saved yet, try: python main.py fetch London")
        return 1

    for city in cities:
        stats = analyseDays(database.getDailySummary(city["id"], args.days))
        if stats:
            printSummary(city["name"], stats)

    return 0


def chartCommand(database, args):
    city = database.getCity(args.city)
    if city is None:
        print(f"No data for '{args.city}', fetch it first")
        return 1

    dailyRows = database.getDailySummary(city["id"], args.days)
    outputPath = drawCityChart(city["name"], dailyRows)
    print(f"Chart saved to {outputPath}")
    return 0


def buildParser():
    parser = argparse.ArgumentParser(description="Weather trends dashboard")
    parser.add_argument("--db", default="weather.db", help="path to the SQLite file")
    commands = parser.add_subparsers(dest="command", required=True)

    fetchParser = commands.add_parser("fetch", help="download weather for one or more cities")
    fetchParser.add_argument("cities", nargs="+")
    fetchParser.add_argument("--days", type=int, default=30, choices=range(1, 93), metavar="1-92")
    fetchParser.set_defaults(handler=fetchCommand)

    summaryParser = commands.add_parser("summary", help="print trends for saved cities")
    summaryParser.add_argument("--days", type=int, default=30)
    summaryParser.set_defaults(handler=summaryCommand)

    chartParser = commands.add_parser("chart", help="save a chart for a city")
    chartParser.add_argument("city")
    chartParser.add_argument("--days", type=int, default=30)
    chartParser.set_defaults(handler=chartCommand)

    return parser


def main():
    # Older Windows consoles choke on the ✓/✗ symbols without this
    sys.stdout.reconfigure(encoding="utf-8")

    args = buildParser().parse_args()
    database = WeatherDatabase(args.db)

    try:
        return args.handler(database, args)
    finally:
        database.close()


if __name__ == "__main__":
    sys.exit(main())
