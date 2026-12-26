"""Renders the VIGIL demo video. Road/hardware are animated (SIMULATED); risk levels come from
ai_engine.risk and the dashboard scene is the real built React UI fed with those outputs.
Needs: ffmpeg, pico2wave, playwright+chromium, `npm run build` in frontend/."""
import sys,json,base64,subprocess,wave,math,io,time
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from ai_engine.risk import RiskEngine
from hardware.simulator.controller import STATES
W,H,FPS,DUR=1280,720,20,170
OUT=ROOT/"results"; OUT.mkdir(exist_ok=True)
COL={"GREEN":(76,213,138),"YELLOW":(255,197,61),"RED":(255,90,82)}
def F(n,b=True): return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if b else ''}.ttf",n)
def T(d,xy,s,n=22,c=(240,244,250),a="mm",b=True): d.text(xy,s,font=F(n,b),fill=c,anchor=a)

# ---------- scripted scenario; braking is triggered BY the engine's RED ----------
def box(x,y,w,h): return [x-w/2,y-h,x+w/2,y]
def simulate():
    e=RiskEngine(); rows=[]; by,v,tw,px=40.0,80.0,None,150.0; dt=1/15
    for i in range(int(22/dt)):
        t=i*dt
        if t>3 and px<860: px+=45*dt
        objs=[{"id":1,"cls":"pedestrian","conf":None,"box":box(px,430,44,110)}]
        if t>=7:
            if tw and t>tw+0.8 and px<650: v=max(0,v-80*dt)
            elif tw and px>=650: v=min(90,v+50*dt)
            by+=v*dt
            if by<640: objs.append({"id":2,"cls":"motorcycle","conf":None,"box":box(560,by,60,110)})
        r=e.update(objs,t,960)
        if r["level"]=="RED" and tw is None: tw=t
        rows.append({"t":t,"px":px,"by":by,"v":v,"objs":objs,"risk":r})
    return rows,tw
SIM,TW=simulate()
levels=[r["risk"]["level"] for r in SIM]
assert TW and levels[0]=="GREEN" and "YELLOW" in levels and levels[-1]=="GREEN", "scenario broken"
at=lambda t:SIM[max(0,min(len(SIM)-1,int(t*15)))]
def lerp(a,b,u): return a+(b-a)*max(0,min(1,u))

# ---------- drawing ----------
def person(d,x,y,h,t,walk=True):
    s=h/110; sw=math.sin(t*7)*12*s if walk else 4*s
    for k in (1,-1): d.line([(x,y-45*s),(x+k*sw,y)],fill=(40,44,70),width=max(2,int(9*s)))
    d.line([(x,y-85*s),(x,y-42*s)],fill=(214,72,104),width=max(3,int(20*s)))
    d.line([(x,y-80*s),(x-sw,y-52*s)],fill=(150,100,75),width=max(2,int(6*s)))
    d.ellipse([x-12*s,y-110*s,x+12*s,y-86*s],fill=(150,100,75))
def bike(d,x,y,h):
    s=h/110
    d.rounded_rectangle([x-9*s,y-42*s,x+9*s,y],8*s,fill=(20,20,24))
    d.polygon([(x-22*s,y-30*s),(x+22*s,y-30*s),(x+14*s,y-60*s),(x-14*s,y-60*s)],fill=(180,40,40))
    d.line([(x-30*s,y-64*s),(x+30*s,y-64*s)],fill=(30,30,30),width=max(2,int(5*s)))
    d.ellipse([x-8*s,y-60*s,x+8*s,y-46*s],fill=(255,240,180))
    d.line([(x,y-88*s),(x,y-58*s)],fill=(45,85,150),width=max(3,int(26*s)))
    d.ellipse([x-14*s,y-112*s,x+14*s,y-84*s],fill=(235,235,240))
