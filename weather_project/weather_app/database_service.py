import sqlite3
from typing import List, Dict, Optional


class DatabaseService:
    def __init__(self, db_path: str = "weather_data.db") -> None:
        self.db_path = db_path
        self._create_table()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _create_table(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS weather (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    location TEXT NOT NULL,
                    date_requested TEXT NOT NULL,
                    date_range TEXT,
                    weather_json TEXT NOT NULL,
                    forecast_csv TEXT
                )
                """
            )
            conn.commit()

    def create_entry(
        self,
        location: str,
        date_requested: str,
        weather_json: str,
        date_range: Optional[str] = None,
        forecast_csv: Optional[str] = None,
    ) -> int:
        """Insert new entry or update if location/date already exists."""
        with self._connect() as conn:
            cursor = conn.cursor()

            cursor.execute(
                "SELECT id FROM weather WHERE location = ? AND date_requested = ?",
                (location, date_requested),
            )
            existing = cursor.fetchone()

            if existing:
                entry_id = existing[0]
                cursor.execute(
                    """
                    UPDATE weather
                    SET weather_json = ?, date_range = ?, forecast_csv = ?
                    WHERE id = ?
                    """,
                    (weather_json, date_range, forecast_csv, entry_id),
                )
                conn.commit()
                return entry_id
            else:
                cursor.execute(
                    """
                    INSERT INTO weather (location, date_requested, date_range, weather_json, forecast_csv)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (location, date_requested, date_range, weather_json, forecast_csv),
                )
                conn.commit()
                return cursor.lastrowid

    def read_entries(self) -> List[Dict[str, Optional[str]]]:
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, location, date_requested, date_range, weather_json, forecast_csv FROM weather"
            )
            rows = cursor.fetchall()
            return [
                {
                    "id": row[0],
                    "location": row[1],
                    "date_requested": row[2],
                    "date_range": row[3],
                    "weather_json": row[4],
                    "forecast_csv": row[5],
                }
                for row in rows
            ]

    def update_entry_full(
        self, entry_id: int, weather_json: str, forecast_csv: Optional[str], date_requested: str
    ) -> bool:
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE weather
                SET weather_json = ?, forecast_csv = ?, date_requested = ?
                WHERE id = ?
                """,
                (weather_json, forecast_csv, date_requested, entry_id),
            )
            conn.commit()
            return cursor.rowcount > 0

    def clear_all_entries(self) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM weather")
            conn.commit()

    def delete_entry(self, entry_id: int) -> bool:
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM weather WHERE id = ?", (entry_id,))
            conn.commit()
            return cursor.rowcount > 0
