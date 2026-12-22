// Draws the country's ground: hills in tiles that get coarser with distance without ever jumping, mountains behind them, and the
// roads. Colour comes from a painted map of the whole land, close up from six tileable textures; land and road share one material.
import {loadLayers,PLACE_GLSL} from './surface.mjs?v=21';
import {SHOULDER,VERGE} from './land.mjs?v=1';
import {get} from './files.mjs?v=2'
const GROUND=['grass','straw','soil','litter','rock','gravel'],CELLS=8,REACH=190,ASPHALT=11;   // REACH: how far the finest tiles go

const VERTEX=`${PLACE_GLSL}
uniform vec3 focus;varying vec3 vSpot;varying float vGone;
#ifdef TILES
attribute vec3 tile;
#endif
#ifdef ROAD
attribute vec4 road;varying vec4 vRoad;
#endif
`;
const SHAPE=`vec3 objectNormal=vec3(0.,0.,1.);
#ifdef TILES
 float grain=tile.z;ivec2 at=ivec2(tile.xy+position.xy*grain);vec2 spot=vec2(at)*4.-2048.;
 // Close to the edge of its zone a tile slides into the shape of the next coarser one.
 float melt=clamp((distance(spot,focus.xy)/(REACH*grain)-.72)/.24,0.,1.);ivec2 odd=ivec2(mod(position.xy,2.))*int(grain);float z=landRaw(at);
 if(odd.x+odd.y>0)z=mix(z,.5*(landRaw(at-odd)+landRaw(at+odd)),melt);
 vec3 shaped=vec3(spot,z);objectNormal=landUp(spot);
#else
 vec3 shaped=position;objectNormal=normal;
#endif
#ifdef USE_TANGENT
 vec3 objectTangent=vec3(1.,0.,0.);
#endif`;
const FRAGMENT=`${PLACE_GLSL}
precision highp sampler2DArray;uniform sampler2DArray groundSet,groundRelief,albedoSet,reliefSet;varying vec3 vSpot;
#ifdef ROAD
varying vec4 vRoad;
#endif
vec3 bump;float rough_,sunHill,sunTree,skyOpen;
float hash21(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
float wave(vec2 p){vec2 i=floor(p),f=p-i;f=f*f*(3.-2.*f);return mix(mix(hash21(i),hash21(i+vec2(1.,0.)),f.x),mix(hash21(i+vec2(0.,1.)),hash21(i+1.),f.x),f.y);}
// One layer of close detail around grey one half; two sizes of it, so that no pattern shows from afar.
void layer(float k,float size,float w,vec2 p,vec2 dx,vec2 dy,float near,inout vec3 c,inout vec3 n,inout float r){
 if(w<.012)return;vec2 a=p/size,b=mat2(.8,.6,-.6,.8)*p/(size*6.3);vec3 fine=textureGrad(groundSet,vec3(a,k),dx/size,dy/size).rgb,wide=texture(groundSet,vec3(b,k),5.).rgb,q=textureGrad(groundRelief,vec3(a,k),dx/size,dy/size).rgb;
 c+=w*mix(vec3(1.),clamp(1.+(fine*2.-1.)*1.3,.15,2.),near)*mix(vec3(1.),wide*2.,.55);n+=w*near*vec3(q.xy*2.-1.,0.);r+=w*mix(.95,q.b,near);
}
vec3 paint(vec2 p,vec3 up,float away){
 vec4 tint=texture2D(landTint,landAt(p)),cover=texture2D(landCover,landAt(p)),light=texture2D(landLight,landAt(p));skyOpen=light.r;sunHill=light.g;sunTree=light.b;
 float near=exp(-away/42.),soil=cover.r,dry=cover.g,wood=cover.b,steep=smoothstep(.20,.42,1.-up.z),edge=cover.a*32.-16.;
 float stony=clamp(soil*smoothstep(3.5,0.,edge)+smoothstep(.5,.9,soil)*smoothstep(.55,.75,tint.r)*.6,0.,1.),bare=soil*(1.-stony),left=1.-steep;
 float w0=max(0.,1.-soil-dry-wood)*left,w1=dry*left*(1.-soil*.5),w2=bare*left,w3=wood*left,w5=stony*left;vec3 c=vec3(0.),n=vec3(0.);float r=0.,sum=w0+w1+w2+w3+w5+steep;vec2 dx=dFdx(p),dy=dFdy(p);
 layer(0.,2.4,w0/sum,p,dx,dy,near,c,n,r);layer(1.,2.4,w1/sum,p,dx,dy,near,c,n,r);layer(2.,3.2,w2/sum,p,dx,dy,near,c,n,r);layer(3.,2.8,w3/sum,p,dx,dy,near,c,n,r);layer(5.,1.1,w5/sum,p,dx,dy,near,c,n,r);
 if(steep>.012){vec2 s=abs(up.x)>abs(up.y)?vSpot.yz:vSpot.xz;layer(4.,7.,steep/sum,s,dFdx(s),dFdy(s),near,c,n,r);}
 // Furrows and mown lines run along the rows of the field.
 float ang=(tint.a*255.-64.)/190.*3.14159265,rows=step(.23,tint.a),plough=smoothstep(.6,.95,bare)*rows,mown=smoothstep(.6,.9,dry)*rows,every=plough>.01?.82:3.1;vec2 across=vec2(sin(ang),-cos(ang));float s=dot(p,across)/every,calm=1.-smoothstep(.12,.5,fwidth(s)),line=sin(s*6.2831853)*calm*max(plough,mown*.45);
 c*=1.+line*mix(.10,.26,plough);n.xy+=across*cos(s*6.2831853)*calm*plough*.75;
 c*=.86+.28*mix(wave(p*.31),wave(p*1.7),.4);bump=n;rough_=r;return tint.rgb*c;
}
`;
const COLOUR=`
 float away=length(vViewPosition);vec3 up=normalize(landUp(vSpot.xy));
 #ifdef DISTANT
  sunHill=1.;sunTree=1.;skyOpen=.95;bump=vec3(0.);rough_=.95;
  // Woods up to the bare tops, scars of rock in between.
  up=normalize(vFar);float rocky=clamp(smoothstep(.10,.30,1.-up.z)*.8+smoothstep(520.,900.,vSpot.z+160.*wave(vSpot.xy*.004)),0.,1.),patch_=wave(vSpot.xy*.011)*.6+wave(vSpot.xy*.034)*.4;
  diffuseColor.rgb=mix(mix(vec3(.075,.088,.030),vec3(.21,.19,.085),smoothstep(.55,.8,patch_)),vec3(.30,.295,.23)*(.7+.5*patch_),rocky*.8)*(.72+.45*wave(vSpot.xy*.09))*(.8+.4*wave(vSpot.xy*.31+vSpot.z*.2));
 #else
 diffuseColor.rgb=paint(vSpot.xy,up,away);
 #endif
 float wet=0.;
 #ifdef ROAD
 {
  float kind=floor(vRoad.w+.02),half_=vRoad.z,u=vRoad.x,a=kind>1.5?half_:abs(u),edge;edge=kind>1.5&&kind<2.5?u:half_-abs(u);   // metres to the road's edge
  if(kind>2.5)edge=9.;
  vec2 p=vSpot.xy;float grit=wave(p*2.3)*.6+wave(p*7.1)*.4,frayed=edge+(grit-.5)*.34,fine=max(fwidth(u),.004);vec4 cloth=texture(albedoSet,vec3(p/3.6,${ASPHALT}.)),relief=texture(reliefSet,vec3(p/3.6,${ASPHALT}.));
  vec3 verge=diffuseColor.rgb;
  if(abs(kind-1.)<.1){
   // White gravel: two pale wheel tracks, loose stones and grass between them.
   vec3 q=mix(vec3(.5),texture(groundSet,vec3(p/.9,5.)).rgb,.55),m=texture(groundRelief,vec3(p/.9,5.)).rgb*2.-1.;float track=exp(-pow((abs(u)-half_*.36)/.62,2.))*(.75+.25*grit);q=mix(q,vec3(.5),track*.45);float green=smoothstep(.45,.75,grit+.45*exp(-u*u*3.)-.25)*(1.-track);
   vec3 road_=mix(vec3(.47,.41,.30),vec3(.62,.56,.44),track)*q*2.;road_=mix(road_,verge,green*.8);float on=smoothstep(-.35,.25,frayed);diffuseColor.rgb=mix(verge,road_,on);bump=mix(bump,vec3(m.xy*(.8-.55*track),0.),on*exp(-away/42.));
  }else{
   float along=vRoad.y,wheels=exp(-pow((abs(abs(u)-half_*.5)-.72)/.30,2.))*step(kind,.9),oil=exp(-pow((abs(u)-half_*.5)/.42,2.))*step(kind,.9),big=wave(p*.21)*.5+wave(p*.67)*.5;
   vec3 tar=mix(cloth.rgb,vec3(dot(cloth.rgb,vec3(.34))),.8)*vec3(1.08,1.09,1.11)*(.86+.34*big);tar*=1.-.10*wheels-.12*oil*grit;
   // Cracks sealed with bitumen, and mended patches.
   float run=floor(along/23.),part=fract(along/23.),lengthwise=abs(abs(u)-half_*.46+(wave(vec2(along*.16,run))-.5)*1.3+(wave(vec2(along*1.3,3.))-.5)*.14),cut=floor(along/13.),across_=abs((fract(along/13.)-.5)*13.+(hash21(vec2(cut,7.))-.5)*8.+(wave(vec2(u*.8,cut))-.5)*1.5+(wave(vec2(u*3.1,cut))-.5)*.22);
   float seam=(1.-smoothstep(.016,.03+fine,lengthwise))*step(.62,hash21(vec2(run,sign(u))))*smoothstep(0.,.05,part)*smoothstep(1.,.95,part)+(1.-smoothstep(.016,.03+fwidth(across_),across_))*step(.6,hash21(vec2(cut,2.)));tar*=1.-.42*min(seam,1.)*step(kind,.9);
   vec2 cell=floor(vec2(along/9.,u>0.?1.:0.));float mend=step(.86,hash21(cell))*step(kind,.9),inset=min(min(fract(along/9.),1.-fract(along/9.))*9.-1.,min(abs(u)-.25,half_-.5-abs(u)));mend*=smoothstep(0.,.06,inset);tar*=1.-.28*mend;
   float dust=smoothstep(.75,0.,edge)*(.35+.5*grit);tar=mix(tar,vec3(.36,.30,.21),dust*.55);
   // Paint: edge lines, and a centre line that closes where overtaking is dangerous.
   float worn=smoothstep(.16,.50,cloth.g*1.9+grit*.42-.18*wheels),line=1.-smoothstep(.055,.055+fine*1.2,abs(edge-.27)-.005);
   if(kind<.5){float shut=step(.4,fract(vRoad.w+.02)),dash=max(shut,smoothstep(.0,.03,.4-fract(along/7.5))*step(.004,fract(along/7.5)));line=max(line,(1.-smoothstep(.055,.055+fine*1.2,abs(u)-.005))*dash);}
   if(kind>2.5)line=0.;
   tar=mix(tar,vec3(.62,.60,.54),line*worn*.88);
   float on=smoothstep(-.10,.06,frayed);diffuseColor.rgb=mix(verge*mix(1.,.86,smoothstep(-1.2,0.,edge)),tar,on);bump=mix(bump,vec3((relief.xy*2.-1.)*.8,0.),on*exp(-away/30.));rough_=mix(rough_,clamp(relief.b*1.02-.10*wheels-.10*line,.45,1.),on);wet=on;
  }
  up=normalize(mix(normalize(vFar),up,smoothstep(${SHOULDER.toFixed(2)},${VERGE.toFixed(2)},-edge)));sunTree=mix(sunTree,1.,.0);
 }
 #endif`;
