"""Configuration constants for the Weather App."""
from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True)
class Config:
    # Base URLs for the OpenWeatherMap API
    GEOCODE_URL: str = "http://api.openweathermap.org/geo/1.0/direct"
    REVERSE_GEOCODE_URL: str = "http://api.openweathermap.org/geo/1.0/reverse"
    WEATHER_URL: str = "https://api.openweathermap.org/data/2.5/weather"
    FORECAST_URL: str = "https://api.openweathermap.org/data/2.5/forecast"

# Single instance used across the app
config = Config()
