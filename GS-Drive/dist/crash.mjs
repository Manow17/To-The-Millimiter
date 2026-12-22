// Crash mechanics. A car's outline is a ring of crush zones. Each zone is elastic for its first few centimetres,
// then yields: it stays bent, gets harder the further it folds, and gives back only a little of the energy.
// The front matches NHTSA barrier tests of 425 cars from 1985-94: force per metre of width = A + B x crush, with A = 69.2 kg/cm
// and B = 8.9 kg/cm2 on average. How much a car bounces back follows Howard's tests: a third of its speed in a tap, .15 in a wreck.
// Bodies are {x,y,a,u,v,r} in their own frame (u forward, v left). Pure mechanics, no drawing: dents.mjs shows it.
const RECOVER=.078,RETURN=.15,EASE=.25,GRIND=.38,CREEP=.3,FOLD=1.1,GHOST=.45,CLIMB=.6,ROOF=1.4;
const ENGINE=.62;   // crush at which the engine meets the firewall and the front turns hard
const clamp=(v,a,b)=>Math.min(b,Math.max(a,v));

// The ring of a car from its box {nose,tail,side}: counter-clockwise from the right front corner. Lighter cars are built softer.
export function outline({nose,tail,side},mass=1740,inertia=mass*((nose+tail)**2+4*side*side)/12){
 const r=Math.min(.32,side*.4),p=[],arc=(cx,cy,from)=>{for(let k=1;k<4;k++){const a=(from+k/4)*Math.PI/2;p.push([cx+r*Math.cos(a),cy+r*Math.sin(a)])}},line=(ax,ay,bx,by,n)=>{for(let k=0;k<n;k++)p.push([ax+(bx-ax)*k/(n-1),ay+(by-ay)*k/(n-1)])};
 line(nose,r-side,nose,side-r,7);arc(nose-r,side-r,0);line(nose-r,side,r-tail,side,12);arc(r-tail,side-r,1);line(-tail,side-r,-tail,r-side,6);arc(r-tail,r-side,2);line(r-tail,-side,nose-r,-side,12);arc(nose-r,r-side,3);
 for(const q of p)if(q[0]>nose-r)q[0]-=.09*(q[1]/side)**2;   // the bumper bows
 const n=p.length,f=k=>new Float32Array(n).map((_,i)=>k(i)),at=i=>p[(i+n)%n],scale=(mass/1740)**.8,length=nose+tail;
 const out=p.map((_,i)=>{const [ax,ay]=at(i-1),[bx,by]=at(i+1),l=Math.hypot(bx-ax,by-ay);return [(by-ay)/l,(ax-bx)/l]});
 const blend=(front,rear,flank)=>f(i=>{const [x,y]=out[i];return x>0?front*x*x+flank*y*y:rear*x*x+flank*y*y}),wheel=x=>Math.min(Math.abs(x-nose*.565),Math.abs(x+tail*.57))<.36?2.2:1;
 const A=blend(67.9e3,60e3,40e3).map((v,i)=>v*scale*(Math.abs(out[i][1])>.9?wheel(p[i][0]):1)),B=blend(873e3,520e3,700e3).map((v,i)=>v*scale*(Math.abs(out[i][1])>.9?wheel(p[i][0]):1));
 return {n,box:{nose,tail,side},mass,inertia,x:f(i=>p[i][0]),y:f(i=>p[i][1]),ox:f(i=>out[i][0]),oy:f(i=>out[i][1]),A,B,
  // Where a zone hangs on the car's stiff middle, how wide it is, how far it is to the next one and how far it can fold.
  spine:f(i=>clamp(p[i][0],Math.min(0,1.35-tail),Math.max(0,nose-1.35))),wide:f(i=>(Math.hypot(at(i+1)[0]-p[i][0],at(i+1)[1]-p[i][1])+Math.hypot(at(i-1)[0]-p[i][0],at(i-1)[1]-p[i][1]))/2),
  gap:f(i=>Math.hypot(at(i+1)[0]-p[i][0],at(i+1)[1]-p[i][1])),limit:f(i=>Math.abs(out[i][0])>.35?length*.26:side*.62)}
}
// What a crash leaves behind: how far each zone has moved, and how high up it was hit.
export class Shell{
 constructor(ring){this.ring=ring;this.ex=new Float32Array(ring.n);this.ey=new Float32Array(ring.n);this.top=new Float32Array(ring.n);this.reset()}
 reset(){this.ex.fill(0);this.ey.fill(0);this.top.fill(0);this.version=(this.version||0)+1;this.crush=this.bank=this.fresh=0;this.quiet()}
 // Once per step: when nothing has touched for a moment, the springs have let go.
 calm(dt){if(this.fresh>0&&(this.fresh-=dt)<=0)this.bank=0}
 // Work done and the hardest contact since somebody last looked, for sound and sparks.
 quiet(){this.work=this.rub=this.doing=this.rubbing=0;this.hit=this.touch=null}
 depth(i){return Math.hypot(this.ex[i],this.ey[i])}
 // Deepest crush of the zones whose rest position passes the test.
 worst(test){let d=0;const {n,x,y}=this.ring;for(let i=0;i<n;i++)if(test(x[i],y[i]))d=Math.max(d,this.depth(i));return d}
 // Centimetres in small whole numbers, for other browsers.
 pack(){return [...this.ex,...this.ey].map(v=>Math.round(v*100)).concat([...this.top].map(v=>Math.round(v*20)))}
 unpack(a){const n=this.ring.n;if(!Array.isArray(a)||a.length!==3*n||!a.every(Number.isFinite))return false;for(let i=0;i<n;i++){this.ex[i]=clamp(a[i]/100,-1.6,1.6);this.ey[i]=clamp(a[n+i]/100,-1.6,1.6);this.top[i]=clamp(a[2*n+i]/20,0,3)}this.settle();return true}
 settle(){this.crush=0;for(let i=0;i<this.ring.n;i++)this.crush=Math.max(this.crush,this.depth(i));this.version++}
 // Force per metre of width at which zone i folds further. Near the end of its travel only the stiff middle of the car is left.
 yield(i){const c=this.depth(i),{A,B,ox,limit}=this.ring,block=ox[i]>.5?Math.max(0,c-ENGINE)*2:0;return (A[i]+B[i]*c)*(1+block+7*(c/limit[i])**10)}
 // Width that resists at zone i: its own, plus the share of the neighbours it is dragging along.
 breadth(i){
  const d=this.depth(i),{n,gap,wide}=this.ring;let sum=wide[i];if(d<.02)return sum
  for(const way of [1,-1])for(let k=i,left=d;;){const next=(k+way+n)%n;left-=FOLD*gap[way>0?k:next];if(left<=0||next===i||this.depth(next)>left*1.05)break;sum+=wide[next]*left/d;k=next}
  return sum
 }
 // Fold zone i by a vector. Bumpers and panels hold together: neighbours are dragged along.
 bend(i,x,y,top){
  const {n,limit,gap}=this.ring,{ex,ey}=this;ex[i]+=x;ey[i]+=y;let d=this.depth(i);if(d>limit[i]){ex[i]*=limit[i]/d;ey[i]*=limit[i]/d;d=limit[i]}
  this.top[i]=Math.max(this.top[i],top);this.crush=Math.max(this.crush,d);this.version++;
  for(const way of [1,-1])for(let k=i,left=d;;){const next=(k+way+n)%n;left-=FOLD*gap[way>0?k:next];if(left<=0||next===i||this.depth(next)>=left)break;const s=left/d;ex[next]=ex[i]*s;ey[next]=ey[i]*s;this.top[next]=Math.max(this.top[next],top);k=next}
 }
 note(x,y,nx,ny,force,speed,slide,work,rub){this.doing+=work;this.rubbing+=rub;if(!this.touch||force>this.touch.force)this.touch={x,y,nx,ny,force,speed,slide}}
 // End of a step: only the share k of those forces really acted.
 share(k){
  this.work+=this.doing*k;this.rub+=this.rubbing*k;this.doing=this.rubbing=0;const t=this.touch;this.touch=null;if(t&&(t.force*=k)>(this.hit?.force||0))this.hit=t
 }
}

