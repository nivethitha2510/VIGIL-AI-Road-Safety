from ai_engine.risk import RiskEngine
from ai_engine.demo import demo_objects
for name,want in [("demo_normal","GREEN"),("demo_caution","YELLOW"),("demo_high","RED")]:
    e=RiskEngine(); seq=[e.update(demo_objects(name,n/15),n/15,960)["level"] for n in range(119)]
    top=max(seq,key=["GREEN","YELLOW","ORANGE","RED"].index); print(name,top); assert top==want
