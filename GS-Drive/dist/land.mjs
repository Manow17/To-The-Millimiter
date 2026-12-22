// The country around the town as numbers (land/terrain.py): hills, roads, plants and props, and what a car can stand on or hit.
// Pure data, no drawing: country.mjs shows the ground, wild.mjs what grows and stands on it, checks.mjs drives over it.
import {terrain} from './terrain.mjs?v=4';
const TAU=2*Math.PI,NONE=-1e3,CELL=8,TILE=128;
export const FOOT=.52,SHOULDER=.9,VERGE=2.9;   // the ground lies FOOT below a road's surface; gravel ends at SHOULDER, the bank at VERGE

// Heights come as differences to the plane through three neighbours, low bytes first.
function heights(bin,at,n,{low,scale}){
 const lo=new Uint8Array(bin,at,n*n),hi=new Uint8Array(bin,at+n*n,n*n),q=new Uint16Array(n*n),out=new Float32Array(n*n);
 for(let j=0,k=0;j<n;j++)for(let i=0;i<n;i++,k++){const e=lo[k]|hi[k]<<8,d=e>>1^-(e&1);q[k]=d+(i?q[k-1]:0)+(j?q[k-n]:0)-(i&&j?q[k-n-1]:0);out[k]=q[k]*scale+low}
 return out
}

// Ribbons for the roads and patches for the junctions. road: metres left of the centre, metres along, half width, what it is
// (0 asphalt, 1 gravel, 2 junction, 3 its mouths, plus .5 where overtaking is banned).
function paving(meta,bin){
 const pos=[],nor=[],road=[],index=[],roads=[];let n=0;const put=(x,y,z,nx,ny,nz,...r)=>{pos.push(x,y,z);nor.push(nx,ny,nz);road.push(...r);return n++};
 for(const r of meta.roads){
  const raw=new Float32Array(bin,r.at,r.n*4),half=r.width/2,first=r.skip||r.trim[0]/4,last=r.n-1-r.trim[1]/4,gravel=r.kind==='gravel'?1:0,at=i=>raw.subarray(i*4,i*4+4);let before=null;roads.push({...r,raw,first,last});
  for(let i=first;i<=last;i++){
   const [x,y,z,bank]=at(i),a=at(Math.max(i-1,0)),b=at(Math.min(i+1,r.n-1)),l=Math.hypot(b[0]-a[0],b[1]-a[1]),tx=(b[0]-a[0])/l,ty=(b[1]-a[1])/l,climb=(b[2]-a[2])/l,bridge=r.span&&i>=r.span[0]&&i<=r.span[1],row=[];
   const c=at(Math.max(i-3,0)),d=at(Math.min(i+3,r.n-1)),turn=Math.abs(Math.atan2(tx*(d[1]-y)-ty*(d[0]-x),tx*(d[0]-x)+ty*(d[1]-y))-Math.atan2(tx*(y-c[1])-ty*(x-c[0]),tx*(x-c[0])+ty*(y-c[1]))),kind=gravel+(turn>.10||Math.abs(climb)>.085?.5:0),lip=r.skip&&i===first?-.02:0;
   for(const [s,drop] of bridge?[[-half-.86,.03],[-half,0],[0,0],[half,0],[half+.86,.03]]:[[-half-VERGE,FOOT],[-half-SHOULDER,.06],[-half,0],[0,0],[half,0],[half+SHOULDER,.06],[half+VERGE,FOOT]]){
    const nz=1/Math.hypot(climb,bank,1);row.push(put(x-ty*s,y+tx*s,z-s*bank-drop+lip,(-climb*tx-bank*ty)*nz,(-climb*ty+bank*tx)*nz,nz,s,(i-first)*4,half,kind))
   }
   // Between a bridge and the bank the outer edges fold down from the deck.
   if(before){const A=before,B=row,pair=A.length===B.length?A.map((v,k)=>[v,B[k]]):A.length>B.length?[[A[0],B[0]],...A.slice(1,-1).map((v,k)=>[v,B[k]]),[A.at(-1),B.at(-1)]]:[[A[0],B[0]],...B.slice(1,-1).map((v,k)=>[A[k],v]),[A.at(-1),B.at(-1)]];
    for(let k=1;k<pair.length;k++){const [a0,b0]=pair[k-1],[a1,b1]=pair[k];if(a0!==a1)index.push(a0,b1,a1);if(b0!==b1)index.push(a0,b0,b1)}}
   before=row
  }
 }
 for(const {at:[x,y,z],ring} of meta.joints){
  const m=ring.length,size=11,middle=(j,kind)=>put(x,y,z,0,0,1,0,0,j,kind),far=Math.min(...ring.map(p=>Math.hypot(p[0]-x,p[1]-y)));
  for(let a=0;a<m;a+=size){
   const right=ring[a],left=ring[a+1],l=Math.hypot(left[0]-right[0],left[1]-right[1]),out=[(left[0]-right[0])/l,(left[1]-right[1])/l];
   index.push(middle(l/2,3),put(...right,z,0,0,1,0,0,l/2,3),put(...left,z,0,0,1,0,0,l/2,3));
   // The corner from this arm to the next: distance to its edge stands in for the offset, so the edge line follows it.
   const next=ring[(a+size)%m],after=ring[(a+size+1)%m],line=[...ring.slice(a+1,a+size),next],k=Math.hypot(after[0]-next[0],after[1]-next[1]),end=[(next[0]-after[0])/k,(next[1]-after[1])/k],hub=put(x,y,z,0,0,1,far*.8,0,0,2);let old=null;
   line.forEach((p,i)=>{
    const q=line[Math.max(0,i-1)],r=line[Math.min(line.length-1,i+1)],d=Math.hypot(r[0]-q[0],r[1]-q[1])||1;let nx=(r[1]-q[1])/d,ny=-(r[0]-q[0])/d;if(nx*(p[0]-x)+ny*(p[1]-y)<0){nx=-nx;ny=-ny}if(i===0)[nx,ny]=out;if(i===line.length-1)[nx,ny]=end;
    const now=[[0,0],[SHOULDER,.06],[VERGE,FOOT]].map(([s,drop])=>put(p[0]+nx*s,p[1]+ny*s,z-drop,0,0,1,-s,i,0,2));
    if(old){index.push(hub,old[0],now[0]);for(let k=0;k<2;k++)index.push(old[k],old[k+1],now[k+1],old[k],now[k+1],now[k])}old=now
   })
  }
 }
 return {pos:new Float32Array(pos),nor:new Float32Array(nor),road:new Float32Array(road),index:new Uint32Array(index),roads}
}

