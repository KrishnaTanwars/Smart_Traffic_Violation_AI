# Data Diver: Traffic Violation Platform

This repo now contains:
- `frontend/` - web interface (dark landing page + live webcam/video preview controls)
- `ml_platform/` - local ML engine for traffic violation detection (vehicle + plate + rule-based case creation with evidence)

## 1) Run Frontend Locally

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`

## 2) Run ML Pipeline Locally

```bash
pip install -r ml_platform/requirements.txt
python -m ml_platform.run_live --source 0 --config ml_platform/sample_config.yaml
```

Or video file:

```bash
python -m ml_platform.run_live --source path/to/video.mp4 --config ml_platform/sample_config.yaml
```

## 3) Push to a New GitHub Repo

```bash
git init
git branch -M main
git add .
git commit -m "Initial commit: web UI + ML platform"
git remote add origin https://github.com/<your-username>/<new-repo>.git
git push -u origin main
```

## 4) Deploy Frontend on Render

This repo includes `render.yaml` for one static web service.

Steps:
1. Create new Web Service on Render using your GitHub repo.
2. Render will auto-detect `render.yaml`.
3. Deploy.

Manual Render settings (if needed):
- Runtime: `Static Site`
- Root Directory: `frontend`
- Build Command: `npm ci && npm run build`
- Publish Directory: `dist`

## Important Deployment Note

`ml_platform` requires local/RTSP camera access and should run on a machine with camera/network video access.
Render static hosting is only for the web interface.