const LIGHT=`#include <lights_fragment_maps>
 float close=clamp(dot(diffuseColor.rgb,vec3(.33))*4.,0.,1.);
 irradiance=(SKYLIGHT*skyOpen*(.62+.38*up.z)+EARTHLIGHT*sunHill*(.5+.5*(1.-up.z)))*PI;iblIrradiance=vec3(0.);
 #ifdef USE_ENVMAP
  radiance*=.55*skyOpen;
 #endif`;

export async function loadCountry({T,renderer,url,world,land,shared,fine}){
 const picture=name=>get(url(name+'.webp')).then(r=>r.blob()).then(b=>createImageBitmap(b,{premultiplyAlpha:'none',colorSpaceConversion:'none',imageOrientation:'none'}));
 const map=(image,srgb)=>{const t=new T.Texture(image);t.flipY=false;t.colorSpace=srgb?T.SRGBColorSpace:T.NoColorSpace;t.minFilter=T.LinearMipmapLinearFilter;t.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());t.needsUpdate=true;return t};
 const [tint,cover,light,layers]=await Promise.all([picture('land_tint'),picture('land_cover'),picture('land_light'),loadLayers(T,renderer,url,fine?1024:512,GROUND,'land_')]);
 const {n,step}=land.meta,{H,half}=land,heights=new T.DataTexture(H,n,n,T.RedFormat,T.FloatType);heights.internalFormat='R32F';heights.minFilter=heights.magFilter=T.NearestFilter;heights.needsUpdate=true;
 // Slopes for the shading, filtered on their own, so the light on a hill does not change with the detail of its tiles.
 const slopes=new Uint8Array(n*n*2);for(let j=0,k=0;j<n;j++)for(let i=0;i<n;i++,k++){const gx=(H[k+(i<n-1?1:0)]-H[k-(i?1:0)])/(step*2),gy=(H[k+(j<n-1?n:0)]-H[k-(j?n:0)])/(step*2),l=1/Math.hypot(gx,gy,1);slopes[k*2]=(-gx*l*.5+.5)*255+.5;slopes[k*2+1]=(-gy*l*.5+.5)*255+.5}
 const faces=new T.DataTexture(slopes,n,n,T.RGFormat);faces.minFilter=T.LinearMipmapLinearFilter;faces.magFilter=T.LinearFilter;faces.generateMipmaps=true;faces.anisotropy=4;faces.unpackAlignment=1;faces.needsUpdate=true;
 Object.assign(shared.uniforms,{landHeight:{value:heights},landFace:{value:faces},landTint:{value:map(tint,true)},landCover:{value:map(cover,false)},landLight:{value:map(light,false)},groundSet:{value:layers.albedo},groundRelief:{value:layers.relief},focus:{value:new T.Vector3()}});
 const root=new T.Group();world.add(root);
 function material(flags,options={}){
  const m=new T.MeshStandardMaterial({roughness:1,...options}),defines=flags.map(f=>'#define '+f+'\n').join('')+`#define REACH ${REACH}.\n#define SUN_FAR sunTree\n#define SUN_GRAZE sunHill\n`,far=flags.includes('DISTANT')||flags.includes('ROAD');
  m.onBeforeCompile=s=>{
   Object.assign(s.uniforms,shared.uniforms);
   s.vertexShader=defines+VERTEX+(far?'varying vec3 vFar;\n':'')+s.vertexShader.replace('#include <beginnormal_vertex>',SHAPE).replace('#include <begin_vertex>','vec3 transformed=shaped;'+(far?'vFar=normal;':'')).replace('#include <project_vertex>',`#include <project_vertex>
    vSpot=transformed;
    #ifdef ROAD
     vRoad=road;
     // Far off the land under a road is drawn coarser than the road: lift the road out of it, in depth only.
     float off_=length(mvPosition.xyz),lift_=1.-.0006-.012*smoothstep(110.,420.,off_);vec4 nearer=projectionMatrix*vec4(mvPosition.xyz*lift_,1.);gl_Position.z=nearer.z/nearer.w*gl_Position.w;
    #endif`);
   s.fragmentShader=defines+(far?'varying vec3 vFar;\n':'')+FRAGMENT+s.fragmentShader.replace('#include <map_fragment>',COLOUR).replace('#include <roughnessmap_fragment>','float roughnessFactor=clamp(rough_,.3,1.);')
    .replace('#include <normal_fragment_begin>',`vec3 normal=normalize((viewMatrix*vec4(normalize(up+vec3(bump.xy*.85,0.)),0.)).xyz);vec3 nonPerturbedNormal=normal;float faceDirection=1.;`).replace('#include <lights_fragment_maps>',LIGHT)
  };
  m.customProgramCacheKey=()=>'country '+flags.join();return m
 }
 // Tiles of 8 x 8 squares; the same small grid is drawn a few hundred times at different sizes.
 const grid=new T.InstancedBufferGeometry(),corner=[],index=[],side=CELLS+1;for(let j=0;j<side;j++)for(let i=0;i<side;i++)corner.push(i,j,0);
 for(let j=0;j<CELLS;j++)for(let i=0;i<CELLS;i++){const a=j*side+i,b=a+1,c=a+side,d=c+1;index.push(a,b,d,a,d,c)}
 const tiles=new T.InstancedBufferAttribute(new Float32Array(3*1400),3).setUsage(T.DynamicDrawUsage);grid.setAttribute('position',new T.Float32BufferAttribute(corner,3));grid.setAttribute('normal',new T.Float32BufferAttribute(corner.map((_,i)=>i%3===2?1:0),3));grid.setAttribute('tile',tiles);grid.setIndex(index);
 const hills=new T.Mesh(grid,material(['TILES']));hills.frustumCulled=false;hills.receiveShadow=true;hills.matrixAutoUpdate=false;hills.renderOrder=6;root.add(hills);
 let last=[1e9,0];
 function cut(x,y){   // a square splits while the circle of its finer half touches it
  let count=0;const put=(i,j,size)=>{const w=size*CELLS*step,x0=i*step-half,y0=j*step-half,d=Math.hypot(Math.max(x0-x,0,x-x0-w),Math.max(y0-y,0,y-y0-w));
   if(size>1&&d<REACH*size/2){const h=size/2;put(i,j,h);put(i+h*CELLS,j,h);put(i,j+h*CELLS,h);put(i+h*CELLS,j+h*CELLS,h)}else if(count<1400)tiles.setXYZ(count++,i,j,size)};
  for(let j=0;j<n-1;j+=256)for(let i=0;i<n-1;i+=256)put(i,j,32);grid.instanceCount=count;tiles.needsUpdate=true
 }
 // Mountains to the horizon, their inner rim tucked under the land.
 {
  const [m,wide]=land.meta.far,F=land.far,h=(m-1)*wide/2,pos=[],nor=[],idx=[],id=new Int32Array(m*m).fill(-1);
  const at=(i,j)=>{const k=j*m+i;if(id[k]>=0)return id[k];const x=i*wide-h,y=j*wide-h,q=(a,b)=>F[Math.min(m-1,Math.max(0,b))*m+Math.min(m-1,Math.max(0,a))],gx=(q(i+1,j)-q(i-1,j))/(2*wide),gy=(q(i,j+1)-q(i,j-1))/(2*wide),l=Math.hypot(gx,gy,1),deep=Math.max(Math.abs(x),Math.abs(y))<half-1?26:0;pos.push(x,y,F[k]-deep);nor.push(-gx/l,-gy/l,1/l);return id[k]=pos.length/3-1};
  for(let j=0;j<m-1;j++)for(let i=0;i<m-1;i++){const x=(i+.5)*wide-h,y=(j+.5)*wide-h;if(Math.max(Math.abs(x),Math.abs(y))<half-wide||Math.hypot(x,y)>h)continue;const a=at(i,j),b=at(i+1,j),c=at(i,j+1),d=at(i+1,j+1);idx.push(a,b,d,a,d,c)}
  const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setAttribute('normal',new T.Float32BufferAttribute(nor,3));g.setIndex(idx);const o=new T.Mesh(g,material(['DISTANT']));o.renderOrder=7;o.frustumCulled=false;o.matrixAutoUpdate=false;root.add(o)
 }
 // Roads, cut into stretches so that only those in view are drawn.
 {
  const {pos,nor,road,index}=land.pave,g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(pos,3));g.setAttribute('normal',new T.BufferAttribute(nor,3));g.setAttribute('road',new T.BufferAttribute(road,4));
  const m=material(['ROAD'],{envMap:shared.sky});shared.wantsSky.push(m);
  for(let a=0;a<index.length;a+=3600){const part=new T.BufferGeometry();for(const k in g.attributes)part.setAttribute(k,g.attributes[k]);const slice=index.subarray(a,a+3600);part.setIndex(new T.BufferAttribute(slice,1));
   const box=new T.Box3(),v=new T.Vector3();for(const i of slice)box.expandByPoint(v.fromArray(pos,i*3));part.boundingBox=box;part.boundingSphere=box.getBoundingSphere(new T.Sphere());const o=new T.Mesh(part,m);o.receiveShadow=true;o.renderOrder=5;o.matrixAutoUpdate=false;root.add(o)}
 }
 // Light on the open land, for the car's own shading: sky and sun as the ground has them.
 const small=document.createElement('canvas'),w=small.width=small.height=512,pen=small.getContext('2d',{willReadFrequently:true});pen.drawImage(light,0,0,w,w);const spots=pen.getImageData(0,0,w,w).data;
 function lightAt(x,y,out={}){const i=Math.min(w-1,Math.max(0,Math.floor((x+half)/(2*half)*w))),j=Math.min(w-1,Math.max(0,Math.floor((y+half)/(2*half)*w))),k=(j*w+i)*4,sky=spots[k]/255,sun=spots[k+1]/255;out.r=.36*sky+.16*sun;out.g=.45*sky+.13*sun;out.b=.62*sky+.08*sun;out.sun=sun;return out}
 return {root,light:lightAt,update(p){shared.uniforms.focus.value.copy(p);if(Math.hypot(p.x-last[0],p.y-last[1])>4){last=[p.x,p.y];cut(p.x,p.y)}}}
}
