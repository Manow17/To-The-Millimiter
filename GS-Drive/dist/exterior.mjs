// The Blender S140 exterior (export_car.py) for other drivers. Geometry loads once and is
// shared; each car gets its own paint and brake lamps. Vehicle frame: X forward, Y left, Z up.
export const PAINTS=[['Warm silver pearl',0xb4aea8],['Onyx',0x17181b],['Royal blue',0x223a6e],['Burgundy',0x5c1822],['Diamond white',0xeae8e2],['Jade',0x2f5c50],['Sunset',0xc4572c]]
const PAINT='01   Warm silver pearl',TAIL='Garnet tail lens'
const AXLES=[[1.29,.7675],[1.29,-.7675],[-1.49,.7575],[-1.49,-.7575]]
// Wheel wells: the decimated body has open arches you could see into the cabin through.
// A dark liner arcs over each tyre (radius .34), flaring from just clear of it inside to beyond the
// arch opening (up to .40) at the body skin, so it tucks behind the arch lip. A wall closes the inner side;
// the front ones leave room for the steered tyre.
// The body shell is open underneath: a dark floor just above the rocker bottom stops views through it.
const FLOOR={from:-2.1,to:1.95,half:.76,z:.21}
const WELL={radius:.365,flare:.43,edge:.405,outer:.865,low:.835,under:35,sill:.2,inner:{front:.49,rear:.61},from:-3,to:183}
function liner(T,inner,hub){
 const len=WELL.outer-inner,deg=Math.PI/180,span=(WELL.to-WELL.from)*deg
 const arch=new T.CylinderGeometry(WELL.flare,WELL.radius,len,28,4,true,Math.PI/2-WELL.to*deg,span).translate(0,inner+len/2,0)
 // Near hub height the body curves in below the arch: ease the flare down to just past the opening,
 // and pull the outer edge in behind the skin (about .85 there).
 const p=arch.attributes.position
 for(let i=0;i<p.count;i++){
  const x=p.getX(i),z=p.getZ(i),r=Math.hypot(x,z),a=Math.atan2(z,x)/deg,k=Math.min(1,(a-WELL.from)/30,(WELL.to-a)/30)
  const t=(r-WELL.radius)/(WELL.flare-WELL.radius),edge=WELL.radius+(WELL.edge-WELL.radius)*t
  const keep=(edge+(r-edge)*Math.max(0,k))/r;p.setX(i,x*keep);p.setZ(i,z*keep)
  const y=p.getY(i),tuck=(WELL.low-inner)/(WELL.outer-inner);p.setY(i,inner+(y-inner)*(tuck+(1-tuck)*Math.max(0,k)))
 }
 arch.computeVertexNormals()
 // The inner wall reaches below hub height, so nothing shows through under the car either.
 const wall=new T.CircleGeometry(WELL.flare,36,(WELL.from-WELL.under)*deg,span+2*WELL.under*deg).rotateX(Math.PI/2).translate(0,inner,0)
 // ...but never below the sill, where it would hang out under the body.
 const wp=wall.attributes.position;for(let i=0;i<wp.count;i++)wp.setZ(i,Math.max(wp.getZ(i),WELL.sill-hub))
 const g=new T.BufferGeometry(),parts=[arch,wall].map(p=>p.toNonIndexed())
 for(const k of ['position','normal'])g.setAttribute(k,new T.Float32BufferAttribute(parts.flatMap(p=>[...p.attributes[k].array]),3))
 return g
}

