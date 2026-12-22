// The Blender S140 exterior (export_car.py) for other drivers. Geometry loads once and is
// shared; each car gets its own paint and brake lamps. Vehicle frame: X forward, Y left, Z up.
import {get} from './files.mjs?v=1'
import {refine} from './dents.mjs?v=12'
import {bentWheel} from './crash.mjs?v=3'
export const PAINTS=[['Warm silver pearl',0xb4aea8],['Onyx',0x17181b],['Royal blue',0x223a6e],['Burgundy',0x5c1822],['Diamond white',0xeae8e2],['Jade',0x2f5c50],['Sunset',0xc4572c]]
const PAINT='01   Warm silver pearl',TAIL='Garnet tail lens',GLASS='Smoked green safety glass',HEIGHT=1.45
// How each material breaks: the outer skin folds finely, lamps burst, and what is inside the cabin stays under the skin.
const BIG=new Set([PAINT,'02   Quartz rocker panels'])
const CABIN=new Set(['Upper dashboard','Sandstone leather','Walnut','Seat piping']),LAMP=new Set(['Fluted aluminised reflector','Amber prism','Optical polycarbonate',TAIL,'Reflector red'])
const AXLES=[[1.29,.7675],[1.29,-.7675],[-1.49,.7575],[-1.49,-.7575]]
// Wheel wells: the decimated body has open arches you could see into the cabin through.
// A dark liner arcs over each tyre (radius .34), flaring from just clear of it inside to beyond the
// arch opening (up to .40) at the body skin, so it tucks behind the arch lip. A wall closes the inner side;
// the front ones leave room for the steered tyre.
// Suspension for the model: each wheel rides up (into the arch) or hangs down to meet the road, and
// whatever still reaches below the road is pressed flat into a contact patch instead of sinking through.
export const TRAVEL={bump:.045,droop:.07,settle:14}
// Past that travel the body rides up instead: heave, pitch and roll that just clear each wheel's excess.
// excess: [front left, front right, rear left, rear right] in metres; returns [heave, slope along x, slope along y].
export function ride([fl,fr,rl,rr]){
 const [[xf,yf],,[xr,yr]]=AXLES,roll=((fl-fr)/(2*yf)+(rl-rr)/(2*yr))/2
 const front=Math.max(fl-roll*yf,fr+roll*yf),rear=Math.max(rl-roll*yr,rr+roll*yr),pitch=(front-rear)/(xf-xr)
 return [front-pitch*xf,pitch,roll]
}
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

