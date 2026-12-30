import React,{useEffect,useRef} from 'react'
import * as T from 'three'
const tau=Math.PI*2,{sin,cos}=Math
function solar(c){
 const n=c.width=c.height=640,g=c.getContext('2d'),im=g.createImageData(n,n)
 let seed=8;const rand=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296)
 const a=Float32Array.from({length:65536},rand),at=(x,y)=>a[(x&255)+256*(y&255)]
 function noise(x,y){
 let i=Math.floor(x),j=Math.floor(y);x-=i;y-=j;x*=x*(3-2*x);y*=y*(3-2*y)
 return (at(i,j)*(1-x)+at(i+1,j)*x)*(1-y)+(at(i,j+1)*(1-x)+at(i+1,j+1)*x)*y}
 for(let i=0;i<n*n;i++){
 let x=i%n/n*12,y=i/n/n*12,u=x+noise(x,y)*.7,v=y+noise(y,x)*.7
 let f=noise(u,v)*.34+noise(u*3,v*3)*.24+noise(u*9,v*9)*.18+noise(u*23,v*23)*.15+rand()*.09
 let h=Math.max(0,(f-.22)*2.1)
 im.data.set([125+h*192,15+145*h*h,4+68*h**4,255],4*i)
 }g.putImageData(im,0,0)
}
export function Star({lite}){
 const ref=useRef()
 useEffect(()=>{
 let el=ref.current,tex=document.createElement('canvas');solar(tex);el.append(tex)
 let stop=()=>{}
 if(!lite)try{
 const r=new T.WebGLRenderer({alpha:true,antialias:true}),scene=new T.Scene(),cam=new T.PerspectiveCamera(32,1,.1,20)
 cam.position.z=3.65;r.setSize(navigator.hardwareConcurrency<=4?440:800,navigator.hardwareConcurrency<=4?440:800,false)
 const map=new T.CanvasTexture(tex);map.colorSpace=T.SRGBColorSpace;map.wrapS=T.RepeatWrapping;map.repeat.x=2
 const sun=new T.Mesh(new T.SphereGeometry(1,80,48),new T.MeshBasicMaterial({map}));scene.add(sun)
 let frame,last=-100
 function tick(t){frame=requestAnimationFrame(tick);if(t-last<45||scrollY>innerHeight)return;last=t;sun.rotation.y=t*.000032+scrollY*.001;sun.rotation.z=.36;r.render(scene,cam)}
 tick(0);el.replaceChildren(r.domElement)
 stop=()=>{cancelAnimationFrame(frame);map.dispose();sun.geometry.dispose();sun.material.dispose();r.dispose()}
 }catch{}
 return ()=>{stop();el.replaceChildren()}
 },[lite])
 return <div className="system"><div className="orbit"/><div className="corona"/><div className="star" ref={ref}/><i/><i/><i/></div>
}
export function Shape({id,lite}){
 const ref=useRef()
 useEffect(()=>{
 const c=ref.current,g=c.getContext('2d'),n=lite?1400:3200
 let frame,last=-90,px=0,py=0
 c.onpointermove=e=>{px=e.offsetX/c.clientWidth-.5;py=e.offsetY/c.clientHeight-.5;if(lite)draw(0)}
 function draw(ms){
 if(!lite)frame=requestAnimationFrame(draw)
 if(ms&&(scrollY<innerHeight*.2||scrollY>innerHeight*9.2))return; if(ms-last< forty()&&ms)return
 last=ms
 let t=lite?.65:ms*.00045,rot=t*.55+px*2+scrollY*.0009,tilt=.36+py
 g.clearRect(0,0,700,700);g.fillStyle=getComputedStyle(c).color
 for(let i=0;i<n;i++){
 let a=i/n*tau,b=i*2.39996,x=0,y=0,z=0,w=0,r=0
 switch(id){
 case 0:r=1+.13*cos(b);x=r*cos(3*a);y=r*sin(3*a);z=.13*sin(b);if(i%3===1)[x,z]=[z,x];if(i%3===2)[y,z]=[z,y];break
 case 1:r=Math.sqrt(i/n);x=.82*r*cos(b)*(1-.25*r*sin(b));y=r*sin(b)+.3*Math.abs(x)**2;z=.6*(1-r*r)+.06*sin(18*r-t*5);break
 case 2:x=cos(5*a+t);y=sin(4*a);z=.7*sin(3*a+t);break
 case 3:r=.85+.26*cos(3*a+t)+.06*sin(b);x=r*cos(2*a);y=r*sin(2*a);z=.48*sin(3*a+t)+.09*cos(b);break
 case 4:{let k=i%7/7*tau,u=(i*7/n)%1,s=(i%2)?.68:1;r=s*(1-u)+u*(s===1?0:1);x=r*cos(k);z=r*sin(k);y=s===1?u*1.25-.4:-.85+.45*u;break}
 case 5:{let v=[0,1,2,3].map(j=>j===i%4?2*i/n-1:((i>>j+2)&1?1:-1));[x,y,z,w]=v;[x,w]=[x*cos(t)-w*sin(t),w*cos(t)+x*sin(t)];r=1.85/(3.8-w);x*=r;y*=r;z*=r;break}
 case 6:x=2*i/n-1;y=.45*sin(4*Math.abs(x)-t*3)+.53*Math.abs(x);z=.47*sin(b)*(1-Math.abs(x))+.25*sin(x*7+t);break
 case 7:r=Math.sqrt(i/n);x=r*cos(b+t);z=r*sin(b+t);y=.85*Math.sin(2*b+2*t)*r+.22*sin(12*r-t*4);break
 }
 let h=x*cos(rot)+z*sin(rot),d=z*cos(rot)-x*sin(rot),v=y*cos(tilt)-d*sin(tilt),depth=d*cos(tilt)+y*sin(tilt),k=225/(1-.16*depth)
 g.globalAlpha=Math.max(.12,Math.min(1,.56+.37*depth));g.fillRect(350+k*h,350+k*v,2.5+depth,2.5+depth)
 }
 }
 function forty(){return navigator.hardwareConcurrency<=4?65:40}
 draw(0);return()=>{cancelAnimationFrame(frame);c.onpointermove=null}
 },[id,lite])
 return <canvas ref={ref} width="700" height="700" aria-hidden="true"/>
}
