// The town's one material: a texture array of plaster, stone, tiles and signs, vertex colours, baked light,
// and small extras per vertex kind (repaintable, glass, lamps, leaves, windows). Buildings, props and traffic
// share it, so hundreds of different objects draw with a handful of programs.
import {get} from './files.mjs?v=1'
import {bendShaders,HAIRLINE} from './dents.mjs?v=12'
export const KIND={paint:1,glass:2,head:3,tail:4,left:5,right:6,beacon:7,leaf:8,lamp:9,window:10};
const NAMES=['plain','plaster','peeling','ashlar','cobbles','slabs','roof','planks','brick','fabric','travertine','asphalt','leaves','signs','posters'];

// Decode every layer onto one canvas, then upload colour and normal/roughness as two texture arrays.
export async function loadLayers(T,renderer,url,size){
 const canvas=Object.assign(document.createElement('canvas'),{width:size,height:size}),p=canvas.getContext('2d',{willReadFrequently:true}),bytes=size*size*4;
 const array=async(suffix,srgb)=>{
  const data=new Uint8Array(bytes*NAMES.length),pictures=await Promise.all(NAMES.map(n=>get(url('town_'+n+suffix+'.webp')).then(r=>r.blob()).then(b=>createImageBitmap(b,{premultiplyAlpha:'none'}))));
  pictures.forEach((im,i)=>{p.clearRect(0,0,size,size);p.drawImage(im,0,0,size,size);data.set(p.getImageData(0,0,size,size).data,i*bytes);im.close()});
  const t=new T.DataArrayTexture(data,size,size,NAMES.length);t.format=T.RGBAFormat;t.wrapS=t.wrapT=T.RepeatWrapping;t.minFilter=T.LinearMipmapLinearFilter;t.magFilter=T.LinearFilter;t.generateMipmaps=true;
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

const VERTEX=`
attribute vec4 tone,look;attribute float kind;
varying vec3 vTone,vTint,vAmbient,vHere;varying vec2 vTile,vLook;varying float vSunFar,vSeed;flat varying int vLayer,vKind;
uniform sampler2D lightGrid;uniform vec4 gridBox;uniform float lightScale;
#ifdef BAKED
attribute vec4 baked;
#endif
#ifdef PLACED
attribute vec4 tint;   // colour, height above the street
#endif
#ifdef SIGNALS
attribute vec4 signals;varying vec4 vSignals;varying float vLift;
#endif
`;
const PLACE=`#include <project_vertex>
 vTone=tone.rgb*tone.rgb;vLayer=int(tone.a*255.+.5);vKind=int(kind+.5);vTile=uv;vLook=look.xy;vHere=position;vTint=vec3(1.);vSeed=0.;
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
 #endif`;
const FRAGMENT=`
precision highp sampler2DArray;
uniform sampler2DArray albedoSet,reliefSet;uniform float clock;
varying vec3 vTone,vTint,vAmbient,vHere;varying vec2 vTile,vLook;varying float vSunFar,vSeed;flat varying int vLayer,vKind;
#ifdef SIGNALS
varying vec4 vSignals;varying float vLift;
#endif
`;
// A cubic B-spline over 4 x 4 shadow texels: soft, and free of the staircase that averaging plain comparisons leaves.
const SHADOW=`#include <shadowmap_pars_fragment>
#ifdef USE_SHADOWMAP
vec4 spline(float f){float g=1.-f;return vec4(g*g*g,4.-6.*f*f+3.*f*f*f,4.-6.*g*g+3.*g*g*g,f*f*f)/6.;}
float softShadow(sampler2D map,vec2 size,float bias,float radius,vec4 at){
 at.xyz/=at.w;at.z+=bias;if(min(min(at.x,at.y),at.z)<0.||max(max(at.x,at.y),at.z)>1.)return 1.;
 vec2 t=at.xy*size-.5,base=floor(t);vec4 u=spline(t.x-base.x),v=spline(t.y-base.y);float lit=0.;
 for(int j=0;j<4;j++)for(int i=0;i<4;i++)lit+=u[i]*v[j]*step(at.z,unpackRGBAToDepth(textureLod(map,(base+vec2(i,j)-.5)/size,0.)));
 return lit;
}
#endif`;
const COLOUR=`
 vec4 cloth=texture(albedoSet,vec3(vTile,float(vLayer))),relief=texture(reliefSet,vec3(vTile,float(vLayer)));
 if(vKind==${KIND.leaf}&&cloth.a<.42)discard;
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
 radiance*=clamp(dot(vAmbient,vec3(.9)),.12,1.1);
 if(vKind==${KIND.leaf})irradiance+=vec3(1.,.82,.45)*vSunFar*.55;`;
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

// flags: BAKED (own light per vertex), PLACED (instanced, tinted), SIGNALS (lamps per instance), GLASS (see-through pass).
// dents: the field that bends crashed cars, for materials whose copies carry a wreck attribute.
export function surface(T,shared,flags,options={},dents=null){
 const m=new T.MeshStandardMaterial({envMap:shared.sky,envMapIntensity:1,side:T.DoubleSide,...options}),defines=flags.map(f=>'#define '+f+'\n').join('');
 m.onBeforeCompile=s=>{
  Object.assign(s.uniforms,shared.uniforms);
  const chunk=T.ShaderChunk.lights_fragment_begin,shadow=/directLight\.color \*= \( directLight\.visible && receiveShadow \) \? getShadow(\( directionalShadowMap[^;]*?\)) : 1\.0;/;
  if(!shadow.test(chunk))throw Error('Unexpected three.js shadow code');
  // Past the edge of the shadow map, fall back on the sun shadows baked into the vertices.
  const lights=chunk.replace(shadow,`{vec3 q=vDirectionalShadowCoord[ i ].xyz/vDirectionalShadowCoord[ i ].w;float rim=max(max(abs(q.x-.5),abs(q.y-.5)),abs(q.z-.5));float lit=receiveShadow?softShadow$1:1.;float far_=smoothstep(.44,.49,rim);
   float graze=smoothstep(.04,.18,abs(dot(geometryNormal,directLight.direction)));   // skimming light would show the shadow map's grain
#ifdef BAKED
   far_=max(far_,1.-graze);directLight.color*=mix(lit,vSunFar,far_);
#else
   directLight.color*=mix(lit,vSunFar,far_)*graze;
#endif
   }`);
  s.vertexShader=defines+VERTEX+s.vertexShader.replace('#include <project_vertex>',PLACE);
  s.fragmentShader=defines+FRAGMENT+s.fragmentShader.replace('#include <map_fragment>',COLOUR+(flags.includes('GLASS')?`
   if(vKind!=${KIND.glass})discard;`:flags.includes('CLEAR')?`
   if(vKind==${KIND.glass})discard;`:'')).replace('#include <shadowmap_pars_fragment>',SHADOW).replace('#include <roughnessmap_fragment>','float roughnessFactor=vLayer==0?vLook.x:clamp(vLook.x*relief.b*1.15,.05,1.);').replace('#include <metalnessmap_fragment>','float metalnessFactor=vLook.y;')
   .replace('#include <normal_fragment_begin>',NORMAL).replace('#include <emissivemap_fragment>',GLOW).replace('#include <lights_fragment_begin>',lights).replace('#include <lights_fragment_maps>',LIGHT);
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
