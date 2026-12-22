import {CRACKS} from './dents.mjs?v=12'
import {sunlight} from './cascades.mjs?v=1'
import {finishing} from './post.mjs?v=1'

// The same low afternoon light reaches the runway and the cabin.
// The exterior stays in world space while the interior rotates under the sun.
// mood: where the sun stands, its colour and strength, and the glow it leaves in the sky.
export function lighting(T,renderer,world,cab,eye,sky,sun,mood){
 const V=T.Vector3, light=new V(...mood.sun).normalize()
 // The warm solar aureole is attached to a painted sky, including in the mirrors.
 if(sky.material.map)sky.material.onBeforeCompile=s=>{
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
 const day=sunlight(T,renderer,world,mood)
 function setup(key,size,radius,range,near,far,bias,offset){
  const s=key.shadow
  s.mapSize.set(size,size);s.radius=radius
  Object.assign(s.camera,{left:-range,right:range,top:range,bottom:-range,near,far})
  s.camera.updateProjectionMatrix();s.normalBias=offset;s.bias=bias
  s.autoUpdate=false;s.needsUpdate=true
 }
 const large=renderer.capabilities.maxTextureSize>=4096
 setup(sun,large?2048:1024,2.4,1.78,4,14,-.000073,.00155)
 sun.color.setHex(0xffe6c6);sun.intensity=4.17
 sun.target.position.set(-.19,.06,.82);cab.add(sun.target)
 const Z=new V(0,0,1)
 let lastYaw=10,stale=true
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
  // The shadow maps look a little ahead of the car.
  day.follow(c.x,c.y,c.h,stale||c.speed>.01||Math.abs(c.a-lastYaw)>.004,[Math.cos(c.a),Math.sin(c.a)]);stale=false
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
 const post=finishing(T,renderer,{eye,light})
 // Sunlight and skylight in the cabin, each from 0 (deep shade) to 1 (open road).
 function cabin(direct,ambient,inside){sun.intensity=4.17*direct;inside.intensity=1.38*ambient}
 return {move,cabin,render:(cam,cockpit=true)=>post(world,cab,cam,cockpit),crack(v){glass.uniforms.hurt.value=v},refresh(){stale=true}}
}
