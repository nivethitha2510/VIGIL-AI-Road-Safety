"""YOLO detection + ByteTrack tracking (COCO: person=0, motorcycle=3)."""
import os
class Detector:
    def __init__(s):
        from ultralytics import YOLO
        s.model=YOLO(os.getenv("VIGIL_MODEL","yolov8n.pt"))  # auto-downloads once
    def __call__(s,frame):
        r=s.model.track(frame,persist=True,tracker="bytetrack.yaml",classes=[0,3],conf=0.35,verbose=False)[0]
        if r.boxes.id is None: return []
        objs=[{"id":int(i),"cls":"pedestrian" if int(c)==0 else "motorcycle","conf":round(float(p),2),"box":[float(v) for v in b]}
              for b,i,c,p in zip(r.boxes.xyxy,r.boxes.id,r.boxes.cls,r.boxes.conf)]
        return [o for o in objs if not (o["cls"]=="pedestrian" and any(rider(o,m) for m in objs if m["cls"]=="motorcycle"))]
def rider(p,m):
    """Heuristic: a 'person' sitting on a motorcycle is not a pedestrian."""
    a,b=p["box"],m["box"]
    ix=max(0,min(a[2],b[2])-max(a[0],b[0])); iy=max(0,min(a[3],b[3])-max(a[1],b[1]))
    area=(a[2]-a[0])*(a[3]-a[1])
    return area>0 and ix*iy/area>0.35 and b[0]<(a[0]+a[2])/2<b[2] and a[1]<b[1] and a[3]<b[3]
