// Traffic in the town and on the country roads. Every car follows a route of lanes and turns, brakes for bends, keeps its distance to whatever is in the way,
// waits for its turn at junctions, loses its patience, and can be hit: a knocked car slides off its line and crumples
// (crash.mjs), then finds its way back, or stays put with its hazards on. Pure simulation, no drawing: fleet.mjs shows it and checks.mjs drives it.
import {GS_BOX,overlap} from './contact.mjs?v=2';
import {outline,Shell,scrape,clash} from './crash.mjs?v=3';
const TICK=1/60,DT=1/360,WRECK=.2,SENSE=5,FREE=999,RANGE=950,CITY=8.4,GAP=1.7,HEADWAY=.85,PULL=1.9,BRAKE=2.6,GRIP=6.5,TAU=2*Math.PI;
const MIX={pulcino:5,scatola:4,berlina:4,marea:5,falcata:2,calabrone:4,bottega:3,navetta:1,vigile:1,rondine:4};
const TOP={calabrone:13.5,navetta:19,bottega:20,pulcino:21};   // metres per second flat out; everyone else keeps up
const wrap=a=>a-TAU*Math.round(a/TAU),clamp=(v,a,b)=>Math.min(b,Math.max(a,v));
const random=seed=>()=>{seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};

// A path with lengths along it, sampled every half metre.
function track(points,extra){
 const pts=[points[0]];let left=.5;
 for(let i=1;i<points.length;i++){
  let [ax,ay]=points[i-1];const [bx,by]=points[i];let d=Math.hypot(bx-ax,by-ay);
  while(d>=left){ax+=(bx-ax)*left/d;ay+=(by-ay)*left/d;pts.push([ax,ay]);d-=left;left=.5}
  left-=d
 }
 const end=points.at(-1);if(Math.hypot(end[0]-pts.at(-1)[0],end[1]-pts.at(-1)[1])>.05)pts.push(end);else pts[pts.length-1]=end;
 const at=[0];for(let i=1;i<pts.length;i++)at.push(at[i-1]+Math.hypot(pts[i][0]-pts[i-1][0],pts[i][1]-pts[i-1][1]));
 return {pts,at,len:at.at(-1),...extra}
}
function point(t,s,out){
 const n=t.pts.length-2,i=clamp(Math.floor(s*2),0,n);let k=i;while(k<n&&t.at[k+1]<s)k++;while(k>0&&t.at[k]>s)k--;
 const f=(s-t.at[k])/Math.max(1e-6,t.at[k+1]-t.at[k]),a=t.pts[k],b=t.pts[k+1];out.x=a[0]+(b[0]-a[0])*f;out.y=a[1]+(b[1]-a[1])*f;return out
}
// How fast a track can be driven: slower in bends, and early enough before them. One value every 2 m.
function pace(t,limit){
 const n=Math.max(1,Math.ceil(t.len/2))+1,A={x:0,y:0},B={x:0,y:0},C={x:0,y:0};t.pace=limit;t.top=new Float32Array(n);
 for(let i=n-1;i>=0;i--){
  const s=Math.min(t.len,i*2),d=Math.min(7,Math.max(1,t.len/3)),m=clamp(s,d,Math.max(d,t.len-d));point(t,m-d,A);point(t,m,B);point(t,m+d,C);
  const bend=Math.abs(wrap(Math.atan2(C.y-B.y,C.x-B.x)-Math.atan2(B.y-A.y,B.x-A.x)))/d;t.top[i]=Math.min(limit*1.12,Math.sqrt(3/Math.max(1e-4,bend)),i<n-1?Math.sqrt(t.top[i+1]**2+6.8):99)
 }
 return t
}
const heading=(t,end)=>{const p=end?t.pts.slice(-3):t.pts.slice(0,3);return Math.atan2(p.at(-1)[1]-p[0][1],p.at(-1)[0]-p[0][0])};

