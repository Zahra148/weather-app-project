"""Utility helpers for the Weather App."""
from __future__ import annotations
from typing import Optional, Tuple


def parse_coords(location: str) -> Optional[Tuple[float, float]]:
    """
    Try to parse 'lat,lon' from the user's location string.

    Returns:
        tuple: (lat, lon) as floats if parsing is successful.
        None: if parsing fails or the input is not coordinates.
    """
    if not location:
        return None
    try:
        parts = [p.strip() for p in location.split(",")]
        if len(parts) == 2:
            lat = float(parts[0])
            lon = float(parts[1])
            return lat, lon
    except ValueError:
        return None
    return None
