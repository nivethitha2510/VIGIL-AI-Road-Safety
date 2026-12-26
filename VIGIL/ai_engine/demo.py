"""SIMULATED objects for demo mode. Not AI detections; they test risk logic and UI."""
def box(x,y): return [x-30,y-150,x+30,y]
def demo_objects(name,t):
    t%=8
    def o(i,c,x,y): return {"id":i,"cls":c,"conf":None,"box":box(x,y)}
    if name=="demo_normal": return [o(1,"pedestrian",100,400),o(2,"motorcycle",640,100+55*t)]
    if name=="demo_caution": return [o(1,"pedestrian",300+8*t,400)]
    return [o(1,"pedestrian",120+50*t,400),o(2,"motorcycle",920-130*t,400)]
