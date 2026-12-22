// Sunlight for a whole landscape: one sun, three shadow maps. The first is sharp and follows the car, the second covers the street,
// the third the hillside; beyond them surfaces fall back on their own baked sun (SUN_FAR). The lights 2 and 3 only carry their maps.
const RANGES=[[13,2048],[52,2048],[230,2048]];

// Teaches every standard material to read the three maps. Scenes with a single light (the cabin) keep three.js' own shadows.
export function teachShadows(T){
 const C=T.ShaderChunk;if(C.lights_fragment_begin.includes('sunReach'))return;
 // A cubic B-spline over 4 x 4 shadow texels: soft, and free of the staircase that averaging plain comparisons leaves.
 C.shadowmap_pars_fragment+=`
#if defined(USE_SHADOWMAP) && NUM_DIR_LIGHT_SHADOWS>2
vec4 spline(float f){float g=1.-f;return vec4(g*g*g,4.-6.*f*f+3.*f*f*f,4.-6.*g*g+3.*g*g*g,f*f*f)/6.;}
float softShadow(sampler2D map,vec2 size,float bias,vec3 at){
 at.z+=bias;vec2 t=at.xy*size-.5,base=floor(t);vec4 u=spline(t.x-base.x),v=spline(t.y-base.y);float lit=0.;
 for(int j=0;j<4;j++)for(int i=0;i<4;i++)lit+=u[i]*v[j]*step(at.z,unpackRGBAToDepth(textureLod(map,(base+vec2(i,j)-.5)/size,0.)));
 return lit;
}
// How far inside a map a point lies: 1 in the middle, fading to 0 at its rim.
float within(vec3 q){vec3 d=abs(q-.5);return 1.-smoothstep(.43,.49,max(max(d.x,d.y),d.z));}
float sunReach(float farther){
 vec3 a=vDirectionalShadowCoord[0].xyz,b=vDirectionalShadowCoord[1].xyz,c=vDirectionalShadowCoord[2].xyz;float left=1.,lit=0.,w=within(a);
 if(w>0.){lit+=w*softShadow(directionalShadowMap[0],directionalLightShadows[0].shadowMapSize,directionalLightShadows[0].shadowBias,a);left-=w;}
 if(left>0.&&(w=within(b)*left)>0.){lit+=w*softShadow(directionalShadowMap[1],directionalLightShadows[1].shadowMapSize,directionalLightShadows[1].shadowBias,b);left-=w;}
 if(left>0.&&(w=within(c)*left)>0.){lit+=w*softShadow(directionalShadowMap[2],directionalLightShadows[2].shadowMapSize,directionalLightShadows[2].shadowBias,c);left-=w;}
 return lit+left*farther;
}
#endif`;
 const loop=/#pragma unroll_loop_start\s+for \( int i = 0; i < NUM_DIR_LIGHTS; i \+\+ \) \{[\s\S]*?#pragma unroll_loop_end/;if(!loop.test(C.lights_fragment_begin))throw Error('Unexpected three.js light code');
 C.lights_fragment_begin=C.lights_fragment_begin.replace(loop,whole=>`
#ifndef SUN_FAR
#define SUN_FAR 1.
#endif
#if defined(USE_SHADOWMAP) && NUM_DIR_LIGHT_SHADOWS>2
 {
  getDirectionalLightInfo(directionalLights[0],directLight);
  #ifdef SUN_FACES
   if(true)
  #else
   if(dot(geometryNormal,directLight.direction)>0.)
  #endif
  {float reach_=receiveShadow?sunReach(SUN_FAR):1.;directLight.color*=reach_;
  #ifdef SUN_FACES
   sunHere=reach_;
  #endif
  #ifdef SUN_GRAZE
   directLight.color*=SUN_GRAZE;
  #endif
  RE_Direct(directLight,geometryPosition,geometryNormal,geometryViewDir,geometryClearcoatNormal,material,reflectedLight);}
 }
#else
${whole}
#endif`)
}

// tag(object, n): it throws shadows into the first n+1 maps only. Small things need not trouble the hillside.
export const tag=(o,reach)=>{o.userData.shade=reach;return o};
export function sunlight(T,renderer,world,{sun,colour,strength}){
 const V=T.Vector3,dir=new V(...sun).normalize(),across=new V().crossVectors(new V(0,0,1),dir).normalize(),along=new V().crossVectors(dir,across).normalize(),fine=renderer.capabilities.maxTextureSize>=8192&&!matchMedia('(pointer:coarse)').matches;
 const maps=RANGES.map(([range,size],i)=>{
  const light=new T.DirectionalLight(colour,i?0:strength),s=light.shadow,px=fine?size:size/2,depth=range*2.2+60;light.castShadow=true;world.add(light,light.target);
  s.mapSize.set(px,px);Object.assign(s.camera,{left:-range,right:range,top:range,bottom:-range,near:1,far:depth*2});s.camera.updateProjectionMatrix();s.autoUpdate=false;s.needsUpdate=true;
  s.bias=-.00012;s.normalBias=[.022,.06,.3][i]*(fine?1:1.7);return {light,s,range,depth,texel:range*2/px,at:new V(1e9,0,0)}
 });
 let turn=0;const p=new V(),paint=renderer.shadowMap.render.bind(renderer.shadowMap);
 renderer.shadowMap.render=(lights,scene,camera)=>{
  if(scene!==world)return paint(lights,scene,camera);
  if(!renderer.shadowMap.autoUpdate||!maps.some(m=>m.s.needsUpdate))return;
  // Things out of the picture may still throw a shadow into it: userData.all counts every copy, not only those in view.
  const casters=[];world.traverseVisible(o=>{if(o.castShadow){casters.push([o,o.count]);if(o.userData.all!==undefined)o.count=o.userData.all}});
  maps.forEach((m,i)=>{if(!m.s.needsUpdate)return;for(const [o] of casters)o.castShadow=(o.userData.shade??1)>=i;paint([m.light],scene,camera)});
  for(const [o,seen] of casters){o.castShadow=true;if(seen!==undefined)o.count=seen}
 };
 return {
  dir,lights:maps.map(m=>m.light),
  // Centre the maps on what is looked at. moved: something near has moved, so the close maps are stale.
  follow(x,y,z,moved,heading=[0,0]){
   maps.forEach((m,i)=>{
    p.set(x+heading[0]*m.range*.35,y+heading[1]*m.range*.35,z);
    // Whole shadow texels only, or every edge would crawl as the map follows the car.
    for(const axis of [across,along])p.addScaledVector(axis,Math.round(p.dot(axis)/m.texel)*m.texel-p.dot(axis));
    const far=m.at.distanceTo(p)>m.range*[.06,.06,.1][i];
    if(far){m.at.copy(p);m.light.target.position.copy(p);m.light.position.copy(p).addScaledVector(dir,m.depth);m.light.updateMatrixWorld();m.light.target.updateMatrixWorld()}
    // The close map follows every frame, the street map now and then, the hills when they come into reach.
    if(far||moved&&(i===0||i===1&&turn%(fine?2:5)===0))m.s.needsUpdate=true
   });turn++
  },
  // Something near has changed. The hills do not care.
  refresh(){maps[0].s.needsUpdate=maps[1].s.needsUpdate=true}
 }
}
