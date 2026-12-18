"""Works out trends from the daily summaries. Plain Python, no numpy needed."""


def average(values):
    """Return the mean of a list, or 0.0 if the list is empty."""
    if len(values) == 0:
        return 0.0
    return sum(values) / len(values)


def linearSlope(values):
    """Return the least squares slope, i.e. how much the value changes per step on average.

    The x values are just the positions 0, 1, 2, ... so each step is one day.
    """
    count = len(values)
    if count < 2:
        return 0.0

    meanX = (count - 1) / 2
    meanY = average(values)

    top = 0.0
    bottom = 0.0
    for x in range(count):
        top += (x - meanX) * (values[x] - meanY)
        bottom += (x - meanX) ** 2

    return top / bottom


def describeTrend(slopePerDay):
    """Turn a slope into a short phrase for the summary."""
    # Under a tenth of a degree a day is basically noise
    if abs(slopePerDay) < 0.1:
        return "holding steady"
    elif slopePerDay > 0:
        return "warming up"
    else:
        return "cooling down"


def analyseDays(dailyRows):
    """Boil the rows from getDailySummary down to a few useful numbers.

    Returns a dict of stats, or None if there are no rows.
    """
    if len(dailyRows) == 0:
        return None

    averages = []
    totalRain = 0.0
    hottest = dailyRows[0]
    coldest = dailyRows[0]
    wettest = dailyRows[0]

    for row in dailyRows:
        averages.append(row["avgTemp"])
        totalRain += row["totalRain"]

        if row["maxTemp"] > hottest["maxTemp"]:
            hottest = row
        if row["minTemp"] < coldest["minTemp"]:
            coldest = row
        if row["totalRain"] > wettest["totalRain"]:
            wettest = row

    slope = linearSlope(averages)

    # Compare the most recent 7 days against the 7 before them
    lastWeek = averages[-7:]
    weekBefore = averages[-14:-7]
    lastWeekAvg = average(lastWeek)

    weekChange = None
    if len(weekBefore) > 0:
        weekChange = lastWeekAvg - average(weekBefore)

    return {
        "days": len(dailyRows),
        "averageTemp": average(averages),
        "slopePerDay": slope,
        "trend": describeTrend(slope),
        "lastWeekAvg": lastWeekAvg,
        "weekChange": weekChange,
        "hottestDay": hottest["day"],
        "hottestTemp": hottest["maxTemp"],
        "coldestDay": coldest["day"],
        "coldestTemp": coldest["minTemp"],
        "wettestDay": wettest["day"],
        "wettestRain": wettest["totalRain"],
        "totalRain": totalRain,
    }
