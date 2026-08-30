import requests

GET_WEATHER_SCHEMA = {
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "Get the current weather conditions for a city.",
        "parameters": {
            "type": "object",
            "properties": {
                "city": {
                    "type": "string",
                    "description": "City name, e.g. 'Lahore' or 'New York'. Do not include words like 'right now' or 'today'.",
                }
            },
            "required": ["city"],
        },
    },
}

GET_AIR_QUALITY_SCHEMA = {
    "type": "function",
    "function": {
        "name": "get_air_quality",
        "description": "Get the current air quality index (AQI) and pollution levels for a city.",
        "parameters": {
            "type": "object",
            "properties": {"city": {"type": "string"}},
            "required": ["city"],
        },
    },
}

_AQI_LABELS = [
    (50, "Good"), (100, "Moderate"), (150, "Unhealthy for sensitive groups"),
    (200, "Unhealthy"), (300, "Very unhealthy"), (10_000, "Hazardous"),
]

_WEATHER_CODES = {
    0: "clear sky", 1: "mostly clear", 2: "partly cloudy", 3: "overcast",
    45: "fog", 48: "depositing rime fog",
    51: "light drizzle", 53: "moderate drizzle", 55: "dense drizzle",
    61: "slight rain", 63: "moderate rain", 65: "heavy rain",
    66: "freezing rain", 67: "heavy freezing rain",
    71: "slight snow", 73: "moderate snow", 75: "heavy snow", 77: "snow grains",
    80: "slight rain showers", 81: "moderate rain showers", 82: "violent rain showers",
    85: "slight snow showers", 86: "heavy snow showers",
    95: "thunderstorm", 96: "thunderstorm with slight hail", 99: "thunderstorm with heavy hail",
}


def geocode_city(city: str) -> dict | None:
    try:
        geo = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city, "count": 1},
            timeout=10,
        ).json()
    except requests.RequestException:
        return None

    results = geo.get("results")
    return results[0] if results else None


def get_weather(city: str) -> str:
    city = city.strip()
    if not city:
        return "Which city would you like the weather for?"

    place = geocode_city(city)
    if place is None:
        return f"I couldn't find a place called '{city}'."
    lat, lon = place["latitude"], place["longitude"]
    label = place.get("name", city)
    country = place.get("country")
    if country:
        label = f"{label}, {country}"

    try:
        forecast = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat,
                "longitude": lon,
                "current_weather": "true",
                "temperature_unit": "celsius",
            },
            timeout=10,
        ).json()
    except requests.RequestException as exc:
        return f"Couldn't reach the weather service: {exc}"

    current = forecast.get("current_weather")
    if not current:
        return f"No current weather data available for {label}."

    temp = current["temperature"]
    wind = current["windspeed"]
    code = current.get("weathercode")
    condition = _WEATHER_CODES.get(code, "unknown conditions")

    return f"Weather in {label}: {temp}°C, {condition}, wind {wind} km/h."


def get_air_quality(city: str) -> str:
    city = city.strip()
    place = geocode_city(city)
    if place is None:
        return f"I couldn't find a place called '{city}'."
    lat, lon = place["latitude"], place["longitude"]
    label = place.get("name", city)

    try:
        r = requests.get(
            "https://air-quality-api.open-meteo.com/v1/air-quality",
            params={"latitude": lat, "longitude": lon, "current": "us_aqi,pm2_5,pm10"},
            timeout=10,
        ).json()
    except requests.RequestException as exc:
        return f"Couldn't reach the air quality service: {exc}"

    current = r.get("current")
    if not current:
        return f"No air quality data available for {label}."

    aqi = current.get("us_aqi")
    pm25 = current.get("pm2_5")
    label_text = next((desc for threshold, desc in _AQI_LABELS if aqi is not None and aqi <= threshold), "Unknown")

    return f"Air quality in {label}: US AQI {aqi} ({label_text}), PM2.5 {pm25} µg/m³."
