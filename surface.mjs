// The town's one material: a texture array of plaster, stone, tiles and signs, vertex colours, baked light,
// and small extras per vertex kind (repaintable, glass, lamps, leaves, windows). Buildings, props, plants and traffic
// share it, so hundreds of different objects draw with a handful of programs.
import {get} from './files.mjs?v=2'
import {bendShaders,HAIRLINE} from './dents.mjs?v=12'
export const KIND={paint:1,glass:2,head:3,tail:4,left:5,right:6,beacon:7,leaf:8,lamp:9,window:10};
const NAMES=['plain','plaster','peeling','ashlar','cobbles','slabs','roof','planks','brick','fabric','travertine','asphalt','leaves','signs','posters','sprigs','crops','roadsigns'];

// Decode every layer onto one canvas, then upload colour and normal/roughness as two texture arrays.
export async function loadLayers(T,renderer,url,size,names=NAMES,prefix='town_'){
 const canvas=Object.assign(document.createElement('canvas'),{width:size,height:size}),p=canvas.getContext('2d',{willReadFrequently:true}),bytes=size*size*4;
 const array=async(suffix,srgb)=>{
  const data=new Uint8Array(bytes*names.length),pictures=await Promise.all(names.map(n=>get(url(prefix+n+suffix+'.webp')).then(r=>r.blob()).then(b=>createImageBitmap(b,{premultiplyAlpha:'none'}))));
  pictures.forEach((im,i)=>{p.clearRect(0,0,size,size);p.drawImage(im,0,0,size,size);data.set(p.getImageData(0,0,size,size).data,i*bytes);im.close()});
  const t=new T.DataArrayTexture(data,size,size,names.length);t.format=T.RGBAFormat;t.wrapS=t.wrapT=T.RepeatWrapping;t.minFilter=T.LinearMipmapLinearFilter;t.magFilter=T.LinearFilter;t.generateMipmaps=true;
  t.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());if(srgb)t.colorSpace=T.SRGBColorSpace;t.needsUpdate=true;return t
 };
 const [albedo,relief]=await Promise.all([array('',true),array('_n',false)]);return {albedo,relief}
}

// Geometry from one mesh record of kit.py's binary.
export function geometry(T,bin,m){
 const g=new T.BufferGeometry(),b=(name,A,at,size,norm)=>g.setAttribute(name,new T.BufferAttribute(new A(bin,at,m.n*size),size,norm)),facing=new T.InterleavedBuffer(new Int8Array(bin,m.q,m.n*4),4);
 b('position',Float32Array,m.p,3);b('uv',Float32Array,m.u,2);b('tone',Uint8Array,m.c,4,true);b('look',Uint8Array,m.m,4,true);if('b' in m)b('baked',Uint8Array,m.b,4,true);
 g.setAttribute('normal',new T.InterleavedBufferAttribute(facing,3,0,true));g.setAttribute('kind',new T.InterleavedBufferAttribute(facing,1,3,false));
 g.setIndex(new T.BufferAttribute(m.n>65535?new Uint32Array(bin,m.x,m.i):new Uint16Array(bin,m.x,m.i),1));g.computeBoundingSphere();return g
}