// How far the wheel at x,y is knocked out of line, 0 to .6 rad: by a blow to its own flank or by a corner folding onto it.
export function bentWheel(shell,x,y){
 const s=Math.sign(y),front=x>0,flank=shell.worst((a,b)=>b*s>.7&&Math.abs(a-x)<.42),end=shell.worst((a,b)=>b*s>.2&&(front?a>1.9:a<-2.2));
 return clamp(flank*1.5+Math.max(0,end-(front?.46:.5))*1.6,0,.6)
}

// Forces gathered in one step, about a body's own centre and in its own frame.
const sum={fx:0,fy:0,m:0,closing:0};
// The share of the springs' force left when the two sides part.
const release=opening=>opening<=0?1:Math.max(RETURN,1-opening/EASE*(1-RETURN));
// Energy rules: contact may brake down to standstill, from there only the springs' return push acts, and they return no more than they stored.
// along: impulse times closing velocity. square: what the impulse alone would add. energy: motion there is now.
function govern(shells,along,square,energy){
 if(square<=0)return 1
 let bank=0;for(const s of shells){bank+=s.bank;s.fresh=.1}
 let k=1;if(along<0)k=Math.min(1,Math.max(-along/square,RETURN));
 const gain=k*along+k*k*square/2,room=Math.max(bank,60-energy);
 if(gain>room)k=(Math.sqrt(along*along+2*square*room)-along)/square;
 const change=k*along+k*k*square/2;for(const s of shells)s.bank=Math.max(0,s.bank-change*(change<0?.2:1)/shells.length);return k
}
let near=[],taken=new Uint8Array(64),deepest=new Float32Array(64),edge=[];

