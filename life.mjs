// What makes the town feel lived in: chairs, cones, pots and scooters that tumble when hit, pigeons that take off,
// and the church bells. Objects sleep in the town's instanced props until something touches them.
import {shove} from './contact.mjs?v=1';
const LOOSE={cafe_table:14,chair:5,parasol:16,menu_board:7,pot_flowers:12,pot_olive:45,pot_lemon:35,box_hedge:50,bin:18,cone:2,barrier:9,crates:14,barrel:30,scooter:95,bicycle:14,gas_bottles:26,sacks:30,cable_reel:40,flower_cart:60,ladder:9};
const STEP=1/60,G=9.81,AWAKE=28,clamp=(v,a,b)=>Math.min(b,Math.max(a,v));

export function life({T,town,sounds,M,Izz}){
 const {ground}=town,V=T.Vector3,items=[],awake=new Set(),flock=[],near=new Map(),CELL=8,key=(x,y)=>Math.floor(x/CELL)*4096+Math.floor(y/CELL),m4=new T.Matrix4(),q=new T.Quaternion(),spin=new T.Quaternion(),a=new V(),b=new V(),n=new V(),one=new V(1,1,1);
 for(const k of town.kinds){
  if(k.name==='pigeon')for(let i=0;i<k.count;i++){const [x,y,z,yaw]=k.src.subarray(i*10,i*10+4);flock.push({k,i,home:[x,y,z],x,y,z,yaw,t:0,peck:Math.random()*6,up:0})}
  if(!LOOSE[k.name])continue
  for(let i=0;i<k.count;i++){
   const s=k.src.subarray(i*10,i*10+10),half=new V((k.size[3]-k.size[0])/2*s[4],(k.size[4]-k.size[1])/2*s[5],(k.size[5]-k.size[2])/2*s[6]),mid=new V((k.size[3]+k.size[0])/2*s[4],(k.size[4]+k.size[1])/2*s[5],(k.size[5]+k.size[2])/2*s[6]);
   const o={k,i,m:LOOSE[k.name],half,mid,r:Math.min(1,Math.hypot(half.x,half.y)*.78),scale:new V(s[4],s[5],s[6]),rest:s.slice(0,4),mat:k.mat.slice(i*16,i*16+16),p:new V(),q:new T.Quaternion(),v:new V(),w:new V(),calm:0};o.I=o.m*(half.x**2+half.y**2+half.z**2)/2.4;home(o);items.push(o);
   const c=key(o.p.x,o.p.y);(near.get(c)||near.set(c,[]).get(c)).push(o)
  }
 }
 function home(o){const [x,y,z,yaw]=o.rest;o.q.setFromAxisAngle(a.set(0,0,1),yaw);o.p.copy(o.mid).applyQuaternion(o.q).add(b.set(x,y,z));o.v.set(0,0,0);o.w.set(0,0,0);o.moved=false}
 function show(o){m4.compose(a.copy(o.mid).negate().applyQuaternion(o.q).add(o.p),o.q,o.scale);town.move(o.k,o.i,m4)}
 function kick(o,j,at){o.v.addScaledVector(j,1/o.m);o.w.addScaledVector(b.crossVectors(at,j),1/o.I);const w=o.w.length();if(w>14)o.w.multiplyScalar(14/w)}
 // One object, resting its eight corners on the street.
 function tumble(o,dt){
  o.v.z-=G*dt;o.p.addScaledVector(o.v,dt);const w=o.w.length();if(w>1e-4){spin.setFromAxisAngle(a.copy(o.w).divideScalar(w),w*dt);o.q.premultiply(spin).normalize()}
  const floor=ground.height(o.p.x,o.p.y,o.p.z+.6);let deep=0;
  if(floor>-900)for(let c=0;c<8;c++){
   const r=n.set(c&1?o.half.x:-o.half.x,c&2?o.half.y:-o.half.y,c&4?o.half.z:-o.half.z).applyQuaternion(o.q),pen=floor-(o.p.z+r.z);if(pen<=0)continue
   deep=Math.max(deep,pen);const arm=r.clone(),v=b.crossVectors(o.w,arm).add(o.v),vz=v.z,slip=Math.hypot(v.x,v.y),k=1/(1/o.m+(arm.x**2+arm.y**2)/o.I);
   const jn=Math.max(0,-(vz<-1?1.28:1)*vz)*k*.55,jt=Math.min(.55*jn+o.m*G*dt*.2,slip*k*.35);kick(o,new V(slip?-v.x/slip*jt:0,slip?-v.y/slip*jt:0,jn),arm)
  }
  if(deep){o.p.z+=deep*.6;o.w.multiplyScalar(1-2.2*dt);o.v.x*=1-1.2*dt;o.v.y*=1-1.2*dt}
  for(const s of ground.walls(o.p.x,o.p.y,o.r)){
   if(s.top<o.p.z||s.bottom>o.p.z+.3)continue
   const ex=s.bx-s.ax,ey=s.by-s.ay,t=((o.p.x-s.ax)*ex+(o.p.y-s.ay)*ey)/(ex*ex+ey*ey),d=(o.p.x-s.ax)*s.nx+(o.p.y-s.ay)*s.ny,side=Math.sign(d)||1,gap=Math.abs(d)-o.r*.55;if(t<0||t>1||gap>=0)continue
   o.p.x-=s.nx*side*gap;o.p.y-=s.ny*side*gap;const vn=(o.v.x*s.nx+o.v.y*s.ny)*side;if(vn<0){o.v.x-=1.35*vn*s.nx*side;o.v.y-=1.35*vn*s.ny*side}
  }
  o.calm=o.v.lengthSq()<.02&&w<.35&&deep?o.calm+dt:0
 }
 // A car {x,y,a,h,u,v,r} pushing into an object. The player's own car feels it.
 function hit(o,c,box,own){
  const co=Math.cos(c.a),si=Math.sin(c.a),dx=o.p.x-c.x,dy=o.p.y-c.y,x=dx*co+dy*si,y=-dx*si+dy*co,px=clamp(x,-box.tail,box.nose),py=clamp(y,-box.side,box.side);let lx=x-px,ly=y-py,d=Math.hypot(lx,ly);
  if(d>o.r||Math.abs(o.p.z-(c.h+.6))>1.1+o.half.z)return false
  if(d<1e-3){const f=box.nose-x,l=box.side-Math.abs(y);if(f<l||x<0&&box.tail+x<l){lx=Math.sign(x);ly=0;d=-Math.min(f,box.tail+x)}else{lx=0;ly=Math.sign(y)||1;d=-l}}else{lx/=d;ly/=d}
  const nx=lx*co-ly*si,ny=lx*si+ly*co,deep=o.r-d,wx=co*c.u-si*c.v-c.r*(py*co+px*si),wy=si*c.u+co*c.v+c.r*(px*co-py*si),vn=(wx-o.v.x)*nx+(wy-o.v.y)*ny;o.p.x+=nx*deep;o.p.y+=ny*deep;
  if(vn>0){
   const j=vn*1.25*o.m,low=clamp(.42+c.h-o.p.z,-o.half.z,o.half.z*.6);kick(o,new V(nx*j,ny*j,j*Math.min(.24,.03*vn)),a.set(-nx*o.r*.6,-ny*o.r*.6,low));o.w.z+=(Math.random()-.5)*vn*.35;
   if(own){const ax=px*co-py*si,ay=px*si+py*co;shove(c,{n:[-nx,-ny],depth:0},{j:j*.9,speed:Math.min(5,vn)*Math.min(1,o.m/40),arm:ax*-ny-ay*-nx},M,Izz);if(vn>1.5)sounds?.knock(o.m,vn)}
  }
  if(!o.moved||!awake.has(o)){o.moved=true;o.calm=0;awake.add(o);if(awake.size>AWAKE){const old=awake.values().next().value;awake.delete(old)}}
  return true
 }
 function scare(x,y,r){for(const p of flock)if(!p.t&&Math.hypot(p.x-x,p.y-y)<r){p.t=.001;const d=Math.atan2(p.y-y,p.x-x)+(Math.random()-.5);p.dir=d;p.turn=(Math.random()<.5?-1:1)*(.25+Math.random()*.3);p.back=11+Math.random()*12;p.late=Math.random()*.25;if(!p.k.told){p.k.told=true;sounds?.wings(p.x,p.y);setTimeout(()=>p.k.told=false,700)}}}
 function fly(p,dt){
  p.peck+=dt;
  if(!p.t){const s=Math.max(0,Math.sin(p.peck*1.3)*Math.sin(p.peck*7));if(s!==p.up){p.up=s;q.setFromAxisAngle(a.set(0,0,1),p.yaw);spin.setFromAxisAngle(b.set(0,1,0),s*.7);m4.compose(a.set(p.x,p.y,p.z),q.multiply(spin),one);town.move(p.k,p.i,m4)}return false}
  p.t+=dt;const t=p.t-p.late;if(t<0)return true
  const left=p.back-t,home_=left<4,v=home_?6:Math.min(9,3+t*5);
  if(home_){const dx=p.home[0]-p.x,dy=p.home[1]-p.y,d=Math.hypot(dx,dy);p.dir=Math.atan2(dy,dx);const s=Math.min(d,Math.max(d/Math.max(.3,left),1)*dt*1.05);p.x+=Math.cos(p.dir)*s;p.y+=Math.sin(p.dir)*s;p.z+=(p.home[2]-p.z)*Math.min(1,dt/Math.max(.2,left)*1.6);if(left<=.05||d<.08){Object.assign(p,{t:0,x:p.home[0],y:p.home[1],z:p.home[2],up:-1});return true}}
  else{p.dir+=p.turn*dt;p.x+=Math.cos(p.dir)*v*dt;p.y+=Math.sin(p.dir)*v*dt;p.z+=(p.z<p.home[2]+13?3.6:0)*dt}
  p.yaw=p.dir;const beat=Math.abs(Math.sin(p.peck*21));q.setFromAxisAngle(a.set(0,0,1),p.dir);spin.setFromAxisAngle(b.set(0,1,0),-.25);m4.compose(a.set(p.x,p.y,p.z),q.multiply(spin),n.set(1,1+beat*2.1,1-.25*beat));town.move(p.k,p.i,m4);return true
 }
 let clock=0,bell=25;
 return {
  // Run dt seconds with the player's car and any others {x,y,a,h,u,v,r,box}. Returns whether anything moved.
  run(dt,car,box,others){
   clock+=Math.min(dt,.2);let busy=false;
   while(clock>=STEP){
    clock-=STEP;const fast=Math.hypot(car.u,car.v)>.05||awake.size;
    if(fast)for(let i=-1;i<2;i++)for(let j=-1;j<2;j++)for(const o of near.get(key(car.x+i*CELL,car.y+j*CELL))||[])if(!o.moved)hit(o,car,box,true)
    for(const o of awake){hit(o,car,box,true);for(const c of others)if(Math.abs(c.x-o.p.x)<5&&Math.abs(c.y-o.p.y)<5)hit(o,{x:c.x,y:c.y,a:c.a,h:c.z,u:c.u,v:0,r:0},c.box);tumble(o,STEP);if(o.calm>.5)awake.delete(o)}
    if(Math.hypot(car.u,car.v)>1.2)scare(car.x,car.y,6.5);for(const p of flock)busy=fly(p,STEP)||busy;
    if((bell-=STEP)<0){bell=170;sounds?.bell(...town.meta.tower,3)}
   }
   for(const o of awake)show(o);return busy||awake.size>0
  },
  // Things knocked over that are now lying still can be hit again: they stay in reach of the car.
  settle(car){for(const o of items)if(o.moved&&!awake.has(o)&&Math.abs(o.p.x-car.x)<4&&Math.abs(o.p.y-car.y)<4)awake.add(o)},
  honk(x,y){scare(x,y,15)},
  reset(){for(const o of items)if(o.moved){home(o);m4.fromArray(o.mat);town.move(o.k,o.i,m4)}awake.clear()}
 }
}