// What every part of the country needs to know about a place: height, colour, cover and light.
export const PLACE_GLSL=`
uniform sampler2D landTint,landCover,landLight,landFace;uniform highp sampler2D landHeight;
vec2 landAt(vec2 p){return (p+2048.)/4096.;}
vec2 faceAt(vec2 p){return ((p+2048.)/4.+.5)/1025.;}
float landRaw(ivec2 p){return texelFetch(landHeight,clamp(p,ivec2(0),ivec2(1024)),0).r;}
// Exactly the triangles the hills are drawn with and the car drives on.
float landZ(vec2 p){vec2 u=clamp((p+2048.)/4.,vec2(0.),vec2(1023.99)),i=floor(u),f=u-i;ivec2 k=ivec2(i);float a=landRaw(k),d=landRaw(k+1);
 return f.x>f.y?a+(landRaw(k+ivec2(1,0))-a)*f.x+(d-landRaw(k+ivec2(1,0)))*f.y:a+(d-landRaw(k+ivec2(0,1)))*f.x+(landRaw(k+ivec2(0,1))-a)*f.y;}
vec3 landUp(vec2 p){vec2 n=texture2D(landFace,faceAt(p)).rg*2.-1.;return vec3(n,sqrt(max(.05,1.-dot(n,n))));}
const vec3 SKYLIGHT=vec3(.36,.45,.62),EARTHLIGHT=vec3(.20,.16,.10);
`;
const VERTEX=`
attribute vec4 tone,look;attribute float kind;
varying vec3 vTone,vTint,vAmbient,vHere;varying vec2 vTile,vLook;varying float vSunFar,vSunHill,vSeed,vOpen;flat varying int vLayer,vKind;
uniform sampler2D lightGrid;uniform vec4 gridBox;uniform float lightScale;${PLACE_GLSL}
#ifdef BANDS
uniform vec4 band;uniform vec3 focus;varying vec2 vBand;   // metres from the eye where a version fades in and out
#endif
#ifdef BAKED
attribute vec4 baked;
#endif
#ifdef PLACED
attribute vec4 tint;   // colour, height above the street
#endif
#ifdef SIGNALS
attribute vec4 signals;varying vec4 vSignals;varying float vLift;
#endif
#ifdef PLANT
uniform float clock;
#endif
`;
const PLACE=`#include <project_vertex>
 vTone=tone.rgb*tone.rgb;vLayer=int(tone.a*255.+.5);vKind=int(kind+.5);vTile=uv;vLook=look.xy;vOpen=look.z>0.?look.z:1.;vHere=position;vTint=vec3(1.);vSeed=0.;vSunHill=1.;
 #ifdef PLACED
  vTint=tint.rgb;vec3 origin=(modelMatrix*instanceMatrix*vec4(0.,0.,0.,1.)).xyz;vSeed=fract(sin(dot(origin.xy,vec2(12.99,78.23)))*4375.85);
 #else
  vec3 origin=modelMatrix[3].xyz;
 #endif
 #ifdef SIGNALS
  vSignals=signals;vLift=(mat3(instanceMatrix)*transformed).z+tint.a;   // height above the road
 #endif
 #ifdef BAKED
  vAmbient=baked.rgb*baked.rgb*lightScale;vSunFar=baked.a;
 #else
  // Dynamic things borrow the light baked into the street under them; it opens up with height.
  vec4 at=modelMatrix*vec4(transformed,1.);vec3 out_=normalize(vec3(0.,0.,.001)+mat3(modelMatrix)*objectNormal);
  #ifdef PLACED
   at=modelMatrix*instanceMatrix*vec4(transformed,1.);out_=mat3(instanceMatrix)*objectNormal;
  #endif
  vec2 away=at.xy-origin.xy;away=(away+out_.xy*1.3)*smoothstep(.9,2.2,length(away));
  vec4 g=texture2D(lightGrid,(origin.xy+away-gridBox.xy)/gridBox.zw);vAmbient=g.rgb*g.rgb*lightScale;vAmbient+=(vec3(.42,.50,.66)-vAmbient)*clamp((transformed.z-.5)/16.,0.,.6);
  #ifdef PLACED
   vAmbient=mix(vAmbient,vec3(.42,.50,.66),clamp(tint.a/22.,0.,.75));
  #endif
  vSunFar=g.a;
  // Out of town the light comes from the map of the land.
  vec2 rim=abs((origin.xy-gridBox.xy)/gridBox.zw-.5);float open_=smoothstep(.465,.498,max(rim.x,rim.y));
  if(open_>0.){vec4 l=texture2D(landLight,landAt(origin.xy+away*.6));vAmbient=mix(vAmbient,(SKYLIGHT*l.r+EARTHLIGHT*l.g*.8)*1.1,open_);vSunFar=mix(vSunFar,l.b,open_);vSunHill=mix(1.,l.g,open_);}
  #ifdef PLANT
   vSunFar=1.;
  #endif
 #endif
 #ifdef BANDS
  float off_=distance(origin.xy,focus.xy);vBand=vec2(band.x<0.?1.:smoothstep(band.x,band.y,off_),smoothstep(band.z,band.w,off_));if(vBand.x<=0.||vBand.y>=1.)gl_Position=vec4(2.,2.,2.,1.);
 #endif`;
// Wind: the whole crown leans with a gust, single branches answer in their own time.
const SWAY=`#include <begin_vertex>
 #ifdef PLANT
  if(look.w>0.){vec3 root=instanceMatrix[3].xyz;float gust=.5+.5*sin(clock*.55+dot(root.xy,vec2(.021,.013))),own=dot(position,vec3(1.7,2.3,1.1))+dot(root.xy,vec2(.7,.9));
   transformed+=look.w*vec3(.10*gust+.055*sin(clock*1.9+own),.05*gust+.055*sin(clock*2.3+own*1.3),.03*sin(clock*2.7+own));}
 #endif`;
