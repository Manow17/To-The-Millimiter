// Contact between two car bodies: oriented boxes in plan, and one impulse shared by both.
// A body is {x,y,a,u,v,r} in its own frame (u forward, v left) with a box {nose,tail,side} around it, tail positive.
export const GS_BOX={nose:2.28,tail:2.62,side:.88};
const axes=(p,b)=>[[Math.cos(p.a),Math.sin(p.a),(b.nose+b.tail)/2],[-Math.sin(p.a),Math.cos(p.a),b.side]];
const centre=(p,b)=>{const m=(b.nose-b.tail)/2;return [p.x+Math.cos(p.a)*m,p.y+Math.sin(p.a)*m]};
export const corners=(p,b)=>{const c=Math.cos(p.a),s=Math.sin(p.a);return [[b.nose,b.side],[b.nose,-b.side],[-b.tail,b.side],[-b.tail,-b.side]].map(([x,y])=>[p.x+c*x-s*y,p.y+s*x+c*y])};

// Deepest separation of a from b: {depth, n (towards a), point}, or null when they are apart.
export function overlap(a,b,boxA=GS_BOX,boxB=GS_BOX){
 if(!b)return null
 const ca=centre(a,boxA),cb=centre(b,boxB),dx=ca[0]-cb[0],dy=ca[1]-cb[1],reach=(boxA.nose+boxA.tail+boxB.nose+boxB.tail)/2+boxA.side;
 if(dx*dx+dy*dy>reach*reach)return null
 const A=axes(a,boxA),B=axes(b,boxB);let best=null;
 for(const [own,[x,y]] of [[true,A[0]],[true,A[1]],[false,B[0]],[false,B[1]]]){
  let depth=0;for(const [ux,uy,h] of A)depth+=Math.abs(ux*x+uy*y)*h;for(const [ux,uy,h] of B)depth+=Math.abs(ux*x+uy*y)*h
  const dist=dx*x+dy*y;depth-=Math.abs(dist);if(depth<=0)return null
  if(!best||depth<best.depth)best={depth,own,n:dist<0?[-x,-y]:[x,y]}
 }
 // The contact is the deepest corner of the car that hits the other's face.
 const [nx,ny]=best.n,dir=best.own?1:-1;
 best.point=(best.own?corners(b,boxB):corners(a,boxA)).reduce((p,q)=>(q[0]*nx+q[1]*ny)*dir>(p[0]*nx+p[1]*ny)*dir?q:p);return best
}
// Impulse along the normal that stops both bodies from closing. Returns {j, speed, arm, armB}; j is 0 when they already part.
export function impulse(a,b,hit,ma,ia,mb,ib,bounce=1.3){
 const [nx,ny]=hit.n,[px,py]=hit.point,ca=Math.cos(a.a),sa=Math.sin(a.a),cb=Math.cos(b.a),sb=Math.sin(b.a),ax=px-a.x,ay=py-a.y,bx=px-b.x,by=py-b.y;
 const vn=(ca*a.u-sa*a.v-a.r*ay-cb*b.u+sb*b.v+b.r*by)*nx+(sa*a.u+ca*a.v+a.r*ax-sb*b.u-cb*b.v-b.r*bx)*ny,arm=ax*ny-ay*nx,armB=bx*ny-by*nx;
 return {j:vn>=0?0:-bounce*vn/(1/ma+1/mb+arm*arm/ia+armB*armB/ib),speed:Math.max(0,-vn),arm,armB}
}
// Give the player's car its half: push it out, change its motion and shake the cabin.
export function shove(car,hit,{j,speed,arm},M,Izz){
 const [nx,ny]=hit.n,push=Math.min(.01,hit.depth*.6);car.x+=nx*push;car.y+=ny*push;if(!j)return
 const c=Math.cos(car.a),s=Math.sin(car.a),nu=nx*c+ny*s,nv=-nx*s+ny*c;
 car.u+=nu*j/M;car.v+=nv*j/M;car.r+=j*arm/Izz;
 car.impact=Math.max(car.impact,Math.min(1,speed/13));car.shock+=Math.min(.3,speed*.03);
 car.dx-=nu*Math.min(1.95,j/M*.15);car.dy-=nv*Math.min(1.12,j/M*.1)
}
