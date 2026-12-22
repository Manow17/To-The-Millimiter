// Shows what crash.mjs bent. Every damaged car gets a small 3D grid of displacements: the crushed zones are held in place,
// the passenger cell stays stiff and the metal in between finds its balance. One texture holds all grids; the shaders of
// the car bodies look up where each point went, add creases where the metal is squeezed, crack the windscreen and drop the side glass.
const NX=24,NY=9,NZ=6,CELLS=NX*NY*NZ,SLOTS=42,EDGE_X=.12,EDGE_Y=.2,SWEEPS=22,PER_FRAME=3;
const clamp=(v,a,b)=>Math.min(b,Math.max(a,v)),smooth=(a,b,v)=>{v=clamp((v-a)/(b-a),0,1);return v*v*(3-2*v)};
const cell=(i,j,k)=>(k*NY+j)*NX+i;

// Creases in squeezed metal: sharp folds, V-shaped across the car, broken up by two slanted sets. They push along a direction
// that depends on the place alone, so trim, paint and glass that touch each other keep touching.
const CREASE=`
float fold(float v){return abs(fract(v)*2.-1.);}
float crease(vec3 p){
 vec3 q=p+.07*vec3(sin(p.y*5.+p.z*3.),sin(p.x*4.3+p.z*2.),sin(p.x*3.7+p.y*4.1));
 return .5*fold(q.x*2.3+abs(q.y)*.7)+.3*fold(q.y*1.7+q.x*1.4+q.z*1.9)+.2*fold(q.x*2.1-q.y*2.6+q.z*2.7+.4)-.5;
}
float kinks(vec3 p){
 vec3 q=p+.07*vec3(sin(p.y*5.+p.z*3.),sin(p.x*4.3+p.z*2.),sin(p.x*3.7+p.y*4.1));
 float a=fold(q.x*2.3+abs(q.y)*.7),b=fold(q.y*1.7+q.x*1.4+q.z*1.9);return smoothstep(.965,.99,max(max(a,1.-a),max(b,1.-b)));
}
vec3 outward(vec3 p){vec3 v=vec3(p.x/2.3,p.y/.86,(p.z-.45)/.55);return normalize(v*v*v+vec3(0.,0.,1e-3));}
`;
const LOOKUP=CREASE+`
uniform highp sampler3D dents;
vec4 bentBy(vec3 p,vec4 w){
 vec3 g=clamp(vec3((p.x+w.z+${EDGE_X})/(w.y+w.z+${2*EDGE_X})*${NX-1}.,(p.y/(w.w+${EDGE_Y})*.5+.5)*${NY-1}.,p.z/(fract(w.x)*10.)*${NZ-1}.),vec3(0.),vec3(${NX-1}.,${NY-1}.,${NZ-1}.))+.5;
 return texture(dents,vec3(g.x/${NX}.,g.y/${NY}.,(floor(w.x)*${NZ}.+g.z)/${NZ*SLOTS}.));
}
// Where the metal is squeezed hardest nothing stays level: lamps, grille and bumper tear loose from each other.
vec3 twist(vec3 p){
 vec3 q=p+.04*vec3(sin(p.z*9.),sin(p.z*7.+p.x*5.),sin(p.y*6.));
 return (vec3(fold(q.y*1.13+q.z*.9+.21)+.6*fold(q.y*2.71-q.z*1.7),.7*fold(q.z*2.3+q.y*.6)+.45,fold(q.y*.83+q.x*.4+.37)+.5*fold(q.y*2.37+q.z*.8+.1))-.8)*vec3(.085,.05,.07);
}
vec3 crumple(vec3 p,vec4 w,out float hurt){vec4 d=bentBy(p,w);hurt=d.w;float k=smoothstep(.45,1.,d.w);return p+d.xyz+outward(p)*crease(p)*d.w*d.w*.08+twist(p)*k;}
`;
const VARY='varying vec3 vRest,vRestNormal;varying float vHurt,vMoved;flat varying int vPane;\n';
const BEND_NORMAL=w=>`#include <beginnormal_vertex>
 vec3 bentTo=position;vRest=position;vRestNormal=normal;vHurt=vMoved=0.;vPane=0;
 if(${w}.x>=1.){
  vec3 t=normalize(abs(normal.z)<.9?cross(normal,vec3(0.,0.,1.)):cross(normal,vec3(1.,0.,0.))),s=cross(normal,t),at=bentBy(position,${w}).xyz;
  bentTo=crumple(position,${w},vHurt);vMoved=smoothstep(.001,.006,distance(bentTo,position));
  objectNormal=normalize(cross(t*.06+bentBy(position+t*.06,${w}).xyz-at,s*.06+bentBy(position+s*.06,${w}).xyz-at)+normal*1e-5);
  #ifdef PANE
   vPane=position.z<fract(${w}.x)*4.4?4:normal.x>.3&&position.x>-.2?0:normal.x<-.3&&position.x<-.2?3:position.y>0.?1:2;if(vPane<4)vHurt=texelFetch(dents,ivec3(vPane,${NY>>1},int(${w}.x)*${NZ}),0).w;
  #endif
 }`;
