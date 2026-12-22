// The drivable world from the Blender map (export_map.py): its mesh, surface heights and walls.
// Flat-ish triangles are ground, either side up (some faces in the map are flipped).
// Steep triangles are walls, kept as 2D segments with a height span.
import {get} from './files.mjs?v=2'
const STEEP=.3, NONE=-1e3;
// Proving ground: start facing the ramps, with free slots across the floor for other drivers.
const SPAWN={x:90,y:3,a:Math.PI};

// extra: more walls as [ax,ay,bx,by,bottom,top], for maps whose houses and posts are not part of the ground mesh.
// size: edge of the squares triangles are looked up in.
export function terrain(pos,index,[x0,y0,x1,y1],spawn=SPAWN,extra=[],size=2){
 const ground=new Map(),walls=new Map(),cell=v=>Math.floor(v/size),key=(i,j)=>(i+4096)*8192+j+4096;
 const add=(map,item,ax,ay,bx,by)=>{for(let i=cell(ax);i<=cell(bx);i++)for(let j=cell(ay);j<=cell(by);j++){const k=key(i,j);(map.get(k)||map.set(k,[]).get(k)).push(item)}};
 const seen=new Set(),wall=(ax,ay,bx,by,bottom,top)=>{
  const id=[ax,ay,bx,by].map(v=>Math.round(v*100)),name=(id[0]<id[2]||id[0]===id[2]&&id[1]<id[3]?id:[id[2],id[3],id[0],id[1]]).join()+','+Math.round(bottom*10)+','+Math.round(top*10);
  if(seen.has(name))return;seen.add(name)
  const len=Math.hypot(bx-ax,by-ay);
  add(walls,{ax,ay,bx,by,nx:(ay-by)/len,ny:(bx-ax)/len,bottom,top},Math.min(ax,bx),Math.min(ay,by),Math.max(ax,bx),Math.max(ay,by))
 };
 const faces=[];
 for(let t=0;t<index.length;t+=3){
  const a=index[t]*3,b=index[t+1]*3,c=index[t+2]*3,p=[pos[a],pos[a+1],pos[a+2],pos[b],pos[b+1],pos[b+2],pos[c],pos[c+1],pos[c+2]];
  const ux=p[3]-p[0],uy=p[4]-p[1],uz=p[5]-p[2],vx=p[6]-p[0],vy=p[7]-p[1],vz=p[8]-p[2];
  const nx=uy*vz-uz*vy,ny=uz*vx-ux*vz,nz=ux*vy-uy*vx,n=Math.hypot(nx,ny,nz);if(n<1e-9)continue
  const lo=[Math.min(p[0],p[3],p[6]),Math.min(p[1],p[4],p[7])],hi=[Math.max(p[0],p[3],p[6]),Math.max(p[1],p[4],p[7])];
  if(Math.abs(nz)>STEEP*n)add(ground,t,lo[0],lo[1],hi[0],hi[1]);
  else{
   // The two corners furthest apart in plan span the wall.
   let best=-1,s;for(const[i,j]of[[0,3],[0,6],[3,6]]){const d=Math.hypot(p[i]-p[j],p[i+1]-p[j+1]);if(d>best){best=d;s=[i,j]}}
   if(best>.05)faces.push([p[s[0]],p[s[0]+1],p[s[1]],p[s[1]+1],Math.min(p[2],p[5],p[8]),Math.max(p[2],p[5],p[8])])
  }
 }
 // A wall only counts above the lower of the grounds on its two sides: faces buried in a ramp vanish.
 for(const[ax,ay,bx,by,bottom,top]of faces){
  const mx=(ax+bx)/2,my=(ay+by)/2,len=Math.hypot(bx-ax,by-ay),nx=(ay-by)/len*.05,ny=(bx-ax)/len*.05;
  const low=Math.max(bottom,Math.min(height(mx+nx,my+ny),height(mx-nx,my-ny)));
  if(top-low>.05)wall(ax,ay,bx,by,low,top)
 }
 for(const w of extra)wall(...w)
 // A barrier just inside the edge of the floor.
 const e=.42,corners=[[x0+e,y0+e],[x1-e,y0+e],[x1-e,y1-e],[x0+e,y1-e]];
 corners.forEach((p,i)=>{const q=corners[(i+1)%4];wall(...p,...q,NONE,-NONE)});
 // Highest ground at (x,y) no higher than top, or NONE. slope gets its gradient.
 function height(x,y,top=Infinity,slope={}){
  // Tiny cracks where joints meet in the map: look a few millimetres aside.
  for(const[dx,dy]of[[0,0],[.004,.004],[-.004,-.004]]){const z=probe(x+dx,y+dy,top,slope);if(z>NONE)return z}
  slope.gx=slope.gy=0;return NONE
 }
 function probe(x,y,top,slope){
  let best=NONE,hit=-1;
  for(const t of ground.get(key(cell(x),cell(y)))||[]){
   const a=index[t]*3,b=index[t+1]*3,c=index[t+2]*3;
   const ax=pos[a]-x,ay=pos[a+1]-y,bx=pos[b]-x,by=pos[b+1]-y,cx=pos[c]-x,cy=pos[c+1]-y;
   const wa=bx*cy-by*cx,wb=cx*ay-cy*ax,wc=ax*by-ay*bx,sum=wa+wb+wc;
   if(sum<0?wa>1e-6||wb>1e-6||wc>1e-6:wa<-1e-6||wb<-1e-6||wc<-1e-6)continue
   const z=(wa*pos[a+2]+wb*pos[b+2]+wc*pos[c+2])/sum;
   if(z<=top&&z>best){best=z;hit=t}
  }
  if(hit>=0){
   const a=index[hit]*3,b=index[hit+1]*3,c=index[hit+2]*3,ux=pos[b]-pos[a],uy=pos[b+1]-pos[a+1],uz=pos[b+2]-pos[a+2],vx=pos[c]-pos[a],vy=pos[c+1]-pos[a+1],vz=pos[c+2]-pos[a+2];
   const nz=ux*vy-uy*vx;slope.gx=-(uy*vz-uz*vy)/nz;slope.gy=-(uz*vx-ux*vz)/nz
  }
  return best
 }
 // Wall segments near (x,y), within r.
 function near(x,y,r){
  const out=new Set();
  for(let i=cell(x-r);i<=cell(x+r);i++)for(let j=cell(y-r);j<=cell(y+r);j++)for(const w of walls.get(key(i,j))||[])out.add(w)
  return out
 }
 return {height,walls:near,spawn,bounds:[x0,y0,x1,y1]}
}

// Fetch map.json/map.bin; returns the scene mesh pieces and the terrain.
export async function loadMap(url){
 const meta=await get(url('map.json')).then(r=>r.json());
 let raw=await get(url('map.bin')).then(r=>r.arrayBuffer());
 if(new Uint8Array(raw,0,2).join()==='31,139')raw=await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
 return unpack(meta,raw)
}
export function unpack(meta,raw){
 const n=meta.vertices,view=new DataView(raw),pos=new Float32Array(n*3),nor=new Float32Array(n*3),mat=new Uint8Array(n);
 for(let i=0;i<n;i++){
  const o=i*16;for(let k=0;k<3;k++){pos[i*3+k]=view.getFloat32(o+k*4,true);nor[i*3+k]=view.getInt8(o+12+k)/127}
  mat[i]=view.getUint8(o+15)
 }
 const index=meta.wide?new Uint32Array(raw,n*16,meta.indices):new Uint16Array(raw,n*16,meta.indices);
 return {meta,pos,nor,mat,index,ground:terrain(pos,index,meta.bounds)}
}
