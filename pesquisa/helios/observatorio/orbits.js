// All eight surfaces share stable particle IDs. Compute their coordinates once,
// then blend positions, rather than evaluating every curve on every frame.
const {PI, sin, cos, sqrt, abs} = Math
const TAU = 2*PI
const frac = x => x-Math.floor(x)
const lerp = (a,b,t) => a+(b-a)*t
const golden = .61803398875

export function formation(id, count){
  const result=new Float32Array(count*4)
  for(let i=0;i<count;i++){
    const u=(i+.5)/count, v=frac(i*golden), a=TAU*u, b=TAU*v
    let x=0,y=0,z=0,w=0
    switch(id){
      case 0:{ // Three interlocked rings
        const r=.73+.094*cos(b), j=i%3, spin=j*TAU/3
        const p=.34+r*cos(a), q=r*sin(a), h=.094*sin(b)
        x=p*cos(spin)-(.87*q-.49*h)*sin(spin)
        y=p*sin(spin)+(.87*q-.49*h)*cos(spin)
        z=.49*q+.87*h
        break
      }
      case 1:{ // Embossed shield with a centre ridge
        const side=i%2?1:-1, s=i%5===0?1:v
        x=side*s*.91*sqrt(1-u**3)
        y=2*u-1+.29*abs(x)*(1-u)-.26*u*abs(x)
        z=.36*(1-abs(x))*(1-u*u)-.07
        if(i%8===0){x=side*v*.91;y=-1+.29*abs(x);z=.36*(1-abs(x))-.07}
        if(i%9===0){x=0;y=u*2-1;z=.36*(1-u*u)-.07}
        break
      }
      case 2:{ // Braided harmonic curves
        const twist=(i%3)*TAU/3
        x=cos(a*3+.33)+.055*cos(b);y=.8*sin(a*2+twist)+.055*sin(b)
        z=.54*sin(a*3+twist)
        x*=.91;y*=.91;z*=.91
        break
      }
      case 3:{
        const radius=.75+.31*cos(3*a)+.11*cos(b)
        x=radius*cos(2*a);y=radius*sin(2*a);z=.51*sin(3*a)+.11*sin(b)
        break
      }
      case 4:{ // Faceted gemstone
        const step=TAU/9, k=(i%9)*step, j=(i>>3)%6
        const p=[.63*cos(k),-.68,.63*sin(k)], q=[cos(k+step/2),-.2,sin(k+step/2)]
        const s=[cos(k-step/2),-.2,sin(k-step/2)], tip=[0,1,0]
        const [from,to]=[[p,q],[p,s],[q,tip],[q,s],[p,[.63*cos(k+step),-.68,.63*sin(k)]],[s,tip]][j]
        x=lerp(from[0],to[0],u); y=lerp(from[1],to[1],u); z=lerp(from[2],to[2],u)
        break
      }
      case 5:{ // The 32 edges of a tesseract
        const k=i%4
        const coord=j=>j===k?2*u-1:((i>>(j+2))&1?1:-1)
        x=coord(0);y=coord(1);z=coord(2);w=coord(3)
        break
      }
      case 6:{
        const r=i%2?1:-1, layer=Math.round(v*21)/21
        x=r*(1.035*u-.10*sin(u*PI)*layer)
        y=.27-.86*u*u-.19*sin(u*PI*2)+.75*layer*(1-u**3)
        z=.34*sin(u*PI*2+layer*1.5)
        break
      }
      case 7:{
        const page=(i%9)/8
        x=(i%2?1:-1)*u*(.81+.18*page)
        y=.91*v-.21-page*.22-(.16+page*.34)*sin(u*2.4)+u*.16
        z=.34*(1-v)+page*.38*u-.26
        break
      }
    }
    const offset=i*4
    result[offset]=x; result[offset+1]=y; result[offset+2]=z; result[offset+3]=w
  }
  return result
}

// Re-target from the visible pose, even when a second selection interrupts a morph.
export function makeCloud(count){
  const models = new Map()
  const start=new Float32Array(count*3), live=new Float32Array(count*3)
  const projection=new Float32Array(count*3)
  let goal, index=-1, transition=1, progress=1, pulse=0, residual=0
  function select(id,instant){
    if(index===id)return
    if(!models.has(id))models.set(id,formation(id,count))
    goal=models.get(id)
    start.set(live)
    residual=pulse
    progress=instant||index===-1?1:0
    index=id
  }
  function project(t,dt,px,py,scale,quiet){
    progress=quiet?1:Math.min(1,progress+dt/.64)
    transition=progress*progress*(3-2*progress)
    pulse=lerp(residual,sin(transition*PI),Math.min(1,transition*3))
    const rot=.42*sin(t*.36)+.67*px+.28*pulse
    const tilt=-.20+.17*cos(t*.42)+.51*py
    const cw=cos(t*.58),sw=sin(t*.58)
    const cr=cos(rot),sr=sin(rot),ct=cos(tilt),st=sin(tilt)
    const radius=(.345+.032*scale)*(1-.16*pulse)
    for(let i=0,j=0;i<count*4;i+=4,j+=3){
      let x=goal[i],y=goal[i+1],z=goal[i+2]
      if(index===5){
        const d=1.92/(3.9-(goal[i+3]*cw+x*sw))
        x=(x*cw-goal[i+3]*sw)*d;y*=d;z*=d
      }
      if(index===6)y+=.3*x*x*sin(t*1.8)
      if(index===7)y+=.09*x*x*sin(t*1.8+z*8)
      live[j]=x=lerp(start[j],x,transition)
      live[j+1]=y=lerp(start[j+1],y,transition)
      live[j+2]=z=lerp(start[j+2],z,transition)
      const h=x*cr+z*sr,depth=z*cr-x*sr,d=depth*ct+y*st
      const k=radius/(1-.19*d)
      projection[j]=.5+k*h
      projection[j+1]=.5+k*(y*ct-depth*st)
      projection[j+2]=d
    }
    return projection
  }
  return {select, project}
}
