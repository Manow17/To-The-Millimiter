// SI units. Vehicle X forward, Y left, Z up. Four rotating wheels and a sprung body.
export const DT=1/360, M=1740, G=9.81, R=.322, Izz=2990, L=2.78, HALF=570;
export const clamp=(a,b,c)=>Math.min(c,Math.max(b,a));
const mix=(a,b,k)=>a+(b-a)*k;
const ax=L*.464,bx=L-ax, ratios=[3.19,2.804,1.531,1,.753], finalDrive=4.08;
const curve=[[0,102],[800,155],[1500,201],[2600,245],[3800,270],[4800,285],[5800,270],[6250,241],[6640,5]];
const torque=r=>{for(let i=1;i<curve.length;i++)if(r<=curve[i][0])return mix(curve[i-1][1],curve[i][1],(r-curve[i-1][0])/(curve[i][0]-curve[i-1][0]));return 0};
const approach=(a,b,rate,dt)=>a+clamp(b-a,-dt*rate,dt*rate);
const spring=(s,x,v,goal,w,d,t)=>{s[v]+=((goal-s[x])*w*w-2*d*w*s[v])*t;s[x]+=s[v]*t};
const road=(x,y)=>.0016*Math.sin(x*1.52+y*.32)+.00065*Math.sin(x*3.71-y*2.35)+.00115*Math.sin(.53*x+.71*y)+.00056*Math.sin(5.3*y+1.41*x);
export class GS {
 constructor(){this.reset()}
 reset(){
 Object.assign(this,{x:-410,y:0,a:0,u:0,v:0,r:0,h:0,vz:0,pitch:0,q:0,roll:0,p:0,
   steer:0,steerRate:0,th:0,br:0,hand:0,gear:1,rpm:760,shift:0,swap:0,ax:0,ay:0,load:0,slip:0,abs:false,
   hx:0,hy:0,hz:0,dx:0,dy:0,dz:0,nod:0,dnod:0,tilt:0,dtilt:0,time:0,impact:0,distance:0,shock:0,
   wheels:[1,-1,1,-1].map((s,i)=>({x:i<2?ax:-bx,y:s*(i<2?.7675:.7575),rpm:0,w:0,fx:0,fy:0,fz:0,abs:1,slip:0,lat:0,skid:0,road:0,front:i<2}))})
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
  const engineTarget=Math.max(stall,coupled+this.th*clamp(285-.038*coupled,12,270));
  this.rpm=mix(this.rpm,Math.min(6650,engineTarget),1-Math.exp(-dt*(this.shift>0?10:17)))
  const converter=1+.49*clamp(1-coupled/Math.max(1,this.rpm),0,1)**1.5;
  const powercut=this.shift>0?1-.83*Math.sin(Math.PI*this.shift/.315):1;
  const overrun=(1-this.th)*clamp((coupled-900)/550,0,1)*(9+.0058*this.rpm);
  const engine=torque(this.rpm)*this.th*converter*powercut*(1-clamp((coupled-6350)/225,0,1))-overrun;
  const drive=Math.min(engine*ratio*.876,2240+Math.min(510,Math.abs(this.u)*63))*(rev?-1:1)*(1-this.hand);
  this.load=engine/285
  const ca=Math.cos(this.a),sa=Math.sin(this.a);
  let FX=-.395*this.u*Math.abs(this.u)-.013*M*G*Math.tanh(this.u*1.9),FY=-.71*this.v*Math.abs(this.v),YAW=0;
  let FZ=-M*G,MP=0,MR=0;this.slip=0;this.abs=false;
  for(const z of w){
    const x=z.x,y=z.y,fr=z.front,px=this.x+ca*x-sa*y,py=this.y+sa*x+ca*y;
    const elevation=road(px,py), wheelV=clamp((elevation-z.road)/dt,-.14,.14);z.road=elevation
    const compression=elevation-this.h-this.pitch*x-this.roll*y;
    const damping=wheelV-this.vz-this.q*x-this.p*y;
    const ref=M*G*(fr?.536:.464)/2;
    const fz=z.fz=clamp(ref+(fr?33200:29800)*compression+(damping>0?2190:3270)*damping-(fr?15650:11850)*this.roll*y+Math.max(0,compression-.066)*195000,0,ref*3.4);
    FZ+=fz;MP+=fz*x;MR+=fz*y;
    const st=fr?Math.atan2(Math.tan(this.steer),1-y*Math.tan(this.steer)/L):0;
    const cs=Math.cos(st),sn=Math.sin(st),vx=this.u-this.r*y,vy=this.v+this.r*x;
    const lon=vx*cs+vy*sn,lat=-vx*sn+vy*cs;
    const denom=Math.max(2.3,Math.abs(lon)),k=(R*z.w-lon)/denom;
    if(this.br>.12&&Math.abs(lon)>2.6&&(fr||this.hand<.08)&&k*Math.sign(lon)<-.155){z.abs=Math.max(.08,z.abs-dt*18)}
    else z.abs=Math.min(1,z.abs+dt*4.8)
    this.abs||=z.abs<.96&&this.br>.15;
    const brake=(fr?2320:1090)*this.br*z.abs+(fr?0:3290*this.hand);
    const tq=fr?0:drive*.5;
    const inertia=fr?1.48:2.06;
    // Implicit wheel/ground coupling stabilises static contact through zero velocity.
    const free=z.w+tq*dt/inertia;
    const release=brake*dt/inertia;
    const omega=approach(free,0,1,release);
    const longitudinal=(omega*R-lon)/denom, lateral=-lat/denom;
    const mu=1.015*clamp(1-.105*(fz/ref-1),.76,1.17);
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
    z.slip=k;z.lat=lat;z.skid=clamp((Math.hypot(k,lat/denom)-.113)*2.65,0,1)*clamp((speed-1)/5,0,1)
    this.slip=Math.max(this.slip,z.skid);
    const fX=cs*z.fx-sn*z.fy,fY=sn*z.fx+cs*z.fy;
    FX+=fX;FY+=fY;YAW+=x*fY-y*fX
  }
  // Body modes include load transfer, road inputs, unequal bump and rebound damping.
  this.vz+=FZ/M*dt;this.h+=this.vz*dt;
  this.q+=(MP+.524*FX)/2770*dt;this.pitch+=this.q*dt;
  this.p+=(MR+.486*FY)/762*dt;this.roll+=this.p*dt;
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
  // Impulses at the four bumper corners. The open pad has a continuous outer barrier.
  for(const x of [2.28,-2.62])for(const y of [-.84,.84]){
    const rx=ca*x-sa*y,ry=sa*x+ca*y,px=this.x+rx,py=this.y+ry
    if(Math.max(Math.abs(px),Math.abs(py))<=HALF)continue
    const nx=Math.abs(px)>HALF?-Math.sign(px):0,ny=nx?0:-Math.sign(py);
    const overlap=(nx?Math.abs(px):Math.abs(py))-HALF;this.x+=nx*overlap;this.y+=ny*overlap;
    const cross=rx*ny-ry*nx,nu=nx*ca+ny*sa,nv=-nx*sa+ny*ca,vn=this.u*nu+this.v*nv+this.r*cross
    if(vn<0){const j=-1.13*vn/(1/M+cross*cross/Izz);this.u+=nu*j/M;this.v+=nv*j/M;this.r+=j*cross/Izz;
    this.impact=Math.max(this.impact,Math.min(1,-vn/13));this.dx-=nu*Math.min(1.95,j/M*.15);this.dy-=nv*Math.min(1.12,j/M*.1)}
  }
  this.ax=mix(this.ax,FX/M,1-Math.exp(-dt*19));this.ay=mix(this.ay,FY/M,1-Math.exp(-dt*19))
  const decel=-this.ax/G,side=-this.ay/G,catchBelt=Math.max(0,decel)*this.hand
  spring(this,'hx','dx',clamp(decel*(decel>0?.127:.069)+catchBelt*.092,-.069,.145),15,.64,dt)
  spring(this,'hy','dy',clamp(side*.087,-.103,.103),11,.69,dt)
  spring(this,'hz','dz',clamp(-FZ/M*.0023-.023*Math.max(0,decel),-.04,.035),19,.66,dt)
  spring(this,'nod','dnod',clamp((decel*.078+catchBelt*.09)-this.q*.055,-.075,.115),16,.655,dt)
  spring(this,'tilt','dtilt',side*.054-this.p*.061,12,.715,dt)
 }
}
