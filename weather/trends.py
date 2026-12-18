"""Works out trends from the daily summaries. Plain Python, no numpy needed."""


def linearSlope(values):
    """Least squares slope, i.e. how much the value changes per step on average."""
    count = len(values)
    if count < 2:
        return 0.0

    meanX = (count - 1) / 2
    meanY = sum(values) / count

    top = sum((x - meanX) * (y - meanY) for x, y in enumerate(values))
    bottom = sum((x - meanX) ** 2 for x in range(count))
    return top / bottom


def average(values):
    return sum(values) / len(values) if values else 0.0


def describeTrend(slopePerDay):
    # Under a tenth of a degree a day is basically noise
    if abs(slopePerDay) < 0.1:
        return "holding steady"
    return "warming up" if slopePerDay > 0 else "cooling down"


def analyseDays(dailyRows):
    """Take rows from getDailySummary and boil them down to a few useful numbers."""
    if not dailyRows:
        return None

    averages = [row["avgTemp"] for row in dailyRows]
    slope = linearSlope(averages)

    # Compare the most recent week against the week before it
    lastWeek = averages[-7:]
    weekBefore = averages[-14:-7]

    hottest = max(dailyRows, key=lambda row: row["maxTemp"])
    coldest = min(dailyRows, key=lambda row: row["minTemp"])
    wettest = max(dailyRows, key=lambda row: row["totalRain"] or 0)

    return {
        "days": len(dailyRows),
        "averageTemp": average(averages),
        "slopePerDay": slope,
        "trend": describeTrend(slope),
        "lastWeekAvg": average(lastWeek),
        "weekChange": average(lastWeek) - average(weekBefore) if weekBefore else None,
        "hottestDay": (hottest["day"], hottest["maxTemp"]),
        "coldestDay": (coldest["day"], coldest["minTemp"]),
        "wettestDay": (wettest["day"], wettest["totalRain"] or 0),
        "totalRain": sum(row["totalRain"] or 0 for row in dailyRows),
    }
