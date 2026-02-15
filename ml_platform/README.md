# ML Platform

Python backend for traffic violation detection.

## Features

- YOLO-based vehicle detection
- OCR-based number plate reading
- Signal-state detection from ROI
- Rule engine:
  - red-light jump
  - overspeed from virtual line crossing
  - seat-belt (optional model)
- Evidence snapshot saving
- SQLite case storage
- Flask API for frontend integration

## Install

```bash
pip install -r ml_platform/requirements.txt
```

## Run API

```bash
python -m ml_platform.api
```

Default port: `8000`

API endpoints:
- `GET /api/health`
- `POST /api/analyze-frame`
- `GET /api/cases?limit=20`
- `GET /api/evidence/<filename>`
- `GET /api/challan/<case_id>`

## Run Local CLI Pipeline (No Web)

```bash
python -m ml_platform.run_live --source 0 --config ml_platform/sample_config.yaml
```

## Config

`ml_platform/sample_config.yaml` contains:
- signal ROI
- speed line positions
- speed limit
- confidence thresholds
- storage paths

You can override via env vars:
- `ML_CONFIG_PATH`
- `ML_EVIDENCE_DIR`
- `ML_DB_PATH`

## Outputs

- Evidence images: `ml_platform/evidence/`
- Case database: `ml_platform/violation_cases.db`