async function unpack(url){
 const [meta,res]=await Promise.all([fetch(url('car.json')).then(r=>r.json()),fetch(url('car.bin')).then(r=>r.arrayBuffer())])
 let bin=res;if(new Uint8Array(bin)[0]==31)bin=await new Response(new Blob([bin]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
 return {meta,bin}
}
function geometry(T,bin,n,ni,off){
 const ints=new Int16Array(bin,off,n*5),bytes=new Int8Array(bin,off,n*10),pos=new Float32Array(n*3),nor=new Float32Array(n*3)
 for(let i=0;i<n;i++)for(let j=0;j<3;j++){pos[i*3+j]=ints[i*5+j]/1e4;nor[i*3+j]=bytes[i*10+6+j]/127}
 const g=new T.BufferGeometry(),at=off+n*10
 g.setAttribute('position',new T.BufferAttribute(pos,3));g.setAttribute('normal',new T.BufferAttribute(nor,3))
 g.setIndex(new T.BufferAttribute(n>65535?new Uint32Array(bin.slice(at,at+ni*4)):new Uint16Array(bin,at,ni),1))
 g.computeBoundingSphere();return g
}
// Under the rocker panels the paint's arch lip sits 2-3 mm proud of the rocker edge and glints like a
// gap. Drop those paint triangles; the rocker covers the spot.
const LIP={reach:.44,top:.56,side:.7}
function trimLip(g,hub){
 const p=g.attributes.position,src=g.index.array,keep=[]
 for(let k=0;k<src.length;k+=3){
  let x=0,y=0,z=0;for(let j=0;j<3;j++){const i=src[k+j];x+=p.getX(i)/3;y+=p.getY(i)/3;z+=p.getZ(i)/3}
  const lip=Math.abs(y)>LIP.side&&z<LIP.top&&AXLES.some(([ax])=>Math.hypot(x-ax,z-hub)<LIP.reach)
  if(!lip)keep.push(src[k],src[k+1],src[k+2])
 }
 g.setIndex(keep)
}
// Bake the runway sky into a filtered cube map, so paint, chrome and glass reflect the real horizon.
function probe(T,renderer,sky){
 const target=new T.WebGLCubeRenderTarget(256),scene=new T.Scene(),dome=sky.clone()
 dome.position.set(0,0,0);scene.add(dome)
 new T.CubeCamera(1,4000,target).update(renderer,scene)
 const pmrem=new T.PMREMGenerator(renderer),env=pmrem.fromCubemap(target.texture).texture
 pmrem.dispose();target.dispose();return env
}

export async function loadExterior(T,url,renderer,sky){
 const {meta,bin}=await unpack(url),envMap=probe(T,renderer,sky)
 const shared={},parts={body:[],wheel:[]}
 for(const [name,d] of Object.entries(meta.materials)){
  const color=new T.Color().setRGB(...d.color,T.LinearSRGBColorSpace)
  shared[name]=new T.MeshStandardMaterial({color,metalness:d.metal,roughness:d.rough,envMap,envMapIntensity:1.1,
   ...(d.glass?{transparent:true,opacity:name.includes('glass')?.62:.35,depthWrite:false}:{})})
 }
 shared['Smoked green safety glass'].color.setRGB(.025,.05,.055)
 for(const [part,name,n,ni,off] of meta.parts){const g=geometry(T,bin,n,ni,off);if(part==='body'&&name===PAINT)trimLip(g,meta.hub[2]);parts[part].push([g,name])}
 const wells={front:liner(T,WELL.inner.front,meta.hub[2]),rear:liner(T,WELL.inner.rear,meta.hub[2]),
  // The shell is single-sided: shade its inside dark so a slit at a panel edge never shows the world through it.
  hollow:new T.MeshStandardMaterial({color:0x0b0c0d,roughness:.92,side:T.BackSide}),
  floor:new T.PlaneGeometry(FLOOR.to-FLOOR.from,2*FLOOR.half).translate((FLOOR.from+FLOOR.to)/2,0,FLOOR.z),material:new T.MeshStandardMaterial({color:0x0b0c0d,roughness:.92,side:T.DoubleSide})}
 return function build(paint){
  const car=new T.Group(),own={[PAINT]:shared[PAINT].clone(),[TAIL]:shared[TAIL].clone()}
  own[PAINT].color.set(paint);own[PAINT].metalness=.45;own[PAINT].roughness=.3
  own[TAIL].emissive.setHex(0xff1508)
  const mesh=(parent,[geo,name])=>{const m=new T.Mesh(geo,own[name]||shared[name]);m.castShadow=!shared[name].transparent;m.receiveShadow=true;parent.add(m)}
  parts.body.forEach(p=>mesh(car,p))
  for(const [geo,name] of parts.body)if(!shared[name].transparent)car.add(new T.Mesh(geo,wells.hollow))
  for(const [x,y] of AXLES){const well=new T.Mesh(x>0?wells.front:wells.rear,wells.material);well.position.set(x,0,meta.hub[2]);well.scale.y=Math.sign(y);well.receiveShadow=true;car.add(well)}
  car.add(new T.Mesh(wells.floor,wells.material))
  // Steer, then mirror the right-hand wheel export for the other side, then spin about the axle.
  const wheels=AXLES.map(([x,y])=>{
   const steer=new T.Group(),side=new T.Group(),spin=new T.Group()
   steer.position.set(x,y,meta.hub[2]);side.scale.y=Math.sign(y);car.add(steer);steer.add(side);side.add(spin)
   parts.wheel.forEach(p=>mesh(spin,p));return {steer,spin,front:x>0}
  })
  let roll=0
  return {car,
   pose(steer,speed,braking,dt){
    roll+=speed*dt/meta.hub[2]
    for(const w of wheels){w.spin.rotation.y=roll;w.steer.rotation.z=w.front?steer:0}
    own[TAIL].emissiveIntensity=braking?2.4:.18
   },
   dispose(){Object.values(own).forEach(m=>m.dispose())}}
 }
}

// A floating name tag, drawn only by the main camera (never in the mirrors, where it would read backwards).
export function tag(T,text,color){
 const c=document.createElement('canvas'),p=c.getContext('2d');c.width=512;c.height=128
 p.font='600 54px system-ui,sans-serif';const w=Math.min(492,p.measureText(text).width+76)
 p.fillStyle='rgba(12,15,17,.72)';p.beginPath();p.roundRect((512-w)/2,22,w,84,42);p.fill()
 p.fillStyle='#'+color.toString(16).padStart(6,'0');p.beginPath();p.arc((512-w)/2+38,64,12,0,7);p.fill()
 p.fillStyle='#f2f2ee';p.textAlign='center';p.textBaseline='middle';p.fillText(text,256+14,66,w-80)
 const map=new T.CanvasTexture(c);map.colorSpace=T.SRGBColorSpace
 const s=new T.Sprite(new T.SpriteMaterial({map,depthWrite:false,fog:false}));s.scale.set(2.4,.6,1);s.position.z=2.05;s.layers.set(3)
 return s
}