// Lanes from the map, joined at the nodes by curves; every turn knows which others it crosses.
export function network(meta){
 const lanes=meta.lanes.map(l=>pace(track(l.p,{a:l.a,b:l.b,lane:true,open:!!l.v,next:[],limit:99,bend:0}),l.v||CITY)),tracks=[...lanes],nodes=meta.nodes.map(()=>({turns:[],users:[]}));
 for(const from of lanes)for(const to of lanes){
  if(to.a!==from.b||to.b===from.a&&lanes.some(l=>l.a===from.b&&l.b!==from.a))continue
  const p=from.pts.at(-1),q=to.pts[0],a=heading(from,true),b=heading(to,false),sharp=Math.abs(wrap(b-a)),k=Math.hypot(q[0]-p[0],q[1]-p[1])*Math.max(.42,Math.min(.8,Math.tan(sharp/4)/Math.sin(sharp/2)/1.5||0)),c1=[p[0]+Math.cos(a)*k,p[1]+Math.sin(a)*k],c2=[q[0]-Math.cos(b)*k,q[1]-Math.sin(b)*k];
  const curve=Array.from({length:25},(_,i)=>{const t=i/24,u=1-t;return [0,1].map(j=>u*u*u*p[j]+3*u*u*t*c1[j]+3*u*t*t*c2[j]+t*t*t*q[j])}),bend=wrap(b-a),turn=track(curve,{node:from.b,from,to,bend});
  turn.limit=clamp(Math.sqrt(2.5*turn.len/Math.max(.05,Math.abs(bend))),3.4,99);pace(turn,Math.min(from.pace,to.pace));turn.next=[to];from.next.push(turn);nodes[from.b].turns.push(turn);tracks.push(turn)
 }
 for(const {turns} of nodes)for(const t of turns)t.crosses=new Set(turns.filter(o=>o!==t&&o.from!==t.from&&t.pts.some(p=>o.pts.some(q=>Math.hypot(p[0]-q[0],p[1]-q[1])<2.5))));
 tracks.forEach((t,i)=>t.id=i);return {lanes,tracks,nodes}
}

