"""Draws the dashboard chart for a city and saves it as a PNG."""

from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw straight to file, no window needed
import matplotlib.pyplot as plt


def drawCityChart(cityName, dailyRows, outputDir="charts"):
    """Draw temperature and rain for one city, save it as a PNG and return the file path."""
    days = [date.fromisoformat(row["day"]) for row in dailyRows]
    minTemps = [row["minTemp"] for row in dailyRows]
    avgTemps = [row["avgTemp"] for row in dailyRows]
    maxTemps = [row["maxTemp"] for row in dailyRows]
    rain = [row["totalRain"] for row in dailyRows]

    # Two charts stacked on top of each other, temperature 3x taller than rain
    figure, (tempAxis, rainAxis) = plt.subplots(
        2, 1, figsize=(11, 7), sharex=True, gridspec_kw={"height_ratios": [3, 1]}
    )

    # Shaded band shows the daily range, line shows the average
    tempAxis.fill_between(days, minTemps, maxTemps, color="#f4a261", alpha=0.3, label="Daily range")
    tempAxis.plot(days, avgTemps, color="#e76f51", linewidth=2, marker="o", markersize=3, label="Daily average")
    tempAxis.set_ylabel("Temperature (°C)")
    tempAxis.set_title(f"{cityName}: last {len(days)} days")
    tempAxis.grid(alpha=0.3)
    tempAxis.legend(loc="upper left")

    rainAxis.bar(days, rain, color="#2a9d8f")
    rainAxis.set_ylabel("Rain (mm)")
    rainAxis.grid(alpha=0.3, axis="y")

    figure.autofmt_xdate()
    figure.tight_layout()

    Path(outputDir).mkdir(exist_ok=True)
    outputPath = Path(outputDir) / f"{cityName.lower().replace(' ', '-')}.png"
    figure.savefig(outputPath, dpi=120)
    plt.close(figure)

    return outputPath