const BEND='#include <begin_vertex>\n transformed=bentTo;';
// Laminated glass, shared with the windscreen seen from the driver's seat.
export const CRACKS=`
float hash(vec3 p){return fract(sin(dot(p,vec3(12.99,78.23,37.72)))*43758.55);}
float fuzz(vec3 p){
 vec3 i=floor(p),f=p-i;f=f*f*(3.-2.*f);
 return mix(mix(mix(hash(i),hash(i+vec3(1.,0.,0.)),f.x),mix(hash(i+vec3(0.,1.,0.)),hash(i+vec3(1.,1.,0.)),f.x),f.y),mix(mix(hash(i+vec3(0.,0.,1.)),hash(i+vec3(1.,0.,1.)),f.x),mix(hash(i+vec3(0.,1.,1.)),hash(i+vec3(1.,1.,1.)),f.x),f.y),f.z);
}
// Laminated glass: a star of hairline rays that wander and stop, tied together by broken rings.
uniform float hairline;
float star(vec2 d,float n,float reach,float seed){
 float r=length(d),a=atan(d.y,d.x),px=max(length(fwidth(d))*.7*hairline,.0006),u=a/6.2832*n+.16*sin(r*19.+seed)+.07*sin(r*53.+seed*3.),k=floor(u+.5),own=hash(vec3(mod(k,n),seed,3.)),away=abs(u-k-(own-.5)*.5)*r*6.2832/n;
 float line=(1.-smoothstep(px*.05,px*.62,away))*.85*smoothstep(reach*(.35+.65*own),reach*(.2+.4*own),r);
 float m=r/.038,ring=floor(m+.22*sin(a*n*.5+seed)),gap=abs(fract(m+.22*sin(a*n*.5+seed))-.5)*.038;
 return max(line,(1.-smoothstep(px*.05,px*.5,gap))*step(.55+ring*.04,hash(vec3(ring,mod(k,n),seed)))*.7);
}
float cracks(vec3 p,float hurt){
 vec2 d=vec2(p.y,(p.z-1.14)*1.7);float c=star(d-vec2(.42,-.05),23.,.15+.9*hurt,1.3);
 if(hurt>.35)c=max(c,star(d+vec2(.37,.16),19.,.75*hurt,5.1));
 return max(c,smoothstep(.055,.0,length(d-vec2(.42,-.05)))*.55*fuzz(p*160.));
}
`;
const DETAIL=`
${VARY}
${CRACKS}
float dented(vec3 p){return crease(p)*.08*vHurt*vHurt*abs(dot(outward(p),vRestNormal))+(fuzz(p*13.)*.7+fuzz(p*31.)*.3)*.009*vHurt;}
`;
const SCRAPE=`
 if(vHurt>.03){   // paint cracks off along the folds and is rubbed away where the car touched something
  vec3 grain=abs(vRestNormal.x)>.6?vec3(9.,6.,60.):vec3(4.,52.,46.);float rub=fuzz(vRest*grain)*.6+fuzz(vRest*grain*2.7)*.4;
  float bare=smoothstep(.62,.72,rub)*smoothstep(.75,1.,vHurt)*.55+kinks(vRest)*smoothstep(.45,.6,fuzz(vRest*23.))*smoothstep(.4,.8,vHurt)*.6;
  diffuseColor.rgb=mix(diffuseColor.rgb*(1.-.18*vHurt*fuzz(vRest*6.)),vec3(.2,.2,.195),min(bare,.85));
 }`;