// kinds: the models with their boxes and paints. hidden(x,y): may a car appear or vanish there unseen?
export function traffic({meta,ground,kinds,count=34,seed=11,hidden=()=>true}){
 const {lanes,tracks,nodes}=network(meta),spots=lanes.flatMap(l=>Array.from({length:Math.max(1,Math.floor(l.len/9)-1)},(_,i)=>({l,s:Math.min(l.len/2,5)+i*9,x:0,y:0,...point(l,Math.min(l.len/2,5)+i*9,{})}))),pick=random(seed),chance=random(seed+1),cars=[],events=[],draw=(list,weight)=>{let r=pick()*list.reduce((s,k)=>s+weight(k),0);return list.find(k=>(r-=weight(k))<=0)||list[0]};
 const P={x:0,y:0},Q={x:0,y:0};let made=0,ticks=0,follower=false,crowd=[];
 function make(kind,extra){
  const [nose,tail,side,height]=kind.box,m=(nose-tail)*side*2*height*105,front=Math.max(...kind.wheels.map(w=>w.x)),rear=Math.min(...kind.wheels.map(w=>w.x));
  return {id:made++,kind,box:{nose,tail:-tail,side},m,I:m*((nose-tail)**2+4*side*side)/12,front,rear,colour:Math.floor(pick()*kind.colors.length),x:0,y:0,z:0,a:0,pitch:0,roll:0,dive:0,ox:0,oy:0,oa:0,vx:0,vy:0,w:0,v:0,u:0,r:0,spin:0,steer:0,person:Math.floor(pick()*97),answer:0,brake:false,blink:0,flash:0,hold:0,lost:0,wait:0,jolt:0,shell:null,dead:false,news:false,told:0,patience:2+pick()*4,pitchOf:.85+pick()*.4,mood:.8+pick()*.4,...extra}
 }
 // The point d metres ahead of (or behind) a car's own position on its route.
 function ahead(c,d,out){
  let s=c.s+d,i=0;if(s<0){if(c.prev)return point(c.prev,Math.max(0,c.prev.len+s),out);return point(c.path[0],s,out)}
  while(s>c.path[i].len){s-=c.path[i].len;if(!c.path[++i]){if(follower)return point(c.path[i-1],c.path[i-1].len+s,out);extend(c)}}
  return point(c.path[i],s,out)
 }
 function extend(c){
  const last=c.path.at(-1),busy=t=>cars.reduce((n,o)=>n+(o.path?.[0]===(t.to||t)),0);
  if(last.next.length===1){c.path.push(last.next[0]);return}
  const wide=c.box.side>.93;let best,score=-1;for(const t of last.next){const v=chance()*(wide&&Math.abs(t.bend)>.5?.35:1)/(1+.6*busy(t));if(v>score){score=v;best=t}}
  c.path.push(best)
 }
 function place(c){   // pose on the route, plus whatever a knock added
  ahead(c,c.front,P);const fx=P.x,fy=P.y;ahead(c,c.rear,P);const k=-c.rear/(c.front-c.rear),a=Math.atan2(fy-P.y,fx-P.x);
  c.x=P.x+(fx-P.x)*k+c.ox;c.y=P.y+(fy-P.y)*k+c.oy;c.a=a+c.oa
 }
 function settle(c){  // stand on the street
  const co=Math.cos(c.a),si=Math.sin(c.a),top=(c.z||1e3)+.7,h=(x,y)=>{const v=ground.height(c.x+co*x-si*y,c.y+si*x+co*y,top,P);return v<-900?c.z:v},f=h(c.front,0),r=h(c.rear,0),l=h(0,c.box.side*.8),q=h(0,-c.box.side*.8),k=-c.rear/(c.front-c.rear);
  c.z=r+(f-r)*k;c.pitch=Math.atan2(f-r,c.front-c.rear);c.roll=Math.atan2(l-q,1.6*c.box.side)
 }
 const clear=(x,y,r)=>cars.every(o=>o.parked||Math.hypot(o.x-x,o.y-y)>r)&&crowd.every(o=>Math.hypot(o.x-x,o.y-y)>r+10);
 const reach=(x,y)=>Math.min(...crowd.map(o=>Math.hypot(o.x-x,o.y-y)));
 // Traffic lives around the drivers: somewhere near one of them, and much denser in town than on the open road.
 function enter(c,unseen){
  const who=crowd[Math.floor(pick()*crowd.length)],near=[];let all=0;for(const p of spots)if(Math.abs(p.x-who.x)<RANGE&&Math.hypot(p.x-who.x,p.y-who.y)<RANGE-40)near.push([p,all+=p.l.open?1:13]);
  for(let i=0;near.length&&i<60;i++){
   const r=pick()*all;let a=0,b=near.length-1;while(a<b){const m=a+b>>1;if(near[m][1]>r)b=m;else a=m+1}
   const {l}=near[a][0],s=clamp(near[a][0].s+pick()*8,0,l.len-1);point(l,s,P);
   if(!clear(P.x,P.y,l.open?24:8.5)||unseen&&!hidden(P.x,P.y))continue
   Object.assign(c,{path:[l],s,prev:null,ox:0,oy:0,oa:0,vx:0,vy:0,w:0,v:unseen||l.open?Math.min(l.top[Math.floor(s/2)],l.pace*.5):0,hold:0,lost:0,wait:0,z:0,turn:null,shell:null,dead:false,idle:0});extend(c);place(c);settle(c);return true
  }
  return false
 }
 // Fill the streets.
 crowd=[{...meta.spawn,...{a:meta.spawn.a}}];
 for(const [x,y,a] of meta.parked){const kind=draw(kinds.filter(k=>k.box[2]<.93&&k.id!=='vigile'),k=>MIX[k.id]||2),c=make(kind,{parked:true,x,y,a,home:[x,y,a]});settle(c);cars.push(c)}
 const roster=[];for(let i=0;i<count;i++){const c=make(draw(kinds,k=>(MIX[k.id]||2)/(1+3*cars.filter(o=>!o.parked&&o.kind===k).length)));if(enter(c,false)){cars.push(c);roster.push(c)}}
 // The first so many of the roster are out driving, always at the end of cars. The others do not exist for anyone.
 const moving=[...roster];let wanted=roster.length;
 const join=()=>{const c=roster[moving.length];moving.push(c);cars.push(c)},trim=n=>{while(moving.length>n){release(moving.pop());cars.pop()}};

 // What is in the way: the first thing whose body reaches into this car's corridor.
 function sense(c){
  const reach=8+c.v*2.4+(c.v>9?c.v*c.v/8:0),near=[];
  for(const o of cars)if(o!==c&&(!o.parked||o.ox||o.oy)&&Math.abs(o.x-c.x)<reach+6&&Math.abs(o.y-c.y)<reach+6)near.push(o)
  for(const o of crowd)if(Math.abs(o.x-c.x)<reach+6&&Math.abs(o.y-c.y)<reach+6)near.push(o)
  c.gap=FREE;c.lead=0;c.by=null;
  for(let d=c.box.nose+.2;near.length&&d<c.box.nose+reach;d+=d<24?.8:2){
   ahead(c,d,P);
   for(const o of near){
    const b=o.box,co=Math.cos(o.a),si=Math.sin(o.a),dx=P.x-o.x,dy=P.y-o.y,x=dx*co+dy*si,y=-dx*si+dy*co;
    if(x>b.nose+.15||x<-b.tail-.15||Math.abs(y)>b.side+c.box.side+.22)continue
    ahead(c,d+.5,Q);const l=Math.hypot(Q.x-P.x,Q.y-P.y)||1,go=((co*o.u-si*(o.v2||0))*(Q.x-P.x)+(si*o.u+co*(o.v2||0))*(Q.y-P.y))/l;
    c.gap=Math.max(.05,d-c.box.nose);c.lead=Math.max(0,go);c.by=o;return
   }
  }
 }
 // Junctions: take the turn only when nobody is crossing it and there is room to leave it.
 function claim(c){
  const turn=c.path[0].lane?c.path[1]:null;c.stop=FREE;if(!turn)return
  const line=c.path[0].len-c.s-c.box.nose-.3;if(c.turn===turn||line>9+c.v*2+c.v*c.v/7)return
  const node=nodes[turn.node],size=c.box.nose+c.box.tail+2,room=cars.every(o=>o===c||o.path?.[0]!==turn.to||o.s-o.box.tail>size||o.v>2.5);
  if(room&&!node.users.some(o=>turn.crosses.has(o.turn))){release(c);c.turn=turn;node.users.push(c)}else c.stop=Math.max(.02,line)
 }
 const release=c=>{if(c.turn){const u=nodes[c.turn.node].users,i=u.indexOf(c);if(i>=0)u.splice(i,1);c.turn=null}};
 function honk(c,long){events.push({type:'horn',x:c.x,y:c.y,pitch:c.pitchOf,long});c.flash=.5}

 function think(c,dt){   // speed from the road, the junction and the car ahead
  const t=c.path[0],mine=t=>Math.min(t.limit,t.pace*(t.pace>CITY?.55+.45*c.mood:c.mood)),far=30+c.v*c.v/3.4;let want=Math.min(TOP[c.kind.id]||99,mine(t),t.top[Math.min(t.top.length-1,Math.floor(c.s/2))]*(.6+.4*c.mood)),left=t.len-c.s;
  for(let i=1;i<c.path.length&&left<far;i++){const n=c.path[i];want=Math.min(want,Math.sqrt(Math.min(mine(n),n.top[0])**2+3.4*Math.max(0,left)));left+=n.len}
  const wish=(gap,lead)=>((GAP+Math.max(0,c.v*HEADWAY+c.v*(c.v-lead)/(2*Math.sqrt(PULL*BRAKE))))/Math.max(.05,gap))**2;
  let push=1-(c.v/want)**4;push-=Math.max(c.gap<FREE?wish(c.gap,c.lead):0,c.stop<FREE?wish(c.stop+GAP*.8,0):0);
  if(c.hold>0||c.lost>0||c.dead)push=-4;
  const acc=clamp(push*PULL,-7.5,PULL);c.v=Math.max(0,c.v+acc*dt);if(c.v<.12&&acc<0)c.v=0;
  c.brake=acc<-.7||c.v<.05;c.dive+=(clamp(-acc*.0075,-.014,.045)-c.dive)*Math.min(1,dt*7);
  const next=c.path[0].lane?c.path[1]:c.path[0],soon=c.path[0].lane?c.path[0].len-c.s<17+c.v*2:true;c.blink=c.lost>0||c.dead?3:soon&&next&&Math.abs(next.bend)>.45?(next.bend>0?1:2):0;
  // Patience: held up by a driver, not by the queue.
  if(c.v<.3&&c.by?.player){c.wait+=dt;if(c.wait>c.patience){honk(c,chance()<.35);c.wait=0;c.patience=1.6+chance()*5}}
  else if(c.v>1)c.wait=0
 }
 const loose=c=>c.vx||c.vy||c.w,shellOf=c=>c.shell??=new Shell(c.kind.ring??=outline(c.box,c.m,c.I));
 // A push on a car in the world frame. From here on it slides instead of driving its line.
 function shunt(c,fx,fy,m,dt){
  if(c.v){c.vx+=c.v*Math.cos(c.a);c.vy+=c.v*Math.sin(c.a);c.v=0}
  c.vx+=fx/c.m*dt;c.vy+=fy/c.m*dt;c.w=clamp(c.w+m/c.I*dt,-9,9);c.jolt+=Math.hypot(fx,fy)/c.m*dt;c.news=true;
  if(c.jolt>.25&&!c.parked)c.hold=Math.max(c.hold,1.2+chance()*2);if(c.shell?.crush>WRECK&&!c.parked)c.dead=true
 }
 // A knocked car: free motion against tyre friction, walls and other cars.
 function slide(c,dt){
  const speed=Math.hypot(c.vx,c.vy),brake=Math.min(1,GRIP*dt/Math.max(1e-6,speed)),dx=c.vx*dt,dy=c.vy*dt;c.vx-=c.vx*brake;c.vy-=c.vy*brake;c.w-=Math.sign(c.w)*Math.min(Math.abs(c.w),6*dt);c.jolt*=1-dt*4;
  c.ox+=dx;c.oy+=dy;c.x+=dx;c.y+=dy;c.oa+=c.w*dt;c.a+=c.w*dt;
  const shell=shellOf(c),b=motion(c),q=scrape(b,shell,ground.walls(c.x,c.y,3.4),dt),co=Math.cos(c.a),si=Math.sin(c.a);shell.calm(dt);
  if(q.fx||q.fy)shunt(c,co*q.fx-si*q.fy,si*q.fx+co*q.fy,q.m,dt)
  for(const o of cars){
   if(o===c||Math.abs(o.x-c.x)>6||Math.abs(o.y-c.y)>6||Math.abs(o.z-c.z)>1.5||loose(o)&&o.id<c.id)continue   // two sliding cars meet once
   const p=clash(motion(c),shell,motion(o),shellOf(o),dt);if(p&&!p.ghost){shunt(c,p.fx,p.fy,p.ma,dt);shunt(o,-p.fx,-p.fy,p.mb,dt)}
  }
 }
 // World motion of a car as a body in its own frame: driving along its nose plus sliding.
 function motion(c){const co=Math.cos(c.a),si=Math.sin(c.a);return {x:c.x,y:c.y,a:c.a,h:c.z,pitch:c.pitch,u:c.v+c.vx*co+c.vy*si,v:-c.vx*si+c.vy*co,r:c.w}}
 function tick(){
  const dt=TICK;ticks++;
  cars.forEach((c,i)=>{
   if(!c.parked&&!follower&&(ticks+i)%SENSE===0){sense(c);claim(c)}
   const sliding=loose(c);c.flash=Math.max(0,c.flash-dt);if(c.answer>0&&(c.answer-=dt)<=0)honk(c,chance()<.3);
   if(!c.parked){
    c.gap??=FREE;c.stop??=FREE;
    if(!follower)think(c,dt)
    c.s+=c.v*dt;
    while(c.s>c.path[0].len&&(c.path[1]||!follower)){if(!c.path[1])extend(c);c.s-=c.path[0].len;c.prev=c.path.shift();if(c.path.length<3&&!follower)extend(c)}
    if(c.turn&&c.path[0]===c.turn.to&&c.s>c.box.tail+.3)release(c)
    if(c.gap<FREE)c.gap-=c.v*dt-c.lead*dt||0;if(c.stop<FREE)c.stop-=c.v*dt;
    if(!sliding){   // drift back onto the line while driving; a badly turned car shuffles back
     const off=Math.hypot(c.ox,c.oy);if(off||c.oa){
      if(!c.lost&&!follower&&(off>1.6||Math.abs(wrap(c.oa))>.6))c.lost=.01
      const k=c.dead?0:c.lost>14?dt*.6:c.lost?0:c.v*dt/3.2;c.ox-=c.ox*k;c.oy-=c.oy*k;c.oa=wrap(c.oa)*(1-k);if(off<.02&&Math.abs(c.oa)<.01)c.ox=c.oy=c.oa=0
      if(c.lost){c.lost+=dt;if(off<.25&&Math.abs(c.oa)<.12)c.lost=0}
     }
     if(c.hold>0&&(c.hold-=dt)<=0&&!follower)honk(c,true)
    }
    const a=c.a;place(c);if(!sliding&&c.v>.3)c.steer+=(clamp(wrap(c.a-a)/(c.v*dt)*(c.front-c.rear),-.6,.6)-c.steer)*.18
    c.spin+=c.v*dt
   }
   if(sliding&&!c.close)for(let k=0;k<6;k++)slide(c,dt/6)
   if(sliding||c.v||!c.z)settle(c)
   c.u=motion(c).u;
   if(!c.parked&&!follower){   // someone stuck for good, or left far behind, moves house when nobody is looking
    c.idle=c.v<.2&&!c.by?.player?(c.idle||0)+dt:0;
    if((ticks+i)%60===0){const d=reach(c.x,c.y);if((d>RANGE||d>28&&(c.idle>(c.dead?20:45)||c.lost>8))&&hidden(c.x,c.y)){release(c);if(enter(c,true))c.idle=0}}
   }
  })
 }
 // Up to two dented cars for the other browsers: fresh damage first, then everyone in turn for those who joined later.
 let round=0;
 function wrecks(){
  const all=cars.filter(c=>c.shell?.crush),fresh=all.filter(c=>c.sent!==c.shell.version).slice(0,2),out=fresh.length?fresh:all.length?[all[round++%all.length]]:[];
  return out.map(c=>{c.sent=c.shell.version;return [cars.indexOf(c),c.dead?1:0,...c.shell.pack()]})
 }
 // The player and the other drivers, as things to avoid.
 const person=(p,player)=>({x:p.x,y:p.y,a:p.a,u:p.u,v2:p.v,box:GS_BOX,player});
 let clock=0,close=[];
 return {
  cars,moving,events,tracks,nodes,
  // Move everything on by dt. Knocks happen in between, at the car's own physics rate (collide).
  // live: the player's car is moving too, and collide() will look after the cars around it.
  run(dt,player,others=[],live=true){
   crowd=[person(player,true),...others.map(o=>person(o,true))];if(!follower&&moving.length<wanted&&enter(roster[moving.length],true))join();clock+=Math.min(dt,1.2);while(clock>=TICK){clock-=TICK;tick()}
   for(const c of close)c.close=false;close=live?cars.filter(c=>Math.abs(c.x-player.x)<9&&Math.abs(c.y-player.y)<9):[];for(const c of close)c.close=true
  },
  // One physics step of the player's car (with its shell and push) against the cars around it. report tells the leader's browser.
  collide(car,report){
   for(const c of close){
    if(c.ghost){if(!overlap(car,c,GS_BOX,c.box))c.ghost=false;continue}   // born inside each other: let them drive apart
    if(Math.abs((car.h||0)-c.z)>1.5)continue
    const q=clash(car,car.shell,motion(c),shellOf(c),DT);if(!q)continue
    if(q.ghost){c.ghost=true;continue}
    const co=Math.cos(car.a),si=Math.sin(car.a);car.push(co*q.fx+si*q.fy,co*q.fy-si*q.fx,q.ma,DT);shunt(c,-q.fx,-q.fy,q.mb,DT)
   }
   for(const c of close){
    if(loose(c))slide(c,DT)
    if(report&&c.news&&ticks-c.told>4){c.news=false;c.told=ticks;report([cars.indexOf(c),c.vx,c.vy,c.w,...shellOf(c).pack()])}
   }
  },
  horn(x,y){for(const c of moving)if(Math.hypot(c.x-x,c.y-y)<26&&chance()<.55)c.answer=.35+chance()*.9},
  // Traffic on or off. Off clears the road at once; on, cars turn up one by one where nobody is looking.
  flow(on){wanted=on?roster.length:0;if(!on)trim(0)},
  // Multiplayer: one driver's browser runs the traffic; the others follow it.
  follow(on){if(on!==follower){follower=on;for(const n of nodes)n.users.length=0;for(const c of moving)c.turn=null}},
  state(){const r=v=>Math.round(v*100)/100;return [moving.map(c=>[c.path[0].id,r(c.s),c.path[1]?.id??-1,c.path[2]?.id??-1,r(c.v),r(c.ox),r(c.oy),r(c.oa),(c.brake?1:0)+c.blink*2+(c.flash>.3?8:0)+(c.shell?.crush?16:0)]),cars.flatMap((c,i)=>c.parked&&(c.ox||c.oy||c.oa)?[[i,r(c.x),r(c.y),r(c.a)]]:[]),wrecks()]},
  apply([rows,shoved,bent=[]]){
   const n=Math.min(rows.length,roster.length);trim(n);while(moving.length<n)join();
   rows.forEach((q,i)=>{const c=moving[i];if(!c||!Array.isArray(q)||!q.every(Number.isFinite)||!tracks[q[0]])return;const {x,y,a}=c;c.path=[q[0],q[2],q[3]].filter(t=>tracks[t]).map(t=>tracks[t]);c.s=q[1];if(c.prev&&c.prev.next.indexOf(c.path[0])<0)c.prev=null
    c.v=q[4];c.ox=q[5];c.oy=q[6];c.oa=q[7];c.brake=!!(q[8]&1);c.blink=q[8]>>1&3;if(q[8]&8&&c.flash<.1)honk(c,false);place(c);const dx=x-c.x,dy=y-c.y,d=Math.hypot(dx,dy);if(d<6){c.ox+=dx*.8;c.oy+=dy*.8;c.oa+=wrap(a-c.a)*.8;place(c)}else{c.z=0;settle(c)}});
   moving.forEach((c,i)=>{if(rows[i]&&!(rows[i][8]&16)&&c.shell?.crush&&ticks-c.told>90){c.shell=null;c.dead=false}});
   for(const [i,dead,...pack] of bent){const c=cars[i];if(c&&shellOf(c).unpack(pack))c.dead=dead===1}
   for(const [i,x,y,a] of shoved){const c=cars[i];if(!c?.parked||!Number.isFinite(x+y+a))continue;c.ox+=x-c.x;c.oy+=y-c.y;c.oa+=a-c.a;c.x=x;c.y=y;c.a=a;settle(c)}
  },
  bump([i,vx,vy,w,...pack]){const c=cars[i];if(c&&[vx,vy,w].every(Number.isFinite)){if(shellOf(c).unpack(pack)&&c.shell.crush>WRECK&&!c.parked)c.dead=true;c.v=0;c.vx=clamp(vx,-15,15);c.vy=clamp(vy,-15,15);c.w=clamp(w,-9,9);c.hold=2}}
 }
}
