"""Run real YOLO+ByteTrack on a video. No ground truth, so NO precision/recall."""
import sys,time,json,cv2
from ai_engine.detector import Detector
path=sys.argv[1]; limit=int(sys.argv[2]) if len(sys.argv)>2 else 200
d=Detector(); c=cv2.VideoCapture(path); n=0; hit=0; lat=[]; ids={}; boxes={}
while n<limit:
    ok,f=c.read()
    if not ok: break
    t=time.time(); objs=d(f); lat.append(time.time()-t); n+=1; hit+=bool(objs)
    for o in objs:
        ids.setdefault(o["cls"],set()).add(o["id"]); boxes[o["cls"]]=boxes.get(o["cls"],0)+1
    if n==100:
        for o in objs:
            x1,y1,x2,y2=map(int,o["box"]); cv2.rectangle(f,(x1,y1),(x2,y2),(0,220,255),2); cv2.putText(f,f'{o["cls"]} {o["id"]} {o["conf"]}',(x1,y1-4),0,.45,(0,220,255),1)
        cv2.imwrite("results/frame100.jpg",f)
assert n,"no frames"
print(json.dumps({"video":path,"frames":n,"frames_with_detections":hit,"boxes":boxes,"unique_ids":{k:len(v) for k,v in ids.items()},
  "fps":round(n/sum(lat),1),"median_ms":round(sorted(lat)[n//2]*1000)}))
