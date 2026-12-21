import {GS,DT} from './dist/vehicle.mjs'
import {unpack} from './dist/terrain.mjs'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {gunzipSync} from 'node:zlib'
let g=new GS();const go=(t,k={},each=()=>{})=>{for(let i=0;i<Math.round(t/DT);i++){
 g.step({gas:0,back:0,hand:0,steer:0,...k});each();
 for(let a of [g.speed,g.rpm,g.nod,g.pitch,g.roll,g.hx,g.a,g.x,g.y,g.r,g.h])assert(Number.isFinite(a));
 }}
go(2);assert.equal(g.speed,0);go(1.7,{back:1});assert(g.u<0&&g.gear===-1);console.log('reverse',g.u)
go(4,{gas:1});assert(g.u>0&&g.gear>0)
g.reset();while(g.speed<26.8224&&g.time<11)go(DT,{gas:1});console.log('0-60',g.time);assert(g.time<9&&g.time>7.5)
go(.3,{hand:1});console.log('head shift cm, tilt degrees',g.hx*100,g.nod*180/Math.PI);assert(g.hx>.045&&g.wheels[2].w===0&&g.wheels[0].w>0)
go(1,{hand:1,steer:1});assert(Math.abs(g.r)>.2);console.log('yaw rate',g.r)
g.reset();go(8.7,{gas:1});const x=g.x;while(g.speed>.1&&g.time<16)go(DT,{brake:1});console.log('braking distance',g.x-x);assert(g.speed<.3)
g.reset();for(let i=0;i<160;i++)go(.56,{gas:+(i%8<6),back:+(i%8==6),steer:Math.sin(i*.65),hand:+(i%11==0)})
g.reset();go(.1,{steer:1});assert(g.steer>.01&&g.steer<.045)
go(.3,{steer:1});assert(g.steer<.14&&g.steer>.12)
go(.8,{steer:1});assert(g.steer>.46&&g.steer<.48)
go(.3,{steer:1});assert(g.steer>.55)
go(.1);assert(g.steer>.52);go(1.1);assert(Math.abs(g.steer)<.004)
g.reset();go(.4,{steer:-1,analog:true});assert(g.steer<-.22&&g.steer>-.24)
go(.55,{steer:-1,analog:true});assert(g.steer<-.55)
console.log('Motion and steering checks passed')

// The Blender map: barrier, kicker jump, pit and wave field.
const asset=f=>readFileSync(new URL('./dist/assets/'+f,import.meta.url)),map=unpack(JSON.parse(asset('map.json')),gunzipSync(asset('map.bin')).buffer)
const place=(x,y,a)=>{g=new GS(map.ground);Object.assign(g,{x,y,a})}
g=new GS(map.ground);go(2);assert(Math.abs(g.h)<.05&&g.speed===0);console.log('spawn rest height',g.h)
place(100,3,0);go(14,{gas:1});const edge=map.meta.bounds[2]-.42-2.28;console.log('barrier',g.x,edge);assert(g.x<edge+.05&&g.x>edge-1)
g=new GS(map.ground);let top=0,air=0;go(9,{gas:1},()=>{top=Math.max(top,g.h);if(g.wheels.every(w=>w.fz===0)){air+=DT;assert(g.wheels.every(w=>w.skid===0))}});console.log('kicker peak',top,'airtime',air,'now at',g.x);assert(top>8&&air>1&&g.x<-20)
place(-20,-17,Math.PI);go(5,{gas:.5});console.log('pit floor',g.h);assert(g.h<-7.5&&g.h>-8.3)
place(-10,40,Math.PI);let pitch=0;go(14,{gas:.45},()=>pitch=Math.max(pitch,Math.abs(g.pitch)));console.log('wave field pitch',pitch,'at',g.x);assert(g.x<-40&&pitch<.5)
console.log('Map checks passed')