const FRAGMENT=`
precision highp sampler2DArray;
uniform sampler2DArray albedoSet,reliefSet;uniform float clock;
varying vec3 vTone,vTint,vAmbient,vHere;varying vec2 vTile,vLook;varying float vSunFar,vSunHill,vSeed,vOpen;flat varying int vLayer,vKind;float sunHere=0.;
#ifdef SIGNALS
varying vec4 vSignals;varying float vLift;
#endif
#ifdef BANDS
varying vec2 vBand;
#endif
`;
const COLOUR=`
 vec4 cloth=texture(albedoSet,vec3(vTile,float(vLayer))),relief=texture(reliefSet,vec3(vTile,float(vLayer)));
#ifdef BANDS
 // Two versions of a thing trade places pixel by pixel.
 float grain_=fract(52.9829189*fract(dot(floor(gl_FragCoord.xy),vec2(.06711056,.00583715))));if(vBand.x<=1.-grain_&&vBand.x<1.||1.-vBand.y<=grain_&&vBand.y>0.)discard;
 #endif
 diffuseColor.a=1.;
 if(vKind==${KIND.leaf}){
  // Small leaves must not thin out with distance; their edges are smoothed over the samples of a pixel.
  vec2 dx=dFdx(vTile)*1024.,dy=dFdy(vTile)*1024.;float a=cloth.a*(1.+.22*max(0.,.5*log2(max(dot(dx,dx),dot(dy,dy)))));
  #ifdef PLANT
   a*=smoothstep(.05,.24,abs(dot(normalize(cross(dFdx(vViewPosition),dFdy(vViewPosition))),normalize(vViewPosition))));   // a card seen from its edge is a streak, not a leaf
  #endif
  a=(a-.42)/max(fwidth(a),.02)+.5;if(a<=.02)discard;diffuseColor.a=min(a,1.);
 }
 diffuseColor.rgb=vTone*cloth.rgb*(vKind==${KIND.paint}?vTint:vec3(1.));
 if(vKind==${KIND.window}){
  // A hint of a room: curtains drawn to a different width in every window.
  float x=abs(fract(vHere.x+.5)-.5),open=.12+.36*fract(vSeed*7.3),fold=.72+.28*sin(vHere.x*95.);
  float drawn=smoothstep(open-.015,open+.015,x)*step(.35,vSeed);diffuseColor.rgb=mix(diffuseColor.rgb*(1.+3.*smoothstep(0.,2.,vHere.z)),vec3(.36,.32,.25)*fold,drawn*.55);
 }`;
const NORMAL=`#include <normal_fragment_begin>
 if(vKind==${KIND.leaf})normal*=faceDirection;
 else if(vLayer>0){
  vec3 dx=dFdx(vViewPosition),dy=dFdy(vViewPosition);vec2 ux=dFdx(vTile),uy=dFdy(vTile);
  vec3 a=cross(dy,normal),b=cross(normal,dx),t=a*ux.x+b*uy.x,s=a*ux.y+b*uy.y;float k=max(dot(t,t),dot(s,s));
  if(k>0.){vec2 n=relief.xy*2.-1.;normal=normalize(normal+(t*n.x-s*n.y)*-inversesqrt(k)*faceDirection);}
 }`;
const LIGHT=`#include <lights_fragment_maps>
 irradiance=vAmbient*PI;iblIrradiance=vec3(0.);
 #ifndef BAKED
 {
  // Shade has a direction too: open sky above, dim street below, a little more from the sunny side; undersides sit in their own shadow.
  vec3 up=inverseTransformDirection(normal,viewMatrix);irradiance*=.70+.36*up.z+.16*dot(up.xy,vec2(.78,-.62));
  #ifdef SIGNALS
   irradiance*=mix(.42,1.,smoothstep(.05,.62,vLift+up.z*.25));
  #endif
 }
 #endif
 irradiance*=vOpen;radiance*=clamp(dot(vAmbient,vec3(.9)),.12,1.1)*vOpen;
 #ifdef PLANT
  if(vKind==${KIND.leaf}){
   // Sun through the leaves, strongest when looking into it.
   vec3 L=directionalLights[0].direction;float through=max(0.,.35-dot(geometryNormal,L)*.65)*.55+pow(max(dot(-geometryViewDir,L),0.),5.)*1.1;
   reflectedLight.directDiffuse+=directionalLights[0].color*sunHere*vSunHill*mix(.25,1.,vOpen)*through*diffuseColor.rgb*vec3(1.05,1.,.42)*RECIPROCAL_PI;
  }
 #else
 if(vKind==${KIND.leaf})irradiance+=vec3(1.,.82,.45)*vSunFar*vSunHill*.55;
 #endif`;
