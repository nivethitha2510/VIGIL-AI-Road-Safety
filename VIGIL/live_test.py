"""Upload the real sample video through the API and read the WebSocket."""
import sys,time; sys.path.insert(0,'backend')
from fastapi.testclient import TestClient
from app.main import app
c=TestClient(app)
print(c.post('/api/upload',files={'file':('v.avi',open('test_videos/vtest.avi','rb'))}).status_code, c.post('/api/start?source=upload').status_code)
time.sleep(25)
with c.websocket_connect('/ws') as w: s=w.receive_json()
print({k:s.get(k) for k in ('camera','error','frame','latency_ms','simulated')},s['risk']['level'],len(s['objects']),s['hardware']['led'])
c.post('/api/stop')
