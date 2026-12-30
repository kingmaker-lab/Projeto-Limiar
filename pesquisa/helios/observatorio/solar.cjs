// Precompute solar radiance, prominences and the star field at build time.
// Indexed PNGs keep shader and non-WebGL versions on the same colour scale.
const {writeFileSync, mkdirSync} = require('node:fs')
const {deflateSync, crc32} = require('node:zlib')
const out = process.argv[2] || 'dist'
mkdirSync(out, {recursive:true})
const {sin,cos,PI,exp,sqrt,floor,abs,pow,max,min} = Math
const clamp = x => max(0,min(1,x))
const byte = n => Math.round(clamp(n)*255)
const word = n => {const b=Buffer.alloc(4); b.writeUInt32BE(n);return b}
function chunk(id,data) {
  const body=Buffer.concat([Buffer.from(id),data])
  return Buffer.concat([word(data.length),body,word(crc32(body))])
}
function image(file,w,h,colors,pixel,alpha) {
  const pixels=Buffer.alloc((w+1)*h)
  for(let y=0;y<h;y++)for(let x=0;x<w;x++) pixels[y*(w+1)+x+1]=byte(pixel((x+.5)/w,(y+.5)/h,x+y*w))
  const palette=Buffer.from(Array.from({length:256},(_,i)=>colors(i/255).map(byte)).flat())
  writeFileSync(out+'/'+file+'.png',Buffer.concat([
    Buffer.from('89504e470d0a1a0a','hex'),
    chunk('IHDR',Buffer.concat([word(w),word(h),Buffer.from([8,3,0,0,0])])),
    chunk('PLTE',palette),...(alpha ? [chunk('tRNS',Buffer.from(Array.from({length:256},(_,i)=>byte(alpha(i/255)))))] : []),chunk('IDAT',deflateSync(pixels,{level:7})),chunk('IEND',Buffer.alloc(0))
  ]))
}
let seed=2027
function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
const table=Float32Array.from({length:1<<16},rand)
const at=(x,y,z)=>table[(x+227*y+2897*z)&65535]
function plane(i,j,k,x,y){
  return (at(i,j,k)*(1-x)+at(i+1,j,k)*x)*(1-y)+(at(i,j+1,k)*(1-x)+at(i+1,j+1,k)*x)*y
}
function noise(x,y,z){
  const i=floor(x),j=floor(y),k=floor(z)
  x-=i;y-=j;z-=k
  x*=x*(3-2*x); y*=y*(3-2*y);z*=z*(3-2*z)
  return plane(i,j,k,x,y)*(1-z)+plane(i,j,k+1,x,y)*z
}
function sun(x,y,z){
  const field=f=>noise(x*f,y*f,z*f)
  const a=field(2.9), b=field(8), c=field(21)
  const u=x+.62*a+.088*b+.024*c, v=y+.4*noise(y*4,z*4,x*4)+.078*c, w=z+.18*b+.054*c
  const cloud=f=>noise(u*f,v*f,w*f)
  const d=cloud(4),e=cloud(9),f=cloud(31),grain=cloud(90),fine=field(260)
  const ribbons=pow(1-abs(2*cloud(13)-1),7)
  const spots=clamp((.18-d*.62-e*.23-f*.15)*6)
  return .49+.31*(a-.5)+.31*(d-.5)+.24*(e-.5)+.23*(f-.5)+.21*(grain-.5)+.20*(fine-.5)+.14*ribbons-.45*spots
}
const amber=t=>[t*1.64+.26, t*t*1.18+t*.36, pow(t,3.5)*1.25+.025*t]
image('photosphere',1280,640,amber,(u,v)=>{
 const theta=u*PI*2,lat=v*PI
 return sun(-cos(theta)*sin(lat),cos(lat),sin(theta)*sin(lat))
})
image('disc',560,560,amber,(u,v)=>{
  const x=2*u-1,y=1-2*v
  return x*x+y*y>1.005?0:sun(x,y,sqrt(max(0,1-x*x-y*y)))
})
// The inner edge of the corona is at 1/3 of the image width.
const n=1024,plasma=new Float32Array(n*n)
function draw(x,y,b){
  let i=floor((x/3+.5)*n),j=floor((y/3+.5)*n)
  if(i>=0&&j>=0&&i<n&&j<n)plasma[i+n*j]+=b
}
for(const [angle,size,span] of [[-.48,.17,.18],[.2,.08,.11],[.9,.12,.14],[-2.46,.13,.18],[2.8,.19,.17],[-1.36,.085,.12],[1.84,.072,.10]]){
 for(let k=0;k<220;k++){
   const shift=(rand()-.5)*.045, h=size*(.42+.55*rand()),freq=rand()*6
   for(let i=0;i<=210;i++){
     const t=i/210,a=angle+span*(t-.5)+.038*sin(PI*2*t)+shift+.007*sin(t*22+freq)
     const r=1+h*sin(PI*t)+.006*sin(t*28+freq)
     draw(r*cos(a),r*sin(a),.016*rand())
   }
 }
}
// Encode the intensity as alpha so the empty parts never cover the sky.
const opacity=t=>clamp(t*1.6)
image('corona',n,n,t=>[1,.65*t**1.6/(opacity(t)||1),.27*t**3/(opacity(t)||1)],(u,v,i)=>{
 const x=3*(u-.5),y=3*(v-.5),r=Math.hypot(x,y),d=r-1
 if(d<-.015||d>=.49)return 0
 const a=Math.atan2(y,x)+.2*d, k=noise(x*16,y*16,4)
 const beam=noise(cos(a)*205,sin(a)*205,d*4)
 const heat=exp(-max(0,d)*(17+19*k))*(.22+.77*noise(x*49,y*49,1))
 return (heat+plasma[i]+exp(-d*9)*(.035+.37*beam**5)+.45*exp(-d*105))*clamp((.48-d)*7)
},opacity)
const sky=new Float32Array(1280*800)
for(let i=0;i<3800;i++){
 const x=floor(rand()*1280),y=floor(rand()*800),m=rand()**7
 const b=(.05+.9*m)*(.35+rand()*.65)
 sky[x+y*1280]=b
 if(m>.92)for(let j=1;j<6;j++){
   for(const step of [-1,1,1280,-1280])sky[x+y*1280+step*j]+=b*.28/j
 }
}
image('sky',1280,800,t=>[t*.88,t*.94,t],(x,y,i)=>sky[i])

