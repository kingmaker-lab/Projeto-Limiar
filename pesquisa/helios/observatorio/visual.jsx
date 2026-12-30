import React,{useEffect,useRef} from 'react'
import {makeCloud} from './orbits'

const lowPower=()=> (navigator.hardwareConcurrency||4)<=2 || (navigator.deviceMemory||8)<=4

// One clock per visible scene. A paused, hidden or offscreen scene schedules no frames.
function clock(element,state,frame,resize){
  let raf=0,last=null,visible=false,dirty=true,time=0,x=0,y=0,tx=0,ty=0,load=0
  const fps=lowPower()?30:60
  function schedule(){
    if(!raf&&visible&&!document.hidden&&(dirty||!state.current.lite))raf=requestAnimationFrame(update)
  }
  function update(now){
    raf=0
    const still=state.current.lite
    const delay=1000/(load>5?24:fps)
    if(last!==null&&!dirty&&now-last<delay-1){schedule();return}
    const dt=last===null?0:Math.min(.075,Math.max(0,now-last)*.001)
    last=now;dirty=false
    if(!still)time+=dt
    const mix=1-Math.exp(-dt*6.2)
    x+=(tx-x)*mix;y+=(ty-y)*mix
    const begin=performance.now()
    frame(time,dt,still?0:x,still?0:y)
    load=Math.min(12,Math.max(0,load+(performance.now()-begin>12?1:-.03)))
    schedule()
  }
  function wake(){dirty=true;schedule()}
  function changed(){
    if(!visible||document.hidden){cancelAnimationFrame(raf);raf=0;last=null}
    element.classList.toggle('sleep',!visible||document.hidden)
    wake()
  }
  const io=new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;changed()})
  const ro=new ResizeObserver(()=>{resize();wake()})
  function move(e){
    if(e.pointerType==='touch'||state.current.lite)return
    const box=element.getBoundingClientRect()
    tx=(e.clientX-box.left)/box.width-.5;ty=(e.clientY-box.top)/box.height-.5
  }
  function leave(){tx=ty=0}
  io.observe(element);ro.observe(element)
  element.addEventListener('pointermove',move,{passive:true})
  element.addEventListener('pointerleave',leave)
  document.addEventListener('visibilitychange',changed)
  state.current.wake=wake
  return ()=>{
    io.disconnect();ro.disconnect();cancelAnimationFrame(raf)
    element.removeEventListener('pointermove',move)
    element.removeEventListener('pointerleave',leave)
    document.removeEventListener('visibilitychange',changed)
    state.current.wake=null
  }
}

export function Star({lite,names,select}){
  const ref=useRef(),canvas=useRef(),state=useRef({lite})
  useEffect(()=>{
    const element=ref.current, surface=canvas.current
    let sun,disposed=false,loading=false
    function size(){sun?.resize(surface.clientWidth)}
    function fallback(){surface.classList.remove('ready')}
    function load(){
      loading=true
      import('./star').then(m=>m.makeSun(surface,lowPower())).then(obj=>{
        if(disposed){obj?.dispose();return}
        sun=obj;size();state.current.wake?.()
      }).catch(()=>{state.current.lite=true;fallback()})
    }
    function draw(time,dt,x,y){
      if(!sun){
        if(!state.current.lite&&!loading)load()
        return
      }
      sun.draw(time,x,y)
      if(!surface.classList.contains('ready'))surface.classList.add('ready')
    }
    surface.addEventListener('webglcontextlost',fallback)
    const stop=clock(element,state,draw,size)
    return ()=>{disposed=true;stop();surface.removeEventListener('webglcontextlost',fallback);sun?.dispose()}
  },[])
  useEffect(()=>{state.current.lite=lite;state.current.wake?.()},[lite])
  return <div ref={ref} className="system" role="group" aria-label="Órbitas das oito frentes">
    <div className="ecliptic"/>
    <div className="corona"/>
    <div className="star"><canvas ref={canvas} aria-hidden="true"/></div>
    <svg className="graticule" viewBox="-250 -250 500 500" aria-hidden="true" fill="none">
      <circle r="233" strokeDasharray=".55 4.33" strokeWidth="4" opacity=".57"/>
      <circle r="223" strokeWidth=".55" opacity=".45"/>
      <circle r="213" strokeWidth=".7" opacity=".52"/>
      <circle r="185" strokeWidth=".45" strokeDasharray="1 4" opacity=".7"/>
      <path d="M-249 0h35M214 0h35M0 -249v34M0 214v35" strokeWidth=".65"/>
      <circle className="track" r="222" strokeWidth="1.4" pathLength="360" strokeDasharray="17 64 3 96"/>
    </svg>
    <div className="sweep"><i/></div>
    {names.map((name,i)=>{
      const angle=(i-1.5)*Math.PI/4, x=Math.cos(angle), y=Math.sin(angle)
      return <button key={name} className="node" aria-label={'Explorar '+name}
        style={{left:(50+42.6*x)+'%',top:(50+42.6*y)+'%','--x':(x*23)+'px','--y':(y*23)+'px'}}
        onClick={()=>select(i)}><span>0{i+1}</span><b>{name}</b></button>
    })}
  </div>
}

export function Shape({id,lite,color,scale}){
  const ref=useRef(),state=useRef({id,lite,color,scale})
  useEffect(()=>{
    const canvas=ref.current,ctx=canvas.getContext('2d')
    const small=lowPower(),count=small?1560:3456
    const cloud=makeCloud(count)
    let size=0,zoom=.5,previousId=-1,from,to,hue,mix=1
    function resize(){
      size=Math.max(160,Math.min(small?510:820,Math.round(canvas.clientWidth*Math.min(1.6,devicePixelRatio))))
      if(canvas.width!==size)canvas.width=canvas.height=size
    }
    function draw(t,dt,x,y){
      const {id,lite,color,scale}=state.current
      cloud.select(id,lite)
      zoom+=(scale-zoom)*(lite?1:1-Math.exp(-dt*9))
      const points=cloud.project(t,dt,x,y,zoom,lite)
      ctx.clearRect(0,0,size,size)
      if(previousId!==id){
        previousId=id
        to=color.slice(1).match(/../g).map(hex=>parseInt(hex,16))
        from=hue||to
        mix=hue?0:1
      }
      mix=lite?1:Math.min(1,mix+dt/.5)
      hue=mix===1?to:to.map((v,i)=>Math.round(from[i]+mix*(v-from[i])))
      ctx.fillStyle=mix===1?color:'rgb('+hue.join(',')+')'
      const width=Math.max(1.2,size*(small?.0041:.0034))
      // Keep the inner loop free of geometry allocation, DOM lookups and trigonometry.
      for(let j=0;j<points.length;j+=3){
        const d=points[j+2],r=Math.max(1,width*(.94+.49*d))
        ctx.globalAlpha=Math.max(.15,Math.min(1,.66+.48*d))
        ctx.fillRect(Math.round(points[j]*size),Math.round(points[j+1]*size),r,r)
      }
      ctx.fillStyle='#fff'
      ctx.globalAlpha=.88
      for(let j=0;j<points.length;j+=93)ctx.fillRect(points[j]*size,points[j+1]*size,width,width)
    }
    resize()
    return clock(canvas,state,draw,resize)
  },[])
  useEffect(()=>{Object.assign(state.current,{id,lite,color,scale});state.current.wake?.()},[id,lite,color,scale])
  return <canvas ref={ref} width="500" height="500" aria-hidden="true"/>
}
