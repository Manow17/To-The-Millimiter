import {GS,DT} from './dist/vehicle.mjs'
import {unpack} from './dist/terrain.mjs'
import {ride,TRAVEL} from './dist/exterior.mjs'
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
place(100,3,0);go(14,{gas:1});const edge=map.meta.bounds[2]-.42-2.28;const folded=g.shell.worst((x,y)=>x>2.1&&Math.abs(y)<.4);console.log('barrier',g.x,edge,'nose folded',folded);assert(g.x<edge+folded+.1&&g.x>edge-1&&folded>.4)
g=new GS(map.ground);let top=0,air=0;go(9,{gas:1},()=>{top=Math.max(top,g.h);if(g.wheels.every(w=>w.fz===0)){air+=DT;assert(g.wheels.every(w=>w.skid===0))}});console.log('kicker peak',top,'airtime',air,'now at',g.x);assert(top>8&&air>1&&g.x<-20)
place(-20,-17,Math.PI);go(5,{gas:.5});console.log('pit floor',g.h);assert(g.h<-7.5&&g.h>-8.3)
place(-10,40,Math.PI);let pitch=0;go(14,{gas:.45},()=>pitch=Math.max(pitch,Math.abs(g.pitch)));console.log('wave field pitch',pitch,'at',g.x);assert(g.x<-40&&pitch<.5)
// Drawn tyres never sink into the road: past the wheel travel the drawn body rides up over them.
const sink=()=>{const gaps=g.wheels.map(w=>{const c=Math.cos(g.a),s=Math.sin(g.a),rest=g.h+g.pitch*w.x+g.roll*w.y
 const h=map.ground.height(g.x+c*w.x-s*w.y,g.y+s*w.x+c*w.y,rest+.3,{});return h<-999?-1:h-rest})
 const [a,b,c]=ride(gaps.map(v=>Math.max(0,v-TRAVEL.bump)));return Math.max(...g.wheels.map((w,i)=>gaps[i]-a-b*w.x-c*w.y-TRAVEL.bump))}
let deepest=0;g=new GS(map.ground);go(9,{gas:1},()=>deepest=Math.max(deepest,sink()))
place(-10,40,Math.PI);go(14,{gas:.45},()=>deepest=Math.max(deepest,sink()));console.log('tyre below road',deepest);assert(deepest<.002)
console.log('Map checks passed')

// Borgo Vespro: the street, its walls and its traffic.
const {townGround}=await import('./dist/town.mjs'),{traffic,network}=await import('./dist/traffic.mjs'),{overlap}=await import('./dist/contact.mjs'),{MAPS}=await import('./dist/maps.mjs')
const meta=JSON.parse(asset('town.json')),town=townGround(meta,gunzipSync(asset('town.bin')).buffer),kinds=JSON.parse(asset('traffic.json')).cars
for(const m of MAPS){asset(m.postcard);if(m.sky)asset(m.sky);assert(m.name.length<=15&&m.note.length<=16)}
g=new GS(town);go(2);assert(g.speed===0&&Math.abs(g.h-town.height(g.x,g.y,9,{}))<.06);console.log('town spawn rest height',g.h)
g=new GS(town);go(6,{gas:.6,steer:.5});assert(g.speed<9);const [bx0,by0,bx1,by1]=meta.bounds;assert(g.x>bx0&&g.x<bx1&&g.y>by0&&g.y<by1);console.log('house front stops the car at',g.x,g.y)
// Every lane and turn leaves room for the widest traffic between walls and posts.
let tight=9;for(const t of network(meta).tracks)for(const [x,y] of t.pts){assert(town.height(x,y,1e9,{})>-900);const z=town.height(x,y,1e9,{})
 for(const w of town.walls(x,y,2)){if(w.top-z<.4||w.bottom-z>2)continue;const dx=w.bx-w.ax,dy=w.by-w.ay,k=Math.max(0,Math.min(1,((x-w.ax)*dx+(y-w.ay)*dy)/(dx*dx+dy*dy)));tight=Math.min(tight,Math.hypot(w.ax+dx*k-x,w.ay+dy*k-y))}}
