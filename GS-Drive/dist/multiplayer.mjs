// Peer-to-peer multiplayer. Browsers form a WebRTC mesh; public Nostr relays only introduce
// peers (Trystero), so no game server exists. Each driver simulates their own car and streams
// its pose; everyone else interpolates it and resolves contact for their own car.
const LIBRARY=['https://esm.run/trystero@0.27.0','https://esm.sh/trystero@0.27.0']
const APP='manow17.github.io/To-The-Millimiter',RATE=20,DELAY=.12,COAST=.25,LOST=8,MAX=8
const ALPHABET='ABCDEFGHJKMNPQRSTUVWXYZ23456789'
// Bumper box in the vehicle frame (matches the barrier contact corners in vehicle.mjs).
const NOSE=2.28,TAIL=2.62,SIDE=.88,MID=(NOSE-TAIL)/2,HALF_L=(NOSE+TAIL)/2

export const newCode=()=>Array.from(crypto.getRandomValues(new Uint8Array(5)),b=>ALPHABET[b%ALPHABET.length]).join('')
export const cleanCode=s=>String(s||'').toUpperCase().replace(/[^A-Z0-9]/g,'').slice(0,8)
const wrap=a=>a-2*Math.PI*Math.round(a/(2*Math.PI))
const lerp=(a,b,k)=>a+(b-a)*k
const now=()=>performance.now()/1000
const saved=(k,d)=>{try{return localStorage.getItem('gsDrive.'+k)??d}catch{return d}}
const store=(k,v)=>{try{localStorage.setItem('gsDrive.'+k,v)}catch{}}

