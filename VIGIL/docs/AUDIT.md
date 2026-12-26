# Audit and priorities
Before: working = simulated demos, 3-level risk logic, REST/WebSocket, React build. Untested = YOLO, upload, webcam.
Missing = ORANGE, cooldown, alert duration log, config file, ESP32 code. Simulated = hardware, video scene.
Defects: shared debounce counter could raise RED from one frame; offline dashboard looked green; alarm beeped continuously.

## Critical
1. Record staged footage with pedestrian AND motorcycle; tune config.json (RED is unproven on real video).
2. Check dashboard and sound in a browser. 3. New video under 120 s and pitch deck (10 slides max).
## Important
Label a test clip to measure precision/recall and false alerts; test ESP32; low light.
## Future
Calibration (homography) for metres; suspected-accident module with human verification (not implemented).

## Architecture
detector.py (YOLO + ByteTrack) → risk.py (motion, closest approach) → alerts.py (confirm, hold, cooldown, log)
→ backend/app/main.py (REST, WebSocket, video) → React dashboard and hardware controller.

## Credits
Ultralytics YOLOv8n (COCO-pretrained, AGPL-3.0), ByteTrack, OpenCV and its vtest.avi sample, PyTorch, FastAPI, React, Vite.
