"""Tkinter GUI wrapper for the Weather App (wraps your existing services)."""

from __future__ import annotations
import threading
import json
import re
from typing import List, Optional, Tuple
import tkinter as tk
from tkinter import messagebox, filedialog
from datetime import datetime, timezone

# Import your services from the same package
from .weather_service import WeatherService
from .database_service import DatabaseService
from . import styles
from .main import remove_accents, forecast_to_csv  # Reuse CLI utilities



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


# --- Helper: run function in background thread without blocking UI ---
def run_in_thread(fn, callback=None, *args, **kwargs):
    def _worker():
        try:
            result = fn(*args, **kwargs)
            if callback:
                root = tk._default_root
                if root:
                    root.after(0, lambda res=result: callback(res, None))
        except Exception as exc:
            if callback:
                root = tk._default_root
                if root:
                    root.after(0, lambda err=exc: callback(None, err))
    t = threading.Thread(target=_worker, daemon=True)
    t.start()


# --- Helper: Parse coordinates ---
def parse_coordinates(text: str) -> Optional[Tuple[float, float]]:
    text = text.strip().replace(" ", "")

    # Match USA style: 38.7946N,106.5348W
    match_ns = re.match(r"^([0-9.\-]+)([NSns]),?([0-9.\-]+)([EWew])$", text)
    if match_ns:
        lat_val, lat_dir, lon_val, lon_dir = match_ns.groups()
        try:
            lat = float(lat_val)
            lon = float(lon_val)
            if lat_dir.upper() == "S":
                lat = -lat
            if lon_dir.upper() == "W":
                lon = -lon
            return lat, lon
        except ValueError:
            return None

    # Match decimal style: 38.7946,-106.5348
    match_dec = re.match(r"^(-?[0-9.]+),(-?[0-9.]+)$", text)
    if match_dec:
        try:
            lat = float(match_dec.group(1))
            lon = float(match_dec.group(2))
            return lat, lon
        except ValueError:
            return None

    return None


class WeatherGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Weather App - GUI")
        self.configure(bg=styles.BG_COLOR)
        self.geometry("1000x650")
        self.svc = WeatherService()
        self.db = DatabaseService()
        self._create_widgets()
        self._load_saved_entries_into_list()

    def _create_widgets(self):
        # Header
        header = tk.Frame(self, bg=styles.BG_COLOR, padx=styles.PAD, pady=styles.SMALL_PAD)
        header.pack(fill="x")
        tk.Label(header, text="Weather App", font=styles.FONT_TITLE, bg=styles.BG_COLOR, fg=styles.FG_COLOR).pack(side="left")
        tk.Button(header, text="Info", command=self._show_info, bg=styles.BUTTON_BG, fg=styles.BUTTON_FG).pack(side="right")

        body = tk.Frame(self, bg=styles.BG_COLOR)
        body.pack(fill="both", expand=True, padx=styles.PAD, pady=styles.PAD)

        # Left panel
        left = tk.Frame(body, bg=styles.PANEL_BG, width=320)
        left.pack(side="left", fill="y", padx=(0, styles.PAD), pady=0)

        # Location input
        tk.Label(left, text="Location (city, zip, lat,lon, etc.)", bg=styles.PANEL_BG, fg=styles.FG_COLOR).pack(anchor="w", padx=8, pady=(8, 0))
        self.location_var = tk.StringVar()
        tk.Entry(left, textvariable=self.location_var, bg=styles.ENTRY_BG, fg=styles.ENTRY_FG, relief="flat").pack(fill="x", padx=8, pady=6)

        # Options
        opts = tk.Frame(left, bg=styles.PANEL_BG)
        opts.pack(fill="x", padx=8)
        self.forecast_var = tk.BooleanVar(value=False)
        tk.Checkbutton(opts, text="Include 5-day forecast", variable=self.forecast_var, bg=styles.PANEL_BG, fg=styles.FG_COLOR, selectcolor=styles.PANEL_BG).pack(anchor="w")
        self.unit_var = tk.StringVar(value="metric")
        unit_frame = tk.Frame(opts, bg=styles.PANEL_BG)
        unit_frame.pack(anchor="w", pady=(4, 8))
        tk.Radiobutton(unit_frame, text="Metric", variable=self.unit_var, value="metric", bg=styles.PANEL_BG, fg=styles.FG_COLOR, selectcolor=styles.PANEL_BG).pack(side="left")
        tk.Radiobutton(unit_frame, text="Imperial", variable=self.unit_var, value="imperial", bg=styles.PANEL_BG, fg=styles.FG_COLOR, selectcolor=styles.PANEL_BG).pack(side="left")

        # Buttons
        btn_frame = tk.Frame(left, bg=styles.PANEL_BG)
        btn_frame.pack(fill="x", padx=8, pady=(6, 12))
        tk.Button(btn_frame, text="Get Weather", command=self._on_get_weather, bg=styles.BUTTON_BG, fg=styles.BUTTON_FG).pack(fill="x")
        tk.Button(btn_frame, text="Save To DB", command=self._on_save_to_db, bg=styles.BUTTON_BG, fg=styles.BUTTON_FG).pack(fill="x", pady=(6, 0))
        tk.Button(btn_frame, text="History", command=self._show_history, bg=styles.BUTTON_BG, fg=styles.BUTTON_FG).pack(fill="x", pady=(6, 0))

        # Saved entries list
        tk.Label(left, text="Saved Entries", bg=styles.PANEL_BG, fg=styles.FG_COLOR).pack(anchor="w", padx=8, pady=(12, 0))
        self.entries_listbox = tk.Listbox(left, bg=styles.ENTRY_BG, fg=styles.ENTRY_FG, height=12, activestyle="none")
        self.entries_listbox.pack(fill="both", expand=False, padx=8, pady=6)
        self.entries_listbox.bind("<<ListboxSelect>>", lambda e: self._on_select_entry())

        entry_btns = tk.Frame(left, bg=styles.PANEL_BG)
        entry_btns.pack(fill="x", padx=8, pady=(4, 8))
        tk.Button(entry_btns, text="Refresh", command=self._on_refresh_all).pack(side="left", expand=True, fill="x")
        tk.Button(entry_btns, text="Delete", command=self._on_delete_selected).pack(side="left", expand=True, fill="x")
        tk.Button(entry_btns, text="Export All CSV", command=self._on_export_all_csv).pack(side="left", expand=True, fill="x")
        tk.Button(entry_btns, text="Export Forecast CSV", command=self._on_export_forecast_csv).pack(side="left", expand=True, fill="x")

        # Right panel
        right = tk.Frame(body, bg=styles.BG_COLOR)
        right.pack(side="left", fill="both", expand=True)

        # Weather display area
        display_frame = tk.LabelFrame(right, text="Current Weather", bg=styles.BG_COLOR, fg=styles.FG_COLOR, font=styles.FONT_SUBTITLE, padx=8, pady=8)
        display_frame.pack(fill="x", padx=(0, styles.PAD), pady=(0, styles.PAD))
        self.weather_text = tk.Text(display_frame, height=8, bg=styles.ENTRY_BG, fg=styles.ENTRY_FG, wrap="word")
        self.weather_text.pack(fill="x", expand=False)

        # Forecast area
        forecast_frame = tk.LabelFrame(right, text="Forecast (if requested)", bg=styles.BG_COLOR, fg=styles.FG_COLOR, font=styles.FONT_SUBTITLE, padx=8, pady=8)
        forecast_frame.pack(fill="both", expand=True, padx=(0, styles.PAD))
        self.forecast_text = tk.Text(forecast_frame, bg=styles.ENTRY_BG, fg=styles.ENTRY_FG, wrap="none")
        self.forecast_text.pack(fill="both", expand=True)

    def _show_info(self):
        messagebox.showinfo(
            "Info",
            "Weather App - Tech Assessment.\n"
            "Author: Nayyab Zahra.\n"
            "Company: Product Manager Accelerator.\n\n"
            "Company Description:\n\n"
            "Sometimes you just need a helping hand, a little boost, and a cheerleader in your back pocket. "
            "That's what we're here for. Whether you're looking for an expert to review your resume so you really "
            "stand out, or you're looking for Dr. Nancy Li to design you a bespoke career strategy, "
            "here's everything you need."
        )

    def _show_history(self):
        try:
            entries = self.db.read_entries()
            if not entries:
                messagebox.showinfo("History", "No saved history available.")
                return
            history_win = tk.Toplevel(self)
            history_win.title("Saved History")
            text_area = tk.Text(history_win, wrap="word", bg=styles.ENTRY_BG, fg=styles.ENTRY_FG)
            text_area.pack(fill="both", expand=True)
            for e in entries:
                text_area.insert("end", f"ID: {e['id']}, Location: {e['location']}, Date: {e['date_requested']}\n")
        except Exception as exc:
            messagebox.showerror("Error", f"Failed to load history: {exc}")

    def _on_get_weather(self):
        location = self.location_var.get().strip()
        if not location:
            messagebox.showwarning("Input required", "Please enter a location.")
            return
        units = self.unit_var.get()
        include_forecast = self.forecast_var.get()

        self.weather_text.delete("1.0", "end")
        self.weather_text.insert("end", "Fetching weather...\n")
        self.forecast_text.delete("1.0", "end")

        def _task():
            coords = parse_coordinates(location)
            if coords:
                lat, lon = coords
            else:
                place = self.svc.geocode(location)
                if not place:
                    raise ValueError("Could not resolve location.")
                lat = place.get("lat")
                lon = place.get("lon")

            current = self.svc.get_current_weather(lat, lon)
            forecast = []
            if include_forecast:
                forecast = self.svc.get_5day_forecast(lat, lon)
            return {"current": current, "forecast": forecast}

        def _on_done(result, error):
            if error:
                messagebox.showerror("Error", f"Failed to fetch weather: {error}")
                self.weather_text.delete("1.0", "end")
                return
            self._render_current(result["current"], units)
            if result["forecast"]:
                self._render_forecast(result["forecast"], units)

        run_in_thread(_task, _on_done)

    def _render_current(self, data: dict, units: str):
        self.weather_text.delete("1.0", "end")
        try:
            name = data.get("name", "Unknown")
            main = data.get("main", {})
            weather = data.get("weather", [{}])[0]
            wind = data.get("wind", {})

            temp_unit = "°C" if units == "metric" else "°F"
            speed_unit = "m/s" if units == "metric" else "mph"

            lines = [
                f"Location: {name}",
                f"Condition: {weather.get('main')} - {weather.get('description')}",
                f"Temperature: {main.get('temp')} {temp_unit} (feels_like: {main.get('feels_like')} {temp_unit})",
                f"Humidity: {main.get('humidity')}%",
                f"Wind speed: {wind.get('speed')} {speed_unit}",
            ]
            self.weather_text.insert("end", "\n".join(lines))
        except Exception as exc:
            self.weather_text.insert("end", f"Error rendering current weather: {exc}")

    def _render_forecast(self, forecast_items: List[dict], units: str):
        self.forecast_text.delete("1.0", "end")
        try:
            temp_unit = "°C" if units == "metric" else "°F"
            for item in forecast_items:
                dt = item.get("dt_txt") or datetime.fromtimestamp(item.get("dt"), tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
                main = item.get("main", {})
                weather = item.get("weather", [{}])[0]

                # Add emoji here
                emoji = WEATHER_EMOJIS.get(weather.get("main"), "")

                # Include emoji in the line
                line = f"{dt}: {weather.get('main')} {emoji} - {weather.get('description')}, {main.get('temp')} {temp_unit}\n"
                self.forecast_text.insert("end", line)
        except Exception as exc:
            self.forecast_text.insert("end", f"Error rendering forecast: {exc}")


    def _on_save_to_db(self):
        location = self.location_var.get().strip()
        if not location:
            messagebox.showwarning("Input required", "Enter a location to save.")
            return

        units = self.unit_var.get()
        include_forecast = self.forecast_var.get()

        def _task():
            coords = parse_coordinates(location)
            if coords:
                lat, lon = coords
            else:
                place = self.svc.geocode(location)
                if not place:
                    raise ValueError("Could not resolve location.")
                lat = place.get("lat")
                lon = place.get("lon")

            current = self.svc.get_current_weather(lat, lon)
            forecast_csv = None
            date_range = None
            if include_forecast:
                forecast = self.svc.get_5day_forecast(lat, lon)
                loc_parts = []
                if current.get("name"):
                    loc_parts.append(current["name"])
                if current.get("sys", {}).get("country"):
                    loc_parts.append(current["sys"]["country"])
                location_str = ", ".join(loc_parts) if loc_parts else location
                location_str = remove_accents(location_str)
                forecast_csv = forecast_to_csv(
                    forecast_list=forecast,
                    units=units,
                    location_str=location_str
                )
                if forecast:
                    date_range = f"{datetime.now().strftime('%Y-%m-%d')} to {forecast[-1].get('dt_txt', '')[:10]}"
            entry_id = self.db.create_entry(
                location=location,
                date_requested=datetime.now().strftime("%Y-%m-%d %I:%M:%S %p"),
                date_range=date_range,
                weather_json=json.dumps(current),
                forecast_csv=forecast_csv,
            )
            return entry_id

        def _on_done(result, error):
            if error:
                messagebox.showerror("Error", f"Failed to save: {error}")
            else:
                messagebox.showinfo("Saved", f"Entry saved with ID {result}")
                self._load_saved_entries_into_list()

        run_in_thread(_task, _on_done)

    def _load_saved_entries_into_list(self):
        self.entries_listbox.delete(0, "end")
        try:
            entries = self.db.read_entries()
            for e in entries:
                self.entries_listbox.insert("end", f"[{e['id']}] {e['location']} - {e['date_requested']}")
        except Exception as exc:
            messagebox.showerror("Error", f"Failed to load entries: {exc}")

    def _on_select_entry(self):
        sel = self.entries_listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        try:
            entries = self.db.read_entries()
            entry = entries[idx]
            weather_data = json.loads(entry.get("weather_json", "{}"))
            self._render_current(weather_data, self.unit_var.get())
            if entry.get("forecast_csv"):
                self.forecast_text.delete("1.0", "end")
                self.forecast_text.insert("end", entry["forecast_csv"])
        except Exception as exc:
            messagebox.showerror("Error", f"Failed to display entry: {exc}")

    def _on_delete_selected(self):
        sel = self.entries_listbox.curselection()
        if not sel:
            messagebox.showwarning("Select", "Please choose an entry to delete.")
            return
        idx = sel[0]
        entries = self.db.read_entries()
        entry = entries[idx]
        if not messagebox.askyesno("Delete", f"Delete entry [{entry['id']}] {entry['location']}?"):
            return
        if self.db.delete_entry(entry["id"]):
            messagebox.showinfo("Deleted", "Entry deleted.")
            self._on_refresh_all()
        else:
            messagebox.showerror("Error", "Failed to delete entry.")

    def _on_refresh_all(self):
        """Refresh both saved entries list and weather/forecast panels."""
        self._load_saved_entries_into_list()
        self.weather_text.delete("1.0", "end")
        self.forecast_text.delete("1.0", "end")
        self.weather_text.insert("end", "Weather panel cleared. Select an entry or fetch new weather.")

    def _on_export_all_csv(self):
        entries = self.db.read_entries()
        if not entries:
            messagebox.showwarning("No Data", "No saved entries to export.")
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                # CSV header
                f.write("id,location,date_requested,date_range,temp,feels_like,temp_min,temp_max,humidity,pressure,condition,description,wind_speed,wind_deg\n")
                for e in entries:
                    weather = json.loads(e.get("weather_json", "{}"))
                    main = weather.get("main", {})
                    weather_info = weather.get("weather", [{}])[0]
                    wind = weather.get("wind", {})

                    row = [
                        e["id"],
                        e["location"],
                        e["date_requested"],
                        e.get("date_range", ""),
                        main.get("temp", ""),
                        main.get("feels_like", ""),
                        main.get("temp_min", ""),
                        main.get("temp_max", ""),
                        main.get("humidity", ""),
                        main.get("pressure", ""),
                        weather_info.get("main", ""),
                        weather_info.get("description", ""),
                        wind.get("speed", ""),
                        wind.get("deg", "")
                    ]
                    # Escape commas by wrapping in quotes
                    f.write(",".join([f'"{str(v)}"' for v in row]) + "\n")

            messagebox.showinfo("Exported", f"Exported {len(entries)} entries to {path}")
        except Exception as exc:
            messagebox.showerror("Error", f"Export failed: {exc}")

    def _on_export_forecast_csv(self):
        sel = self.entries_listbox.curselection()
        if not sel:
            messagebox.showwarning("Select", "Please choose an entry to export forecast CSV.")
            return
        idx = sel[0]
        try:
            entries = self.db.read_entries()
            entry = entries[idx]
            if not entry.get("forecast_csv"):
                messagebox.showinfo("No Forecast", "This entry has no stored forecast CSV.")
                return
            path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv"), ("All files", "*.*")])
            if not path:
                return
            with open(path, "w", encoding="utf-8") as f:
                f.write(entry["forecast_csv"])
            messagebox.showinfo("Exported", f"Forecast CSV exported to {path}")
        except Exception as exc:
            messagebox.showerror("Error", f"Export failed: {exc}")


if __name__ == "__main__":
    app = WeatherGUI()
    app.mainloop()
