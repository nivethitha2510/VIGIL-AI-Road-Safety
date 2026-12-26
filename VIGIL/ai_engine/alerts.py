"""Intelligent Alert Management: confirm, hold, cooldown, log. Time is video time (s)."""
from collections import deque
NAMES=["GREEN","YELLOW","ORANGE","RED"]
class AlertManager:
    def __init__(s,cfg):
        s.c=cfg; s.win=deque(maxlen=cfg["window"]); s.level=0; s.low=None
        s.sounded={}; s.alarm_id=0; s.episode=None; s.done=[]; s.last=0
    def update(s,raw,pairs,reasons,t):
        s.last=t; s.win.append(raw)
        # highest level seen in >= votes of the last `window` frames (tolerates a dropped frame)
        ok=max(l for l in range(4) if l==0 or sum(r>=l for r in s.win)>=s.c["votes"])
        if ok>=s.level: s.low=None
        elif s.low is None: s.low=t
        if ok>s.level: s.level=ok
        elif s.low is not None and t-s.low>=s.c["hold_s"]: s.level=ok; s.low=None
        if s.level and not s.episode: s.episode={"start":round(t,1),"peak":0,"reason":""}
        e=s.episode
        if e and s.level>e["peak"]: e["peak"]=s.level; e["reason"]="; ".join(reasons)
        if s.level==3 and raw==3:       # sound once per road-user pair; new pairs bypass cooldown
            fresh=[p for p in pairs if t-s.sounded.get(p,-1e9)>=s.c["cooldown_s"]]
            if fresh: s.alarm_id+=1
            for p in pairs:
                if p in fresh: s.sounded[p]=t
        if e and s.level==0: s.close("cleared")
        return NAMES[s.level]
    def close(s,outcome):
        e=s.episode
        if e:
            s.done.append({**e,"peak":NAMES[e["peak"]],"end":round(s.last,1),"duration_s":round(s.last-e["start"],1),"outcome":outcome})
            s.episode=None