// town: ground of the town in the middle; models: collision outlines of the props (country.json) and trunks (plants.json).
export function country(meta,bin,town,models={}){
 const {n,step}=meta,half=(n-1)*step/2,H=heights(bin,meta.heights,n,meta),far=heights(bin,meta.distant,meta.far[0],meta),pave=paving(meta,bin),box=[-half,-half,half,half],asphalt=terrain(pave.pos,pave.index,box,null,[],4);
 // The bare land: two triangles per square, split like the drawn ones.
 function bare(x,y,slope){
  const u=Math.min(n-1.001,Math.max(0,(x+half)/step)),v=Math.min(n-1.001,Math.max(0,(y+half)/step)),i=Math.floor(u),j=Math.floor(v),f=u-i,g=v-j,k=j*n+i,a=H[k],b=H[k+1],c=H[k+n],d=H[k+n+1],gx=f>g?b-a:d-c,gy=f>g?d-b:c-a;
  if(slope){slope.gx=gx/step;slope.gy=gy/step}return a+gx*f+gy*g
 }
 const [tx0,ty0,tx1,ty1]=town.bounds,other={gx:0,gy:0},inside=(x,y,r=0)=>x>tx0-r&&x<tx1+r&&y>ty0-r&&y<ty1+r;
 // Highest of street, road and land that is not above top. Under everything there is always the land.
 function height(x,y,top=Infinity,slope={}){
  let z=inside(x,y)?town.height(x,y,top,slope):NONE;if(z<=NONE)slope.gx=slope.gy=0;
  const r=asphalt.height(x,y,top,other);if(r>z){z=r;slope.gx=other.gx;slope.gy=other.gy}
  const l=bare(x,y,other);if(l>z&&(l<=top||z<=NONE)){z=l;slope.gx=other.gx;slope.gy=other.gy}
  return z
 }
 // Plants: positions in 1/16 m, sorted by squares of 128 m; height, size, turn and shade per plant.
 const plants={};
 for(const [name,[count,at,small]] of Object.entries(meta.plants)){
  const xy=new Uint16Array(bin,at,count*2),s=new Uint8Array(bin,small,count*3),spot=new Float32Array(count*4),look=new Float32Array(count*2),tiles=[];
  for(let i=0;i<count;i++){
   const x=xy[i]/15.99-half,y=xy[count+i]/15.99-half,t=Math.floor((y+half)/TILE)*32+Math.floor((x+half)/TILE);spot.set([x,y,bare(x,y)-.04,s[i]/128],i*4);look[i*2]=s[count+i]/256*TAU;look[i*2+1]=(s[2*count+i]-128)/127;
   if(tiles.at(-1)?.[0]!==t)tiles.push([t,i,0]);tiles.at(-1)[2]=i+1
  }
  plants[name]={count,spot,look,tiles:new Map(tiles.map(([t,a,b])=>[t,[a,b]])),trunk:models.plants?.[name]?.trunk}
 }
 const props={};for(const [name,[count,at]] of Object.entries(meta.props))props[name]=new Float32Array(bin,at,count*7);
 // Walls in squares of 8 m; the trunks of a square are looked up when somebody first comes near.
 const cells=new Map(),key=(i,j)=>(i+4096)*8192+j,cell=v=>Math.floor((v+half)/CELL),grown=new Set();
 function wall(ax,ay,bx,by,bottom,top){
  const len=Math.hypot(bx-ax,by-ay);if(len<.01)return;const w={ax,ay,bx,by,nx:(ay-by)/len,ny:(bx-ax)/len,bottom,top};
  for(let i=cell(Math.min(ax,bx));i<=cell(Math.max(ax,bx));i++)for(let j=cell(Math.min(ay,by));j<=cell(Math.max(ay,by));j++){const k=key(i,j);(cells.get(k)||cells.set(k,[]).get(k)).push(w)}
 }
 const post=(x,y,r,bottom,top,sides=6)=>{for(let i=0;i<sides;i++){const a=i/sides*TAU,b=(i+1)/sides*TAU;wall(x+r*Math.cos(a),y+r*Math.sin(a),x+r*Math.cos(b),y+r*Math.sin(b),bottom,top)}};
 for(const [name,list] of Object.entries(props)){
  const m=models.assets?.[name];if(!m||name==='delineatore')continue;
  for(let i=0;i<list.length;i+=7){
   const [x,y,z,yaw,sx,sz,pitch]=list.subarray(i,i+7),c=Math.cos(yaw),s=Math.sin(yaw),t=Math.tan(pitch),to=(u,v)=>[x+u*sx*c-v*s,y+u*sx*s+v*c];
   for(const [ax,ay,bx,by,low,high] of m.walls){const tilt=Math.abs(t*(bx-ax)*sx)/2,mid=t*(ax+bx)/2*sx;wall(...to(ax,ay),...to(bx,by),z+mid+low*sz-tilt,z+mid+high*sz+tilt)}
   for(const [u,v,r,top] of m.posts)post(...to(u,v),r,z-1,z+top*sz,r>.5?10:5)
  }
 }
 const e=half-6;for(const w of [[-e,-e,e,-e],[e,-e,e,e],[e,e,-e,e],[-e,e,-e,-e]])wall(...w,-1e3,1e3);
 function grow(i,j){
  const id=key(i,j);if(grown.has(id))return;grown.add(id);const t=Math.floor(j*CELL/TILE)*32+Math.floor(i*CELL/TILE);
  for(const p of Object.values(plants)){const span=p.trunk&&p.tiles.get(t);if(span)for(let k=span[0];k<span[1];k++){const [x,y,z,s]=p.spot.subarray(k*4,k*4+4);if(cell(x)===i&&cell(y)===j)post(x,y,p.trunk[0]*s,z-1,z+p.trunk[1]*s)}}
 }
 function walls(x,y,r){
  const out=new Set();if(inside(x,y,r+2))for(const w of town.walls(x,y,r))if(w.top<-NONE)out.add(w);   // the fence around the town alone is gone here
  for(let i=cell(x-r)-1;i<=cell(x+r)+1;i++)for(let j=cell(y-r)-1;j<=cell(y+r)+1;j++)grow(i,j);
  for(let i=cell(x-r);i<=cell(x+r);i++)for(let j=cell(y-r);j<=cell(y+r);j++)for(const w of cells.get(key(i,j))||[])out.add(w);
  return out
 }
 // Does a hill stand between an eye and a point?
 function behind(eye,x,y,z){const d=Math.hypot(x-eye.x,y-eye.y),n=Math.min(60,Math.ceil(d/14));for(let i=1;i<n;i++){const t=i/n;if(bare(eye.x+(x-eye.x)*t,eye.y+(y-eye.y)*t)>eye.z+(z-eye.z)*t)return true}return false}
 return {meta,H,far,half,pave,plants,props,bare,behind,inside,ground:{height,walls,spawn:town.spawn,bounds:box}}
}
// Town streets and country roads as one network for the traffic.
export const joined=(town,land)=>({...town,nodes:[...town.nodes,...Object.values(land.nodes)],lanes:[...town.lanes,...land.lanes],parked:[...town.parked,...land.parked]});
