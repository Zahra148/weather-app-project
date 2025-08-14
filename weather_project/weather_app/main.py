"""CLI entry point for the Weather App with DB integration."""
from __future__ import annotations
import argparse
import json
import csv
from typing import Optional
from datetime import datetime, timezone
from timezonefinder import TimezoneFinder
import pytz
import io
import unicodedata  # keep accents handling

from .weather_service import WeatherService
from .database_service import DatabaseService

try:
    from tabulate import tabulate
except ImportError:
    tabulate = None  # fallback if not installed

INFO_BUTTON_TEXT = (
    "Weather App - Tech Assessment.\n"
    "Features: Current weather, 5-day forecast, database CRUD.\n"
    "Author: Nayyab Zahra.\n"
    "Company: Product Manager Accelerator."
)

# ---------- Weather emoji mapping ----------
WEATHER_EMOJIS = {
    "Clear": "☀️",
    "Clouds": "☁️",
    "Rain": "🌧️",
    "Thunderstorm": "⛈️",
    "Drizzle": "🌦️",
    "Snow": "❄️",
    "Mist": "🌫️",
    "Fog": "🌁",
    "Haze": "🌫️",
    "Smoke": "💨",
    "Dust": "🌪️",
    "Sand": "🏜️",
}

# ---------- Helpers ----------
def get_location_local_time(lat: float, lon: float) -> datetime:
    """Return tz-aware datetime for a given lat/lon, else UTC now()."""
    try:
        tf = TimezoneFinder()
        tz_name = tf.timezone_at(lat=lat, lng=lon)
        tz = pytz.timezone(tz_name) if tz_name else pytz.utc
        return datetime.now(tz)
    except Exception:
        return datetime.now(timezone.utc)

def get_dual_times(lat: float, lon: float) -> dict:
    """Return both local time (user) and target location time."""
    local_time = datetime.now().astimezone()  # local system time
    target_time = get_location_local_time(lat, lon)
    return {"local_time": local_time, "target_time": target_time}

def remove_accents(input_str: str) -> str:
    nfkd_form = unicodedata.normalize('NFKD', input_str)
    return "".join([c for c in nfkd_form if not unicodedata.combining(c)])

# ---------- Forecast CSV helper with short timezone ----------
def forecast_to_csv(
    forecast_list: list[dict],
    units: str = "metric",
    location_str: str = "",
    times: dict | None = None,
    lat: float | None = None,
    lon: float | None = None
) -> str:
    if not forecast_list:
        return ""

    output = io.StringIO()
    writer = csv.writer(output)

    headers = [
        "Location", "dt_txt", "temp", "feels_like", "temp_min", "temp_max",
        "pressure", "humidity", "weather_main", "weather_description",
        "wind_speed", "wind_deg"
    ]
    writer.writerow(headers)

    deg_sign = "°C" if units == "metric" else "°F"

    for item in forecast_list:
        main = item.get("main", {})
        weather = item.get("weather", [{}])[0]
        wind = item.get("wind", {})

        def fmt_temp(val):
            try:
                return f"{val}{deg_sign}"
            except Exception:
                return val

        dt_txt = item.get("dt_txt")
        if dt_txt:
            dt_obj = datetime.strptime(dt_txt, "%Y-%m-%d %H:%M:%S")
            if lat is not None and lon is not None:
                tz = pytz.timezone(TimezoneFinder().timezone_at(lat=lat, lng=lon) or "UTC")
                dt_obj = pytz.utc.localize(dt_obj).astimezone(tz)
            tz_code = dt_obj.strftime('%Z') or 'UTC'
            formatted_dt = dt_obj.strftime("%Y-%m-%d %I:%M %p") + f" {tz_code}"
        elif times:
            local_time = times['local_time']
            tz_code = local_time.strftime('%Z') or 'Local'
            formatted_dt = local_time.strftime("%Y-%m-%d %I:%M %p") + f" {tz_code} (Local)"
        else:
            formatted_dt = datetime.now().strftime("%Y-%m-%d %I:%M %p UTC")

        row = [
            location_str,
            formatted_dt,
            fmt_temp(main.get("temp", "")),
            fmt_temp(main.get("feels_like", "")),
            fmt_temp(main.get("temp_min", "")),
            fmt_temp(main.get("temp_max", "")),
            main.get("pressure", ""),
            main.get("humidity", ""),
            weather.get("main", ""),
            weather.get("description", ""),
            wind.get("speed", ""),
            wind.get("deg", ""),
        ]
        writer.writerow(row)

    return output.getvalue()