// Lamps burst: shards go missing and leave black holes, what is left is crazed.
const BURST=`
 if(vHurt>.5){
  vec3 q=vRest*vec3(20.,26.,30.)+1.6*fuzz(vRest*24.);float shard=hash(floor(q)),k=smoothstep(.5,.95,vHurt);
  if(shard<k*.62)diffuseColor.rgb*=.04;else diffuseColor.rgb*=.75;
  vec3 e=abs(fract(q)-.5);if(max(e.x,max(e.y,e.z))>.47&&shard<k)diffuseColor.rgb=vec3(.5);
 }`;
// Seen from behind a panel is a dark cavity, except where it folded over.
const INSIDE='\n bool inside=!gl_FrontFacing&&vHurt<.25;if(inside)diffuseColor.rgb=vec3(.0033,.0037,.004);',DULL='\n if(inside){roughnessFactor=.92;metalnessFactor=0.;}';
const RELIEF=`
 vec3 px_=dFdx(-vViewPosition),py_=dFdy(-vViewPosition),rx_=dFdx(vRest),ry_=dFdy(vRest);
 if(vHurt>.02){
  vec3 qx=cross(py_,normal),qy=cross(normal,px_);float deter=dot(px_,qx)*faceDirection,h0=dented(vRest);
  vec2 slope=vec2(dented(vRest+rx_)-h0,dented(vRest+ry_)-h0);normal=normalize(abs(deter)*normal-sign(deter)*(slope.x*qx+slope.y*qy)+normal*1e-12);
 }`;
// Side and rear windows are tempered and fall out in crumbs; the windscreen is laminated and holds together.
const SHATTER=`
 if(vHurt>.02){
  if(vPane>0&&vPane<4&&vHurt>.5)discard;
  if(vPane==0){float c=cracks(vRest,vHurt);diffuseColor=vec4(mix(diffuseColor.rgb,vec3(.58,.66,.65),c),max(diffuseColor.a,c*.62)+.05*vHurt);}
 }`;
// Rewrites the shaders of a car body: w names the vec4 with its grid and box, glass picks the window treatment.
// glass, lamp: how it breaks. shell: outer skin, seen from both sides. lift: metres towards the eye for trim that lies on the paint, so folds never swallow it.
export function bendShaders(s,w,{glass=false,lamp=false,shell=false,instanced=false,lift=0}={}){
 s.vertexShader=(glass?'#define PANE\n':'')+(instanced?'attribute':'uniform')+' vec4 '+w+';\n'+VARY+LOOKUP+s.vertexShader.replace('#include <beginnormal_vertex>',BEND_NORMAL(w)).replace('#include <begin_vertex>',BEND);
 if(lift)s.vertexShader=s.vertexShader.replace('#include <project_vertex>',`#include <project_vertex>\n if(vMoved>0.){vec4 near_=projectionMatrix*(mvPosition+vec4(0.,0.,${lift}*vMoved,0.));gl_Position.z=near_.z/near_.w*gl_Position.w;}`);
 s.fragmentShader='#define DENTED\n'+CREASE+DETAIL+s.fragmentShader.replace('#include <alphamap_fragment>',(glass?SHATTER:lamp?BURST:SCRAPE)+(shell?INSIDE:'')+'\n#include <alphamap_fragment>').replace('#include <metalnessmap_fragment>','#include <metalnessmap_fragment>'+(shell?DULL:'')).replace('#include <normal_fragment_maps>','#include <normal_fragment_maps>'+(glass?'':RELIEF))
}

