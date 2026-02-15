from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Dict, Tuple


@dataclass
class Detection:
    track_id: int
    bbox: Tuple[int, int, int, int]
    label: str
    confidence: float
    plate_number: str = "UNKNOWN"


@dataclass
class ViolationCase:
    case_id: str
    vehicle_no: str
    violation_type: str
    timestamp: str
    confidence: float
    screenshot_path: str
    location: str

    @staticmethod
    def create(case_id: str, vehicle_no: str, violation_type: str, confidence: float, screenshot_path: str, location: str) -> "ViolationCase":
        return ViolationCase(
            case_id=case_id,
            vehicle_no=vehicle_no,
            violation_type=violation_type,
            timestamp=datetime.now(timezone.utc).isoformat(),
            confidence=confidence,
            screenshot_path=screenshot_path,
            location=location,
        )

    def to_dict(self) -> Dict:
        return asdict(self)