# ---------- Printing helpers ----------
def print_current_weather(data: dict, units: str = "metric") -> None:
    name = data.get("name") or "Unknown location"
    main = data.get("main", {})
    weather = data.get("weather", [{}])[0]
    wind = data.get("wind", {})

    temp_unit = "°C" if units == "metric" else "°F"
    speed_unit = "m/s" if units == "metric" else "mph"
    emoji = WEATHER_EMOJIS.get(weather.get("main"), "")

    print(f"Location: {name}")
    print(f"Condition: {weather.get('main')} {emoji} - {weather.get('description')}")
    print(f"Temperature: {main.get('temp')} {temp_unit} (feels_like: {main.get('feels_like')} {temp_unit})")
    print(f"Humidity: {main.get('humidity')}%")
    print(f"Wind speed: {wind.get('speed')} {speed_unit}")

def print_weather_forecast(forecast_items: list, units: str = "metric") -> None:
    if not forecast_items:
        print("No forecast data available")
        return
    temp_unit = "°C" if units == "metric" else "°F"
    print('\n5-day forecast (approx midday readings):')
    for item in forecast_items:
        dt = item.get("dt_txt")
        main = item.get("main", {})
        weather = item.get("weather", [{}])[0]
        emoji = WEATHER_EMOJIS.get(weather.get("main"), "")
        print(f"- {dt}: {weather.get('main')} {emoji} {weather.get('description')}, {main.get('temp')} {temp_unit}")

# ---------- Latitude/Longitude parsing ----------
def parse_lat_lon(coord_str: str) -> str:
    try:
        parts = coord_str.replace("°", "").replace("'", "").replace('"', "").split(",")
        lat_str = parts[0].strip().upper()
        lon_str = parts[1].strip().upper()

        lat = float("".join(ch for ch in lat_str if (ch.isdigit() or ch == "." or ch == "-")))
        if "S" in lat_str:
            lat = -abs(lat)

        lon = float("".join(ch for ch in lon_str if (ch.isdigit() or ch == "." or ch == "-")))
        if "W" in lon_str:
            lon = -abs(lon)

        return f"{lat},{lon}"
    except Exception:
        return coord_str