def background():
    im=Image.new("RGB",(960,540),(96,128,62)); d=ImageDraw.Draw(im)
    rng=np.random.default_rng(3)
    for x,y in rng.integers(0,[960,540],(2500,2)): d.point((int(x),int(y)),fill=(120,150,70))
    d.polygon([(285,0),(675,0),(770,540),(190,540)],fill=(158,122,82))     # earth shoulders
    d.polygon([(320,0),(640,0),(720,540),(240,540)],fill=(68,70,74))       # asphalt
    for y in range(10,540,70): d.line([(480,y),(480,y+36)],fill=(230,220,160),width=5)
    for x,y,r in [(90,90,55),(190,240,38),(70,480,60),(850,120,60),(900,330,45),(780,40,35)]:
        d.ellipse([x-8,y,x+8,y+r],fill=(90,60,40)); d.ellipse([x-r,y-r,x+r,y+r/2],fill=(46,92,44))
    d.rectangle([790,420,900,500],fill=(226,208,170)); d.polygon([(778,420),(845,378),(912,420)],fill=(170,75,50))
    d.rectangle([832,455,860,500],fill=(90,60,40))
    return im
BG=background()
def camera(st,mode="raw",t=None):
    """960x540 roadside camera view. mode: raw, detect, track, risk."""
    im=BG.copy(); d=ImageDraw.Draw(im); t=st["t"] if t is None else t
    for o in sorted(st["objs"],key=lambda o:o["box"][3]):
        x=(o["box"][0]+o["box"][2])/2; y=o["box"][3]
        if o["cls"]=="pedestrian": person(d,x,y,110,t,st["t"]>3)
        else: bike(d,x,y,110)
    if mode=="raw": return im
    for o in st["objs"]:
        ped=o["cls"]=="pedestrian"; c=(80,210,255) if ped else (255,170,60); b=o["box"]
        d.rectangle(b,outline=c,width=3)
        label=o["cls"].upper()+(f"  ID {o['id']}" if mode!="detect" else "")+f"  {0.91 if ped else 0.88:.2f} sim"
        d.rectangle([b[0],b[1]-22,b[0]+len(label)*8.4+8,b[1]],fill=c); T(d,(b[0]+4,b[1]-11),label,13,(10,15,25),"lm")
        x,y=(b[0]+b[2])/2,b[3]
        if mode in ("track","risk"):
            for k in range(1,14):
                p=next((q for q in at(st["t"]-k*.2)["objs"] if q["id"]==o["id"]),None)
                if p: qx=(p["box"][0]+p["box"][2])/2; d.ellipse([qx-3,p["box"][3]-3,qx+3,p["box"][3]+3],fill=c)
        if mode=="risk":
            ex,ey=(x+140,y) if ped else (x,y+min(240,st["v"]*3))
            if math.hypot(ex-x,ey-y)>20:
                for k in range(0,10,2): d.line([(lerp(x,ex,k/10),lerp(y,ey,k/10)),(lerp(x,ex,(k+1)/10),lerp(y,ey,(k+1)/10))],fill=c,width=5)
                a=math.atan2(ey-y,ex-x); d.polygon([(ex+14*math.cos(a),ey+14*math.sin(a))]+[(ex+10*math.cos(a+s),ey+10*math.sin(a+s)) for s in (2.3,-2.3)],fill=c)
    if mode=="risk" and st["risk"]["level"]=="RED":
        d.ellipse([515,405,605,455],outline=COL["RED"],width=5); T(d,(610,460),"possible path conflict",17,COL["RED"],"lm")
    return im
def led(d,r,level,t):
    d.rounded_rectangle(r,10,fill=(5,5,7),outline=(90,100,120),width=6)
    m=STATES[level][0].split(" – "); c=COL[level]; cx=(r[0]+r[2])/2; cy=(r[1]+r[3])/2; n=int((r[2]-r[0])/13)
    if level!="RED" or int(t*3)%2==0 or True:
        T(d,(cx,cy-n*.55),m[0],n,c); T(d,(cx,cy+n*.8),m[1],int(n*.72),c)
def speaker(d,x,y,level,t):
    d.polygon([(x-40,y-18),(x-12,y-18),(x+22,y-48),(x+22,y+48),(x-12,y+18),(x-40,y+18)],fill=(190,196,208))
    if level!="GREEN":
        for k in range(3):
            r=40+22*k+(t*40)%22
            d.arc([x+10-r,y-r,x+10+r,y+r],-38,38,fill=COL[level],width=5)
    T(d,(x,y+75),STATES[level][1],18,COL[level])
