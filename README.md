---
title: RoadWatch
emoji: 🚧
colorFrom: green
colorTo: blue
sdk: docker
pinned: false
app_port: 7860
---

# ROADWATCH
### Road Defect Intelligence & Maintenance Reporting System

A full-stack research prototype for road-condition evidence intake, pothole detection, GPS tagging, risk triage, maintenance workflow tracking and authority-ready reporting.

## 1. Run on Windows (recommended)
1. Extract the complete ZIP to a normal folder (do not run it from the ZIP preview).
2. Install Python 3.10, 3.11 or 3.12 if it is not already installed. Python 3.12 is recommended. During installation, enable **Add Python to PATH**.
3. Double-click `START_ROADWATCH.bat`.
4. On the first launch, the script creates `.venv` and installs the dependencies automatically. This is a large installation and requires an internet connection; allow several minutes.
5. RoadWatch opens at http://127.0.0.1:7860. Keep the terminal window open while using the application.
6. On future launches, double-click `START_ROADWATCH.bat` again. You do not need to repeat the setup unless you delete `.venv` or change dependencies.

You can also run `install_windows.bat` manually for setup, then use `START_ROADWATCH.bat`. The older `run_windows.bat` is retained as a compatibility shortcut.

The first AI analysis downloads the YOLO model weights from Hugging Face. Keep an internet connection for that first analysis. Later analyses use the locally cached model. CPU inference works; a compatible NVIDIA GPU can accelerate processing.

## 2. Features
- Responsive infrastructure dashboard and inspection register.
- Image and video upload (JPG/JPEG/PNG/WEBP/MP4/MOV/AVI/MKV/WEBM).
- YOLO-based pothole detection with confidence scores and annotated evidence images.
- Video frame sampling (up to 16 frames) and peak per-frame defect count.
- Browser GPS capture with manual latitude/longitude fallback.
- Road type, traffic exposure, water exposure, reporter, ward and last-repaired fields.
- Optional field-measured pothole depth and affected dimensions.
- Transparent 0–100 maintenance triage index, severity and urgency rank.
- Provisional repair-planning band and re-inspection reminder.
- Geospatial map of submitted GPS-tagged reports.
- Government-style PDF report and CSV export per inspection.
- Optional SMTP email transmission of PDF + CSV to an authority inbox after the official recipient and mail credentials are configured.
- Authority workflow: submitted, under review, assigned, scheduled, in progress, completed and closed.
- Assignment, official notes, repair start/completion date and verification record.
- SQLite persistence and JSON endpoint at `/api/inspections`.

## 3. AI model
The default detector is `tahaUgan/pothole-yolo11n` from Hugging Face, model file `pothole2v.pt` (Pothole + Sewage-Manhole classes), distributed with CC BY 4.0 according to its model card. Model is downloaded automatically on first inference. The project keeps the original model attribution; review the model card and license before redistribution or public deployment:
https://huggingface.co/tahaUgan/pothole-yolo11n

To use another compatible Ultralytics checkpoint, place it in `weights/` and set environment variables before starting:
- `ROADWATCH_MODEL_REPO` — Hugging Face model repository.
- `ROADWATCH_MODEL_FILE` — checkpoint filename.

If the detector cannot be downloaded or loaded, the app falls back to an OpenCV dark-region screening heuristic. The report clearly marks this as fallback screening; it is not a trained pothole classifier.

## 4. Engineering validity — important
This is a working academic prototype, not an authority-certified road inspection system.

**What the AI can do:** identify likely pothole objects in an image/frame, return bounding boxes and confidence scores, sample video frames, save annotated evidence and rank a report for human review.

**What a normal RGB image/video cannot establish reliably:** true pothole depth in centimetres, subsurface pavement damage, accident probability, repair cost, guaranteed crew completion time, or remaining service life. The application therefore accepts depth/dimensions only as explicitly entered field measurements, and labels the risk value as a *triage index*, never as accident probability. Repair windows are planning bands, not promises. Re-inspection dates are workflow reminders, not a prediction of how long a repair will last.

For a valid safety/engineering deployment, collect calibrated depth/scale measurements, traffic volume and speed, crash history, road geometry, weather/drainage, pavement material and government work-order outcomes; then train and independently validate local severity, crash-risk and repair-duration models. A qualified engineer must approve work orders.

## 5. Government submission
The PDF/CSV is formatted for forwarding to a local government/roads authority. The application includes an optional email transmission workflow. It remains disabled until an authorised recipient and SMTP credentials are configured. Copy `.env.example` to `.env` and set `GOVERNMENT_EMAIL`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER` and `SMTP_PASSWORD`. The app loads `.env` automatically. No government email address or API credentials are prefilled. Do not transmit personal information without authority and consent.

## 6. Data and privacy
- Local SQLite database: `instance/roadwatch.sqlite3`
- Uploaded media and annotated outputs: `uploads/`
- Model weights: `weights/`
- Reports are generated on demand and streamed to the browser.
- Keep this demo on `127.0.0.1`; do not expose it publicly without authentication, access control, HTTPS, CSRF protection, upload malware scanning, rate limiting, retention controls and security review.

## 7. Reset demo records
Stop the application, then delete `instance/roadwatch.sqlite3` and the contents of `uploads/`. Do not delete model weights unless you want them downloaded again.

## 8. Troubleshooting
- **`python` not recognised:** reinstall Python and select Add Python to PATH, or use the `py` launcher.
- **Model download fails:** check internet access and retry. The fallback mode remains available, but is not equivalent to YOLO detection.
- **Video upload fails:** use MP4/H.264 or a supported video format; very large files may take longer.
- **GPS does not work:** allow location permission in your browser and use localhost; otherwise enter coordinates manually.
- **Map is blank:** the map tiles require internet access.
- **Slow first start:** PyTorch and the detector weights are large; CPU inference can take time.


## 7. Online competition demo (Hugging Face Spaces)

This repository is configured as a Docker Space. Create a new **Docker** Space, upload/push the complete project files to its repository, and wait for the build. The public Space URL can then be shared with evaluators. The container listens on port 7860 and uses Gunicorn.

**Demo-storage limitation:** the default Space disk is not persistent. Uploaded inspections, SQLite records and generated files may be lost when the Space restarts or rebuilds. Do not use this public demo for real citizen reports or sensitive personal data. The public URL allows visitors to submit demo records. Use a persistent database/object store and add authentication, CSRF protection, abuse controls and a privacy notice before any real-world deployment.

The first AI analysis downloads the detector weights and may take longer. If the detector cannot load, RoadWatch visibly labels the OpenCV fallback rather than presenting it as trained AI detection.


### Post-repair follow-up forecast

When an authority marks an inspection as completed and records the repair method, RoadWatch displays a provisional follow-up / re-repair review window. The prototype uses transparent rules based on the recorded repair method, traffic exposure, water exposure and measured defect depth. It is **not a trained machine-learning model**, is not validated against historical repair outcomes, and does not predict a guaranteed failure date. Treat it as a prompt to schedule a site re-inspection. A future validated model would require linked repair records and subsequent condition assessments over time.
