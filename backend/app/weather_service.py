"""OpenWeatherMap lookup with deterministic regional fallback."""

import os
from datetime import datetime
from typing import Optional, Tuple

import requests
from dotenv import load_dotenv


load_dotenv()

REGIONAL_DEFAULTS = {
    "west bengal": (26.0, 78.0, 210.0),
    "maharashtra": (29.0, 52.0, 85.0),
    "punjab": (24.0, 55.0, 70.0),
    "uttar pradesh": (27.0, 66.0, 120.0),
    "madhya pradesh": (28.0, 58.0, 105.0),
    "karnataka": (27.0, 67.0, 130.0),
    "tamil nadu": (31.0, 72.0, 95.0),
    "andhra pradesh": (30.0, 70.0, 120.0),
    "telangana": (30.0, 62.0, 100.0),
    "rajasthan": (30.0, 42.0, 40.0),
    "gujarat": (29.0, 54.0, 75.0),
    "bihar": (27.0, 71.0, 150.0),
    "kerala": (29.0, 82.0, 260.0),
}

CITY_REGIONS = {
    "kolkata": "west bengal",
    "siliguri": "west bengal",
    "pune": "maharashtra",
    "mumbai": "maharashtra",
    "nagpur": "maharashtra",
    "ludhiana": "punjab",
    "amritsar": "punjab",
    "lucknow": "uttar pradesh",
    "kanpur": "uttar pradesh",
    "bhopal": "madhya pradesh",
    "indore": "madhya pradesh",
    "bengaluru": "karnataka",
    "mysuru": "karnataka",
    "chennai": "tamil nadu",
    "coimbatore": "tamil nadu",
    "hyderabad": "telangana",
    "jaipur": "rajasthan",
    "ahmedabad": "gujarat",
    "patna": "bihar",
    "kochi": "kerala",
}


def _season(month: int) -> str:
    if month in (12, 1, 2):
        return "Winter"
    if month in (3, 4, 5):
        return "Summer"
    if month in (6, 7, 8, 9):
        return "Monsoon"
    return "Post-monsoon"


def _fallback(location: str, lat: Optional[float], lon: Optional[float]) -> Tuple[float, float, float, str]:
    month = datetime.now().month
    season = _season(month)
    normalized = location.lower()
    normalized = CITY_REGIONS.get(normalized, normalized)
    defaults = next(
        (values for region, values in REGIONAL_DEFAULTS.items() if region in normalized),
        None,
    )
    if defaults:
        temperature, humidity, rainfall = defaults
    elif lat is not None and lon is not None:
        temperature = 30.0 - abs(lat - 20.0) * 0.25
        humidity = min(88.0, max(35.0, 68.0 - abs(lon - 78.0) * 0.35))
        rainfall = 90.0
    else:
        temperature, humidity, rainfall = 28.0, 65.0, 110.0

    seasonal_adjustment = {
        "Winter": -4.0,
        "Summer": 4.0,
        "Monsoon": -1.0,
        "Post-monsoon": 1.0,
    }[season]
    return round(temperature + seasonal_adjustment, 1), humidity, rainfall, season


def get_weather(
    city: Optional[str] = None,
    lat: Optional[float] = None,
    lon: Optional[float] = None,
) -> dict:
    api_key = os.getenv("OPENWEATHER_API_KEY", "").strip()
    location = city or "India"
    latitude = lat if lat is not None else 20.5937
    longitude = lon if lon is not None else 78.9629

    if api_key:
        params = {"appid": api_key, "units": "metric"}
        if city:
            params["q"] = city
        elif lat is not None and lon is not None:
            params.update({"lat": lat, "lon": lon})
        else:
            params["q"] = "India"

        try:
            response = requests.get(
                "https://api.openweathermap.org/data/2.5/weather",
                params=params,
                timeout=5,
            )
            response.raise_for_status()
            payload = response.json()
            weather = payload["main"]
            coords = payload.get("coord", {})
            return {
                "city": payload.get("name", location),
                "latitude": float(coords.get("lat", latitude)),
                "longitude": float(coords.get("lon", longitude)),
                "temperature": float(weather["temp"]),
                "humidity": float(weather["humidity"]),
                "rainfall": float(payload.get("rain", {}).get("1h", 0.0)),
                "source": "openweathermap",
                "season": _season(datetime.now().month),
            }
        except (requests.RequestException, KeyError, TypeError, ValueError):
            pass

    temperature, humidity, rainfall, season = _fallback(location, lat, lon)
    return {
        "city": location,
        "latitude": latitude,
        "longitude": longitude,
        "temperature": temperature,
        "humidity": humidity,
        "rainfall": rainfall,
        "source": "regional_fallback",
        "season": season,
    }