def node(d,x,y,title,sub,c=(110,168,254),on=True):
    d.rounded_rectangle([x-105,y-48,x+105,y+48],14,fill=(28,42,66),outline=c if on else (80,90,110),width=4)
    T(d,(x,y-13),title,21); T(d,(x,y+18),sub,14,(170,185,205),b=False)
def arrow(d,a,b,t,c=(110,168,254),active=True):
    d.line([a,b],fill=(90,105,135),width=4)
    if active:
        for k in range(3):
            u=(t*.7+k/3)%1; x,y=lerp(a[0],b[0],u),lerp(a[1],b[1],u); d.ellipse([x-7,y-7,x+7,y+7],fill=c)
def base(): 
    im=Image.new("RGB",(W,H),(16,26,43)); return im,ImageDraw.Draw(im)
def full(img): return img.resize((1280,720),Image.LANCZOS)

# ---------- real dashboard screenshots ----------
def dashboard_shots(times):
    from playwright.sync_api import sync_playwright
    dist=ROOT/"frontend"/"dist"; shots=[]
    def serve(route):
        p=route.request.url.split("vigil.local")[1].lstrip("/") or "index.html"
        f=dist/p
        if f.is_file(): route.fulfill(body=f.read_bytes(),content_type={"js":"text/javascript","css":"text/css","html":"text/html"}[f.suffix[1:]])
        else: route.fulfill(status=204)
    with sync_playwright() as p:
        br=p.chromium.launch(); pg=br.new_page(viewport={"width":1216,"height":900})
        pg.route("**/*",lambda r: serve(r) if "vigil.local" in r.request.url else r.fulfill(status=204))
        pg.add_init_script("window.WebSocket=class{constructor(){window.__ws=this}close(){}}")
        pg.goto("http://vigil.local/"); pg.wait_for_function("window.__ws")
        events=[]; last="GREEN"; k=0
        for t in times:
            while k<=int(t*15):
                lv=SIM[k]["risk"]["level"]
                if lv!=last: events.insert(0,{"time":f"demo +{SIM[k]['t']:.1f}s","type":"Risk changed","level":lv,"warning":STATES[lv][1],"simulated":True}); last=lv
                k+=1
            s=at(t); lv=s["risk"]["level"]
            data={"running":True,"source":"demo_story","simulated":True,"camera":"simulated","error":None,"objects":s["objs"],"risk":s["risk"],
                  "hardware":{"led":STATES[lv][0],"buzzer":STATES[lv][1],"level":lv},"events":events,
                  "totals":{"pedestrians":1,"motorcycles":int(t>=7),"caution":sum(e["level"]=="YELLOW" for e in events),"high":sum(e["level"]=="RED" for e in events)}}
            pg.evaluate("d=>window.__ws.onmessage({data:JSON.stringify(d)})",data)
            buf=io.BytesIO(); camera(s,"track").save(buf,"JPEG")
            pg.evaluate("u=>{const i=document.querySelector('.video img');i.src=u;return i.decode()}","data:image/jpeg;base64,"+base64.b64encode(buf.getvalue()).decode())
            shots.append(Image.open(io.BytesIO(pg.screenshot())).convert("RGB"))
        br.close()
    return shots

# ---------- scenes ----------
SCENES=[(0,15),(15,35),(35,55),(55,80),(80,105),(105,130),(130,150),(150,170)]
S5=[6+i*.2 for i in range(28)]   # sim seconds shown in the dashboard scene
def sim_time(i,u):
    if i==2: return 5+3*u/20
    if i==3: return lerp(7.3,TW+1,u/22)
    if i==4: return S5[min(len(S5)-1,int(u/22*len(S5)))]
    if i==5: return lerp(TW-.8,TW+3,(u)/23)
    if i==6: return lerp(TW+3,21,u/17)
