// SI units. Vehicle X forward, Y left, Z up. Four rotating wheels, a sprung body and a shell that crumples (crash.mjs).
import {outline,Shell,scrape,bentWheel} from './crash.mjs?v=3'
export const DT=1/360, M=1740, G=9.81, R=.322, Izz=2990, L=2.78;
export const clamp=(a,b,c)=>Math.min(c,Math.max(b,a));
const mix=(a,b,k)=>a+(b-a)*k;
const ax=L*.464,bx=L-ax, ratios=[3.19,2.804,1.531,1,.753], finalDrive=4.08;
const curve=[[0,102],[800,155],[1500,201],[2600,245],[3800,270],[4800,285],[5800,270],[6250,241],[6640,5]];
const torque=r=>{for(let i=1;i<curve.length;i++)if(r<=curve[i][0])return mix(curve[i-1][1],curve[i][1],(r-curve[i-1][0])/(curve[i][0]-curve[i-1][0]));return 0};
const approach=(a,b,rate,dt)=>a+clamp(b-a,-dt*rate,dt*rate);
const spring=(s,x,v,goal,w,d,t)=>{s[v]+=((goal-s[x])*w*w-2*d*w*s[v])*t;s[x]+=s[v]*t};
// Bumpers at x 2.28 and -2.62. Wheels climb anything up to CLIMB; taller faces are walls, shorter ones steps.
// Pitch and roll stop short of a rollover.
const NOSE=2.28,TAIL=2.62,MID=(NOSE-TAIL)/2,HALF_L=(NOSE+TAIL)/2,CLIMB=.6,TIP=1.1,LEAN=.7,IP=2770,IR=762;
export const RING=outline({nose:NOSE,tail:TAIL,side:.86},M,Izz);
// An airbag fires when the car loses this much forward speed within a tenth of a second (m/s), as in a 22 km/h wall hit.
const BAG=6.2;
// How far belt, seat and side glass let the driver's head go: position, speed, limits.
const REACH=[['hx','dx',-.13,.25],['hy','dy',-.17,.17],['nod','dnod',-.22,.4],['tilt','dtilt',-.3,.3]];
// An endless flat floor, for tests and until the map loads. height() also reports the slope.
const FLAT={height:(x,y,top,slope)=>(slope.gx=slope.gy=0),walls:()=>[],spawn:{x:0,y:0,a:0}};
const slope={gx:0,gy:0};
const road=(x,y)=>.0016*Math.sin(x*1.52+y*.32)+.00065*Math.sin(x*3.71-y*2.35)+.00115*Math.sin(.53*x+.71*y)+.00056*Math.sin(5.3*y+1.41*x);
export class GS {
 constructor(ground=FLAT){this.ground=ground;this.shell=new Shell(RING);this.reset()}
 reset(){
 const {x,y,a}=this.ground.spawn,h=this.ground.height(x,y,Infinity,slope);
 Object.assign(this,{x,y,a,h,u:0,v:0,r:0,vz:0,pitch:0,q:0,roll:0,p:0,
   steer:0,steerRate:0,th:0,br:0,hand:0,gear:1,rpm:760,shift:0,swap:0,ax:0,ay:0,load:0,slip:0,abs:false,
   hx:0,hy:0,hz:0,dx:0,dy:0,dz:0,nod:0,dnod:0,tilt:0,dtilt:0,time:0,impact:0,distance:0,shock:0,
   wheels:[1,-1,1,-1].map((s,i)=>({x:i<2?ax:-bx,y:s*(i<2?.7675:.7575),rpm:0,w:0,fx:0,fy:0,fz:0,abs:1,slip:0,lat:0,skid:0,road:h,gu:0,gv:0,front:i<2,toe:0,rub:0,flat:0}))});
 this.mend()
 }
 mend(){
  Object.assign(this,{jolt:0,bag:0,leak:0,heat:0,life:1,seen:-1});for(const z of this.wheels)z.toe=z.rub=z.flat=0;
  this.shell.reset()
 }
 // As good as new, right where it stands. Straightened bodywork needs its room back, so the car moves over to the nearest
 // spot where it touches nothing. taken(spot): does something other than a wall stand there?
 repair(taken=()=>false){
  this.mend();const {x,y,a,h,pitch}=this,spot={x,y,a,h,pitch,u:0,v:0,r:0},whole=new Shell(RING),walls=this.ground.walls(x+Math.cos(a)*MID,y+Math.sin(a)*MID,HALF_L+2.2);
  const free=()=>{const q=scrape(spot,whole,walls,DT);if(!q.fx&&!q.fy)return !taken(spot);whole.reset();return false};
  for(let k=0;k<=24;k++)for(let i=0;i<(k?24:1);i++){
   const way=a+i*Math.PI/12;spot.x=x+Math.cos(way)*k*.05;spot.y=y+Math.sin(way)*k*.05;
   if(free()){this.x=spot.x;this.y=spot.y;return}
  }
 }
 get speed(){return Math.hypot(this.u,this.v)}
 change(g){if(this.gear==g)return;this.gear=g;this.shift=.315;this.shock+=.095}
 step(keys,dt=DT){
  this.time+=dt;this.shift=Math.max(0,this.shift-dt);this.shock*=Math.exp(-dt*12);this.impact*=Math.exp(-dt*6)
  const speed=this.speed;let rev=this.gear===-1;const gas=rev?keys.back:keys.gas, foot=rev?keys.gas:keys.back;
  if(foot>.35&&gas<.05&&speed<.34&&this.hand<.15){this.swap+=dt;if(this.swap>(rev?.14:.47)){this.change(rev?1:-1);rev=!rev;this.swap=0}}else this.swap=0;
  this.th=approach(this.th,gas,gas>this.th?3.9:8,dt);
  this.br=approach(this.br,Math.max(foot,keys.brake||0),8,dt);
  this.hand=approach(this.hand,keys.hand,keys.hand?15:10,dt);
  const maxAngle=keys.analog?.555:.555/(1+.012*speed*speed)**.67;
  const target=keys.steer*maxAngle;
  // Finite steering-wheel acceleration and damping, with faster unwinding at speed.
  const centering=Math.abs(keys.steer)<.01;
  const rate=centering ? .515+.135*Math.tanh(speed/9)
    : keys.analog ? .74 : .425/(1+.021*speed);
  const desired=clamp((target-this.steer)*(centering?8.2:6.7),-rate,rate);
  this.steerRate+=(desired-this.steerRate)*(1-Math.exp(-dt*(centering?13:10.8)));
  const before=this.steer;
  this.steer=clamp(before+this.steerRate*dt,-.555,.555);
  if((target-before)*(target-this.steer)<=0){this.steer=target;this.steerRate=0}
  const w=this.wheels, out=(w[2].w+w[3].w)*.5*(rev?-1:1);
  let ratio=ratios[this.gear<0?0:this.gear]*finalDrive;
  const turbine=Math.max(0,this.u/R*ratio*9.5493);
  if(!rev&&this.shift===0&&this.hand<.15){
   const up=2360+this.th*3930,down=1040+this.th*1760;
   if(this.br<.05&&turbine>up&&this.gear<4)this.change(this.gear+1);
   else if(turbine<down&&this.gear>1&&turbine*ratios[this.gear-1]/ratios[this.gear]<5860)this.change(this.gear-1)
  }
  ratio=ratios[this.gear<0?0:this.gear]*finalDrive;
  const stall=760+this.th*1600, coupled=Math.max(0,out*ratio*9.5493);
  const engineTarget=this.life<.02?0:Math.max(stall,coupled+this.th*clamp(285-.038*coupled,12,270));
  this.rpm=mix(this.rpm,Math.min(6650,engineTarget),1-Math.exp(-dt*(this.shift>0?10:17)))
  const converter=1+.49*clamp(1-coupled/Math.max(1,this.rpm),0,1)**1.5;
  const powercut=this.shift>0?1-.83*Math.sin(Math.PI*this.shift/.315):1;
  const overrun=(1-this.th)*clamp((coupled-900)/550,0,1)*(9+.0058*this.rpm);
  const engine=torque(this.rpm)*this.life*this.th*converter*powercut*(1-clamp((coupled-6350)/225,0,1))-overrun;
  const drive=Math.min(engine*ratio*.876,2240+Math.min(510,Math.abs(this.u)*63))*(rev?-1:1)*(1-this.hand);
  this.load=engine/285
  const ca=Math.cos(this.a),sa=Math.sin(this.a);
  let FX=-.395*this.u*Math.abs(this.u)-.013*M*G*Math.tanh(this.u*1.9),FY=-.71*this.v*Math.abs(this.v),YAW=0;
  let FZ=-M*G,MP=0,MR=0;this.slip=0;this.abs=false;
  for(const z of w){
    const x=z.x,y=z.y,fr=z.front,px=this.x+ca*x-sa*y,py=this.y+sa*x+ca*y;
    // A wheel climbs onto ground up to CLIMB above it; anything taller is a wall.
    const rest=this.h+this.pitch*x+this.roll*y,found=this.ground.height(px,py,rest+CLIMB,slope);
    const elevation=found>-999?found+road(px,py):z.road, wheelV=clamp((elevation-z.road)/dt,-12,12);z.road=elevation
    const compression=elevation-rest;
    const damping=wheelV-this.vz-this.q*x-this.p*y;
    const ref=M*G*(fr?.536:.464)/2;
    const fz=z.fz=clamp(ref+(fr?33200:29800)*compression+(damping>0?2190:3270)*damping-(fr?15650:11850)*this.roll*y+Math.max(0,compression-.066)*195000,0,ref*3.4);
    FZ+=fz;MP+=fz*x;MR+=fz*y;
    // The ground pushes along its normal: on slopes part of the load acts along the road.
    const gu=z.gu=clamp(slope.gx*ca+slope.gy*sa,-3,3),gv=z.gv=clamp(slope.gy*ca-slope.gx*sa,-3,3);
    FX-=fz*gu;FY-=fz*gv;YAW+=y*fz*gu-x*fz*gv;
    const st=(fr?Math.atan2(Math.tan(this.steer),1-y*Math.tan(this.steer)/L):0)+z.toe;
    const cs=Math.cos(st),sn=Math.sin(st),vx=this.u-this.r*y,vy=this.v+this.r*x;
    const lon=vx*cs+vy*sn,lat=-vx*sn+vy*cs;
    const denom=Math.max(2.3,Math.abs(lon)),k=(R*z.w-lon)/denom;
    if(this.br>.12&&Math.abs(lon)>2.6&&(fr||this.hand<.08)&&k*Math.sign(lon)<-.155){z.abs=Math.max(.08,z.abs-dt*18)}
    else z.abs=Math.min(1,z.abs+dt*4.8)
    this.abs||=z.abs<.96&&this.br>.15;
    const brake=(fr?2320:1090)*this.br*z.abs+(fr?0:3290*this.hand)+z.rub;
    const tq=fr?0:drive*.5;
    const inertia=fr?1.48:2.06;
    // Implicit wheel/ground coupling stabilises static contact through zero velocity.
    const free=z.w+tq*dt/inertia;
    const release=brake*dt/inertia;
    const omega=approach(free,0,1,release);
    const longitudinal=(omega*R-lon)/denom, lateral=-lat/denom;
    const mu=1.015*clamp(1-.105*(fz/ref-1),.76,1.17)*(1-.38*z.flat);
    const sx=longitudinal*10.8,sy=lateral*(fr?7.45:8.13), mag=Math.max(.000001,Math.hypot(sx,sy));
    const grip=mu*fz*Math.sin(1.63*Math.atan(mag-.19*(mag-Math.atan(mag))));
    const stiffness=grip*10.8/mag/denom;
    let fy=sy*grip/mag;let fx=(omega*R-lon)*stiffness/(1+stiffness*R*R*dt/inertia);
    if(Math.abs(lon)<21 || brake>0){
      for(let j=0;j<4;j++){
        const dx=(R*omega-lon-fx*R*R*dt/inertia)*10.8/denom;
        const m=Math.max(.000001,Math.hypot(dx,sy));
        const coeff=mu*fz*Math.sin(1.63*Math.atan(m-.19*(m-Math.atan(m))))/m;
        fx=(R*omega-lon)*10.8*coeff/(denom+10.8*coeff*R*R*dt/inertia);
        fy=sy*coeff;
      }
    }
    
    if(brake>0&&Math.abs(free-fx*R*dt/inertia)<=release){fx=sx*grip/mag;fy=sy*grip/mag}
    const relax=clamp(dt*Math.max(13,Math.abs(lon))/.222,.08,1)
    z.fx=fx;z.fy=mix(z.fy,fy,relax)
    const cap=Math.max(1,Math.hypot(z.fx,z.fy)/Math.max(1,fz*mu))
    z.fx/=cap;z.fy/=cap;
    z.w=approach(free-z.fx*R*dt/inertia,0,1,release);
    z.slip=k;z.lat=lat;z.skid=fz>0?clamp((Math.hypot(k,lat/denom)-.113)*2.65,0,1)*clamp((speed-1)/5,0,1):0
    this.slip=Math.max(this.slip,z.skid);
    const fX=cs*z.fx-sn*z.fy,fY=sn*z.fx+cs*z.fy;
    FX+=fX;FY+=fY;YAW+=x*fY-y*fX
  }
  // Body modes include load transfer, road inputs, unequal bump and rebound damping.
  this.vz+=FZ/M*dt;this.h+=this.vz*dt;
  // Bottoming out: a hard contact along the ground's normal at any wheel more than .2 m into it.
  for(const z of w){
    const deep=z.road-this.h-this.pitch*z.x-this.roll*z.y-.2;if(deep<=0)continue
    const lift=1/M+z.x*z.x/IP+z.y*z.y/IR,k=lift+(z.gu*z.gu+z.gv*z.gv)/M;
    const j=Math.max(0,-(this.vz+this.q*z.x+this.p*z.y-this.u*z.gu-this.v*z.gv))/k;
    this.h+=deep/M/lift;this.pitch+=deep*z.x/IP/lift;this.roll+=deep*z.y/IR/lift;
    this.vz+=j/M;this.q+=j*z.x/IP;this.p+=j*z.y/IR;this.u-=j*z.gu/M;this.v-=j*z.gv/M;
    this.impact=Math.max(this.impact,Math.min(1,j/M/9))
  }
  this.q+=(MP+.524*FX)/IP*dt;this.p+=(MR+.486*FY)/IR*dt;
  // In the air the nose settles along the flight path and the body levels, so jumps land on the wheels.
  if(w.every(z=>z.fz===0)){
    const path=clamp(Math.atan2(this.vz,Math.abs(this.u)+.5)*(this.u<0?-1:1),-.8,.8);
    this.q+=((path-this.pitch)*5-this.q*3)*dt;this.p+=(-this.roll*5-this.p*3)*dt
  }
  this.pitch+=this.q*dt;this.roll+=this.p*dt;
  if(Math.abs(this.pitch)>TIP){this.pitch=Math.sign(this.pitch)*TIP;this.q=0}
  if(Math.abs(this.roll)>LEAN){this.roll=Math.sign(this.roll)*LEAN;this.p=0}
  const prevU=this.u, prevV=this.v
  this.r+=YAW/Izz*dt
  const da=this.r*dt,c=Math.cos(da),s=Math.sin(da)
  this.u=(prevU+FX/M*dt)*c+(prevV+FY/M*dt)*s
  this.v=(prevV+FY/M*dt)*c-(prevU+FX/M*dt)*s
  if(this.speed<.085&&Math.abs(this.r)<.035&&(this.th<.015||this.br>.5||this.hand>.7)){
    this.u=this.v=this.r=0;for(const z of w){z.w=z.fy=0}
  }
  this.a+=da;this.x+=(ca*this.u-sa*this.v)*dt;this.y+=(sa*this.u+ca*this.v)*dt;
  this.distance+=speed*dt;
  this.walls(dt)
  this.ax=mix(this.ax,FX/M,1-Math.exp(-dt*19));this.ay=mix(this.ay,FY/M,1-Math.exp(-dt*19))
  const decel=-this.ax/G,side=-this.ay/G,catchBelt=Math.max(0,decel)*this.hand
  spring(this,'hx','dx',clamp(decel*(decel>0?.127:.069)+catchBelt*.092,-.069,.145),15,.64,dt)
  spring(this,'hy','dy',clamp(side*.087,-.103,.103),11,.69,dt)
  spring(this,'hz','dz',clamp(-FZ/M*.0023-.023*Math.max(0,decel),-.04,.035),19,.66,dt)
  spring(this,'nod','dnod',clamp((decel*.078+catchBelt*.09)-this.q*.055,-.075,.115),16,.655,dt)
  spring(this,'tilt','dtilt',side*.054-this.p*.061,12,.715,dt)
  for(const [x,v,low,high] of REACH)if(this[x]<low||this[x]>high){this[x]=clamp(this[x],low,high);this[v]*=-.2}
 }
 // Walls push back through the crumpling shell.
 walls(dt){
  this.shell.calm(dt);
  const c=Math.cos(this.a),s=Math.sin(this.a),q=scrape(this,this.shell,this.ground.walls(this.x+c*MID,this.y+s*MID,HALF_L+1),dt);
  if(q.fx||q.fy)this.push(q.fx,q.fy,q.m,dt)
  this.wear(dt)
 }
 // A crash force in the car's own frame. It acts below the centre of mass, so the far end lifts, and belts catch the driver.
 push(fx,fy,m,dt){
  const du=fx/M*dt,dv=fy/M*dt;this.u+=du;this.v+=dv;this.r+=m/Izz*dt;this.q+=.08*fx/IP*dt;this.p+=.045*fy/IR*dt;
  this.impact=Math.max(this.impact,Math.min(1,Math.hypot(fx,fy)/M/G/32));
  this.dx-=du*.22;this.dy-=dv*.16;this.dnod-=du*.34;this.dtilt-=dv*.2;
  this.jolt-=du;if(this.jolt>BAG&&!this.bag)this.bag=this.time
 }
 // What the damage does: bent wheels pull and drag, a split radiator slowly cooks the engine.
 wear(dt){
  this.jolt*=Math.exp(-dt/.09);
  if(this.leak&&this.heat<1.4){this.heat+=this.leak*(.35+.65*this.rpm/5000)*dt/26;if(this.heat>1)this.life=Math.max(0,this.life-dt*.16)}
  if(this.seen===this.shell.version)return;this.seen=this.shell.version;
  const nose=this.shell.worst((x,y)=>x>2.1&&Math.abs(y)<.5);
  for(const z of this.wheels){
   const bent=bentWheel(this.shell,z.x,z.y);
   z.toe=Math.sign(z.y)*bent*(z.front?.42:.25);z.rub=1500*bent*bent;z.flat=clamp((bent-.3)*6,0,1)
  }
  this.leak=clamp((nose-.24)*3,0,1);if(this.heat<1)this.life=1-.75*clamp((nose-.5)/.45,0,1)**2
 }
}