console.log('narrowest lane, centre to wall',tight);assert(tight>1)
// The street runs on right up to and just under every house front: no hole to look through.
let holes=0;for(const [ax,ay,bx,by] of meta.fronts){const l=Math.hypot(bx-ax,by-ay);if(l<.3)continue;for(let k=.1;k<1;k+=.2)for(const off of [-.7,0,.7])if(town.height(ax+(bx-ax)*k-(by-ay)/l*off,ay+(by-ay)*k+(bx-ax)/l*off,1e9,{})<-900)holes++}
console.log('holes along the house fronts',holes);assert(holes===0)
const driver=(x,y)=>({x,y,a:0,u:0,v:0,r:0,h:town.height(x,y,1e9,{}),impact:0,shock:0,dx:0,dy:0}),streets=traffic({meta,ground:town,kinds,count:34}),away=driver(0,16);let sum=0,bumps=0
for(let i=0;i<60*90;i++){streets.run(1/60,away);for(const c of streets.moving)sum+=c.v;if(i%30===0)for(const a of streets.moving)for(const b of streets.cars)if(a!==b&&Math.hypot(a.x-b.x,a.y-b.y)<6&&overlap(a,b,a.box,b.box)?.depth>.05)bumps++}
console.log('traffic mean speed',sum/5400/34,'touching',bumps);assert.equal(kinds.length,10);assert(sum/5400/34>2.5&&bumps===0)
// A parked car hit at 50 km/h moves, and so does its driver's day.
const c=streets.cars[3],p=new GS(town);Object.assign(p,{x:c.x-Math.cos(c.a)*8,y:c.y-Math.sin(c.a)*8,a:c.a,h:c.z,u:14});for(let i=0;i<720;i++){if(i%6===0)streets.run(1/60,p);streets.collide(p);p.x+=Math.cos(p.a)*p.u/360;p.y+=Math.sin(p.a)*p.u/360}
console.log('parked car shoved',Math.hypot(c.ox,c.oy),'striker keeps',p.u);assert(Math.hypot(c.ox,c.oy)>.8&&p.u<9&&p.shell.crush>.1&&c.shell.crush>.1)
// A guest that only receives the leader's state sees the same traffic.
const guest=traffic({meta,ground:town,kinds,count:34});guest.follow(true);let gap=0
for(let i=0;i<1200;i++){streets.run(1/60,away);guest.run(1/60,away);if(i%9===0)guest.apply(JSON.parse(JSON.stringify(streets.state())));if(i>60)guest.moving.forEach((q,k)=>gap=Math.max(gap,Math.hypot(q.x-streets.moving[k].x,q.y-streets.moving[k].y)))}
console.log('leader and guest differ by',gap);assert(gap<.4)
// Traffic off empties the road for the leader and the guest; back on, everyone returns, and only out of sight.
const calm=s=>s.moving.length===0&&s.cars.every(c=>c.parked)&&s.nodes.every(n=>!n.users.length),sync=()=>guest.apply(JSON.parse(JSON.stringify(streets.state()))),parked=streets.cars.length-streets.moving.length
streets.flow(false);sync();for(let i=0;i<120;i++){streets.run(1/60,away);guest.run(1/60,away)}
assert(calm(streets)&&calm(guest)&&streets.cars.length===parked)
const shy=traffic({meta,ground:town,kinds,count:34,hidden:(x,y)=>Math.hypot(x,y-16)>60});shy.flow(false);shy.flow(true);let seen=0
for(let i=0;i<600;i++){const n=shy.moving.length;shy.run(1/60,away);const c=shy.moving[n];if(c&&Math.hypot(c.x,c.y-16)<59)seen++}
streets.flow(true);for(let i=0;i<600;i++){streets.run(1/60,away);guest.run(1/60,away);if(i%9===0)sync()}
console.log('traffic back on',streets.moving.length,guest.moving.length,shy.moving.length,'popped up in sight',seen);assert(streets.moving.length===34&&guest.moving.length===34&&shy.moving.length===34&&seen===0)
console.log('Town checks passed')

