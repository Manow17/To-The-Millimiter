// Crash tests for dist/crash.mjs: a barrier, a pole, two cars, then hundreds of random crashes.
import {outline,Shell,scrape,clash} from './dist/crash.mjs'
import {DT,GS as Drivable} from './dist/vehicle.mjs'
import assert from 'node:assert/strict'

const GS={nose:2.28,tail:2.62,side:.88,mass:1740},SMALL={nose:1.62,tail:1.7,side:.74,mass:900},VAN={nose:2.86,tail:2.84,side:1,mass:2700}
const car=({mass,...box},pose)=>{const ring=outline(box,mass);return {x:0,y:0,a:0,u:0,v:0,r:0,...pose,mass,inertia:ring.inertia,shell:new Shell(ring)}}
const wall=(ax,ay,bx,by)=>({ax,ay,bx,by,top:5,bottom:-5})
const pole=(x,y,r)=>[0,1,2,3].map(i=>{const at=k=>[x+r*Math.cos((k+.5)*Math.PI/2),y+r*Math.sin((k+.5)*Math.PI/2)];return wall(...at(i),...at(i+1))})
const turn=(o,x,y)=>[Math.cos(o.a)*x-Math.sin(o.a)*y,Math.sin(o.a)*x+Math.cos(o.a)*y]
const energy=cars=>cars.reduce((sum,o)=>sum+.5*o.mass*(o.u**2+o.v**2)+.5*o.inertia*o.r**2,0)
const momentum=cars=>cars.reduce((sum,o)=>{const [x,y]=turn(o,o.u,o.v);return [sum[0]+o.mass*x,sum[1]+o.mass*y,sum[2]+o.inertia*o.r+o.mass*(o.x*y-o.y*x)]},[0,0,0])

// Lets one or two cars run without tyres, so only the crash itself acts.
function crash(cars,walls=[],seconds=2){
 const before=energy(cars);let most=before,peak=0
 for(let step=0;step<seconds/DT;step++){
  const push=cars.map(o=>{o.shell.calm(DT);const hit=scrape(o,o.shell,walls,DT);return [...turn(o,hit.fx,hit.fy),hit.m]})
  const hit=cars[1]&&clash(cars[0],cars[0].shell,cars[1],cars[1].shell,DT)
  if(hit){push[0][0]+=hit.fx;push[0][1]+=hit.fy;push[0][2]+=hit.ma;push[1][0]-=hit.fx;push[1][1]-=hit.fy;push[1][2]+=hit.mb}
  cars.forEach((o,i)=>{
   const [fx,fy,m]=push[i],[vx,vy]=turn(o,o.u,o.v),wx=vx+fx/o.mass*DT,wy=vy+fy/o.mass*DT
   peak=Math.max(peak,Math.hypot(fx,fy)/o.mass/9.81);o.r+=m/o.inertia*DT;o.x+=wx*DT;o.y+=wy*DT;o.a+=o.r*DT;[o.u,o.v]=turn({a:-o.a},wx,wy)
  })
  most=Math.max(most,energy(cars))
 }
 return {crush:cars.map(o=>o.shell.crush),peak,left:energy(cars)/before,grew:most-before}
}
const near=(value,low,high,what)=>assert(value>=low&&value<=high,`${what}: ${value} is not within ${low} and ${high}`)

// Rigid barrier. A mid-size car of the nineties folds about half a metre at 56 km/h, pulls 45 to 65 g and bounces off at a sixth of its speed.
const barrier=kmh=>{const o=car(GS,{u:kmh/3.6}),result=crash([o],[wall(3,-9,3,9)]);return {...result,crush:o.shell.crush,bounce:-o.u*3.6/kmh}}
near(barrier(5).crush,0,.005,'crush at 5 km/h')
near(barrier(30).crush,.2,.32,'crush at 30 km/h')
const ncap=barrier(56);near(ncap.crush,.45,.58,'crush at 56 km/h');near(ncap.peak,45,65,'peak g at 56 km/h');near(ncap.bounce,.08,.22,'bounce at 56 km/h')
let last=0;for(const kmh of [8,16,30,40,56,64,100]){const {crush}=barrier(kmh);assert(crush>last,`more speed, more damage at ${kmh}`);last=crush}
console.log('56 km/h barrier: crush',ncap.crush.toFixed(2),'m, peak',ncap.peak.toFixed(0),'g, bounce',ncap.bounce.toFixed(2))