// Splits long triangles so flat panels can fold, finest at the ends of the car. Every edge is cut by its own length and
// place, so neighbours still meet.
export function refine(T,g,coarse=1){
 const p=[...g.attributes.position.array],n=[...g.attributes.normal.array],mid=new Map();let list=[...g.index.array];
 const cut=(a,b)=>{
  const x=Math.abs(p[a*3]+p[b*3])/2,longest=(x>2?.06:x>1?.08:.14)*coarse;if(Math.hypot(p[a*3]-p[b*3],p[a*3+1]-p[b*3+1],p[a*3+2]-p[b*3+2])<=longest)return -1
  const key=a<b?a*1e6+b:b*1e6+a;let m=mid.get(key);if(m!==undefined)return m
  m=p.length/3;mid.set(key,m);const way=[0,1,2].map(i=>n[a*3+i]+n[b*3+i]),l=Math.hypot(...way)||1;
  for(let i=0;i<3;i++){p.push((p[a*3+i]+p[b*3+i])/2);n.push(way[i]/l)}
  return m
 };
 for(let round=0;round<6;round++){
  const next=[];let split=false;
  for(let k=0;k<list.length;k+=3){
   const [a,b,c]=[list[k],list[k+1],list[k+2]],x=cut(a,b),y=cut(b,c),z=cut(c,a);
   if(x<0&&y<0&&z<0){next.push(a,b,c);continue}split=true;
   if(x>=0&&y>=0&&z>=0)next.push(a,x,z,x,b,y,z,y,c,x,y,z);
   else if(x>=0&&y>=0)next.push(x,b,y,a,x,y,a,y,c);else if(y>=0&&z>=0)next.push(y,c,z,b,y,z,b,z,a);else if(z>=0&&x>=0)next.push(z,a,x,c,z,x,c,x,b);
   else if(x>=0)next.push(a,x,c,x,b,c);else if(y>=0)next.push(b,y,a,y,c,a);else next.push(c,z,b,z,a,b)
  }
  list=next;if(!split)break
 }
 const o=new T.BufferGeometry();o.setAttribute('position',new T.BufferAttribute(new Float32Array(p),3));o.setAttribute('normal',new T.BufferAttribute(new Float32Array(n),3));
 o.setIndex(new T.BufferAttribute(p.length/3>65535?new Uint32Array(list):new Uint16Array(list),1));o.computeBoundingSphere();return o
}

