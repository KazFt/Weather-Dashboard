import requests

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

WMO_CODES = {
    0: ("Clear Sky", "☀️"),
    1: ("Mainly Clear", "🌤️"),
    2: ("Partly Cloudy", "⛅"),
    3: ("Overcast", "☁️"),
    45: ("Foggy", "🌫️"),
    48: ("Icy Fog", "🌫️"),
    51: ("Light Drizzle", "🌦️"),
    53: ("Drizzle", "🌦️"),
    55: ("Heavy Drizzle", "🌧️"),
    61: ("Slight Rain", "🌧️"),
    63: ("Rain", "🌧️"),
    65: ("Heavy Rain", "🌧️"),
    71: ("Slight Snow", "🌨️"),
    73: ("Snow", "❄️"),
    75: ("Heavy Snow", "❄️"),
    77: ("Snow Grains", "🌨️"),
    80: ("Slight Showers", "🌦️"),
    81: ("Showers", "🌧️"),
    82: ("Violent Showers", "⛈️"),
    85: ("Snow Showers", "🌨️"),
    86: ("Heavy Snow Showers", "❄️"),
    95: ("Thunderstorm", "⛈️"),
    96: ("Thunderstorm w/ Hail", "⛈️"),
    99: ("Thunderstorm w/ Heavy Hail", "⛈️"),
}


def get_coordinates(city: str):
    """Get lat/lon for a city name using Open-Meteo Geocoding API."""
    try:
        resp = requests.get(GEOCODING_URL, params={"name": city, "count": 1, "language": "en", "format": "json"}, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        if not data.get("results"):
            return None
        result = data["results"][0]
        return {
            "name": result["name"],
            "country": result.get("country", ""),
            "lat": result["latitude"],
            "lon": result["longitude"],
            "timezone": result.get("timezone", "auto"),
        }
    except requests.RequestException as e:
        raise ConnectionError(f"Failed to fetch location: {e}")


def get_weather(lat: float, lon: float, timezone: str = "auto"):
    """Fetch current + 5-day forecast from Open-Meteo."""
    params = {
        "latitude": lat,
        "longitude": lon,
        "timezone": timezone,
        "current": [
            "temperature_2m", "relative_humidity_2m", "apparent_temperature",
            "weathercode", "windspeed_10m", "winddirection_10m",
            "precipitation", "surface_pressure", "visibility",
        ],
        "daily": [
            "weathercode", "temperature_2m_max", "temperature_2m_min",
            "precipitation_sum", "windspeed_10m_max", "sunrise", "sunset",
        ],
        "forecast_days": 6,
        "wind_speed_unit": "kmh",
    }
    try:
        resp = requests.get(WEATHER_URL, params=params, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except requests.RequestException as e:
        raise ConnectionError(f"Failed to fetch weather: {e}")


def parse_weather(data: dict):
    """Parse raw API response into clean dicts."""
    current = data["current"]
    daily = data["daily"]

    code = current.get("weathercode", 0)
    desc, icon = WMO_CODES.get(code, ("Unknown", "🌡️"))

    current_parsed = {
        "temp": current["temperature_2m"],
        "feels_like": current["apparent_temperature"],
        "humidity": current["relative_humidity_2m"],
        "wind_speed": current["windspeed_10m"],
        "wind_dir": current["winddirection_10m"],
        "precipitation": current["precipitation"],
        "pressure": current["surface_pressure"],
        "visibility": current.get("visibility", "N/A"),
        "description": desc,
        "icon": icon,
    }

    forecast = []
    for i in range(1, 6):  # next 5 days
        d_code = daily["weathercode"][i]
        d_desc, d_icon = WMO_CODES.get(d_code, ("Unknown", "🌡️"))
        forecast.append({
            "date": daily["time"][i],
            "max_temp": daily["temperature_2m_max"][i],
            "min_temp": daily["temperature_2m_min"][i],
            "precipitation": daily["precipitation_sum"][i],
            "wind_max": daily["windspeed_10m_max"][i],
            "sunrise": daily["sunrise"][i].split("T")[1] if "T" in daily["sunrise"][i] else daily["sunrise"][i],
            "sunset": daily["sunset"][i].split("T")[1] if "T" in daily["sunset"][i] else daily["sunset"][i],
            "description": d_desc,
            "icon": d_icon,
        })

    return current_parsed, forecast