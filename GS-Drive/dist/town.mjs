// Borgo Vespro and the country around it: loads the town built by town/town.py, draws it, sets it into the land (land.mjs) and
// answers questions about both (ground, walls, light and line of sight) for the car, the traffic and the cameras.
import {terrain} from './terrain.mjs?v=4';
import {loadLayers,geometry,surface,leafShadow} from './surface.mjs?v=21';
import {country,joined} from './land.mjs?v=1';
import {loadCountry} from './country.mjs?v=1';
import {wild,wildModels} from './wild.mjs?v=1';
import {water} from './water.mjs?v=1';
import {reflections} from './probe.mjs?v=1';
import {tag} from './cascades.mjs?v=1';
import {get,loadBin} from './files.mjs?v=2'
const RAYS=720,TAU=2*Math.PI,wrap=a=>a-TAU*Math.floor(a/TAU);

// Walls of the solids (posts, trees, the fountain) as short segments around each.
export function obstacles(meta){
 const out=meta.walls.map(w=>[...w]);
 for(const [x,y,r,top,half] of meta.solids.map(s=>s[2]==='box'?[s[0],s[1],s[3],s[4],true]:s)){
  const n=half?4:r>.8?10:4,q=half?r*Math.SQRT2:r,p=Array.from({length:n},(_,i)=>{const a=(i+.5)*TAU/n;return [x+q*Math.cos(a),y+q*Math.sin(a)]});
  p.forEach((a,i)=>out.push([...a,...p[(i+1)%n],-50,top]))
 }
 return out
}
export function townGround(meta,bin){
 const m=meta.street,pos=new Float32Array(bin,m.p,m.n*3),index=m.n>65535?new Uint32Array(bin,m.x,m.i):new Uint16Array(bin,m.x,m.i);
 return terrain(pos,index,meta.bounds,meta.spawn,obstacles(meta))
}