def frame(i,u,shots):
    s=at(sim_time(i,u)) if i in (2,3,4,5,6) else None; lv=s["risk"]["level"] if s else "GREEN"
    if i==0:
        st={"t":u,"v":0,"objs":[{"id":1,"cls":"pedestrian","conf":None,"box":box(235,520-u*17,44,110)},
            {"id":2,"cls":"motorcycle","conf":None,"box":box(555 if u<8 else 400,(u%8)*95 if u<8 else 700-(u%8)*95,60,110)}]}
        im=full(camera(st,t=u)); d=ImageDraw.Draw(im,"RGBA")
        if u>2:
            d.rectangle([0,205,W,405],fill=(8,14,26,225)); T(d,(640,265),"VIGIL",84)
            T(d,(640,345),"AI-POWERED ROADSIDE COLLISION RISK",30); T(d,(640,383),"DETECTION & WARNING SYSTEM",30)
    elif i==1:
        im,d=base(); T(d,(640,50),"Prototype hardware setup",36); T(d,(640,90),"Illustration. Physical devices and the ESP32 link are not yet built or tested.",18,(255,197,61))
        d.rectangle([95,260,111,610],fill=(130,135,145)); d.rounded_rectangle([75,225,175,285],8,fill=(215,220,230)); d.ellipse([155,238,190,273],fill=(40,60,90))
        T(d,(130,640),"Camera on pole",20)
        d.rounded_rectangle([330,330,560,480],8,fill=(40,50,70),outline=(190,196,208),width=5); d.polygon([(300,485),(590,485),(620,520),(270,520)],fill=(150,156,170))
        im.paste(camera(at(8),"track").resize((210,128)),(340,340)); d=ImageDraw.Draw(im); T(d,(445,550),"Laptop: AI processing",20)
        d.rounded_rectangle([730,345,850,505],6,fill=(20,90,70)); d.rectangle([760,375,820,440],fill=(40,45,50)); T(d,(790,408),"ESP32",16); T(d,(790,550),"ESP32 controller",20)
        led(d,[960,210,1250,340],"GREEN",u); T(d,(1105,365),"LED display",20); speaker(d,1100,500,"GREEN",u); T(d,(1100,610),"Speaker / buzzer",20)
        for k,(a,b) in enumerate([((195,300),(320,390)),((630,420),(720,420)),((860,390),(950,290)),((860,450),(1040,500))]):
            if u>3+k*3: arrow(d,a,b,u)
        if u>14: T(d,(640,680),"Camera → Laptop AI → ESP32 → LED display + speaker",24,(110,168,254))
    elif i==2:
        mode="raw" if u<4 else "detect" if u<11 else "track"
        im=full(camera(s,mode,u)); d=ImageDraw.Draw(im,"RGBA"); d.rectangle([0,0,W,66],fill=(8,14,26,230))
        T(d,(24,33),{"raw":"Camera feed","detect":"Step 1: YOLO object detection","track":"Step 2: ByteTrack gives each object an ID"}[mode],28,a="lm")
        T(d,(1256,33),"SIMULATED feed, boxes and confidence",18,(255,197,61),"rm")
    elif i in (3,6):
        im,d=base(); im.paste(camera(s,"risk").resize((960,540)),(20,90)); d=ImageDraw.Draw(im)
        T(d,(20,45),"Movement and path analysis" if i==3 else "Risk clears, system resets",30,a="lm")
        T(d,(1260,45),"Slow motion. Simulated scene." if i==3 else "Simulated scene",18,(255,197,61),"rm")
        for k,n in enumerate(["RED","YELLOW","GREEN"]):
            y=130+k*85; on=n==lv
            d.rounded_rectangle([1000,y,1260,y+70],12,fill=COL[n] if on else (30,42,62))
            T(d,(1130,y+35),n+{"RED":" – HIGH RISK","YELLOW":" – CAUTION","GREEN":" – SAFE"}[n],20,(10,15,25) if on else (130,145,170))
        led(d,[1000,410,1260,520],lv,u); T(d,(1130,550),"Buzzer: "+STATES[lv][1],16,COL[lv])
        T(d,(1130,600),"An estimate, not a guarantee",15,(170,185,205))
    elif i==4:
        im,d=base(); shot=shots[min(len(shots)-1,int(u/22*len(shots)))]
        sw=int(shot.width*720/shot.height); im.paste(shot.resize((sw,720),Image.LANCZOS),((W-sw)//2,0)); d=ImageDraw.Draw(im)
        side=(W-sw)//4
        for k,s_ in enumerate(["Real VIGIL","dashboard UI","","Simulated","detections"]): T(d,(side,300+k*24),s_,16,(255,197,61))
        if lv=="RED":
            d.rounded_rectangle([290,540,990,635],14,fill=COL["RED"]); T(d,(640,570),"HIGH COLLISION RISK DETECTED",30,(20,5,5)); T(d,(640,610),"WARNING ACTIVATED (simulated)",22,(20,5,5))
    elif i==5:
        im,d=base(); T(d,(30,40),"Warning hardware response",30,a="lm"); T(d,(1250,40),"HARDWARE SIMULATION: no physical device tested",18,(255,197,61),"rm")
        on=lv=="RED"
        node(d,135,150,"Laptop",f"risk = {lv}"); arrow(d,(245,150),(365,150),u,COL[lv],on); T(d,(305,120),"Wi-Fi",15)
        d.rounded_rectangle([375,95,545,260],8,fill=(20,90,70),outline=COL[lv],width=4); d.rectangle([420,115,500,180],fill=(40,45,50)); T(d,(460,147),"ESP32",18); T(d,(460,225),f"got: {lv}",17,COL[lv])
        led(d,[760,90,1240,260],lv,u); speaker(d,1000,400,lv,u)
        for pts,lab in [([(545,130),(760,130)],"proposed: DIN 23, CLK 18, CS 5"),([(545,230),(640,230),(640,400),(950,400)],"proposed: GPIO 25 + driver")]:
            d.line(pts,fill=(230,190,90) if on else (100,105,120),width=5); T(d,(pts[-2][0]+8,pts[-2][1]-16),lab,13,a="lm")
        im.paste(camera(s,"risk").resize((480,270)),(30,300)); d=ImageDraw.Draw(im)
        T(d,(30,590),"Rider sees the warning and slows (staged)" if on and s["t"]>TW+.8 else "Monitoring the approach",20,a="lm")
        T(d,(1000,540),f"Rider speed: {s['v']/80*100:.0f}% of approach speed",19)
    else:
        im,d=base(); T(d,(640,70),"VIGIL",64); T(d,(640,135),"SEE THE RISK. WARN EARLY. IMPROVE ROAD SAFETY.",27,(76,213,138))
        items=[("Camera","simulated input"),("Laptop","AI + risk engine"),("Dashboard","React"),("ESP32","planned"),("LED display","simulated"),("Speaker","simulated")]
        for k,(a,b) in enumerate(items):
            x=250+(k%3)*390; y=280+(k//3)*170; node(d,x,y,a,b)
            if k in (0,1,3): arrow(d,(x+110,y),(x+280,y),u)
        arrow(d,(640,330),(250,400),u); d.line([(250,500),(250,540),(1030,540),(1030,500)],fill=(90,105,135),width=4)
        T(d,(640,610),"Prototype demonstration with simulated road scene and hardware.",18,(170,185,205),b=False)
    return im,lv

# ---------- audio ----------
NARR=["Road accidents involving pedestrians and two-wheeler riders are a serious safety concern. VIGIL aims to identify potential collision risks early and alert nearby road users.",
"VIGIL is designed to use a roadside camera connected to an A I powered processing system. When a potential collision risk is identified, the system sends an alert to the roadside warning hardware.",
"Using computer vision, VIGIL is built to detect pedestrians and motorcycles. Object tracking helps the system understand their movement across video frames.",
"VIGIL analyses the movement of both road users and checks for potential path conflicts. When the estimated risk becomes high, it generates an early warning.",
"The dashboard displays the detected objects and current risk level. When a high risk situation is identified, the warning system is automatically activated.",
"In the planned hardware setup, the alert is sent to an E S P 32 controller, which activates the L E D warning display and audio alarm. This warns riders without requiring a special receiver on their vehicle.",
"Once the risk condition disappears, the warning is reset automatically and the system continues monitoring the road.",
"VIGIL combines A I based detection, movement analysis and roadside warning technology to support safer roads for pedestrians and two-wheeler riders."]
SR=44100
def voice(text):
    p=OUT/"v.wav"; subprocess.run(["pico2wave","-l","en-GB","-w",str(p),text],check=True)
    with wave.open(str(p)) as w: a=np.frombuffer(w.readframes(w.getnframes()),np.int16)/32768; r=w.getframerate()
    p.unlink(); return np.interp(np.arange(0,len(a)/r,1/SR),np.arange(len(a))/r,a)
def srt_t(s): return f"00:{int(s//60):02d}:{int(s%60):02d},{int(s*1000%1000):03d}"
def main():
    voices=[voice(n) for n in NARR]; subs=[]
    for (a,b),n,v in zip(SCENES,NARR,voices):
        assert len(v)/SR+1<b-a, "narration too long"
        words=n.replace("A I","AI").replace("E S P 32","ESP32").replace("L E D","LED").split(); chunks=[" ".join(words[k:k+10]) for k in range(0,len(words),10)]
        t=a+.6; total=sum(map(len,chunks))
        for c in chunks: dt=len(v)/SR*len(c)/total; subs.append((t,t+dt,c)); t+=dt
    (OUT/"VIGIL_demo.srt").write_text("".join(f"{i+1}\n{srt_t(a)} --> {srt_t(b)}\n{c}\n\n" for i,(a,b,c) in enumerate(subs)))
    shots=dashboard_shots(S5)
    silent=OUT/"silent.mp4"
    ff=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-preset","veryfast","-crf","23","-pix_fmt","yuv420p",str(silent)],stdin=subprocess.PIPE)
    red=np.zeros(DUR*FPS,bool)
    for n in range(DUR*FPS):
        t=n/FPS; i=next(k for k,(a,b) in enumerate(SCENES) if a<=t<b); a,b=SCENES[i]
        im,lv=frame(i,t-a,shots); red[n]=lv=="RED"
        d=ImageDraw.Draw(im,"RGBA")
        cur=next((c for x,y,c in subs if x<=t<y),None)
        if cur:
            w=d.textlength(cur,font=F(20,False)); d.rectangle([640-w/2-12,678,640+w/2+12,714],fill=(0,0,0,190)); T(d,(640,696),cur,20,b=False)
        k=min(1,(t-a)/.4,(b-t)/.4)
        if k<1: im=Image.eval(im,lambda p:int(p*k))
        ff.stdin.write(im.tobytes())
    ff.stdin.close(); assert ff.wait()==0
    N=DUR*SR; tm=np.arange(N)/SR
    music=np.zeros(N)
    for k,ch in enumerate([(220,277,330),(196,247,294),(175,220,262),(196,247,330)]*6):
        a,b=k*8*SR,min(N,(k+1)*8*SR)
        if a>=N: break
        seg=tm[a:b]-tm[a]; env=np.minimum(1,np.minimum(seg/1.5,(8-seg)/1.5).clip(0))
        music[a:b]=sum(np.sin(2*np.pi*f/1*seg) for f in ch)*env*.018
    mix=music
    for (a,_),v in zip(SCENES,voices): s=int((a+.6)*SR); mix[s:s+len(v)]=mix[s:s+len(v)]*.5+v*.85
    on=red[(tm*FPS).astype(int)] & ((tm%.5)<.22)
    mix+=on*np.sin(2*np.pi*950*tm)*.07
    with wave.open(str(OUT/"a.wav"),"wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix.clip(-1,1)*32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",str(silent),"-i",str(OUT/"a.wav"),"-c:v","copy","-c:a","aac","-shortest",str(OUT/"VIGIL_demo.mp4")],check=True)
    silent.unlink(); (OUT/"a.wav").unlink()
    print("done; RED first at sim",round(TW,1))
if __name__=="__main__":
    if "--preview" in sys.argv:
        shots=dashboard_shots(S5)
        ims=[frame(i,u,shots)[0].resize((640,360)) for i,u in [(0,5),(1,16),(2,17),(3,21),(4,20),(5,15),(6,14),(7,5)]]
        sheet=Image.new("RGB",(1280,1440))
        for k,im in enumerate(ims): sheet.paste(im,((k%2)*640,(k//2)*360))
        sheet.save(OUT/"preview.png")
    else: main()
