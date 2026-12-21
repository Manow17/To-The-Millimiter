import * as T from './dist/three.mjs'
import {createDriver,gripPose} from './dist/driver.mjs'
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
const scene=new T.Scene()
const rig=await createDriver(T,scene,f=>'data:application/octet-stream;base64,'+readFileSync(new URL('./dist/assets/'+f,import.meta.url)).toString('base64'))
const V=T.Vector3, tip=new V(),M=new T.Matrix4(),unit=new T.Matrix4().makeScale(1000,1000,1000)
const positions=(o)=>o.geometry.attributes.position
const stats={gap:Infinity,rim:Infinity,shirt:Infinity,leg:Infinity,high:0,low:1}
const limbs=['Left','Right'].map(s=>scene.getObjectByName(s+' hand and forearm'))
const pivot=new V(209,380,859),axis=new V(-Math.cos(.326),0,Math.sin(.326)),up=new V(Math.sin(.326),0,Math.cos(.326))
const samples=+process.argv[2]||120
for(let i=0;i<=samples;i++){
 const phi=18.3*.555*(2*i/samples-1)
 rig(phi,{hx:.14*Math.max(0,Math.sin(phi*2.7)),hy:.11*Math.cos(phi*3.1)},1)
 scene.updateMatrixWorld(true)
 for(let j=0;j<2;j++){
  const side=j?-1:1,limb=limbs[j],p=positions(limb)
  const {angle}=gripPose(phi,side)
  stats.high=Math.max(stats.high,angle);stats.low=Math.min(stats.low,angle)
  M.multiplyMatrices(unit,limb.matrixWorld)
  let gap=Infinity,rim=Infinity
  for(let k=0;k<p.count;k+=3){
   tip.fromBufferAttribute(p,k).applyMatrix4(M)
   gap=Math.min(gap,(tip.y-380)*side)
   const {x,y,z}=tip
   const dy=Math.abs(y-383)-82-40*(x+77)/480
   const shirt=Math.hypot((x+38+.31*(z-540)-15)/95,(y-383)/180)
   stats.shirt=Math.min(stats.shirt,shirt)
   stats.leg=Math.min(stats.leg,Math.hypot(dy,z-590)-76)
   tip.sub(pivot)
   rim=Math.min(rim,Math.hypot(Math.hypot(tip.y,tip.dot(up))-174,tip.dot(axis)))
  }
  stats.gap=Math.min(stats.gap,gap);stats.rim=Math.min(stats.rim,rim)
 }
}
console.log('Sampled poses',samples+1,stats)
assert(stats.gap>40 && stats.leg>0 && stats.rim>16.9)
assert(stats.low>-.47&&stats.high<1.01)
console.log('Steering range, hand separation, rim and leg clearance passed.')

// Check the full width of the moving webbing at the buckle and the return,
// including the half-turn over the fixed pin, with simultaneous head motion.
const strap=positions(scene.getObjectByName('Shoulder belt'))
const at=(r,c)=>new V().fromBufferAttribute(strap,r*17+c)
let travel=0
rig(0,{hx:0,hy:0},1)
const clavicle=at(73,8)
for(let i=0;i<=80;i++){
 const v=i/80
 rig(3.2*Math.sin(v*9),{hx:.145*v,hy:.11*Math.cos(8*v)},1,1/60,5.18*v-2.59,.8*Math.sin(v*11))
 travel=Math.max(travel,at(73,8).distanceTo(clavicle))
 for(let c=0;c<=16;c++){
  const q=c/8-1
  assert(at(0,c).distanceTo(new V(-62+18*q,152,581))<.001)
  assert(at(144,c).distanceTo(new V(-223+23*q,606,1152))<.001)
  for(let r=128;r<=144;r++){
   const p=at(r,c)
   assert(Math.abs(Math.hypot(p.y-600,p.z-1152)-6)<.001)
  }
 }
 for(let r=0;r<=144;r++)assert(at(r,0).distanceTo(at(r,16))>30,'Belt collapsed at '+r)
}
assert(travel>30)
console.log('Buckle, shoulder, roller and return checked in 81 poses.')

// Cartesians in the cabin export are millimetres. Measure sole clearance
// over the actual pad rectangle at idle, full throttle and full braking.
scene.userData.driverPedals=[new T.Group(),new T.Group()]
const footNormal=new V(-Math.cos(.42),0,Math.sin(.42))
const footUp=new V(Math.sin(.42),0,Math.cos(.42))
function sole(o,origin,width,height){
 const pts=positions(o),m=unit.clone().multiply(o.matrixWorld)
 let contact=Infinity,floor=Infinity
 for(let i=0;i<pts.count;i++){
  tip.fromBufferAttribute(pts,i).applyMatrix4(m)
  floor=Math.min(floor,tip.z)
  tip.sub(origin)
  if(Math.abs(tip.y)<width*.5&&Math.abs(tip.dot(footUp))<height*.5)contact=Math.min(contact,tip.dot(footNormal)-15.55)
 }
 return {contact,floor}
}
for(const [th,br] of [[0,0],[1,0],[0,1],[0,0]]){
 for(let f=0;f<18;f++)rig(0,{hx:0,hy:0,br,th},1,1/60)
 scene.updateMatrixWorld(true)
 const origin=new V(569,br?483:296,br?410:397).addScaledVector(scene.userData.driverPedals[br].position,1000)
 const r=sole(scene.getObjectByName('Right shoe'),origin,br?111:53,br?62:117)
 const l=sole(scene.getObjectByName('Left shoe'),new V(512,602,402),92,153)
 for(const foot of [r,l]){
  assert(Math.abs(foot.contact)<.05,'Lost contact with pedal or footrest')
  assert(foot.floor>=320&&foot.floor<321,'Heel lost contact with carpet')
 }
 console.log('Foot contact passed', {th,br,r,l})
}