# ---------- Main CLI ----------
def main(argv: Optional[list] = None) -> None:
    parser = argparse.ArgumentParser(description="Weather App (with DB CRUD)")
    parser.add_argument("location", nargs="?", help="Location (country, city or 'lat,lon')")
    parser.add_argument("--forecast", action="store_true", help="Include 5-day forecast")
    parser.add_argument("--info", action="store_true", help="Show project info")
    parser.add_argument("--save", action="store_true", help="Save fetched weather data to DB")
    parser.add_argument("--list", action="store_true", help="List all saved weather entries")
    parser.add_argument("--update", type=int, help="Update an existing entry by ID")
    parser.add_argument("--delete", type=int, help="Delete an entry by ID")
    parser.add_argument("--get", type=int, help="Get a specific saved weather record by ID")
    parser.add_argument("--search-location", type=str, help="Search saved entries by location substring")
    parser.add_argument("--filter-date", type=str, help="Filter saved entries by date (YYYY-MM-DD)")
    parser.add_argument("--export", choices=["csv"], help="Export saved entries to a file")
    parser.add_argument("--output", type=str, help="Output filename for export")
    parser.add_argument("--clear", action="store_true", help="Delete all saved entries with confirmation")
    parser.add_argument("--ttl", type=int, default=24, help="TTL in hours to use cached data instead of fetching new")
    parser.add_argument("--units", choices=["metric", "imperial"], default="metric", help="Units for temperature and wind")
    parser.add_argument(
        "--export-forecast-csv",
        type=int,
        metavar="ID",
        help="Export stored forecast CSV of a saved entry by ID to a file"
    )

    args = parser.parse_args(argv)
    db = DatabaseService()
    svc = WeatherService()

    # ---------- Info ----------
    if args.info:
        print(INFO_BUTTON_TEXT)
        return

    # ---------- Clear ----------
    if args.clear:
        confirm = input("Are you sure you want to delete ALL saved entries? Type 'yes' to confirm: ")
        if confirm.lower() == "yes":
            db.clear_all_entries()
            print("All entries deleted.")
        else:
            print("Clear operation canceled.")
        return

    # ---------- List / Search / Filter ----------
    if args.list or args.search_location or args.filter_date:
        entries = db.read_entries()
        if args.search_location:
            entries = [e for e in entries if args.search_location.lower() in e["location"].lower()]
        if args.filter_date:
            entries = [e for e in entries if args.filter_date in e["date_requested"]]
        if not entries:
            print("No matching saved entries found.")
            return
        if tabulate:
            table = []
            for e in entries:
                try:
                    dt_req = datetime.fromisoformat(e["date_requested"])
                    dt_req_str = dt_req.strftime("%Y-%m-%d %I:%M %p") + f" {dt_req.tzname() or 'Local'}"
                except Exception:
                    dt_req_str = e["date_requested"]
                date_range = e.get("date_range") or ""
                table.append([e["id"], e["location"], dt_req_str, date_range])
            print(tabulate(table, headers=["ID", "Location", "Date Requested", "Date Range"], tablefmt="pretty"))
        else:
            for e in entries:
                print(f"[{e['id']}] {e['location']} - {e['date_requested']} - {e.get('date_range') or ''}")
        return

    # ---------- Delete ----------
    if args.delete:
        if db.delete_entry(args.delete):
            print(f"Entry {args.delete} deleted.")
        else:
            print(f"Entry {args.delete} not found.")
        return

    # ---------- Get ----------
    if args.get:
        entries = db.read_entries()
        record = next((e for e in entries if e["id"] == args.get), None)
        if not record:
            print(f"No record found with ID {args.get}")
            return
        try:
            weather_data = json.loads(record["weather_json"])
            print(f"[{record['id']}] Original input location: {record['location']}")
            print(f"Resolved location name from API data: {weather_data.get('name', 'Unknown')}")
            print(f"Date requested: {record['date_requested']} - Date range: {record.get('date_range') or ''}")
            print_current_weather(weather_data, units=args.units)
        except Exception:
            print("Error parsing stored weather data.")
        return

    # ---------- Export ----------
    if args.export == "csv":
        if not args.output:
            print("Please specify output filename with --output")
            return
        entries = db.read_entries()
        if not entries:
            print("No entries to export.")
            return
        keys = ["id", "location", "date_requested", "date_range", "weather_json"]
        try:
            with open(args.output, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=keys)
                writer.writeheader()
                for e in entries:
                    writer.writerow({k: e.get(k, "") for k in keys})
            print(f"Exported {len(entries)} entries to {args.output}")
        except Exception as e:
            print(f"Failed to export: {e}")
        return

    # ---------- Export Forecast CSV ----------
    if args.export_forecast_csv:
        entries = db.read_entries()
        record = next((e for e in entries if e["id"] == args.export_forecast_csv), None)
        if not record:
            print(f"No record found with ID {args.export_forecast_csv}")
            return
        location_str = remove_accents(record["location"])
        csv_text = record.get("forecast_csv")
        if not csv_text:
            print(f"No forecast CSV data available for record ID {args.export_forecast_csv}")
            return
        filename = args.output or f"forecast_{location_str.replace(' ', '_')}_{record['date_requested'].replace(':', '-').replace(' ', '_')}.csv"
        try:
            with open(filename, "w", encoding="utf-8") as f:
                f.write(csv_text)
            print(f"Forecast CSV exported successfully to '{filename}'.")
        except Exception as e:
            print(f"Failed to write CSV file: {e}")
        return

    # ---------- Fetch Weather ----------
    if args.location:
        if "," in args.location and any(c in args.location.upper() for c in ("N", "S", "E", "W")):
            args.location = parse_lat_lon(args.location)
        place = svc.geocode(args.location)
        if not place:
            print("Could not resolve location. Try a more specific name or include country code.")
            return
        lat, lon = place.get("lat"), place.get("lon")
        times = get_dual_times(lat, lon)

        try:
            current = svc.get_current_weather(lat, lon)
            print_current_weather(current, units=args.units)

            forecast_data, forecast_csv = [], None
            if args.forecast:
                forecast_data = svc.get_5day_forecast(lat, lon)
                print_weather_forecast(forecast_data, units=args.units)
                location_str = remove_accents(f"{current.get('name', args.location)}, {current.get('sys', {}).get('country', '')}".strip(", "))
                forecast_csv = forecast_to_csv(
                    forecast_data,
                    units=args.units,
                    location_str=location_str,
                    times=times,
                    lat=lat,
                    lon=lon
                )

            if args.save:
                # shortened timezone for saved dates
                start_str = times['local_time'].strftime('%Y-%m-%d %I:%M %p') + f" {times['local_time'].tzname() or 'Local'}"
                date_range = start_str
                if args.forecast and forecast_data:
                    last_dt_txt = forecast_data[-1].get('dt_txt')
                    if last_dt_txt:
                        dt_obj = datetime.strptime(last_dt_txt, "%Y-%m-%d %H:%M:%S")
                        tz = times['local_time'].tzinfo
                        dt_obj = pytz.utc.localize(dt_obj).astimezone(tz)
                        end_str = dt_obj.strftime('%Y-%m-%d %I:%M %p') + f" {dt_obj.tzname() or 'Local'}"
                        date_range = f"{start_str} to {end_str}"

                db.create_entry(
                    location=args.location,
                    date_requested=start_str,
                    date_range=date_range,
                    weather_json=json.dumps(current),
                    forecast_csv=forecast_csv
                )
                print("Weather data saved to database.")

        except Exception as exc:
            print(f"Error fetching weather: {exc}")
    else:
        parser.print_help()


if __name__ == "__main__":
    import sys
    main(sys.argv[1:])