const GLOW=`#include <emissivemap_fragment>
 if(vKind==${KIND.lamp})totalEmissiveRadiance+=vec3(1.,.72,.36)*1.5;
 #ifdef SIGNALS
  float bulb=1.;
  #ifdef DENTED
   bulb=step(vHurt,.6);   // smashed lamps stay dark
  #endif
  if(vKind==${KIND.head})totalEmissiveRadiance+=vec3(1.,.95,.82)*vSignals.w*1.3*bulb;
  if(vKind==${KIND.tail})totalEmissiveRadiance+=vec3(1.,.03,.015)*(.12+vSignals.x*2.2)*bulb;
  if(vKind==${KIND.left})totalEmissiveRadiance+=vec3(1.,.38,.02)*vSignals.y*2.4*bulb;
  if(vKind==${KIND.right})totalEmissiveRadiance+=vec3(1.,.38,.02)*vSignals.z*2.4*bulb;
 #endif
 if(vKind==${KIND.beacon})totalEmissiveRadiance+=vec3(.02,.12,1.)*pow(.5+.5*sin(clock*9.+vHere.y*6.),6.)*3.;`;

// flags: BAKED (own light per vertex), PLACED (instanced, tinted), SIGNALS (lamps per instance), GLASS (see-through pass),
// BANDS (fades with distance, options.band), PLANT (moves in the wind, lets the sun through).
// dents: the field that bends crashed cars, for materials whose copies carry a wreck attribute.
export function surface(T,shared,flags,{band,...options}={},dents=null){
 const see=flags.includes('GLASS'),m=new T.MeshStandardMaterial({envMap:shared.sky,envMapIntensity:1,side:T.DoubleSide,alphaToCoverage:!see,...options}),graze='smoothstep(.04,.18,abs(dot(geometryNormal,directLight.direction)))';
 // Past the shadow maps the sun comes from the baked light. Skimming light would show the maps' grain.
 const defines=flags.map(f=>'#define '+f+'\n').join('')+(flags.includes('BAKED')?'#define SUN_FAR vSunFar\n#define SUN_GRAZE 1.\n':`#define SUN_FAR vSunFar\n#define SUN_GRAZE (vSunHill*mix(.35,1.,vOpen)*${flags.includes('PLANT')?'1.':graze})\n`)+(flags.includes('PLANT')?'#define SUN_FACES\n':'');
 if(!shared.sky)shared.wantsSky?.push(m)
 m.onBeforeCompile=s=>{
  Object.assign(s.uniforms,shared.uniforms);
  if(band)s.uniforms.band={value:band};
  s.vertexShader=defines+VERTEX+s.vertexShader.replace('#include <project_vertex>',PLACE).replace('#include <begin_vertex>',SWAY);
  s.fragmentShader=defines+FRAGMENT+s.fragmentShader.replace('#include <map_fragment>',COLOUR+(flags.includes('GLASS')?`
   if(vKind!=${KIND.glass})discard;`:flags.includes('CLEAR')?`
   if(vKind==${KIND.glass})discard;`:'')).replace('#include <roughnessmap_fragment>','float roughnessFactor=vLayer==0?vLook.x:clamp(vLook.x*relief.b*1.15,.05,1.);').replace('#include <metalnessmap_fragment>','float metalnessFactor=vLook.y;')
   .replace('#include <normal_fragment_begin>',NORMAL).replace('#include <emissivemap_fragment>',GLOW).replace('#include <lights_fragment_maps>',LIGHT);
  if(!see)s.fragmentShader=s.fragmentShader.replace('#include <opaque_fragment>','gl_FragColor=vec4(outgoingLight,diffuseColor.a);');
  if(dents){s.uniforms.dents=dents.uniform;s.uniforms.hairline=HAIRLINE;bendShaders(s,'wreck',{glass:flags.includes('GLASS'),instanced:true})}
 };
 m.customProgramCacheKey=()=>flags.join()+(dents?' dented':'');return m
}
// Shadow caster that respects the gaps between leaves.
export function leafShadow(T,shared){
 const m=new T.MeshDepthMaterial({depthPacking:T.RGBADepthPacking,side:T.DoubleSide});
 m.onBeforeCompile=s=>{s.uniforms.albedoSet=shared.uniforms.albedoSet;
  s.vertexShader='attribute vec4 tone;attribute float kind;varying vec2 vTile;flat varying int vLayer,vKind;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvTile=uv;vLayer=int(tone.a*255.+.5);vKind=int(kind+.5);');
  s.fragmentShader='precision highp sampler2DArray;uniform sampler2DArray albedoSet;varying vec2 vTile;flat varying int vLayer,vKind;\n'+s.fragmentShader.replace('#include <map_fragment>',`if(vKind==${KIND.leaf}&&texture(albedoSet,vec3(vTile,float(vLayer))).a<.42)discard;`)};
 m.customProgramCacheKey=()=>'leaf shadow';return m
}