// A pole goes in much deeper than a wall at the same speed.
const post=car(GS,{u:40/3.6});crash([post],pole(3,.12,.2));assert(post.shell.crush>barrier(40).crush*1.2)

// Two cars: momentum stays, twins share the damage, the lighter car takes more of it, and a parked one is shoved away.
const pair=(kind,pose,own={u:50/3.6})=>{const cars=[car(GS,own),car(kind,pose)],before=momentum(cars),result=crash(cars),after=momentum(cars);after.forEach((v,i)=>assert(Math.abs(v-before[i])<GS.mass*.01,'momentum is conserved'));return {...result,cars}}
const twins=pair(GS,{x:5.6,a:Math.PI,u:50/3.6});near(twins.crush[0]/twins.crush[1],.95,1.05,'twins head-on')
const uneven=pair(SMALL,{x:5.6,a:Math.PI,u:50/3.6});assert(uneven.crush[1]>uneven.crush[0]*1.5)
const parked=pair(GS,{x:5.6});assert(parked.cars[1].u>6&&parked.cars[0].u<8)
// Cars that suddenly are inside each other pass through, unbent.
const ghosts=[car(GS,{u:5}),car(GS,{x:1})],met=clash(ghosts[0],ghosts[0].shell,ghosts[1],ghosts[1].shell,DT);assert(met.ghost&&ghosts.every(o=>o.shell.crush===0))

// Repair on the spot: whole again, hardly moved, never through the wall, and it stays whole. Then it drives as if nothing happened.
const push={gas:1,back:0,hand:0,steer:0},park={gas:0,back:0,hand:1,steer:0},settle=(o,keys,seconds)=>{for(let i=0;i<seconds/DT;i++)o.step(keys)}
const corner=[wall(20,-40,20,40),wall(-40,2.6,40,2.6)]
for(const [name,walls,pose] of [['wall',[wall(20,-40,20,40)],{u:16}],['pole',pole(20,.2,.25),{u:14}],['corner',corner,{u:17,a:.09}],['side',[wall(-40,3,40,3)],{v:9}],['house',[...corner,wall(-40,-1.4,40,-1.4)],{u:15}]]){
 const o=new Drivable({height:(x,y,top,slope)=>(slope.gx=slope.gy=0),walls:()=>walls,spawn:{x:0,y:0,a:0}});Object.assign(o,pose);settle(o,push,3);settle(o,park,1.5);   // foot down against it, then the handbrake
 const {x,y,a}=o,{crush}=o.shell;assert(crush>.1,`${name}: only ${crush} m of damage`);o.repair();
 const moved=Math.hypot(o.x-x,o.y-y);assert(moved<crush+.35&&o.a===a,`${name}: moved ${moved} m after ${crush} m of damage`);assert(o.x<20&&o.y<3,`${name}: behind the wall`)
 settle(o,park,2);assert(o.shell.crush<.01,`${name}: bent again by ${o.shell.crush} m`);assert(!o.bag&&o.life===1&&!o.leak&&o.wheels.every(z=>!z.toe&&!z.flat));near(Math.hypot(o.x-x,o.y-y),0,crush+.4,`${name}: distance after the repair`)
 console.log('repair at a',name+':',crush.toFixed(2),'m of damage gone, moved',moved.toFixed(2),'m')
}

// Random crashes: nothing blows up, no energy appears, and nobody ends up behind a wall.
let seed=1;const random=()=>{seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/2**32},spread=s=>(random()-.5)*s
const COUNT=600;let through=0
for(let n=0;n<COUNT;n++){
 const cars=[car(GS,{u:random()*40,v:spread(6),r:spread(3)})];if(n%2)cars.push(car([GS,SMALL,VAN][random()*3|0],{x:8+random()*4,y:spread(3),a:random()*2*Math.PI,u:random()*40-20,v:spread(6),r:spread(3)}))
 const x=n%2?24:9,tilt=spread(2),walls=n%3?[wall(x+30*Math.sin(tilt),-30*Math.cos(tilt),x-30*Math.sin(tilt),30*Math.cos(tilt))]:pole(x,spread(1.8),.1+random()*.4)
 const {left,grew}=crash(cars,walls);assert(Number.isFinite(left),`crash ${n} blew up`);assert(grew<energy(cars)*.02+500,`crash ${n} made ${grew} J`)
 if(n%3)through+=cars.filter(o=>(o.x-x)*Math.cos(tilt)+o.y*Math.sin(tilt)>0).length
}
console.log(COUNT,'random crashes, through a wall:',through);assert(through<COUNT*.01)
console.log('Crash checks passed')
