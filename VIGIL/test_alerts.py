"""Synthetic-input logic tests (not detection accuracy). Writes results/TEST_REPORT.md."""
from ai_engine.risk import RiskEngine,C
from ai_engine.alerts import AlertManager
from ai_engine.demo import box
def alerts(seq,pairs=((1,2),)):
    a=AlertManager(C); return [a.update(r,list(pairs) if r==3 else [],["x"],i*.1) for i,r in enumerate(seq)],a
def scene(ped,bike=None,n=45):
    e=RiskEngine(); out=[]
    for i in range(n):
        t=i/15; o=[]
        for k,cls,f in ((1,"pedestrian",ped),(2,"motorcycle",bike)):
            if f: o.append({"id":k,"cls":cls,"conf":None,"box":box(*f(t))})
        out.append(e.update(o,t,960)["level"])
    return out
T=[]
def check(name,want,got): T.append((name,want,got,"PASS" if want==got else "FAIL"))
check("Empty road","GREEN",scene(None)[-1])
check("Pedestrian in road zone","YELLOW",scene(lambda t:(300,400))[-1])
check("Motorcycle approaching path","RED",scene(lambda t:(300+40*t,400),lambda t:(900-160*t,400))[-1])
check("Motorcycle moving away","YELLOW",scene(lambda t:(300,400),lambda t:(700+120*t,400))[-1])
check("Single RED frame ignored","YELLOW",alerts([1,1,1,3,1,1])[0][-1])
check("RED with one dropped frame","RED",alerts([3,3,0,3,3])[0][-1])
s,a=alerts([3]*200); check("Continuous danger: alarms in 20s",2,a.alarm_id)
s,a=alerts([3]*10); [a.update(3,[(5,6)],["new"],1+i*.1) for i in range(3)]; check("New pair bypasses cooldown",2,a.alarm_id)
s,a=alerts([3]*10+[0]*40); check("Resets when danger ends","GREEN",s[-1]); check("Episode logged","cleared",a.done[0]["outcome"] if a.done else None)
table="".join(f"| {n} | {w} | {g} | {r} |\n" for n,w,g,r in T)
open("results/TEST_REPORT.md","w").write("# Logic tests (synthetic input)\n\n| Test | Expected | Actual | Result |\n|---|---|---|---|\n"+table)
print(table)
