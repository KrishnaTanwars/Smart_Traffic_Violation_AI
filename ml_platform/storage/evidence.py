from datetime import datetime, timezone
from pathlib import Path

import cv2


def save_evidence_image(frame, bbox, violation_type: str, output_dir: str) -> str:
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    x1, y1, x2, y2 = bbox
    preview = frame.copy()
    cv2.rectangle(preview, (x1, y1), (x2, y2), (0, 0, 255), 2)
    cv2.putText(preview, violation_type, (x1, max(y1 - 10, 0)), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

    ts = datetime.now(timezone.utc).isoformat().replace(":", "-").replace(".", "-")
    file_path = Path(output_dir) / f"{violation_type}_{ts}.jpg"
    cv2.imwrite(str(file_path), preview)
    return str(file_path)
