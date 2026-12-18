"""Talks to the Open-Meteo API (free, no key needed)."""

import requests

geocodeUrl = "https://geocoding-api.open-meteo.com/v1/search"
forecastUrl = "https://api.open-meteo.com/v1/forecast"
requestTimeout = 10

hourlyFields = ["temperature_2m", "relative_humidity_2m", "precipitation", "wind_speed_10m"]


class WeatherApiError(Exception):
    """Raised for anything that goes wrong talking to the API, so callers only catch one thing."""


def getJson(url, params):
    """Send a GET request and return the JSON body, turning any failure into a WeatherApiError."""
    try:
        response = requests.get(url, params=params, timeout=requestTimeout)
        response.raise_for_status()
        return response.json()
    except requests.Timeout:
        raise WeatherApiError(f"Request to {url} timed out after {requestTimeout}s")
    except requests.ConnectionError:
        raise WeatherApiError("Couldn't connect, check your internet connection")
    except requests.HTTPError as error:
        raise WeatherApiError(f"API returned an error: {error}")
    except ValueError:
        # .json() raises ValueError when the body isn't valid JSON
        raise WeatherApiError("API sent back something that wasn't JSON")


def findCity(cityName):
    """Look up a city's coordinates.

    Returns a dict with name, country, latitude and longitude.
    Raises WeatherApiError if no city matches.
    """
    data = getJson(geocodeUrl, {"name": cityName, "count": 1})
    results = data.get("results")

    if not results:
        raise WeatherApiError(f"Couldn't find a city called '{cityName}'")

    match = results[0]
    return {
        "name": match["name"],
        "country": match.get("country", ""),
        "latitude": match["latitude"],
        "longitude": match["longitude"],
    }


def fetchHourlyWeather(city, pastDays=30):
    """Return hourly readings for the last pastDays days plus today, as a list of dicts."""
    params = {
        "latitude": city["latitude"],
        "longitude": city["longitude"],
        "hourly": ",".join(hourlyFields),
        "past_days": pastDays,
        "forecast_days": 1,
        "timezone": "auto",
    }
    data = getJson(forecastUrl, params)

    hourly = data.get("hourly")
    if not hourly or "time" not in hourly:
        raise WeatherApiError("Response was missing the hourly data")

    readings = []
    for i, timestamp in enumerate(hourly["time"]):
        temperature = hourly["temperature_2m"][i]

        # The API pads future hours with nulls, no point storing those
        if temperature is None:
            continue

        readings.append({
            "time": timestamp,
            "temperature": temperature,
            "humidity": hourly["relative_humidity_2m"][i],
            "precipitation": hourly["precipitation"][i],
            "windSpeed": hourly["wind_speed_10m"][i],
        })

    return readings
