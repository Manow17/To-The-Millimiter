import {GS,DT,HALF} from './dist/vehicle.mjs'
import assert from 'node:assert/strict'
const g=new GS(), go=(t,k={})=>{for(let i=0;i<Math.round(t/DT);i++){
 g.step({gas:0,back:0,hand:0,steer:0,...k});
 for(let a of [g.speed,g.rpm,g.nod,g.pitch,g.roll,g.hx,g.a,g.x,g.y,g.r])assert(Number.isFinite(a));
 assert(Math.abs(g.x)<HALF+.05 && Math.abs(g.y)<HALF+.05)
 }}
go(2);assert.equal(g.speed,0);go(1.7,{back:1});assert(g.u<0&&g.gear===-1);console.log('reverse',g.u)
go(4,{gas:1});assert(g.u>0&&g.gear>0)
g.reset();while(g.speed<26.8224&&g.time<11)go(DT,{gas:1});console.log('0-60',g.time);assert(g.time<9&&g.time>7.5)
go(.3,{hand:1});console.log('head shift cm, tilt degrees',g.hx*100,g.nod*180/Math.PI);assert(g.hx>.045&&g.wheels[2].w===0&&g.wheels[0].w>0)
go(1,{hand:1,steer:1});assert(Math.abs(g.r)>.2);console.log('yaw rate',g.r)
g.reset();go(8.7,{gas:1});const x=g.x;while(g.speed>.1&&g.time<16)go(DT,{brake:1});console.log('braking distance',g.x-x);assert(g.speed<.3)
g.reset();go(32,{gas:1});console.log('barrier',g.x,g.speed);assert(g.x>500)
g.reset();for(let i=0;i<160;i++)go(.56,{gas:+(i%8<6),back:+(i%8==6),steer:Math.sin(i*.65),hand:+(i%11==0)})
g.reset();go(.1,{steer:1});assert(g.steer>.01&&g.steer<.045)
go(.3,{steer:1});assert(g.steer<.14&&g.steer>.12)
go(.8,{steer:1});assert(g.steer>.46&&g.steer<.48)
go(.3,{steer:1});assert(g.steer>.55)
go(.1);assert(g.steer>.52);go(1.1);assert(Math.abs(g.steer)<.004)
g.reset();go(.4,{steer:-1,analog:true});assert(g.steer<-.22&&g.steer>-.24)
go(.55,{steer:-1,analog:true});assert(g.steer<-.55)
console.log('Motion and steering checks passed')
