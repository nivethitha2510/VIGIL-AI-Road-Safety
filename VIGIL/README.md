# VIGIL prototype

## Run (Python 3.10+, Node 18+)
From the VIGIL folder:

    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r backend/requirements.txt
    uvicorn app.main:app --app-dir backend --port 8000

Second terminal:

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173 and click "Enable alarm sound".

The first real video run downloads yolov8n.pt (needs internet). Offline: download it from the
Ultralytics releases page and set VIGIL_MODEL to its path. If loading fails the dashboard shows the
error; it never substitutes fake detections. Demo buttons are SIMULATED objects run through the real
risk engine.

## Risk logic (ai_engine/risk.py)
Ground points and velocities of tracked objects give time and distance of closest approach.
Yellow: pedestrian in road zone, or a moving motorcycle near/approaching. Red: predicted close pass within 3 s.
Set ROAD_ZONE and thresholds for your camera.

## Limitations
- One camera, no calibration: no metres or km/h. Distances are relative to person height.
- Perspective, occlusion, camera shake and ID switches cause false or missed alerts.
- The rider filter is a heuristic. The score is not a probability. Accuracy has not been measured.
- Not a safety-certified system.

## Not included yet
ESP32 firmware/MQTT (implement set_level in a class like hardware/simulator/controller.py),
long-term analytics charts, webcam selection, multi-user or authenticated access.

## Update: levels, alerts, evaluation
GREEN, YELLOW, ORANGE (developing conflict, no sound), RED (LED + short alarm once per pair; 10 s cooldown).
Thresholds are in config.json (times in s; distances in person heights; restart the backend after editing).

    python test_risk.py && python test_alerts.py
    python evaluate.py test_videos/YOUR.mp4 200

ESP32: hardware/esp32_controller (untested). It polls /api/hardware, so start uvicorn with --host 0.0.0.0,
on a trusted network only (there is no authentication).
`production/make_video.py` and the old video use the earlier 3-level logic and need updating.
The status above and in docs/AUDIT.md supersedes older notes here.
