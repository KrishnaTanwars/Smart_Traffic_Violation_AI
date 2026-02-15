import sqlite3
from pathlib import Path

from ml_platform.models import ViolationCase


class ViolationCaseStore:
    def __init__(self, db_path: str):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init()

    def _init(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS violation_cases (
                    case_id TEXT PRIMARY KEY,
                    vehicle_no TEXT NOT NULL,
                    violation_type TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    confidence REAL,
                    screenshot_path TEXT NOT NULL,
                    location TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def save(self, case: ViolationCase):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO violation_cases
                (case_id, vehicle_no, violation_type, timestamp, confidence, screenshot_path, location)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    case.case_id,
                    case.vehicle_no,
                    case.violation_type,
                    case.timestamp,
                    case.confidence,
                    case.screenshot_path,
                    case.location,
                ),
            )
            conn.commit()

    def list_recent(self, limit: int = 20):
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT case_id, vehicle_no, violation_type, timestamp, confidence, screenshot_path, location
                FROM violation_cases
                ORDER BY timestamp DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        return [
            {
                "case_id": row[0],
                "vehicle_no": row[1],
                "violation_type": row[2],
                "timestamp": row[3],
                "confidence": row[4],
                "screenshot_path": row[5],
                "location": row[6],
            }
            for row in rows
        ]

    def get_case(self, case_id: str):
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                """
                SELECT case_id, vehicle_no, violation_type, timestamp, confidence, screenshot_path, location
                FROM violation_cases
                WHERE case_id = ?
                """,
                (case_id,),
            ).fetchone()

        if row is None:
            return None

        return {
            "case_id": row[0],
            "vehicle_no": row[1],
            "violation_type": row[2],
            "timestamp": row[3],
            "confidence": row[4],
            "screenshot_path": row[5],
            "location": row[6],
        }
