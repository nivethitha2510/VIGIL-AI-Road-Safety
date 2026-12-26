# Logic tests (synthetic input)

| Test | Expected | Actual | Result |
|---|---|---|---|
| Empty road | GREEN | GREEN | PASS |
| Pedestrian in road zone | YELLOW | YELLOW | PASS |
| Motorcycle approaching path | RED | RED | PASS |
| Motorcycle moving away | YELLOW | YELLOW | PASS |
| Single RED frame ignored | YELLOW | YELLOW | PASS |
| RED with one dropped frame | RED | RED | PASS |
| Continuous danger: alarms in 20s | 2 | 2 | PASS |
| New pair bypasses cooldown | 2 | 2 | PASS |
| Resets when danger ends | GREEN | GREEN | PASS |
| Episode logged | cleared | cleared | PASS |

`test_risk.py` (3 simulated demos): normal GREEN, caution YELLOW, high RED.

## Real video (OpenCV sample vtest.avi, daylight, pedestrians only, 1 CPU)
200 frames: detections in all 200, 15 pedestrian IDs, 13.2 FPS, median 73 ms. Upload → WebSocket worked (YELLOW, 7 objects).
No ground truth: precision, recall and ID-switch rate are NOT measured.

## Not tested
Real motorcycles, real RED warning, night, rain, occlusion, crowds of motorcycles, webcam, browser UI and sound
after these changes, backend disconnect, hardware disconnect, ESP32 firmware, warning latency.
Pedestrian-crosses and motorcycle-leaves resets are covered only by synthetic logic tests.