// A well in the car's own frame, so it bends with the wing around it.
function arch(T,g,x,y,hub){
 g.scale(1,Math.sign(y),1).translate(x,0,hub);const n=g.attributes.position.count;g.setIndex(Array.from({length:n},(_,i)=>i));return g
}
// The bonnet and wings of the paintwork on their own.
function ahead(T,g){
 const p=g.attributes.position,i=g.index.array,keep=[];for(let k=0;k<i.length;k+=3)if([0,1,2].every(j=>p.getX(i[k+j])>.92&&p.getZ(i[k+j])>.62))keep.push(i[k],i[k+1],i[k+2])
 const o=new T.BufferGeometry();o.setAttribute('position',p);o.setAttribute('normal',g.attributes.normal);o.setIndex(keep);return o
}
async function unpack(url){
 const [meta,res]=await Promise.all([get(url('car.json')).then(r=>r.json()),get(url('car.bin')).then(r=>r.arrayBuffer())])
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
// The export split the black band round the screens from the glass along whole triangles, which left teeth. Smooths the line they share.
function smoothBand(glass,band){
 const where=new Map(),next=new Map(),key=(g,i)=>[0,1,2].map(k=>Math.round(g.attributes.position.array[i*3+k]*1e4)).join();
 const borders=g=>{const set=new Set(),{array}=g.index;for(let i=0;i<g.attributes.position.count;i++){const k=key(g,i);where.has(k)||where.set(k,[]);where.get(k).push([g,i])}for(let t=0;t<array.length;t+=3)for(let e=0;e<3;e++)set.add([key(g,array[t+e]),key(g,array[t+(e+1)%3])].sort().join('|'));return set};
 const own=borders(glass);for(const edge of borders(band))if(own.has(edge)){const [a,b]=edge.split('|');if(a!==b)for(const [p,q] of [[a,b],[b,a]]){next.has(p)||next.set(p,[]);next.get(p).push(q)}}
 let at=new Map([...next.keys()].map(k=>[k,k.split(',').map(v=>v/1e4)]));
 for(let round=0;round<8;round++)at=new Map([...at].map(([k,p])=>{const n=next.get(k);return [k,n.length===2?p.map((v,i)=>v/2+(at.get(n[0])[i]+at.get(n[1])[i])/4):p]}));
 for(const [k,p] of at)for(const [g,i] of where.get(k))g.attributes.position.array.set(p,i*3)
}
// Flatten anything below the contact plane (wheel-local, per wheel) onto it: the tyre's footprint.
function contact(T,material,plane){
 const m=material.clone()
 m.onBeforeCompile=sh=>{
  sh.uniforms.contact=plane
  sh.vertexShader='uniform vec4 contact;\n'+sh.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n{float d=dot(contact.xyz,transformed)-contact.w;if(d<0.)transformed-=contact.xyz*d;}')
 }
 m.customProgramCacheKey=()=>'contact';return m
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
// A dark slot hidden under the bonnet would poke through once that folds.
function trimSlot(g){
 const p=g.attributes.position,i=g.index.array,keep=[],under=k=>p.getX(k)>1.6&&p.getX(k)<1.8&&Math.abs(p.getY(k))<.63&&p.getZ(k)>.7;
 for(let k=0;k<i.length;k+=3)if(![0,1,2].every(j=>under(i[k+j])))keep.push(i[k],i[k+1],i[k+2])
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

// env: a ready-made reflection map; without it the car mirrors the open sky.
// dents: the deformation field (dents.mjs) that bends the panels of a crashed car.
export async function loadExterior(T,url,renderer,sky,env,dents){
 const {meta,bin}=await unpack(url),envMap=env||probe(T,renderer,sky)
 const shared={},parts={body:[],wheel:[]}
 for(const [name,d] of Object.entries(meta.materials)){
  const color=new T.Color().setRGB(...d.color,T.LinearSRGBColorSpace)
  shared[name]=new T.MeshStandardMaterial({color,metalness:d.metal,roughness:d.rough,envMap,envMapIntensity:1.1,
   ...(d.glass?{transparent:true,opacity:name.includes('glass')?.62:.35,depthWrite:false}:{})})
 }
 shared[GLASS].color.setRGB(.025,.05,.055)
 for(const [part,name,n,ni,off] of meta.parts)parts[part].push([geometry(T,bin,n,ni,off),name])
 const body=name=>parts.body.find(p=>p[1]===name)[0];
 trimLip(body(PAINT),meta.hub[2]);trimSlot(body('Shadow line'));smoothBand(body(GLASS),body('EPDM weatherseal'));
 for(const p of parts.body)p[0]=refine(T,p[0],BIG.has(p[1])?1:1.7);
 const wells={arches:AXLES.map(([x,y])=>refine(T,arch(T,liner(T,x>0?WELL.inner.front:WELL.inner.rear,meta.hub[2]),x,y,meta.hub[2]))),
  // The shell is single-sided: shade its inside dark so a slit at a panel edge never shows the world through it.
  hollow:new T.MeshStandardMaterial({color:0x0b0c0d,roughness:.92,side:T.BackSide}),
  floor:new T.PlaneGeometry(FLOOR.to-FLOOR.from,2*FLOOR.half,24,6).translate((FLOOR.from+FLOOR.to)/2,0,FLOOR.z),material:new T.MeshStandardMaterial({color:0x0b0c0d,roughness:.92,side:T.DoubleSide})}
 const nose=ahead(T,body(PAINT))
 return function build(paint){
  const car=new T.Group(),whole=new T.Group(),who={value:new T.Vector4()},own={},shade=dents.shadow(who)
  for(const [,name] of parts.body)own[name]??=dents.wear(shared[name].clone(),who,{glass:name.includes('glass'),lamp:LAMP.has(name),shell:BIG.has(name),lift:BIG.has(name)||CABIN.has(name)||shared[name].transparent?0:.008})
  const hollow=dents.wear(wells.hollow.clone(),who),lining=dents.wear(wells.material.clone(),who)
  for(const name of BIG)Object.assign(own[name],{side:T.DoubleSide,shadowSide:T.BackSide})
  own[PAINT].color.set(paint);own[PAINT].metalness=.45;own[PAINT].roughness=.3
  own[TAIL].emissive.setHex(0xff1508)
  const mesh=(parent,[geo,name])=>{const m=new T.Mesh(geo,own[name]);m.customDepthMaterial=shade;m.castShadow=!shared[name].transparent;m.receiveShadow=true;parent.add(m)}
  const front=new T.Mesh(nose,own[PAINT]);front.receiveShadow=true;front.visible=false;car.add(whole,front)
  parts.body.forEach(p=>mesh(whole,p))
  for(const [geo,name] of parts.body)if(!shared[name].transparent&&!BIG.has(name))whole.add(new T.Mesh(geo,hollow))
  for(const g of wells.arches){const well=new T.Mesh(g,lining);well.receiveShadow=true;whole.add(well)}
  whole.add(new T.Mesh(wells.floor,lining))
  // Steer, then mirror the right-hand wheel export for the other side, then spin about the axle.
  const hub=meta.hub[2],wheels=AXLES.map(([x,y])=>{
   const steer=new T.Group(),side=new T.Group(),spin=new T.Group(),plane={value:new T.Vector4(0,0,1,-99)}
   steer.position.set(x,y,hub);side.scale.y=Math.sign(y);whole.add(steer);steer.add(side);side.add(spin)
   const tread={};for(const [geo,name] of parts.wheel){
    const m=new T.Mesh(geo,tread[name]??=contact(T,shared[name],plane));m.castShadow=m.receiveShadow=true;spin.add(m)}
   Object.values(tread).forEach((m,i)=>own[`wheel ${x} ${y} ${i}`]=m)
   return {x,y,steer,side,spin,plane,lift:0,front:x>0,bent:0}
  })
  const at=new T.Vector3(),up=new T.Vector3(),tilt=new T.Quaternion(),turn=new T.Euler(),normal=new T.Vector3(),flat=new T.Plane(),local=new T.Matrix4(),slope={}
  let roll=0,seen=null,version=-1
  return {car,
   // From the driver's seat only the bonnet can be in sight, once it has folded up.
   show(all){whole.visible=all;front.visible=!all},
   // Bend the panels to a shell from crash.mjs and move the wheels along with the metal that carries them.
   dent(shell){
    const {nose,tail,side}=shell.ring.box,slot=dents.slot(shell,HEIGHT);who.value.set(slot?slot+HEIGHT/10:0,nose,tail,side)
    if(seen===shell&&version===shell.version)return;seen=shell;version=shell.version
    for(const w of wheels){
     at.set(w.x,w.y,hub);if(slot)dents.shift(shell,HEIGHT,at);w.bent=bentWheel(shell,w.x,w.y)
     w.steer.position.set(at.x,at.y-Math.sign(w.y)*w.bent*.08,hub);w.side.rotation.x=-w.bent*.5*Math.sign(w.y)
    }
   },
   // ground: the terrain (height(x,y,top,slope)); without it the wheels stay at ride height.
   pose(steer,speed,braking,dt,ground){
    roll+=speed*dt/hub
    for(const w of wheels){w.spin.rotation.y=roll;w.steer.rotation.z=(w.front?steer:0)+Math.sign(w.y)*w.bent*(w.front?.42:.25)}
    own[TAIL].emissiveIntensity=braking?2.4:.18
    if(!ground)return
    // Road height above the model's ride plane under each wheel, measured along the body's up.
    const gap=()=>{car.updateMatrixWorld();up.set(0,0,1).applyQuaternion(car.quaternion)
     return wheels.map(w=>{at.set(w.x,w.y,hub).applyMatrix4(car.matrixWorld)
      const h=ground.height(at.x,at.y,at.z+.3,slope);w.ground=h>-999?h:null;w.gx=slope.gx;w.gy=slope.gy
      return w.ground===null?-1:(h-(at.z-hub*up.z))/Math.max(.3,up.z)})}
    const [heave,pitch,lean]=ride(gap().map(g=>Math.max(0,g-TRAVEL.bump)))
    if(heave||pitch||lean){car.position.addScaledVector(up,heave);car.quaternion.multiply(tilt.setFromEuler(turn.set(lean,-pitch,0)))}
    const gaps=gap()
    for(const [i,w] of wheels.entries()){
     const road=w.ground!==null,goal=road?Math.min(TRAVEL.bump,Math.max(-TRAVEL.droop,gaps[i])):-TRAVEL.droop
     w.lift=goal>w.lift?goal:w.lift+(goal-w.lift)*-Math.expm1(-dt*TRAVEL.settle)
     w.steer.position.z=hub+w.lift
    }
    car.updateMatrixWorld()
    for(const w of wheels){
     if(w.ground===null){w.plane.value.set(0,0,1,-99);continue}
     at.set(w.x,w.y,hub).applyMatrix4(car.matrixWorld);at.z=w.ground
     flat.setFromNormalAndCoplanarPoint(normal.set(-w.gx,-w.gy,1).normalize(),at).applyMatrix4(local.copy(w.spin.matrixWorld).invert())
     w.plane.value.set(flat.normal.x,flat.normal.y,flat.normal.z,-flat.constant)
    }
   },
   dispose(){for(const m of [...Object.values(own),hollow,lining,shade])m.dispose()}}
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
