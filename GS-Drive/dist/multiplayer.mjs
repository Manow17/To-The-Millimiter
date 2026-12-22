// Peer-to-peer multiplayer. Browsers form a WebRTC mesh; public Nostr relays only introduce
// peers (Trystero), so no game server exists. Each driver simulates their own car and streams
// its pose; everyone else interpolates it and resolves contact for their own car.
import {overlap} from './contact.mjs?v=2'
import {Shell,clash} from './crash.mjs?v=3'
const LIBRARY=['https://esm.run/trystero@0.27.0','https://esm.sh/trystero@0.27.0']
const APP='manow17.github.io/To-The-Millimiter',RATE=20,DELAY=.12,COAST=.25,LOST=8,MAX=8
const ALPHABET='ABCDEFGHJKMNPQRSTUVWXYZ23456789'
export const newCode=()=>Array.from(crypto.getRandomValues(new Uint8Array(5)),b=>ALPHABET[b%ALPHABET.length]).join('')
export const cleanCode=s=>String(s||'').toUpperCase().replace(/[^A-Z0-9]/g,'').slice(0,8)
const wrap=a=>a-2*Math.PI*Math.round(a/(2*Math.PI))
const lerp=(a,b,k)=>a+(b-a)*k
const now=()=>performance.now()/1000
const saved=(k,d)=>{try{return localStorage.getItem('gsDrive.'+k)??d}catch{return d}}
const store=(k,v)=>{try{localStorage.setItem('gsDrive.'+k,v)}catch{}}

