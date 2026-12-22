import {CRACKS} from './dents.mjs?v=12'

// The same low afternoon light reaches the runway and the cabin.
// The exterior stays in world space while the interior rotates under the sun.
// mood: where the sun stands, its colour and strength, and the glow it leaves in the sky.
export function lighting(T,renderer,world,cab,eye,sky,sun,mood){
 const V=T.Vector3, light=new V(...mood.sun).normalize()
 // The warm solar aureole is attached to the sky, including in the mirrors.
 sky.material.onBeforeCompile=s=>{
  s.uniforms.solar={value:light}
  s.vertexShader='varying vec3 skyDir;\n'+s.vertexShader.replace('#include <project_vertex>',
   'skyDir=mat3(modelMatrix)*position;\n#include <project_vertex>')
  s.fragmentShader='varying vec3 skyDir;uniform vec3 solar;\n'+s.fragmentShader.replace('#include <map_fragment>',`
   #include <map_fragment>
   vec3 dir=normalize(skyDir);
   float t=max(0.,1.-dot(dir,solar));
   vec3 radiance=vec3(1.,.817,.57);
   diffuseColor.rgb*=mix(vec3(.96,.985,1.04),vec3(1.13,1.05,.96),exp(-t*3.));
   diffuseColor.rgb+=radiance*(.11*exp(-t*10.)+.37*exp(-t*149.)+1.6*exp(-t*4200.));
  `)
 }
 const runway=new T.DirectionalLight(mood.colour,mood.strength)
 runway.castShadow=true;world.add(runway,runway.target)
 function setup(key,size,radius,range,near,far,bias,offset){
  const s=key.shadow
  s.mapSize.set(size,size);s.radius=radius
  Object.assign(s.camera,{left:-range,right:range,top:range,bottom:-range,near,far})
  s.camera.updateProjectionMatrix();s.normalBias=offset;s.bias=bias
  s.autoUpdate=false;s.needsUpdate=true
 }
 const large=renderer.capabilities.maxTextureSize>=4096
 setup(runway,large?2048:1024,1.3,36,1,132,-.00015,mood.bias??.025)
 setup(sun,large?2048:1024,2.4,1.78,4,14,-.000073,.00155)
 sun.color.setHex(0xffe6c6);sun.intensity=4.17
 sun.target.position.set(-.19,.06,.82);cab.add(sun.target)
 const Z=new V(0,0,1),texel=72/runway.shadow.mapSize.x,across=new V().crossVectors(Z,light).normalize(),along=new V().crossVectors(light,across).normalize()
 let lastYaw=10,dirty=true
 // A shadow-only body gives the car a moving silhouette even in the mirrors.
 const chassis=new T.Group();world.add(chassis)
 const hidden=new T.MeshBasicMaterial({colorWrite:false,depthWrite:false})
 function shell(x,z,l,w,h){
  const mesh=new T.Mesh(new T.BoxGeometry(l,w,h),hidden)
  mesh.position.set(x,0,z);mesh.castShadow=true;chassis.add(mesh)
 }
 shell(-.17,.54,4.71,1.78,.65);shell(-.37,1.06,2.49,1.52,.59)
 for(const x of [-1.49,1.29])shell(x,.32,.52,1.77,.5)
 function move(c){
  chassis.position.set(c.x,c.y,c.h);chassis.rotation.z=c.a
  const p=runway.target.position
  if(dirty||Math.hypot(p.x-c.x,p.y-c.y,p.z-c.h)>5){
   runway.shadow.needsUpdate=true
   // Whole shadow texels only, or every edge would crawl as the map follows the car.
   p.set(c.x,c.y,c.h);for(const axis of [across,along])p.addScaledVector(axis,Math.round(p.dot(axis)/texel)*texel-p.dot(axis))
   runway.position.copy(p).addScaledVector(light,64);dirty=false
  }
  // Update while moving even when the light's shadow projection is stationary.
  if(c.speed>.01||runway.shadow.needsUpdate||Math.abs(c.a-lastYaw)>.004)runway.shadow.needsUpdate=true
  if(Math.abs(c.a-lastYaw)>.002){
   sun.position.copy(light).applyAxisAngle(Z,-c.a).multiplyScalar(9).add(sun.target.position)
   sun.shadow.needsUpdate=true;lastYaw=c.a
  }
 }
 move({x:0,y:0,h:0,a:0,speed:0})
 // Bake a filtered radiance probe once. Actual window openings shape the
 // dashboard highlights, instead of reflecting an unobstructed sky indoors.
 const probe=new T.WebGLCubeRenderTarget(128,{type:renderer.extensions.has('EXT_color_buffer_float')?T.HalfFloatType:T.UnsignedByteType})
 const capture=new T.CubeCamera(.04,12,probe), dome=sky.clone()
 dome.scale.multiplyScalar(.004);dome.position.set(-.12,.06,1.04)
 capture.position.copy(dome.position);cab.add(dome)
 const driver=cab.getObjectByName('Driver'),auto=renderer.autoClear
 driver.visible=false;renderer.autoClear=true
 capture.update(renderer,cab)
 driver.visible=true;renderer.autoClear=auto;cab.remove(dome)
 const pmrem=new T.PMREMGenerator(renderer)
 cab.environment=pmrem.fromCubemap(probe.texture).texture
 pmrem.dispose();sun.shadow.needsUpdate=true
 // Thin laminated windscreen. Reflect the dash into the lower glass
 // using the same cabin probe as the walnut and chrome.
 const glass=new T.ShaderMaterial({
  depthWrite:false,transparent:true,side:T.DoubleSide,
  uniforms:{interior:{value:probe.texture},sunLocal:{value:sun.position},hurt:{value:0},hairline:{value:1.9}},
  vertexShader:`varying vec3 point;
   void main(){point=position;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}`,
  fragmentShader:`varying vec3 point;uniform samplerCube interior;uniform vec3 sunLocal;uniform float hurt;
   ${CRACKS}
   void main(){
    vec3 sight=normalize(point-cameraPosition);
    vec3 n=normalize(vec3(.485,.174*point.y,.875));
    vec3 bounced=reflect(sight,n);
    vec3 reflected=textureCube(interior,bounced).rgb;
    float incidence=1.-clamp(dot(n,sight),0.,1.);
    float opacity=.049+.12*pow(incidence,4.);
    float edge=smoothstep(1.315,1.402,point.z);
    vec3 tint=vec3(.039,.10,.123);
    vec3 coated=mix(min(reflected,vec3(.48)),tint,.21+edge*.7);
    float glint=max(0.,dot(sight,normalize(sunLocal-vec3(-.19,.06,.82))));
    coated+=vec3(.61,.46,.32)*pow(glint,13.);
    gl_FragColor=vec4(coated,opacity+.14*edge);
    float broken=cracks(point,max(hurt,.001))*step(.01,hurt);
    gl_FragColor=mix(gl_FragColor,vec4(mix(vec3(.5,.56,.56),vec3(.9,.86,.78),glint),.8),broken);gl_FragColor.a+=.05*hurt;
    #include <colorspace_fragment>
   }`
 })
 const wind=new T.PlaneGeometry(1,1,32,12),points=wind.attributes.position
 for(let i=0;i<points.count;i++){
  const u=points.getX(i)*2,t=points.getY(i)+.5
  points.setXYZ(i,1.01-.877*t-.096*u*u,u*(.76-.12*t),.961+.487*t-.035*u*u)
 }
 wind.computeBoundingSphere()
 glass.forceSinglePass=true
 const pane=new T.Mesh(wind,glass);pane.renderOrder=-1;cab.add(pane)
 cab.traverse(o=>{
  const m=o.material
  if(!m?.isMeshStandardMaterial)return
  m.envMapIntensity=m.metalness>.45?1.18:m.roughness<.36?.82:.48
 })
 // Preserve depth only for the last (cockpit) layer. This prevents the
 // landscape from bleeding dark silhouettes onto the window frames.
 const size=new T.Vector2()
 const high=renderer.capabilities.isWebGL2&&renderer.extensions.has('EXT_color_buffer_float')
 const scene=new T.Scene(),camera=new T.OrthographicCamera(-1,1,1,-1,0,1)
 const color=new T.WebGLRenderTarget(1,1,{type:high?T.HalfFloatType:T.UnsignedByteType,
  samples:high?Math.min(4,renderer.capabilities.maxSamples):0,depthTexture:new T.DepthTexture(1,1,T.UnsignedIntType)})
 const occlusion=new T.WebGLRenderTarget(1,1,{depthBuffer:false})
 const glow=new T.WebGLRenderTarget(1,1,{depthBuffer:false})
 const uniforms={beauty:{value:color.texture},depthMap:{value:color.depthTexture},occlusion:{value:occlusion.texture},glow:{value:glow.texture},
  px:{value:new T.Vector2()},lens:{value:new T.Vector2()},limits:{value:new T.Vector2(eye.near,eye.far)},reach:{value:3.5}}
 const vertexShader='varying vec2 st;void main(){st=uv;gl_Position=vec4(position.xy,0.,1.);}'
 const shared=`
 varying vec2 st;
 uniform sampler2D beauty,depthMap,occlusion,glow;
 uniform vec2 px,lens,limits;
 uniform float reach;
 float distanceAt(vec2 uv){
  float d=textureLod(depthMap,uv,0.).r;
  return limits.x*limits.y/(limits.y-d*(limits.y-limits.x));
 }
 vec3 pointAt(vec2 uv){return vec3((2.*uv-1.)*lens,-1.)*distanceAt(uv);}
 float hash(vec2 p){return fract(52.982*.99996*fract(dot(p,vec2(.06711056,.00583715))));}
 `
 function pass(code){
  return new T.ShaderMaterial({uniforms,vertexShader,fragmentShader:shared+code,depthTest:false,depthWrite:false})
 }
 const contact=pass(`
 vec3 nearestDelta(vec3 p,vec2 delta){
  vec3 a=pointAt(st+delta)-p,b=p-pointAt(st-delta);
  return abs(a.z)<abs(b.z)?a:b;
 }
 void main(){
  vec3 p=pointAt(st);
  float z=-p.z;
  if(z>3.5){gl_FragColor=vec4(1.);return;}
  vec3 n=normalize(cross(nearestDelta(p,vec2(px.x,0.)),nearestDelta(p,vec2(0.,px.y))));
  float angle=hash(gl_FragCoord.xy)*6.283185;
  vec2 dir=vec2(cos(angle),sin(angle));
  float radius=min(.145,.065+.08*z);
  vec2 span=.5*radius/(lens*z);
  float sum=0.;
  for(int i=0;i<18;i++){
   float t=(float(i)+.7)/18.;
   vec3 v=pointAt(st+dir*span*(.023+.977*t*t))-p;
   float len=max(length(v),.0001);
   float cosine=max(0.,(dot(n,v)-.00065)/len-.083);
   sum+=cosine*(1.-smoothstep(.001,radius,len));
   dir=mat2(-.73737,.67549,-.67549,-.73737)*dir;
  }
  gl_FragColor=vec4(max(.24,exp(-sum*.32)),min(1.,z/3.5),0.,1.);
 }`)
 // Soft highlight scatter from sunlit trim and the backlit instruments.
 const scatter=pass(`
 void main(){
  vec3 radiance=vec3(0.);
  for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){
   vec3 c=texture2D(beauty,st+vec2(float(i),float(j))*px*1.35).rgb;
   float value=max(c.r,max(c.g,c.b));
   radiance+=min(c,vec3(3.))*smoothstep(.72,1.35,value);
  }
  gl_FragColor=vec4(radiance/18.,1.);
 }`)
 const finish=pass(`
 vec3 shoulder(vec3 c){
  // Luminance roll-off leaves gauge colours and deep leather intact.
  float peak=max(max(c.r,c.g),c.b);
  float excess=max(peak-.66,0.);
  return c*((min(.66,peak)+.34*(1.-exp(-excess/.34)))/max(peak,.00001));
 }
 void main(){
  vec3 c=texture2D(beauty,st).rgb;
  float d=distanceAt(st);
  if(d<reach){
   // Nine whole texels with equal weight: together they cancel the pattern of the sampling directions.
   float total=0.,weight=0.;vec2 centre=(floor(gl_FragCoord.xy*.5)+.5)*2.*px;
   for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){
    vec2 shift=vec2(float(i),float(j));
    vec2 a=textureLod(occlusion,centre+shift*px*2.,0.).rg;
    float w=exp(-abs(a.g*3.5-d)*33.);
    total+=w*a.r;weight+=w;
   }
   float ao=weight<.001?1.:total/weight;
   c*=mix(ao,1.,smoothstep(.25,1.1,max(c.r,max(c.g,c.b))));
  }
  vec2 span=px*4.8;
  vec3 halo=.30*texture2D(glow,st).rgb;
  halo+=.175*(texture2D(glow,st+span).rgb+texture2D(glow,st-span).rgb+
     texture2D(glow,st+span*vec2(1.,-1.)).rgb+texture2D(glow,st-span*vec2(1.,-1.)).rgb);
  c+=halo*.135;
  vec2 v=st-.5;
  float luma=dot(c,vec3(.2126,.7152,.0722));
  c=mix(vec3(luma),c,1.045);
  c*=1.08-.23*dot(v,v);
  c=shoulder(max(c,vec3(0.)));
  gl_FragColor=vec4(c,1.);
  #include <colorspace_fragment>
  gl_FragColor.rgb+=(hash(gl_FragCoord.xy)-.5)/255.;
 }`)
 const quad=new T.Mesh(new T.PlaneGeometry(2,2),contact)
 quad.frustumCulled=false;scene.add(quad)
 // The cockpit draws over the world with its own camera; third person shows the world alone.
 function render(cam,cockpit=true){
  if(!renderer.capabilities.isWebGL2){
   renderer.clear();renderer.render(world,cam);if(cockpit){renderer.clearDepth();renderer.render(cab,eye)}return
  }
  renderer.getDrawingBufferSize(size)
  if(color.width!==size.x||color.height!==size.y){
   color.setSize(size.x,size.y);occlusion.setSize(Math.ceil(size.x/2),Math.ceil(size.y/2))
   glow.setSize(Math.ceil(size.x/4),Math.ceil(size.y/4))
   uniforms.px.value.set(1/size.x,1/size.y)
  }
  const view=cockpit?eye:cam,f=Math.tan(view.fov*Math.PI/360)
  uniforms.lens.value.set(f*view.aspect,f);uniforms.limits.value.set(view.near,view.far);uniforms.reach.value=cockpit?3.5:0
  renderer.setRenderTarget(color);renderer.clear();renderer.render(world,cam)
  if(cockpit){renderer.clearDepth();renderer.render(cab,eye)}
  // Close contact shading is made for the cabin; on open ground its noise would show as stripes.
  if(cockpit){renderer.setRenderTarget(occlusion);quad.material=contact;renderer.render(scene,camera)}
  renderer.setRenderTarget(glow);quad.material=scatter;renderer.render(scene,camera)
  renderer.setRenderTarget(null);quad.material=finish;renderer.render(scene,camera)
 }
 // Sunlight and skylight in the cabin, each from 0 (deep shade) to 1 (open road).
 function cabin(direct,ambient,inside){sun.intensity=4.17*direct;inside.intensity=1.38*ambient}
 return {move,render,cabin,crack(v){glass.uniforms.hurt.value=v},refresh(){runway.shadow.needsUpdate=true;dirty=true}}
}