export function multiplayer({T,world,car,M,Izz,exterior,tag,paints}){
 const rivals=new Map(),listeners=new Set()
 const me={name:saved('name','Driver '+Math.floor(100+Math.random()*900)),paint:Number(saved('paint',0))%paints.length}
 let room=null,code=null,state='offline',error='',timer=0,actions={},build=null
 const emit=()=>listeners.forEach(f=>f())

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
   actions.pose.onMessage((data,meta)=>receive(meta.userId,data))
   actions.profile.onMessage((data,meta)=>introduce(meta.userId,data))
   room.onUserJoin(({userId})=>{actions.profile.send(me,{target:userId});emit()})
   room.onUserLeave(({userId})=>drop(userId))
   room.onError?.(e=>{error=e.code==='room-full'?'That room is full ('+MAX+' drivers).':String(e.message||e.code);emit()})
   actions.profile.send(me)
   timer=setInterval(broadcast,1000/RATE)
   state='online';history.replaceState(null,'','#room='+target);emit()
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
  actions.pose?.send([car.x,car.y,car.a,car.h,car.pitch,car.roll,car.steer,car.u,car.v,car.r,car.br].map(r))
  const t=now()
  for(const [id,rival] of rivals)if(t-rival.heard>LOST)drop(id)
 }
 function rival(id){
  let r=rivals.get(id)
  if(!r){r={id,name:'Driver',paint:0,ghost:true,snaps:[],heard:now(),model:null,label:null};rivals.set(id,r);dress(r);emit()}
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
  r.since=Number(data.since)||0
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
 const pack=s=>({x:s[0],y:s[1],a:s[2],h:s[3],pitch:s[4],roll:s[5],steer:s[6],u:s[7],v:s[8],r:s[9],br:s[10]})
 // Dead reckoning from the newest pose, in world space.
 function coast(p,dt){
  const c=Math.cos(p.a),s=Math.sin(p.a)
  p.x+=(c*p.u-s*p.v)*dt;p.y+=(s*p.u+c*p.v)*dt;p.a+=p.r*dt;return p
 }
 function present(r){
  const last=r.snaps.at(-1);if(!last)return null
  const p=coast(pack(last.s),Math.min(COAST,now()-last.t));p.speed=Math.hypot(p.u,p.v);return p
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
   const o=r.model.car;o.position.set(p.x,p.y,p.h);o.quaternion.setFromEuler(euler.set(p.roll,-p.pitch,p.a,'ZYX'))
   const speed=p.u;r.model.pose(p.steer,speed,p.br>.12,dt)
   const d=Math.hypot(p.x-eye.x,p.y-eye.y);r.label.scale.set(2.4,.6,1).multiplyScalar(Math.max(1,d/28))
   r.label.visible=d>3.5
   busy||=d<45&&Math.abs(speed)>.05
  }
  return busy
 }
 // Oriented-box contact against every rival. Each browser resolves only its own car,
 // so the response is applied with both masses in the impulse and once per side.
 const corners=p=>{const c=Math.cos(p.a),s=Math.sin(p.a);return [[NOSE,SIDE],[NOSE,-SIDE],[-TAIL,SIDE],[-TAIL,-SIDE]].map(([x,y])=>[p.x+c*x-s*y,p.y+s*x+c*y])}
 const axes=p=>[[Math.cos(p.a),Math.sin(p.a),HALF_L],[-Math.sin(p.a),Math.cos(p.a),SIDE]]
 const centre=p=>[p.x+Math.cos(p.a)*MID,p.y+Math.sin(p.a)*MID]
 function overlap(a,b){
  if(!b)return null
  const ca=centre(a),cb=centre(b),d=[ca[0]-cb[0],ca[1]-cb[1]]
  if(Math.hypot(...d)>2*HALF_L+.5)return null
  let best=null
  for(const [owner,[x,y]] of [...axes(a).map(v=>['a',v]),...axes(b).map(v=>['b',v])]){
   const project=p=>axes(p).reduce((s,[ux,uy,h])=>s+Math.abs(ux*x+uy*y)*h,0)
   const dist=d[0]*x+d[1]*y,depth=project(a)+project(b)-Math.abs(dist)
   if(depth<=0)return null
   if(!best||depth<best.depth)best={depth,owner,n:dist<0?[-x,-y]:[x,y]}
  }
  // The contact is the deepest corner of the car that hits the other's face.
  const [n0,n1]=best.n,pts=best.owner==='b'?corners(a):corners(b),dir=best.owner==='b'?-1:1
  best.point=pts.reduce((p,q)=>(q[0]*n0+q[1]*n1)*dir>(p[0]*n0+p[1]*n1)*dir?q:p)
  return best
 }
 function collide(){
  const t=now()
  for(const r of rivals.values()){
   const b=present(r),hit=overlap(car,b)
   // Cars that start inside each other (shared spawn, a reset, a lagging peer) pass through
   // as ghosts until they separate, instead of being flung apart.
   if(!hit){r.ghost=false;continue}
   if(r.ghost||hit.depth>.9||t-r.heard>.5){r.ghost=true;continue}
   const [nx,ny]=hit.n,[px,py]=hit.point,push=Math.min(.01,hit.depth*.6)
   car.x+=nx*push;car.y+=ny*push
   const ca=Math.cos(car.a),sa=Math.sin(car.a),cb=Math.cos(b.a),sb=Math.sin(b.a)
   const ax=px-car.x,ay=py-car.y,bx=px-b.x,by=py-b.y
   const va=[ca*car.u-sa*car.v-car.r*ay,sa*car.u+ca*car.v+car.r*ax]
   const vb=[cb*b.u-sb*b.v-b.r*by,sb*b.u+cb*b.v+b.r*bx]
   const vn=(va[0]-vb[0])*nx+(va[1]-vb[1])*ny;if(vn>=0)continue
   const arm=ax*ny-ay*nx,armB=bx*ny-by*nx
   const j=-1.3*vn/(2/M+arm*arm/Izz+armB*armB/Izz)
   const nu=nx*ca+ny*sa,nv=-nx*sa+ny*ca
   car.u+=nu*j/M;car.v+=nv*j/M;car.r+=j*arm/Izz
   car.impact=Math.max(car.impact,Math.min(1,-vn/13));car.shock+=Math.min(.3,-vn*.03)
   car.dx-=nu*Math.min(1.95,j/M*.15);car.dy-=nv*Math.min(1.12,j/M*.1)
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
  actions.profile?.send(me);emit()
 }
 return {
  join,leave,update,collide,spawn,profile,
  host:()=>join(newCode()),
  subscribe:f=>{listeners.add(f);return()=>listeners.delete(f)},
  get active(){return rivals.size>0},get state(){return state},get code(){return code},get error(){return error},get me(){return me},
  get drivers(){return [...rivals.values()].map(r=>({name:r.name,paint:r.paint,live:r.snaps.length>0}))},
  invite:()=>location.origin+location.pathname+'#room='+code
 }
}
