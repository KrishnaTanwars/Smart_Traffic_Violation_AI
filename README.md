# AI-Driven Traffic Violation Detection System

This project is now combined into a single deployable stack (without Docker):
- `ml_platform/` - Python ML API for detection + rule engine + case storage + image evidence
- `frontend/` - React web interface for live camera/uploaded video analysis

## What Works Right Now

- Live camera or uploaded video input from browser
- Vehicle detection (YOLO)
- Plate OCR (EasyOCR)
- Red-light and overspeed rule checks
- Optional seat-belt rule (requires a seat-belt model path in config)
- Violation case creation with screenshot evidence
- SQLite case history and evidence image serving via API

## Local Run (Windows / macOS / Linux)

### 1) Run ML API

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate
pip install -r ml_platform/requirements.txt
python -m ml_platform.api
```

API runs on `http://127.0.0.1:8000` by default.

### 2) Point Frontend to API

Create `frontend/.env`:

```bash
VITE_API_BASE_URL=http://127.0.0.1:8000
```

### 3) Run Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`, then:
1. Click `Start Camera` or upload a traffic video.
2. The UI sends frames to ML API every ~1.2s.
3. New violation cases appear in `Recent Violation Cases`.
4. `View Evidence` opens screenshot proof.

Optional one-command launcher (Windows PowerShell):

```bash
.\run_local.ps1
```

## API Endpoints

- `GET /api/health`
- `POST /api/analyze-frame` body: `{ "image": "<base64 data-url>" }`
- `GET /api/cases?limit=20`
- `GET /api/evidence/<filename>`
- `GET /api/challan/<case_id>`

## Render Deployment (No Docker)

This repo includes `render.yaml` with two services:
1. `traffic-violation-api` (Python web service)
2. `traffic-violation-web` (Static React site)

### Deploy Steps

1. Push this repo to GitHub.
2. In Render, create a new Blueprint and select this repo.
3. Deploy both services from `render.yaml`.
4. Update frontend env var `VITE_API_BASE_URL` to your real API URL if service name differs.

## Important Notes

- First run may download YOLO weights automatically.
- First `POST /api/analyze-frame` after startup can take longer while models initialize.
- Seat-belt detection is disabled until `seatbelt_model` is set in `ml_platform/sample_config.yaml`.
- For production-grade accuracy, use calibrated camera geometry and dedicated ANPR/seat-belt models.