// Body b against walls {ax,ay,bx,by,top,bottom}. Bends the shell and returns the push on the car.
export function scrape(b,shell,walls,dt){
 sum.fx=sum.fy=sum.m=sum.closing=0;
 const {ring}=shell,{n,x,y,spine,box,wide}=ring,{ex,ey}=shell,c=Math.cos(b.a),s=Math.sin(b.a);near.length=0;
 for(const w of walls){
  // Compare heights where the wall meets the body, which may be pitched up a ramp.
  const along=clamp(((w.ax+w.bx)/2-b.x)*c+((w.ay+w.by)/2-b.y)*s,-box.tail,box.nose),base=(b.h||0)+Math.sin(b.pitch||0)*along;
  if(w.top-w.bottom<CLIMB||w.top<base+CLIMB||w.bottom>base+ROOF)continue
  const px=w.ax-b.x,py=w.ay-b.y,qx=w.bx-b.x,qy=w.by-b.y,ax=c*px+s*py,ay=c*py-s*px,bx=c*qx+s*qy,by=c*qy-s*qx;
  if(Math.min(ax,bx)>box.nose||Math.max(ax,bx)<-box.tail||Math.min(ay,by)>box.side||Math.max(ay,by)<-box.side)continue
  const l=Math.hypot(bx-ax,by-ay);if(l>1e-6)near.push({ax,ay,bx,by,nx:(ay-by)/l,ny:(bx-ax)/l,top:Math.min(ROOF,w.top-base)})
 }
 if(!near.length)return sum
 taken.fill(0);
 for(let i=0;i<n;i++){   // zones that went through a wall, seen from the middle of the car
  const sx=spine[i],rx=x[i]+ex[i]-sx,ry=y[i]+ey[i];let first=1,wall=null;
  for(const w of near){
   const qx=w.bx-w.ax,qy=w.by-w.ay,den=rx*qy-ry*qx;if(Math.abs(den)<1e-9)continue
   const dx=w.ax-sx,dy=w.ay,t=(dx*qy-dy*qx)/den,k=(dx*ry-dy*rx)/den;if(t>0&&t<first&&k>=0&&k<=1){first=t;wall=w}
  }
  if(!wall)continue
  taken[i]=1;const px=x[i]+ex[i],py=y[i]+ey[i],side=(sx-wall.ax)*wall.nx-wall.ay*wall.ny<0?-1:1,nx=wall.nx*side,ny=wall.ny*side;
  press(b,shell,i,i,0,px,py,nx,ny,(wall.ax-px)*nx+(wall.ay-py)*ny,shell.breadth(i),wall.top,c,s,dt)
 }
 // Posts and corners slip in between two zones: find the pair they push apart.
 edge.length=0;deepest.fill(0);
 for(const w of near)for(const [ax,ay] of [[w.ax,w.ay],[w.bx,w.by]]){
  if(ax>box.nose||ax<-box.tail||Math.abs(ay)>box.side)continue
  for(let i=0;i<n;i++){
   const j=(i+1)%n;if(taken[i]||taken[j])continue
   const ix=x[i]+ex[i],iy=y[i]+ey[i],jx=x[j]+ex[j],jy=y[j]+ey[j];
   // Inside the slice between both zones and the spine, and on their side of it?
   if((ax-spine[i])*(ix-spine[i])+ay*iy<=0||(ix-spine[i])*ay-iy*(ax-spine[i])<0||(jx-spine[j])*ay-jy*(ax-spine[j])>0)continue
   const l=Math.hypot(jx-ix,jy-iy),nx=(iy-jy)/l,ny=(jx-ix)/l,p=(ax-ix)*nx+(ay-iy)*ny;if(p<=0||p<=deepest[i])continue
   deepest[i]=p;edge[i]={i,j,t:clamp(((ax-ix)*(jx-ix)+(ay-iy)*(jy-iy))/(l*l),0,1),nx,ny,p,x:ax-nx*p,y:ay-ny*p,top:w.top}
  }
 }
 for(const e of edge)if(e)press(b,shell,e.i,e.j,e.t,e.x,e.y,e.nx,e.ny,e.p,Math.max(shell.breadth(e.i),shell.breadth(e.j)),e.top,c,s,dt)
 const {mass,inertia}=ring,k=govern([shell],(sum.fx*b.u+sum.fy*b.v+sum.m*b.r)*dt,((sum.fx**2+sum.fy**2)/mass+sum.m**2/inertia)*dt*dt,(mass*(b.u*b.u+b.v*b.v)+inertia*b.r*b.r)/2);
 shell.share(k);sum.fx*=k;sum.fy*=k;sum.m*=k;return sum
}
// One contact with something that cannot move, p deep, between zones i and j.
function press(b,shell,i,j,t,px,py,nx,ny,p,wide,top,c,s,dt){
 if(p<=0)return
 const strength=shell.yield(i)*(1-t)+shell.yield(j)*t,vx=b.u-b.r*py,vy=b.v+b.r*px,vn=vx*nx+vy*ny,slide=vx*-ny+vy*nx;let bent=0;
 if(p>RECOVER){
  const more=p-RECOVER,smear=-clamp(slide,-1,1)*CREEP*more,mx=nx*more-ny*smear,my=ny*more+nx*smear,k=1/((1-t)**2+t*t);
  if(vn<0||more>.02){if(t<1)shell.bend(i,mx*(1-t)*k,my*(1-t)*k,top);if(t>0)shell.bend(j,mx*t*k,my*t*k,top);bent=1}
 }
 const force=strength*wide*Math.min(p/RECOVER,shell.depth(i)>=shell.ring.limit[i]*.99?3:1)*release(vn),rub=-force*GRIND*clamp(slide/.3,-1,1),fx=nx*force-ny*rub,fy=ny*force+nx*rub;
 sum.fx+=fx;sum.fy+=fy;sum.m+=px*fy-py*fx;sum.closing=Math.max(sum.closing,-vn);
 shell.note(b.x+c*px-s*py,b.y+s*px+c*py,c*nx-s*ny,s*nx+c*ny,force,Math.max(0,-vn),Math.abs(slide),bent*force*Math.max(0,-vn)*dt,Math.abs(rub*slide)*dt)
}

