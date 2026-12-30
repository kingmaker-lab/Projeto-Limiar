// Node 24+. Pure projection test, without browser, rasterization or GPU time.
const assert = require('node:assert/strict')
const {makeCloud} = require('./orbits.js')

for (const n of [1560,3456]) {
  const cloud = makeCloud(n)
  const frame = dt => cloud.project(.8,dt,0,0,.5,false)
  let last
  for (const id of [0,1,2,3,4,5,6,7,4,3,0]) {
    cloud.select(id,false)
    const first=frame(0)
    if(last) assert(first.every((x,j)=>Math.abs(x-last[j])<1e-6),
      'Discontinuity during a change of target')
    last=frame(.07).slice()
    assert(last.every(Number.isFinite))
  }
  // Keep the formations in frame at the maximum zoom and pointer extremes.
  for(let id=0;id<8;id++){
    cloud.select(id,true)
    for(let t=0;t<60;t+=1.25)for(const x of [-.5,0,.5])for(const y of [-.5,0,.5]){
      const points=cloud.project(t,.033,x,y,1,true)
      for(let k=0;k<points.length;k+=3){
        assert(points[k]>=0&&points[k]<=.992&&points[k+1]>=0&&points[k+1]<=.992,
          'Out of bounds in formation '+id)
      }
    }
  }
  const timings=[]
  for(let id=0;id<8;id++){
    cloud.select(id,false)
    for(let j=0;j<80;j++){
      const start=performance.now()
      const points=cloud.project(j*.033,.033,0,0,.5,false)
      timings.push(performance.now()-start)
      assert.equal(points.length,n*3)
      assert(points.every(Number.isFinite))
    }
  }
  timings.sort((a,b)=>a-b)
  console.log(n,'points, 640 projections, p50/p95 (ms)',timings[319].toFixed(3),timings[607].toFixed(3))
}