// map: where this browser drives. A room shares one map: the first driver's, or wherever anyone takes everybody (onTravel).
export function multiplayer({T,world,car,M,Izz,ring,exterior,tag,paints,map,onTravel,onTraffic,onFlow,onBump}){
 const rivals=new Map(),listeners=new Set()
 const me={map,name:saved('name','Driver '+Math.floor(100+Math.random()*900)),paint:Number(saved('paint',0))%paints.length}
 let room=null,code=null,state='offline',error='',timer=0,told=-1,toldAt=0,actions={},build=null
 const emit=()=>listeners.forEach(f=>f())
 // Someone leaving mid-message is no error.
 const send=(action,...message)=>{actions[action]?.send(...message)?.catch?.(()=>{})}

 async function library(){
  let last;for(const url of LIBRARY){try{return await import(url)}catch(e){last=e}}
  throw last
 }
 async function join(target){
  target=cleanCode(target);if(!target)return
  leave();code=target;state='connecting';error='';me.since=Date.now();emit()
  try{
   // The networking library and the exterior model load on first use only.
   const [{joinRoom},make]=await Promise.all([library(),exterior()]);build=make
   if(code!==target)return
   room=joinRoom({appId:APP,identity:'none',maxUsers:MAX},'ttm-'+target)
   actions.pose=room.makeAction('pose');actions.profile=room.makeAction('profile')
   actions.travel=room.makeAction('travel');actions.travel.onMessage(id=>onTravel(String(id)))
   // The town's traffic runs in the first driver's browser; the others get its state and report their knocks.
   actions.traffic=room.makeAction('traffic');actions.traffic.onMessage((data,meta)=>{if(leader()===meta.userId&&Array.isArray(data))onTraffic?.(data)})
   // Switching it on or off is a request to that driver, so there is only ever one answer.
   actions.flow=room.makeAction('flow');actions.flow.onMessage(([on])=>{if(!leader())onFlow?.(on===1)})
   actions.bump=room.makeAction('bump');actions.bump.onMessage(data=>{if(!leader()&&Array.isArray(data)&&data.every(Number.isFinite))onBump?.(data)})
   // Every driver works out their own damage; the others show it.
   actions.wreck=room.makeAction('wreck');actions.wreck.onMessage((data,meta)=>{rivals.get(meta.userId)?.shell.unpack(data)})
   actions.pose.onMessage((data,meta)=>receive(meta.userId,data))
   actions.profile.onMessage((data,meta)=>introduce(meta.userId,data))
   room.onUserJoin(({userId})=>{send('profile',me,{target:userId});if(car.shell.crush)send('wreck',car.shell.pack(),{target:userId});emit()})
   room.onUserLeave(({userId})=>drop(userId))
   room.onError?.(e=>{error=e.code==='room-full'?'That room is full ('+MAX+' drivers).':String(e.message||e.code);emit()})
   send('profile',me)
   timer=setInterval(broadcast,1000/RATE)
   state='online';history.replaceState(null,'','#room='+target+'&map='+map);emit()
  }catch(e){
   console.error(e);state='offline';code=null;error='Could not reach the multiplayer network. Check your connection.';emit()
  }
 }
 function leave(){
  clearInterval(timer);timer=0
  if(room){try{room.leave()}catch{}}
  room=null;actions={};code=null;state='offline'
  for(const id of [...rivals.keys()])drop(id)
  if(location.hash.startsWith('#room='))history.replaceState(null,'',location.pathname+location.search)
  emit()
 }
 function broadcast(){
  const r=v=>Math.round(v*1000)/1000
  send('pose',[car.x,car.y,car.a,car.h,car.pitch,car.roll,car.steer,car.u,car.v,car.r,car.br].map(r))
  const t=now();if(car.shell.version!==told&&t-toldAt>.15){told=car.shell.version;toldAt=t;send('wreck',car.shell.pack())}
  for(const [id,rival] of rivals)if(t-rival.heard>LOST)drop(id)
 }
 function rival(id){
  let r=rivals.get(id)
  if(!r){r={id,name:'Driver',paint:0,ghost:true,shell:new Shell(ring),body:null,off:[0,0,0],at:{a:0,vx:0,vy:0},snaps:[],heard:now(),model:null,label:null};rivals.set(id,r);dress(r);emit()}
  return r
 }
 function dress(r){
  if(r.model)discard(r)
  r.model=build(paints[r.paint][1]);r.label=tag(T,r.name,paints[r.paint][1]);r.model.car.add(r.label);world.add(r.model.car)
  r.model.car.visible=r.snaps.length>0
 }
 function discard(r){
  world.remove(r.model.car);r.model.dispose();r.label.material.map.dispose();r.label.material.dispose()
 }
 function introduce(id,data){
  const r=rival(id);if(!data||typeof data!=='object')return
  const name=String(data.name||'Driver').slice(0,24),paint=Math.abs(Number(data.paint)|0)%paints.length
  r.since=Number(data.since)||0;r.map=data.map
  if(data.map&&data.map!==map&&r.since<me.since){onTravel(String(data.map));return}
  if(name!==r.name||paint!==r.paint){r.name=name;r.paint=paint;dress(r);emit()}
 }
 function receive(id,data){
  if(!Array.isArray(data)||data.length<11||!data.every(Number.isFinite))return
  const r=rival(id),t=now();r.heard=t
  r.snaps.push({t,s:data});if(r.snaps.length>12)r.snaps.shift()
  r.model.car.visible=true
  // A driver parked at the start moves aside when an earlier arrival occupies the slot.
  if(car.distance<.01&&car.speed===0&&(r.since||0)<=me.since&&overlap(car,present(r)))spawn()
 }
 function drop(id){
  const r=rivals.get(id);if(!r)return
  discard(r);rivals.delete(id);emit()
 }
 // Whoever has been here longest leads; null when that is this browser.
 function leader(){let id=null,since=me.since||0;for(const r of rivals.values())if(r.since&&r.since<since){since=r.since;id=r.id}return id}
 const pack=s=>({x:s[0],y:s[1],a:s[2],h:s[3],pitch:s[4],roll:s[5],steer:s[6],u:s[7],v:s[8],r:s[9],br:s[10]})
 // Dead reckoning from the newest pose, in world space.
 function coast(p,dt){
  const c=Math.cos(p.a),s=Math.sin(p.a)
  p.x+=(c*p.u-s*p.v)*dt;p.y+=(s*p.u+c*p.v)*dt;p.a+=p.r*dt;return p
 }
 function present(r,ago=0){
  const last=r.snaps.at(-1);if(!last)return null
  const p=coast(pack(last.s),Math.max(-COAST,Math.min(COAST,now()-last.t-ago)));p.speed=Math.hypot(p.u,p.v);return p
 }
 // Render slightly in the past and blend between received poses.
 function sample(r,t){
  const s=r.snaps;if(!s.length)return null
  if(t>=s.at(-1).t){const p=coast(pack(s.at(-1).s),Math.min(COAST,t-s.at(-1).t));return p}
  let i=s.length-1;while(i>0&&s[i-1].t>t)i--
  if(i===0)return pack(s[0].s)
  const a=s[i-1].s,b=s[i].s,k=(t-s[i-1].t)/Math.max(1e-3,s[i].t-s[i-1].t)
  return pack(a.map((v,j)=>j===2||j===6?v+wrap(b[j]-v)*k:lerp(v,b[j],k)))
 }
 const euler=new T.Euler()
 function update(dt,eye){
  const t=now()-DELAY;let busy=false
  for(const r of rivals.values()){
   const p=sample(r,t);if(!p)continue
   // In a crash show the stand-in, then ease back onto what the other browser says.
   if(r.body)r.off=[r.body.x-p.x,r.body.y-p.y,wrap(r.body.a-p.a)];else r.off=r.off.map(v=>v*Math.exp(-dt/.16))
   p.x+=r.off[0];p.y+=r.off[1];p.a+=r.off[2]
   const o=r.model.car;o.position.set(p.x,p.y,p.h);o.quaternion.setFromEuler(euler.set(p.roll,-p.pitch,p.a,'ZYX'))
   r.at={a:p.a,vx:p.u*Math.cos(p.a)-p.v*Math.sin(p.a),vy:p.u*Math.sin(p.a)+p.v*Math.cos(p.a)}
   const speed=p.u;r.model.dent(r.shell);r.model.pose(p.steer,speed,p.br>.12,dt,car.ground)
   const d=Math.hypot(p.x-eye.x,p.y-eye.y);r.label.scale.set(2.4,.6,1).multiplyScalar(Math.max(1,d/28))
   r.label.visible=d>3.5
   busy||=d<45&&Math.abs(speed)>.05
  }
  return busy
 }
 // Contact with every rival. Each browser bends and pushes only its own car. The other one gets a stand-in for the
 // length of the crash, as its real answer takes longer to arrive than the whole impact lasts.
 // behind: seconds the simulation still has to catch up, so the others are met where they were at that moment.
 function collide(dt,behind=0){
  const t=now()
  for(const r of rivals.values()){
   const b=r.body||present(r,behind);if(!b)continue
   if(r.ghost){if(!overlap(car,b))r.ghost=false;continue}
   const q=t-r.heard<.5?clash(car,car.shell,b,r.shell,dt):null
   // Cars that start inside each other (shared spawn, a reset, a lagging peer) pass through
   // as ghosts until they separate, instead of being flung apart.
   if(q?.ghost){r.ghost=true;r.body=null;continue}
   if(q){
    const c=Math.cos(car.a),s=Math.sin(car.a),o=r.body??={...b},k=Math.cos(o.a),n=Math.sin(o.a);r.until=t+.3;
    car.push(c*q.fx+s*q.fy,c*q.fy-s*q.fx,q.ma,dt);o.u-=(k*q.fx+n*q.fy)/M*dt;o.v-=(k*q.fy-n*q.fx)/M*dt;o.r+=q.mb/Izz*dt
   }
   if(r.body){
    const o=r.body;r.shell.calm(dt);o.v*=1-dt*2.5;o.r*=1-dt*1.5;const u=o.u,v=o.v,d=o.r*dt;coast(o,dt);o.u=u*Math.cos(d)+v*Math.sin(d);o.v=v*Math.cos(d)-u*Math.sin(d);if(t>r.until)r.body=null
   }
  }
 }
 // Free start slots side by side at the map's spawn point.
 function spawn(){
  const others=[...rivals.values()].map(present).filter(Boolean),{x,y,a}=car.ground.spawn
  for(const d of [0,-3.4,3.4,-6.8,6.8,-13.6,13.6,-17,17]){
   const px=x-Math.sin(a)*d,py=y+Math.cos(a)*d
   if(others.every(p=>Math.hypot(p.x-px,p.y-py)>6.5)){car.x=px;car.y=py;return}
  }
 }
 function profile(change){
  Object.assign(me,change);store('name',me.name);store('paint',String(me.paint))
  send('profile',me);emit()
 }
 return {
  travel:id=>send('travel',id),
  traffic:data=>send('traffic',data),flow:on=>send('flow',[on?1:0]),bump:data=>send('bump',data),get leads(){return !leader()},
  join,leave,update,collide,spawn,profile,
  present:()=>[...rivals.values()].map(r=>present(r)).filter(Boolean),
  // The other cars as crash bodies, for debris and sound.
  crashed:()=>[...rivals.values()].filter(r=>r.shell.crush&&r.snaps.length).map(r=>({x:r.model.car.position.x,y:r.model.car.position.y,h:r.model.car.position.z,a:r.at.a,vx:r.at.vx,vy:r.at.vy,shell:r.shell,paint:r.paint})),
  host:()=>join(newCode()),
  subscribe:f=>{listeners.add(f);return()=>listeners.delete(f)},
  get active(){return rivals.size>0},get state(){return state},get code(){return code},get error(){return error},get me(){return me},
  get drivers(){return [...rivals.values()].map(r=>({name:r.name,paint:r.paint,live:r.snaps.length>0}))},
  invite:()=>location.origin+location.pathname+'#room='+code+'&map='+map
 }
}