// Two bodies against each other. Returns the push on a in the world frame, with both turning moments, or null if they are apart.
const pair={fx:0,fy:0,ma:0,mb:0,closing:0,ghost:false};
export function clash(a,sa,b,sb,dt){
 const dx=b.x-a.x,dy=b.y-a.y,ra=sa.ring.box,rb=sb.ring.box,reach=Math.max(ra.nose,ra.tail)+Math.max(rb.nose,rb.tail)+2*Math.max(ra.side,rb.side);if(dx*dx+dy*dy>reach*reach)return null
 pair.fx=pair.fy=pair.ma=pair.mb=pair.closing=0;pair.ghost=false;
 // Cars that suddenly are deep inside each other did not crash: they pass through, and nothing bends.
 if(!(sa.fresh>0&&sb.fresh>0)&&(sunk(a,sa,b,sb)||sunk(b,sb,a,sa))){pair.ghost=true;return pair}
 const met=probe(a,sa,b,sb,1,dt),back=probe(b,sb,a,sa,-1,dt);if(!met&&!back)return null
 const A=sa.ring,B=sb.ring,ca=Math.cos(a.a),na=Math.sin(a.a),cb=Math.cos(b.a),nb=Math.sin(b.a),vx=ca*a.u-na*a.v-cb*b.u+nb*b.v,vy=na*a.u+ca*a.v-nb*b.u-cb*b.v,{fx,fy,ma,mb}=pair;
 const k=govern([sa,sb],(fx*vx+fy*vy+ma*a.r+mb*b.r)*dt,((fx*fx+fy*fy)*(1/A.mass+1/B.mass)+ma*ma/A.inertia+mb*mb/B.inertia)*dt*dt,(A.mass*B.mass/(A.mass+B.mass)*(vx*vx+vy*vy)+A.inertia*a.r*a.r+B.inertia*b.r*b.r)/2);
 sa.share(k);sb.share(k);pair.fx*=k;pair.fy*=k;pair.ma*=k;pair.mb*=k;return pair
}
const sunk=(a,sa,b,sb)=>{for(let i=0;i<sa.ring.n;i++)if(find(a,sa,b,sb,i)&&spot.p>GHOST)return true;return false};
// The zones of a against the outline of b. Each side carries half of the contact, so both count the same.
function probe(a,sa,b,sb,sign,dt){let met=false;for(let i=0;i<sa.ring.n;i++)if(find(a,sa,b,sb,i)){met=true;squeeze(spot,a,sa,b,sb,sign,dt)}return met}
// Is zone i of a inside b? Then spot says how deep (p), and where on b: between zones j and m, with the way out ex,ey.
const spot={i:0,j:0,m:0,t:0,ex:0,ey:0,p:0,wx:0,wy:0};
function find(a,sa,b,sb,i){
 const A=sa.ring,B=sb.ring,ca=Math.cos(a.a),na=Math.sin(a.a),cb=Math.cos(b.a),nb=Math.sin(b.a),{nose,tail,side}=B.box;
 const lx=A.x[i]+sa.ex[i],ly=A.y[i]+sa.ey[i],wx=ca*lx-na*ly,wy=na*lx+ca*ly,gx=a.x+wx-b.x,gy=a.y+wy-b.y,qx=cb*gx+nb*gy,qy=cb*gy-nb*gx;
 if(qx>nose||qx<-tail||Math.abs(qy)>side)return false
 let best=9,j=0,t=0,ex=0,ey=0,outside=false;
 for(let k=0;k<B.n;k++){
  const m=(k+1)%B.n,kx=B.x[k]+sb.ex[k],ky=B.y[k]+sb.ey[k],tx=B.x[m]+sb.ex[m]-kx,ty=B.y[m]+sb.ey[m]-ky,l2=tx*tx+ty*ty,f=clamp(((qx-kx)*tx+(qy-ky)*ty)/l2,0,1),ox=qx-kx-tx*f,oy=qy-ky-ty*f,d=ox*ox+oy*oy;
  if(d<best){best=d;j=k;t=f;const l=Math.sqrt(l2);ex=ty/l;ey=-tx/l;outside=ox*ex+oy*ey>0}
 }
 spot.i=i;spot.j=j;spot.m=(j+1)%B.n;spot.t=t;spot.ex=ex;spot.ey=ey;spot.p=Math.sqrt(best);spot.wx=wx;spot.wy=wy;return !outside
}
function squeeze({i,j,m,t,ex,ey,p,wx,wy},a,sa,b,sb,sign,dt){
 const A=sa.ring,B=sb.ring,ca=Math.cos(a.a),na=Math.sin(a.a),cb=Math.cos(b.a),nb=Math.sin(b.a);
 // n pushes a out of b. The two act as springs in a row; the weaker one yields.
 const nx=cb*ex-nb*ey,ny=nb*ex+cb*ey,fa=sa.yield(i),fb=sb.yield(j)*(1-t)+sb.yield(m)*t,weak=Math.min(fa,fb),soft=RECOVER/fa+RECOVER/fb,room=weak*soft;
 const bx=a.x+wx-b.x,by=a.y+wy-b.y,vx=ca*a.u-na*a.v-a.r*wy-(cb*b.u-nb*b.v-b.r*by),vy=na*a.u+ca*a.v+a.r*wx-(nb*b.u+cb*b.v+b.r*bx),vn=vx*nx+vy*ny,slide=vx*-ny+vy*nx,wide=sa.breadth(i)/2;let bent=0;
 if(p>room&&(vn<0||p>room+.02)){
  const more=p-room,smear=-clamp(slide,-1,1)*CREEP*more,mx=nx*more-ny*smear,my=ny*more+nx*smear,top=.95;bent=1;
  if(fa<=fb)sa.bend(i,ca*mx+na*my,ca*my-na*mx,top);
  else{const k=-1/((1-t)**2+t*t),ux=cb*mx+nb*my,uy=cb*my-nb*mx;if(t<1)sb.bend(j,ux*(1-t)*k,uy*(1-t)*k,top);if(t>0)sb.bend(m,ux*t*k,uy*t*k,top)}
 }
 const firm=sa.depth(i)>=A.limit[i]*.99||sb.depth(j)>=B.limit[j]*.99,force=weak*wide*Math.min(p/room,firm?3:1)*release(vn),rub=-force*GRIND*clamp(slide/.3,-1,1),fx=nx*force-ny*rub,fy=ny*force+nx*rub;
 pair.fx+=fx*sign;pair.fy+=fy*sign;const ma=wx*fy-wy*fx,mb=-(bx*fy-by*fx);if(sign>0){pair.ma+=ma;pair.mb+=mb}else{pair.mb+=ma;pair.ma+=mb}
 pair.closing=Math.max(pair.closing,-vn);const heat=Math.abs(rub*slide)*dt,work=bent*force*Math.max(0,-vn)*dt;sa.note(a.x+wx,a.y+wy,nx,ny,force,Math.max(0,-vn),Math.abs(slide),work/2,heat/2);sb.note(a.x+wx,a.y+wy,-nx,-ny,force,Math.max(0,-vn),Math.abs(slide),work/2,heat/2)
}