// The country: every road drivable from end to end, the land under it and never through it, and traffic that keeps its lanes.
const {country,joined}=await import('./dist/land.mjs'),landMeta=JSON.parse(asset('land.json')),raw=gunzipSync(asset('land.bin')),land=country(landMeta,raw.buffer.slice(raw.byteOffset,raw.byteOffset+raw.length),town,{plants:JSON.parse(asset('plants.json')).plants,assets:JSON.parse(asset('country.json')).assets}),wide=joined(meta,landMeta),web=network(wide)
assert(web.lanes.every(l=>l.next.length));let over=-9,steep=0,close=9,samples=0
for(const r of land.pave.roads)for(let i=Math.ceil(r.first);i<r.last-1;i++){const p=r.raw.subarray(i*4,i*4+8);steep=Math.max(steep,Math.abs(p[6]-p[2])/Math.hypot(p[4]-p[0],p[5]-p[1]));if(r.span&&i>=r.span[0]&&i<=r.span[1])continue
 for(const s of [-1,-.5,0,.5,1]){const a=Math.atan2(p[5]-p[1],p[4]-p[0]),x=p[0]-Math.sin(a)*s*r.width/2,y=p[1]+Math.cos(a)*s*r.width/2;if(land.inside(x,y,2))continue;over=Math.max(over,land.bare(x,y)-(p[2]-s*r.width/2*p[3]));samples++}}
console.log('land against the roads',over,'steepest',steep,'samples',samples);assert(over<-.05&&steep<.125)
// Nothing stands in a lane, and the road is where the lanes are, but for the inside of the sharpest corner.
let verge=0;
for(const t of web.tracks)for(let i=0;i<t.pts.length;i+=3){const [x,y]=t.pts[i];if(land.inside(x,y,4))continue;const z=land.ground.height(x,y,1e9,{});if(z<land.bare(x,y)+.05)verge++
 for(const w of land.ground.walls(x,y,2)){if(w.top-z<.4||w.bottom-z>2)continue;const dx=w.bx-w.ax,dy=w.by-w.ay,k=Math.max(0,Math.min(1,((x-w.ax)*dx+(y-w.ay)*dy)/(dx*dx+dy*dy)));close=Math.min(close,Math.hypot(w.ax+dx*k-x,w.ay+dy*k-y))}}
console.log('nearest obstacle to a lane',close,'spots on the verge',verge);assert(close>1.2&&verge<=2)
const flow=traffic({meta:wide,ground:land.ground,kinds,count:84,hidden:(x,y)=>Math.hypot(x-120,y+670)>400}),me={x:120,y:-670,a:0,u:0,v:0,r:0},high=new Map();let mean=0,touch=0,jumps=0
for(let i=0;i<60*40;i++){flow.run(1/60,me);for(const c of flow.moving){mean+=c.v/2400/84;const p=high.get(c);if(p&&Math.hypot(p.x-c.x,p.y-c.y)<2&&Math.abs(p.z-c.z)>.5)jumps++;high.set(c,{x:c.x,y:c.y,z:c.z})}
 if(i%30===0)for(const a of flow.moving)for(const b of flow.moving)if(a.id<b.id&&Math.hypot(a.x-b.x,a.y-b.y)<6&&Math.abs(a.z-b.z)<2&&overlap(a,b,a.box,b.box)?.depth>.05)touch++}
const around=flow.moving.filter(c=>Math.hypot(c.x-120,c.y+670)<1000).length;console.log('country traffic',flow.moving.length,'mean speed',mean,'touching',touch,'jumps',jumps,'around the driver',around);assert(mean>7&&touch===0&&jumps===0&&around>70)
console.log('Country checks passed')
