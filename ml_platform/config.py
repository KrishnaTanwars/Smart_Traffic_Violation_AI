from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

import yaml


@dataclass
class PipelineConfig:
    speed_limit_kmh: float = 60.0
    line_distance_m: float = 12.0
    stop_line_y: int = 420
    speed_line1_y: int = 360
    speed_line2_y: int = 470
    pixel_to_meter: float = 0.06
    signal_roi: Tuple[int, int, int, int] = (20, 20, 180, 280)
    case_cooldown_sec: int = 10
    evidence_dir: str = "ml_platform/evidence"
    sqlite_path: str = "ml_platform/violation_cases.db"
    vehicle_model: str = "yolov8n.pt"
    vehicle_confidence: float = 0.15
    plate_model: str = ""
    seatbelt_model: str = ""
    location_name: str = "Unknown Junction"


def load_config(path: str | None) -> PipelineConfig:
    if not path:
        return PipelineConfig()

    cfg_path = Path(path)
    if not cfg_path.exists():
        raise FileNotFoundError(f"Config not found: {cfg_path}")

    with cfg_path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}

    return PipelineConfig(**data)
