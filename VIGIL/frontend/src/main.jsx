import React,{useEffect,useRef,useState} from 'react'
import {createRoot} from 'react-dom/client'
import './style.css'
const API='http://localhost:8000'
function App(){
  const [s,set]=useState(null),[err,setErr]=useState(''),[sound,setSound]=useState(false),[now,setNow]=useState(new Date())
  const audio=useRef()
  useEffect(()=>{let ws,t,dead=false
    const go=()=>{ws=new WebSocket('ws://localhost:8000/ws');ws.onmessage=e=>set(JSON.parse(e.data))
      ws.onclose=()=>{set(null);if(!dead)t=setTimeout(go,1500)}};go()
    const c=setInterval(()=>setNow(new Date()),1000)
    return()=>{dead=true;clearTimeout(t);clearInterval(c);ws.close()}},[])
  const level=s?.hardware.level||'GREEN'
  const alarm=s?.hardware.alarm_id||0, played=useRef(0)
  useEffect(()=>{if(alarm<=played.current){played.current=alarm;return}played.current=alarm
    if(!sound)return; const a=audio.current
    for(let i=0;i<3;i++){const o=a.createOscillator(),g=a.createGain();o.frequency.value=950;g.gain.value=.15;o.connect(g).connect(a.destination);o.start(a.currentTime+i*.4);o.stop(a.currentTime+i*.4+.25)}},[alarm,sound])
  async function call(path,opt){setErr('');try{const r=await fetch(API+path,{method:'POST',...opt});if(!r.ok)throw Error((await r.json()).detail);return true}catch(e){setErr(e.message)}}
  async function upload(e){const f=e.target.files[0];if(!f)return;const body=new FormData();body.append('file',f);if(await call('/api/upload',{body}))await call('/api/start?source=upload');e.target.value=''}
  const count=c=>s?.objects.filter(o=>o.cls===c).length??0, tot=s?.totals||{}
  const bars=[['Pedestrians tracked',tot.pedestrians],['Motorcycles tracked',tot.motorcycles],['Caution events',tot.caution],['High-risk events',tot.high]]
  const max=Math.max(1,...bars.map(b=>b[1]||0))
  return <main className={s?level:'OFFLINE'}>
    <header><h1>VIGIL</h1><span>{s?'System online':'Backend offline'}</span><span>Camera: {s?.camera||'unknown'}</span><time>{now.toLocaleString()}</time></header>
    <div className="board"><strong>{s?s.hardware.led:'NO SIGNAL'}</strong><small>Simulated roadside LED. Buzzer: {s?.hardware.buzzer||'unknown'}</small></div>
    <nav>
      <label className="btn">Upload video<input type="file" accept="video/*" onChange={upload}/></label>
      {[['webcam','Start webcam'],['demo_normal','Demo: normal'],['demo_caution','Demo: caution'],['demo_high','Demo: high risk']].map(([k,n])=><button key={k} onClick={()=>call('/api/start?source='+k)}>{n}</button>)}
      <button onClick={()=>call('/api/stop')}>Stop</button>
      <button onClick={async()=>{audio.current||=new AudioContext();await audio.current.resume();setSound(!sound)}}>{sound?'Mute alarm':'Enable alarm sound'}</button>
    </nav>
    {(err||s?.error)&&<p role="alert">{err||s.error}</p>}
    <div className="grid">
      <section className="video">{s?.running?<img key={s.source} src={API+'/video?s='+s.source} alt="Live processed video"/>:<p>Upload a video, start the webcam or run a demo.</p>}
        <p>{s?.running?(s.simulated?'Simulated demo running':'AI processing'):'Idle'}</p></section>
      <section><h2>Risk: {s?.risk.level||'unknown'}</h2><p className="score">{s?.risk.score??'–'}<small>/100 heuristic score</small></p>
        <p>Pedestrians now: {count('pedestrian')}<br/>Motorcycles now: {count('motorcycle')}</p>
        <p>Latency: {s?.latency_ms??'–'} ms, frame {s?.frame??'–'}. Score is a fixed value per level, not a probability.</p><ul>{s?.risk.situations.map((x,i)=><li key={i}>{x}</li>)}</ul></section>
      <section><h2>Session totals</h2>{bars.map(([n,v])=><div key={n}>{n}: {v||0}<i style={{width:(v||0)/max*100+'%'}}/></div>)}</section>
      <section className="video"><h2>Event history</h2><table><thead><tr><th>Time</th><th>Event</th><th>Risk</th><th>Warning</th></tr></thead>
        <tbody>{s?.events.map((e,i)=><tr key={i}><td>{e.time}</td><td>{e.type}{e.reason&&': '+e.reason}{e.simulated&&' (simulated)'}</td><td>{e.level}</td><td>{e.warning}</td></tr>)}</tbody></table></section>
    </div></main>
}
createRoot(document.getElementById('root')).render(<App/>)
