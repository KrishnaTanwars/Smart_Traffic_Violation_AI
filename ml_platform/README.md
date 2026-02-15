# ML Traffic Violation Platform (No Dashboard)

This module provides a live-feed ML pipeline that:
- receives live camera feed (RTSP/video/webcam)
- detects vehicles
- reads plate numbers
- detects violations (red-light, over-speed, seat-belt if model provided)
- creates violation cases with screenshot evidence
- stores all cases in SQLite

## Install

```bash
pip install -r ml_platform/requirements.txt
```

## Run

```bash
python -m ml_platform.run_live --source 0 --config ml_platform/sample_config.yaml
```

For video file:

```bash
python -m ml_platform.run_live --source VersionsVideo/v1.mp4 --config ml_platform/sample_config.yaml --max-frames 500
```

Press `q` to stop preview window.

## Output

- Evidence images: `ml_platform/evidence/`
- Case database: `ml_platform/violation_cases.db`

Each case contains:
- `case_id`
- `vehicle_no`
- `violation_type`
- `timestamp`
- `screenshot_path`
- `location`

## Notes

- Vehicle detection uses YOLO (`yolov8n.pt`).
- Plate reading uses EasyOCR on vehicle ROI.
- Seat-belt detection needs a custom classifier model path in config (`seatbelt_model`).
- For production accuracy, use a dedicated number-plate detector + ANPR model and calibrated lane geometry.
- If vehicles are far/small, lower `vehicle_confidence` in `sample_config.yaml` (for example `0.08`) or use a larger YOLO model.
