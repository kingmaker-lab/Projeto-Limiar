import {WebGLRenderer,Scene,OrthographicCamera,Mesh,MeshBasicMaterial,
        TextureLoader,SRGBColorSpace,SphereGeometry,RepeatWrapping} from 'three'

export async function makeSun(canvas,small){
  const map=await new TextureLoader().loadAsync('/photosphere.png')
  if(!canvas.isConnected){map.dispose();return}
  map.colorSpace=SRGBColorSpace
  map.wrapS=RepeatWrapping
  const r=new WebGLRenderer({canvas,alpha:false,antialias:false,powerPreference:'low-power'})
  const cam=new OrthographicCamera(-.997,.997,.997,-.997,.1,9)
  cam.position.z=3
  const scene=new Scene()
  const sun=new Mesh(new SphereGeometry(1,80,48),new MeshBasicMaterial({map}))
  scene.add(sun)
  return {
    resize(w){const size=Math.max(192,Math.min(small?448:820,Math.ceil(w*Math.min(1.5,devicePixelRatio))))
      if(canvas.width!==size)r.setSize(size,size,false)},
    draw(t,x,y){
      sun.rotation.y=t*.038+x*.18
      sun.rotation.x=y*.14
      sun.rotation.z=.045*Math.sin(.13*t)
      r.render(scene,cam)
    },
    dispose(){map.dispose();sun.geometry.dispose();sun.material.dispose();r.dispose()}
  }
}