export async function loadTown({T,renderer,url,world,size,sky,sun}){
 const fine=size>512,[meta,bin,layers,landMeta,landBin,models]=await Promise.all([get(url('town.json')).then(r=>r.json()),loadBin(url('town.bin')),loadLayers(T,renderer,url,size),get(url('land.json')).then(r=>r.json()),loadBin(url('land.bin')),wildModels(url)]);
 const land=country(landMeta,landBin,townGround(meta,bin),{plants:models[0].plants,assets:models[1].assets}),{ground}=land,L=meta.light,cells=new Uint8Array(bin,L.at,L.w*L.h*4),grid=new T.DataTexture(cells,L.w,L.h);
 grid.minFilter=grid.magFilter=T.LinearFilter;grid.needsUpdate=true;
 const shared={sky:null,wantsSky:[],uniforms:{albedoSet:{value:layers.albedo},reliefSet:{value:layers.relief},lightGrid:{value:grid},gridBox:{value:new T.Vector4(L.x-.5,L.y-.5,L.w,L.h)},lightScale:{value:meta.scale},clock:{value:0}}};
 const root=new T.Group();world.add(root);
 const earth=await loadCountry({T,renderer,url,world,land,shared,fine}),lake=water({T,world,land,shared,dome:sky,sun}),growth=wild({T,renderer,world,land,shared,models,fine,sun});
 const fixed=surface(T,shared,['BAKED']),placed=surface(T,shared,['PLACED']),leaf=leafShadow(T,shared);
 const still=(m,shadow)=>{const o=new T.Mesh(geometry(T,bin,m),fixed);o.castShadow=shadow;o.receiveShadow=true;o.matrixAutoUpdate=false;root.add(o);return o};
 for(const b of meta.blocks)tag(still(b,true),2);still(meta.street,false);

 // Placed copies: matrices and tints are ready made; each look around picks who is drawn, near or far version.
 const kinds=Object.entries(meta.assets).map(([name,a])=>{
  const src=new Float32Array(bin,a.at,a.count*10),mat=new Float32Array(a.count*16),tint=new Float32Array(a.count*4),o=new T.Object3D(),big=Math.hypot(a.size[3]-a.size[0],a.size[4]-a.size[1],a.size[5]-a.size[2]);
  for(let i=0;i<a.count;i++){const s=src.subarray(i*10,i*10+10);o.position.set(s[0],s[1],s[2]);o.rotation.set(0,0,s[3]);o.scale.set(s[4],s[5],s[6]);o.updateMatrix();o.matrix.toArray(mat,i*16);tint.set(s.subarray(7),i*4);const h=ground.height(s[0],s[1],s[2]+.5);tint[i*4+3]=h>-999?Math.max(0,s[2]-h):5}
  const make=(m,shadow)=>{const g=geometry(T,bin,m),k=new T.InstancedMesh(g,placed,a.count);g.setAttribute('tint',new T.InstancedBufferAttribute(new Float32Array(a.count*4),4).setUsage(T.DynamicDrawUsage));k.instanceMatrix.setUsage(T.DynamicDrawUsage);k.customDepthMaterial=leaf;k.castShadow=shadow;k.receiveShadow=true;k.frustumCulled=false;k.count=0;root.add(k);return k};
  return {name,count:a.count,src,mat,tint,big,size:a.size,near:make(a.near,big>.3),far:a.far&&make(a.far,false),slot:new Int32Array(a.count)}
 });

 // Lines of sight for the traffic, which may only appear or vanish out of view: a ring of rays against the house fronts.
 const depth=Array.from({length:RAYS},()=>[]),fronts=meta.fronts;
 function look(x,y,z){
  for(const r of depth)r.length=0;
  for(const [ax,ay,bx,by,top] of fronts){
   let a=wrap(Math.atan2(ay-y,ax-x)),b=wrap(Math.atan2(by-y,bx-x)),d=b-a;if(d>Math.PI)d-=TAU;else if(d<-Math.PI)d+=TAU;if(d<0){a=b;d=-d}
   const first=Math.ceil(a/TAU*RAYS-.5),last=Math.floor((a+d)/TAU*RAYS+.5),ex=bx-ax,ey=by-ay;
   for(let i=first;i<=last;i++){const q=i/RAYS*TAU,c=Math.cos(q),s=Math.sin(q),k=c*ey-s*ex;if(Math.abs(k)<1e-6)continue;const t=((ax-x)*ey-(ay-y)*ex)/k;if(t>0)depth[(i+RAYS)%RAYS].push([t,(top-z)/t])}
  }
  for(const r of depth){r.sort((a,b)=>a[0]-b[0]);let high=-9;for(const h of r)h[1]=high=Math.max(high,h[1])}
 }
 // Highest wall in the way of a point at distance d along angle a.
 function hidden(a,d,rise){let high=-9;for(const h of depth[Math.round(wrap(a)/TAU*RAYS)%RAYS]){if(h[0]>d-1.2)break;high=h[1]}return rise<high}
 const eye={x:1e9,y:0,z:0};
 function visible(x,y,top,reach=2){const dx=x-eye.x,dy=y-eye.y,d=Math.hypot(dx,dy);if(d<14)return true;const a=Math.atan2(dy,dx),s=Math.min(.5,reach/d),r=(top-eye.z)/d;return !hidden(a,d,r)||!hidden(a+s,d,r)||!hidden(a-s,d,r)}
 // Pick near or far versions around the eye. Nothing is skipped for being hidden: houses must never blink at a corner.
 function refresh(){
  look(eye.x,eye.y,eye.z);
  for(const k of kinds){
   k.slot.fill(0);let n=0,f=0;const {src,mat,tint,near,far}=k,close=k.big>3?48:30;
   for(let i=0;i<k.count;i++){
    const d=Math.hypot(src[i*10]-eye.x,src[i*10+1]-eye.y);if(k.big/d<.006)continue;   // under two pixels
    const far_=far&&d>close,m=far_?far:near,j=far_?f++:n++;k.slot[i]=far_?-1-j:1+j;m.instanceMatrix.array.set(mat.subarray(i*16,i*16+16),j*16);m.geometry.attributes.tint.array.set(tint.subarray(i*4,i*4+4),j*4)
   }
   for(const [m,c] of [[near,n],[far,f]])if(m){m.count=c;m.visible=c>0;if(c){m.instanceMatrix.clearUpdateRanges?.();m.instanceMatrix.needsUpdate=true;m.geometry.attributes.tint.needsUpdate=true}}
  }
 }
 // Move one placed copy (life.mjs): slot says where it is drawn right now, positive in near, negative in far.
 function move(k,i,matrix){
  matrix.toArray(k.mat,i*16);const s=k.slot[i];if(!s)return;const m=s>0?k.near:k.far;matrix.toArray(m.instanceMatrix.array,(Math.abs(s)-1)*16);m.instanceMatrix.needsUpdate=true
 }
 // Light at a point on the street: baked ambient colour and how much sun reaches it.
 function light(x,y,out={}){
  const i=Math.min(L.w-1,Math.max(0,Math.round(x-L.x))),j=Math.min(L.h-1,Math.max(0,Math.round(y-L.y))),o=(j*L.w+i)*4,v=k=>(cells[o+k]/255)**2*meta.scale;
  out.r=v(0);out.g=v(1);out.b=v(2);out.sun=cells[o+3]/255;return out
 }
 // Is the sun above the roofs, seen from here? 1 in the open, 0 in the shade.
 const [sx,sy,sz]=meta.sun,flat=Math.hypot(sx,sy),rise=sz/flat,ux=sx/flat,uy=sy/flat;
 function sunlit(x,y,z){
  for(const [ax,ay,bx,by,top] of fronts){const ex=bx-ax,ey=by-ay,k=ux*ey-uy*ex;if(Math.abs(k)<1e-6)continue;const t=((ax-x)*ey-(ay-y)*ex)/k;if(t<=0||z+t*rise>top)continue;const s=((ax-x)*uy-(ay-y)*ux)/k;if(s>=0&&s<=1)return 0}
  return 1
 }
 const outside=(x,y)=>!land.inside(x,y,-4);
 return {floor:-160,parts:{town:root,earth:earth.root,growth:growth.root,lake},meta:joined(meta,landMeta),ground,land,shared,root,light:(x,y,out)=>outside(x,y)?earth.light(x,y,out):light(x,y,out),sunlit:(x,y,z)=>outside(x,y)&&!land.inside(x,y,60)?earth.light(x,y).sun:sunlit(x,y,z),visible,kinds,move,
  // Call every frame with the camera; the detail follows in steps of a few metres.
  update(camera,time){
   const p=camera.position;shared.uniforms.clock.value=time;earth.update(p);growth.update(camera);
   if(Math.hypot(p.x-eye.x,p.y-eye.y)>3||Math.abs(p.z-eye.z)>1.5){Object.assign(eye,{x:p.x,y:p.y,z:p.z});refresh()}
  },
  // What this camera sees of the plants; the mirrors ask for themselves.
  look:growth.look,
  // The first reflections; from then on they follow the car. warm(): makes the shaders for all that stands here by now.
  async capture(camera,warm){
   const p=camera.position;earth.update(p);growth.update(camera,true);Object.assign(eye,{x:p.x,y:p.y,z:p.z});refresh();
   const probe=this.mirror=reflections({T,renderer,world,look:c=>growth.look(c,false),size:fine?128:64});shared.sky=probe.texture;for(const m of shared.wantsSky){m.envMap=shared.sky;m.needsUpdate=true}shared.wantsSky.length=0;await warm();probe.take(p);return shared.sky
  }}
}
