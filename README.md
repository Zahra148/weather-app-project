# Weather App

A Python desktop application to fetch, display, and store real-time weather data using the OpenWeatherMap API.  
It features a GUI built with Tkinter, database integration with SQLite, and timezone detection.

## Features
- Search and display real-time weather data.
- Detect local time zones.
- Store and retrieve weather data from a local SQLite database.
- Export weather data to CSV.
- Environment-based API key management.
- Simple and responsive Tkinter GUI.

## Installation

1. **Clone the repository**
```bash
git clone https://github.com/yourusername/weather_project.git
cd weather_project
```

2. **Set up a virtual environment** (optional but recommended)
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure API key**
- Create a `.env` file in the root directory with:
```
API_KEY=your_openweathermap_api_key
```
I use openweathermap API here.

## Usage
```bash
python -m weather_app.main
```

## Project Structure
```
weather_app/
│── config.py           # Configuration variables
│── css_loader.py       # Loads CSS-like styles
│── database_service.py # SQLite database interactions
│── main.py             # CLI entry point
│── main_gui.py         # GUI entry point
│── styles.py           # GUI styles
│── utils.py            # Helper functions
│── weather_service.py  # Weather API calls
```

## Requirements
See `requirements.txt`.


