import asyncio,json,sys,threading,time,shutil,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
import cv2, numpy as np
from fastapi import FastAPI,WebSocket,WebSocketDisconnect,UploadFile,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from ai_engine.risk import RiskEngine,ROAD_ZONE
from ai_engine.demo import demo_objects
from hardware.simulator.controller import SimulatedController

app=FastAPI(title="VIGIL")
app.add_middleware(CORSMiddleware,allow_origins=["http://localhost:5173"],allow_methods=["*"],allow_headers=["*"])
hw=SimulatedController(); lock=threading.Lock(); stop=threading.Event(); worker=None; upload=None
def fresh(**kw):
    return {"running":False,"source":None,"simulated":False,"camera":"idle","error":None,"objects":[],
            "risk":{"level":"GREEN","score":0,"situations":[]},**kw}
state=fresh(); events=[]; jpeg=None; seen=set()
LOG=ROOT/"results"/"events.jsonl"

def add_event(kind,level,reason=""):
    e={"reason":reason,"objects":sorted({o["cls"] for o in state["objects"]}),"time":time.strftime("%Y-%m-%d %H:%M:%S"),"type":kind,"level":level,"warning":hw.state["buzzer"],"simulated":state["simulated"]}
    events.append(e); LOG.parent.mkdir(exist_ok=True); LOG.open("a").write(json.dumps(e)+"\n")

def run(source):
    global jpeg,state
    demo=source.startswith("demo_"); cap=None
    try:
        if not demo:
            from ai_engine.detector import Detector
            det=Detector()
            cap=cv2.VideoCapture(0 if source=="webcam" else upload)
            if not cap.isOpened(): raise RuntimeError("Cannot open camera or video")
        engine=RiskEngine(); logged=0; n=0; start=time.time()
        fps=(cap.get(cv2.CAP_PROP_FPS) if cap else 15) or 25
        state["camera"]="simulated" if demo else "connected"
        while not stop.is_set():
            if demo:
                began=time.time(); t=n/fps; frame=np.full((540,960,3),35,np.uint8); objs=demo_objects(source,t)
                if t and n%int(8*fps)==0: engine.hist={}
            else:
                ok,frame=cap.read()
                if not ok:
                    if n==0 or source=="webcam": raise RuntimeError("No frames: invalid video or camera lost")
                    break
                t=time.time()-start if source=="webcam" else n/fps
                began=time.time(); objs=det(frame)
            n+=1; h,w=frame.shape[:2]
            risk=engine.update(objs,t,w)
            changed=risk["level"]!=hw.state["level"]; k=len(engine.alerts.done)
            hw.set_level(risk["level"],risk["alarm_id"])
            if changed: add_event("Risk changed",risk["level"],"; ".join(risk["situations"]))
            for ep in engine.alerts.done[logged:]: add_event(f"Alert {ep['outcome']} after {ep['duration_s']}s",ep["peak"],ep["reason"])
            logged=len(engine.alerts.done)
            for o in objs:
                key=(o["cls"],o["id"])
                if key not in seen: seen.add(key)
                x1,y1,x2,y2=map(int,o["box"]); c=(80,200,255) if o["cls"]=="pedestrian" else (255,170,60)
                cv2.rectangle(frame,(x1,y1),(x2,y2),c,2)
                label=f'{o["cls"]} #{o["id"]} {o["conf"] if o["conf"] is not None else "sim"}'
                cv2.putText(frame,label,(x1,max(15,y1-6)),0,0.5,c,1)
            for f in ROAD_ZONE: cv2.line(frame,(int(f*w),0),(int(f*w),h),(120,120,120),1)
            if demo: cv2.putText(frame,"SIMULATED DEMO - NOT AI DETECTION",(20,30),0,0.8,(0,200,255),2)
            jpeg=cv2.imencode(".jpg",frame)[1].tobytes()
            with lock: state.update(objects=objs,risk=risk,frame=n,latency_ms=round((time.time()-began)*1000))
            stop.wait(max(0,start+n/fps-time.time()))
    except Exception as ex:
        state["error"]=f"{type(ex).__name__}: {ex}"; state["camera"]="error"
    finally:
        if cap: cap.release()
        if "engine" in locals() and engine.alerts.episode:
            engine.alerts.close("ended by stop or end of video"); ep=engine.alerts.done[-1]; add_event(f"Alert {ep['outcome']}",ep["peak"],ep["reason"])
        hw.set_level("GREEN"); state.update(running=False,objects=[],risk=fresh()["risk"])

def halt():
    stop.set()
    if worker: worker.join(10)
    if worker and worker.is_alive(): raise HTTPException(409,"Still stopping; try again")

@app.post("/api/start")
def start(source:str):
    global worker,state,jpeg
    if source not in ("demo_normal","demo_caution","demo_high","webcam","upload"): raise HTTPException(400,"Unknown source")
    if source=="upload" and not upload: raise HTTPException(400,"Upload a video first")
    halt(); stop.clear(); jpeg=None; seen.clear()
    state=fresh(running=True,source=source,simulated=source.startswith("demo_"),camera="starting")
    worker=threading.Thread(target=run,args=(source,),daemon=True); worker.start(); return {"ok":True}
@app.post("/api/stop")
def stop_(): halt(); return {"ok":True}
@app.post("/api/upload")
def up(file:UploadFile):
    global upload
    ext=Path(file.filename or "").suffix.lower()
    if ext not in (".mp4",".avi",".mov",".mkv"): raise HTTPException(400,"Use mp4, avi, mov or mkv")
    p=ROOT/"test_videos"/f"{uuid.uuid4().hex}{ext}"
    with p.open("wb") as out: shutil.copyfileobj(file.file,out)
    upload=str(p); return {"ok":True}
def snapshot():
    with lock: s=dict(state)
    mine=[k for k,_ in seen]
    s.update(hardware=hw.state,events=events[-50:][::-1],totals={"pedestrians":mine.count("pedestrian"),"motorcycles":mine.count("motorcycle"),
        "caution":sum(e["level"]=="YELLOW" and e["type"]=="Risk changed" for e in events),"high":sum(e["level"]=="RED" and e["type"]=="Risk changed" for e in events)})
    return s
@app.get("/api/health")
def health(): return {"status":"ok"}
@app.get("/api/status")
def status(): return {k:state[k] for k in ("running","source","simulated","camera","error")}
@app.get("/api/detections")
def detections(): return state["objects"]
@app.get("/api/risk")
def risk_(): return state["risk"]
@app.get("/api/warning")
@app.get("/api/hardware")
def warning(): return hw.state
@app.get("/api/events")
def history(): return events[::-1]
@app.websocket("/ws")
async def ws(sock:WebSocket):
    await sock.accept()
    try:
        while True: await sock.send_json(snapshot()); await asyncio.sleep(0.2)
    except (WebSocketDisconnect,RuntimeError): pass
@app.get("/video")
async def video():
    async def gen():
        while True:
            if jpeg: yield b"--f\r\nContent-Type: image/jpeg\r\n\r\n"+jpeg+b"\r\n"
            await asyncio.sleep(0.07)
    return StreamingResponse(gen(),media_type="multipart/x-mixed-replace; boundary=f")
