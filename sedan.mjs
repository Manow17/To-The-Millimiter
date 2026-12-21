// Exterior GS 300 (S140) for other drivers. Vehicle frame: X forward, Y left, Z up, origin at road level.
// Profiles are side silhouettes (x, z) extruded across the track width.
export const PAINTS=[['Silver pearl',0xb9b6b0],['Onyx',0x17181b],['Royal blue',0x223a6e],['Burgundy',0x5c1822],['Diamond white',0xeae8e2],['Jade',0x2f5c50],['Sunset',0xc4572c]]
const FRONT=1.29,REAR=-1.49,TIRE=.322

function arch(cx){
 const r=.43,pts=[[cx-r,.26]]
 for(let i=0;i<=12;i++){const t=Math.PI*(1-i/12);pts.push([cx+r*Math.cos(t),.3+r*Math.sin(t)])}
 return pts.concat([[cx+r,.26]])
}
const LOWER=[[2.1,.26],[2.2,.33],[2.24,.46],[2.22,.57],[2.15,.665],[1.6,.745],[1,.81],[.92,.86],[-1.8,.95],[-2.32,.965],[-2.47,.9],[-2.53,.74],[-2.54,.52],[-2.5,.34],[-2.42,.26],...arch(REAR),...arch(FRONT)]
const CABIN=[[.96,.84],[.2,1.33],[.02,1.37],[-.72,1.385],[-.98,1.36],[-1.84,.96],[-1.84,.84]]
const ROOF=[[.17,1.335],[.02,1.375],[-.72,1.39],[-.98,1.365],[-1.12,1.3],[-.72,1.342],[.02,1.332]]

export function sedan(T,paint){
 const car=new T.Group(),V2=T.Vector2,PI=Math.PI
 const std=(color,o={})=>new T.MeshStandardMaterial({color,...o})
 const body=std(paint,{roughness:.34,metalness:.2}),glass=std(0x0c1317,{roughness:.07,metalness:.4})
 const trim=std(0x252628,{roughness:.6}),chrome=std(0xc9cccd,{roughness:.22,metalness:.85})
 const lamp=std(0xf4f1e6,{emissive:0xfff6dc,emissiveIntensity:.35,roughness:.15})
 const tail=std(0x5a0b0b,{emissive:0xff1a12,emissiveIntensity:.25,roughness:.25})
 const add=(geo,mat,x=0,y=0,z=0)=>{const m=new T.Mesh(geo,mat);m.position.set(x,y,z);m.castShadow=m.receiveShadow=true;car.add(m);return m}
 const extrude=(pts,width,mat,bevel)=>{
  const depth=width-2*bevel,geo=new T.ExtrudeGeometry(new T.Shape(pts.map(([x,z])=>new V2(x,z))),
   {depth,bevelEnabled:true,bevelThickness:bevel,bevelSize:bevel*.45,bevelSegments:4,curveSegments:6})
  return add(geo.rotateX(PI/2).translate(0,depth/2,0),mat)
 }
 const box=(mat,x,y,z,l,w,h)=>add(new T.BoxGeometry(l,w,h),mat,x,y,z)
 extrude(LOWER,1.78,body,.07)
 extrude(CABIN,1.5,glass,.09)
 extrude(ROOF,1.36,body,.07)
 // Blacked-out B pillar, lamps, grille, bumper rub strips and mirrors.
 for(const s of [1,-1]){
  box(trim,-.33,s*.73,1.12,.1,.05,.46)
  box(lamp,2.17,s*.58,.6,.08,.42,.1)
  box(tail,-2.515,s*.5,.8,.06,.68,.13)
  box(trim,.86,s*.95,.95,.12,.14,.09)
  box(trim,.2,s*.895,.52,3.1,.03,.07)
 }
 box(trim,2.2,0,.6,.06,.62,.09);box(chrome,2.235,0,.6,.02,.08,.07)
 box(trim,2.23,0,.37,.06,1.74,.1);box(trim,-2.53,0,.4,.06,1.74,.12)
 box(trim,-2.52,0,.8,.055,.4,.12)
 // Wheels: an outer group steers, the inner one spins about the axle.
 const tire=new T.CylinderGeometry(TIRE,TIRE,.205,28),rim=new T.CylinderGeometry(.2,.2,.212,10),spoke=new T.BoxGeometry(.34,.216,.05)
 const wheels=[FRONT,FRONT,REAR,REAR].map((x,i)=>{
  const steer=new T.Group(),spin=new T.Group(),y=(i%2?-1:1)*(i<2?.7675:.7575)
  steer.position.set(x,y,TIRE);car.add(steer);steer.add(spin)
  for(const [geo,mat] of [[tire,trim],[rim,chrome]]){const m=new T.Mesh(geo,mat);m.castShadow=true;spin.add(m)}
  for(let k=0;k<3;k++){const m=new T.Mesh(spoke,trim);m.rotation.y=k*PI/3;spin.add(m)}
  return {steer,spin,front:i<2}
 })
 // Soft contact shadow for when the car is outside the sun's shadow window.
 const blob=new T.Mesh(new T.CircleGeometry(1,24),new T.MeshBasicMaterial({color:0x10151a,transparent:true,opacity:.32,depthWrite:false}))
 blob.scale.set(2.75,1.15,1);blob.position.set(-.17,0,.012);car.add(blob)
 let roll=0
 return {car,pose(steer,speed,braking,dt){
  roll+=speed*dt/TIRE
  for(const w of wheels){w.spin.rotation.y=roll;w.steer.rotation.z=w.front?steer:0}
  tail.emissiveIntensity=braking?1.6:.25
 },dispose(){car.traverse(o=>{o.geometry?.dispose();o.material?.dispose?.()})}}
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
