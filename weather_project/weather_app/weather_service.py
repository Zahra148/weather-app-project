"""Small wrapper around OpenWeatherMap API for geocoding, current weather and forecast."""
from __future__ import annotations

from typing import Optional, Dict, Any, List
import os
import requests
from dotenv import load_dotenv
from . import config
from .utils import parse_coords

# Load .env automatically when the service is imported
load_dotenv()


class WeatherService:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("OPENWEATHER_API_KEY", "")
        if not self.api_key:
            raise RuntimeError(
                "OPENWEATHER_API_KEY is not set. Put it in a .env file or environment variables."
            )

    def check_api_key_validity(self) -> bool:
        """Test the API key by making a harmless API request to OpenWeatherMap."""
        try:
            url = config.config.WEATHER_URL
            # Test with a known location (London) to check if key works
            resp = requests.get(
                url,
                params={"q": "London", "appid": self.api_key},
                timeout=5
            )
            if resp.status_code == 401:
                return False
            return resp.ok
        except requests.RequestException:
            return False

    def _request(self, url: str, params: Dict[str, Any]) -> Dict[str, Any]:
        params = dict(params)
        params["appid"] = self.api_key
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        return resp.json()

    def geocode(self, location: str) -> Optional[Dict[str, Any]]:
        """
        Resolve a location string into latitude/longitude coordinates.

        Supports:
        - City names (e.g., "London")
        - Latitude/longitude strings (e.g., "33.6844,73.0479")

        Returns:
            dict with keys 'lat', 'lon', and optionally 'name',
            or None if the location could not be resolved.
        """
        coords = parse_coords(location)
        if coords:
            return {"lat": coords[0], "lon": coords[1], "name": f"{coords[0]},{coords[1]}"}

        params = {"q": location, "limit": 1}
        data = self._request(config.config.GEOCODE_URL, params)

        if isinstance(data, list) and data:
            entry = data[0]
            if "lat" in entry and "lon" in entry:
                return entry

        return None


    def get_current_weather(self, lat: float, lon: float) -> Dict[str, Any]:
        params = {"lat": lat, "lon": lon, "units": "metric"}
        return self._request(config.config.WEATHER_URL, params)

    def get_5day_forecast(self, lat: float, lon: float) -> List[Dict[str, Any]]:
        params = {"lat": lat, "lon": lon, "units": "metric"}
        data = self._request(config.config.FORECAST_URL, params)
        items = data.get("list", [])
        daily = [item for item in items if "12:00:00" in item.get("dt_txt", "")]
        if not daily and items:
            daily = items[::8]
        return daily[:5]