// Width of a crack in pixels, as seen from outside.
export const HAIRLINE={value:1};
export function dentField(T){
 const half=T.DataUtils.toHalfFloat,data=new Uint16Array(CELLS*SLOTS*4),texture=new T.Data3DTexture(data,NX,NY,NZ*SLOTS);
 texture.format=T.RGBAFormat;texture.type=T.HalfFloatType;texture.minFilter=texture.magFilter=T.LinearFilter;texture.unpackAlignment=1;texture.needsUpdate=true;
 const slots=Array.from({length:SLOTS},()=>null),mine=new Map(),plans=new WeakMap(),uniform={value:texture};let frame=0,done=0;
 // What the grid of a kind of car looks like: which columns hang on which zone of the ring, and how stiff each cell is.
 function plan(ring){
  if(plans.has(ring))return plans.get(ring)
  const {nose,tail,side}=ring.box,X=i=>-tail-EDGE_X+(nose+tail+2*EDGE_X)*i/(NX-1),Y=j=>(j/(NY-1)*2-1)*(side+EDGE_Y),rim=[],stiff=new Float32Array(NX*NY);
  for(let j=0;j<NY;j++)for(let i=0;i<NX;i++){
   const x=X(i),y=Y(j),front=nose-1.3*Math.min(1,(nose+tail)/4.4),back=-tail+1.15*Math.min(1,(nose+tail)/4.4);
   stiff[j*NX+i]=.012+.5*smooth(front+.1,front-.35,x)*smooth(back-.1,back+.35,x)*smooth(side*1.05,side*.55,Math.abs(y));
   if(i&&j&&i<NX-1&&j<NY-1)continue
   let best=1e9,at=0,t=0;for(let k=0;k<ring.n;k++){const m=(k+1)%ring.n,ex=ring.x[m]-ring.x[k],ey=ring.y[m]-ring.y[k],f=clamp(((x-ring.x[k])*ex+(y-ring.y[k])*ey)/(ex*ex+ey*ey),0,1),d=Math.hypot(x-ring.x[k]-ex*f,y-ring.y[k]-ey*f);if(d<best){best=d;at=k;t=f}}
   rim.push({c:j*NX+i,a:at,b:(at+1)%ring.n,t})
  }
  const p={rim,stiff,front:nose-1.3*Math.min(1,(nose+tail)/4.4),back:-tail+1.15*Math.min(1,(nose+tail)/4.4),X,Y};plans.set(ring,p);return p
 }
 function solve(s,shell,height){
  const {ring}=shell,{rim,stiff,front,back,X,Y}=plan(ring),u=s.u,held=s.held;held.fill(0);
  for(const {c,a,b,t} of rim){
   const ex=shell.ex[a]*(1-t)+shell.ex[b]*t,ey=shell.ey[a]*(1-t)+shell.ey[b]*t,top=Math.max(shell.top[a],shell.top[b]);if(ex*ex+ey*ey<1e-4)continue
   for(let k=0;k<NZ;k++)if(height*k/(NZ-1)<=top+.12){const q=k*NX*NY+c;held[q]=1;u[q*3]=ex;u[q*3+1]=ey;u[q*3+2]=0}
  }
  for(let n=0;n<SWEEPS;n++)for(let w=0;w<CELLS;w++){
   const q=n&1?CELLS-1-w:w;if(held[q])continue
   const i=q%NX,j=(q/NX|0)%NY,k=q/(NX*NY)|0;let x=0,y=0,z=0,m=stiff[q%(NX*NY)];const add=o=>{x+=u[o*3];y+=u[o*3+1];z+=u[o*3+2];m++};
   if(i)add(q-1);if(i<NX-1)add(q+1);if(j)add(q-NX);if(j<NY-1)add(q+NX);if(k)add(q-NX*NY);if(k<NZ-1)add(q+NX*NY);u[q*3]=x/m;u[q*3+1]=y/m;u[q*3+2]=z/m
  }
  // Metal that gets shorter has to go somewhere: bonnet and boot lid rise in a ridge, wings bulge, the roof buckles.
  const out=s.out,flat=height<1.55?1:.3,at=v=>clamp(Math.round((v+ring.box.tail+EDGE_X)/(ring.box.nose+ring.box.tail+2*EDGE_X)*(NX-1)),0,NX-1),nf=at(front),nb=at(back),lf=ring.box.nose-front,lb=back+ring.box.tail;
  for(let j=0;j<NY;j++){
   const f=Math.max(0,u[cell(nf,j,2)*3]-u[cell(NX-1,j,2)*3]),r=Math.max(0,u[cell(0,j,2)*3]-u[cell(nb,j,2)*3]),y=Math.abs(Y(j))/ring.box.side,inner=smooth(1.02,.6,y);
   const lift=(c,l)=>.5*Math.sqrt(Math.max(0,l*l-Math.max(0,l-c)**2)),hood=Math.min(.36,lift(f,lf)*.62)*flat,lid=Math.min(.24,lift(r,lb)*.42)*flat;
   for(let k=0;k<NZ;k++)for(let i=0;i<NX;i++){
    const q=cell(i,j,k),x=X(i),z=k/(NZ-1),high=smooth(.36,.58,z),a=(x-front)/lf,b=(back-x)/lb,ridge=v=>v<=0||v>=1?0:v<.52?smooth(0,.52,v):smooth(1,.52,v);
    out[q*4]=u[q*3];out[q*4+1]=u[q*3+1]+Math.sign(Y(j))*smooth(.6,1,y)*.16*(f*ridge(a)+r*ridge(b))*smooth(.75,.45,z);out[q*4+2]=u[q*3+2]+high*inner*(hood*ridge(a)+lid*ridge(b))
   }
  }
  // Squeeze per cell: how much a point moved against its neighbours.
  for(let k=0;k<NZ;k++)for(let j=0;j<NY;j++)for(let i=0;i<NX;i++){
   const q=cell(i,j,k);let e=0;for(const o of [i<NX-1?q+1:q-1,j<NY-1?q+NX:q-NX,k<NZ-1?q+NX*NY:q-NX*NY])e=Math.max(e,Math.hypot(out[q*4]-out[o*4],out[q*4+1]-out[o*4+1],out[q*4+2]-out[o*4+2]));
   out[q*4+3]=clamp((e/.23-.015)*2.1,0,1)
  }
  // Glass goes with the pillars around it: a hit door empties its windows, a folded front cracks the windscreen.
  // Four damages, kept in cells under the boot floor that no panel reaches: windscreen, left, right, rear window.
  const door=[1,-1].map(s=>shell.worst((x,y)=>y*s>ring.box.side*.8&&x<front+.2&&x>back-.2)),nosed=shell.worst(x=>x>ring.box.nose-.4),tailed=shell.worst(x=>x<.4-ring.box.tail);
  const panes=[Math.max(smooth(.2,.75,nosed),smooth(.15,.4,Math.max(...door))*.5),...door.map(d=>Math.max(smooth(.07,.2,d),smooth(.66,.9,nosed))),smooth(.2,.42,tailed)];panes.forEach((v,i)=>out[cell(i,NY>>1,0)*4+3]=v);s.panes=panes;
  const base=s.index*CELLS*4;for(let q=0;q<CELLS*4;q++)data[base+q]=half(out[q]);texture.needsUpdate=true
 }
 return {uniform,
  frame(){frame++;done=0},
  // The grid of a shell, up to date and ready to draw; 0 for a car without a dent. The one unseen for longest makes room.
  slot(shell,height){
   if(!shell||shell.crush<.008)return 0
   let s=mine.get(shell);
   if(!s){let index=1;for(let i=1;i<SLOTS;i++){if(!slots[i]){index=i;break}if(slots[i].used<slots[index].used)index=i}if(slots[index])mine.delete(slots[index].shell);s=slots[index]={index,shell,used:0,version:-1,u:new Float32Array(CELLS*3),held:new Uint8Array(CELLS),out:new Float32Array(CELLS*4)};mine.set(shell,s)}
   s.used=frame;if(s.version!==shell.version&&(done<PER_FRAME||s.version<0)){if(shell.version<s.version||shell.crush<(s.crush||0))s.u.fill(0);done++;s.version=shell.version;s.crush=shell.crush;solve(s,shell,height)}
   return s.index
  },
  // Where a point of the car went, for parts that move as a whole: adds the shift to v and returns the damage there.
  shift(shell,height,v){
   const s=mine.get(shell);if(!s||s.version<0)return 0
   const {nose,tail,side}=shell.ring.box,g=[clamp((v.x+tail+EDGE_X)/(nose+tail+2*EDGE_X)*(NX-1),0,NX-1.001),clamp((v.y/(side+EDGE_Y)*.5+.5)*(NY-1),0,NY-1.001),clamp(v.z/height*(NZ-1),0,NZ-1.001)],b=g.map(Math.floor),f=g.map((x,i)=>x-b[i]),r=[0,0,0,0];
   for(let n=0;n<8;n++){const w=(n&1?f[0]:1-f[0])*(n&2?f[1]:1-f[1])*(n&4?f[2]:1-f[2]),q=cell(b[0]+(n&1),b[1]+(n>>1&1),b[2]+(n>>2))*4;for(let i=0;i<4;i++)r[i]+=s.out[q+i]*w}
   v.x+=r[0];v.y+=r[1];v.z+=r[2];return r[3]
  },
  // Damage to the glass: windscreen, left, right, rear, from 0 to 1.
  panes:shell=>shell.crush>=.008&&mine.get(shell)?.panes||[0,0,0,0],
  // Makes a standard material follow the grid. who: uniform vec4 (slot + height/10, nose, tail, side).
  wear(m,who,look={}){
   const before=m.onBeforeCompile;
   m.onBeforeCompile=(s,r)=>{before?.call(m,s,r);s.uniforms.hairline=HAIRLINE;s.uniforms.dents=uniform;s.uniforms.who=who;
    bendShaders(s,'who',look)};
   m.customProgramCacheKey=()=>'dented'+JSON.stringify(look);return m
  },
  // Shadows of bent cars. instanced: the grid comes with each copy (attribute wreck) instead of a uniform.
  shadow(who){
   const m=new T.MeshDepthMaterial({depthPacking:T.RGBADepthPacking,side:T.DoubleSide}),w=who?'who':'wreck';
   m.onBeforeCompile=s=>{s.uniforms.dents=uniform;if(who)s.uniforms.who=who;s.vertexShader=(who?'uniform':'attribute')+' vec4 '+w+';\n'+LOOKUP+s.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>\n if(${w}.x>=1.){float h_;transformed=crumple(position,${w},h_);}`)};
   m.customProgramCacheKey=()=>'dent shadow '+w;return m
  }}
}
