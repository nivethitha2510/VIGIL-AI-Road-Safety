"""Image-space collision risk. Distances are in 'person heights' (rough, NOT metres)."""
import math,json
from pathlib import Path
from .alerts import AlertManager,NAMES
C=json.loads((Path(__file__).resolve().parents[1]/"config.json").read_text())
from collections import deque
ROAD_ZONE=C["road_zone"]

class RiskEngine:
    def __init__(s): s.hist={}; s.alerts=AlertManager(C)

    def _motion(s,o,t):
        x1,y1,x2,y2=o["box"]; p=((x1+x2)/2,y2)   # ground contact point
        h=s.hist.setdefault(o["id"],deque()); h.append((t,*p))
        while t-h[0][0]>1.0: h.popleft()
        dt=t-h[0][0]
        v=((p[0]-h[0][1])/dt,(p[1]-h[0][2])/dt) if dt>=0.35 else None
        return p,v,y2-y1

    def update(s,objs,t,width):
        m={o["id"]:s._motion(o,t) for o in objs}
        level,cases,pairs=0,[],[]
        bikes=[o for o in objs if o["cls"]=="motorcycle"]
        for a in (o for o in objs if o["cls"]=="pedestrian"):
            pa,va,ha=m[a["id"]]
            on_road=ROAD_ZONE[0]*width<pa[0]<ROAD_ZONE[1]*width
            if on_road: level=max(level,1); cases.append(f"Pedestrian #{a['id']} in road zone")
            for b in bikes:
                pb,vb,hb=m[b["id"]]
                if va is None or vb is None: continue
                if max(ha,hb)/max(min(ha,hb),1)>2.5: continue   # very different depth
                u=(ha+hb)/2
                rx,ry=(pa[0]-pb[0])/u,(pa[1]-pb[1])/u
                vx,vy=(va[0]-vb[0])/u,(va[1]-vb[1])/u
                d=math.hypot(rx,ry); v2=vx*vx+vy*vy
                if math.hypot(*vb)/u<0.25: continue            # parked bike
                tc=-(rx*vx+ry*vy)/v2 if v2>1e-6 else -1
                if tc<=0: continue                             # moving apart
                miss=math.hypot(rx+vx*tc,ry+vy*tc)
                if tc<C["red_ttc"] and miss<C["red_miss"] and d<C["red_dist"]:
                    level=3; pairs.append((a["id"],b["id"])); cases.append(f"Motorcycle #{b['id']} on a conflicting path with pedestrian #{a['id']}, about {tc:.1f}s (estimate)")
                elif tc<C["orange_ttc"] and miss<C["orange_miss"]:
                    level=max(level,2); cases.append(f"Possible conflict developing: motorcycle #{b['id']} and pedestrian #{a['id']}")
                elif d<C["near_dist"]:
                    level=max(level,1); cases.append(f"Motorcycle #{b['id']} near pedestrian #{a['id']}")
        s.hist={k:v for k,v in s.hist.items() if t-v[-1][0]<2}
        name=s.alerts.update(level,pairs,cases,t)
        return {"level":name,"score":[10,40,60,85][NAMES.index(name)],"situations":cases,"alarm_id":s.alerts.alarm_id}
