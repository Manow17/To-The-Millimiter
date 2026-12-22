import {loadProving} from './proving.mjs?v=4';
import {loadTown} from './town.mjs?v=16';
import {traffic} from './traffic.mjs?v=11';
import {life} from './life.mjs?v=5';
import {GS_BOX,overlap} from './contact.mjs?v=2';
import {loadFleet,townSounds} from './fleet.mjs?v=26';
import {MAPS,chosen,remember} from './maps.mjs?v=7';
import {board} from './board.mjs?v=3';
import {lighting} from './lighting.mjs?v=17';
import {teachShadows} from './cascades.mjs?v=1';
import {clouds,teachAir} from './sky.mjs?v=1';
import {createDriver} from './driver.mjs?v=20';
import * as T from './three.mjs';
import {GS,DT,M,Izz,RING,clamp} from './vehicle.mjs?v=16';
import {loadExterior,tag,PAINTS} from './exterior.mjs?v=25';
import {dentField} from './dents.mjs?v=12';
import {debris} from './debris.mjs?v=3';
import {crashSounds} from './crunch.mjs?v=2';
import {airbag} from './airbag.mjs?v=2';
import {multiplayer} from './multiplayer.mjs?v=12';
import {lobby} from './lobby.mjs?v=2';
import {touchControls} from './touch.mjs?v=2';
import {quality} from './quality.mjs?v=2';
import {get} from './files.mjs?v=2'
const canvas=document.getElementById('scene'), car=new GS();
const PI=Math.PI, V=T.Vector3, Z=new V(0,0,1), white=0xeaeae6;
const world=new T.Scene(), cab=new T.Scene(), eye=new T.PerspectiveCamera(73,1,.028,10), cam=new T.PerspectiveCamera(73,1,.2,2700);
const url=name=>'./assets/'+name;
let place,desk,streets,town,noises,fleet,scene,fill,mp,panel,pads,lightRig,exterior,driver,renderer,sky,sun,inside,ratio,mirrors=[],parts={},trails=[],track=[],lastMirror=-10;
const texloader=new T.TextureLoader(), cache={}, dents=dentField(T);
function texture(name,color=true,wrap=true){
 if(!cache[name])cache[name]=texloader.loadAsync(url(name)).then(t=>{
 if(color)t.colorSpace=T.SRGBColorSpace;
 if(wrap)t.wrapS=t.wrapT=T.RepeatWrapping;
 t.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());return t})
 return cache[name]
}
const solid=(color,opt={})=>new T.MeshStandardMaterial({color,...opt});
const basic=(color,opt={})=>new T.MeshBasicMaterial({color,...opt});
function put(parent,g,m,x=0,y=0,z=0){
 const o=new T.Mesh(g,m);o.position.set(x,y,z);parent.add(o);return o
}
function batch(g,m,list){
 const b=new T.InstancedMesh(g,m,list.length),o=new T.Object3D();
 list.forEach(([x,y,z,sx=1,sy=1,sz=1,ang=0],i)=>{o.position.set(x,y,z);o.rotation.z=ang;o.scale.set(sx,sy,sz);o.updateMatrix();b.setMatrixAt(i,o.matrix)});
 b.castShadow=!(g.type==='PlaneGeometry'||g.type==='CircleGeometry');b.receiveShadow=true;world.add(b);return b
}
const seatAsset=name=>{const src=url(name);return src.startsWith('data:')?src:src+'?reflect=5'}
const paintYaw={value:0};
function mirrorFinish(base,pano,glass){
 const mat=glass?solid(0x19262a,{roughness:.21,side:T.DoubleSide}):base.clone();
 mat.metalness=glass?0:.23;
 mat.onBeforeCompile=shader=>{
  shader.uniforms.paintSky={value:pano};shader.uniforms.carHeading=paintYaw;
  shader.fragmentShader='uniform sampler2D paintSky; uniform float carHeading;\n'+shader.fragmentShader.replace('#include <opaque_fragment>',`
   vec3 viewRay=normalize(vViewPosition);
   vec3 bounced=inverseTransformDirection(reflect(-viewRay,normal),viewMatrix);
   float u=fract(.5+(atan(bounced.y,bounced.x)+carHeading+.35)/6.2831853);
   float v=.5+atan(bounced.z/.74,length(bounced.xy))/3.14159265;
   vec3 scenery=texture2D(paintSky,vec2(u,v),1.6).rgb;
   float rim=pow(1.-clamp(dot(viewRay,normal),0.,1.),3.);
   vec3 clearcoat=mix(scenery,vec3(dot(scenery,vec3(.2126,.7152,.0722))),.55)*vec3(.89,.95,1.);
   clearcoat=mix(clearcoat,vec3(.15,.16,.17),1.-smoothstep(.42,.51,v));
   outgoingLight=mix(outgoingLight,clearcoat,${glass?'0.36+0.29*rim':'0.17+0.39*rim'});
   #include <opaque_fragment>
  `)
 };
 mat.customProgramCacheKey=()=>glass?'sideGlazing':'sidePearl';
 return mat
}
async function cockpit(){
 const pedals=cab.userData.driverPedals=[new T.Group(),new T.Group()]
 cab.add(...pedals)
 const [meta,res]=await Promise.all([get(seatAsset('cabin.json')).then(r=>r.json()),get(seatAsset('cabin.bin')).then(r=>r.arrayBuffer())])
 let bin=res;if(new Uint8Array(bin)[0]==31)bin=await new Response(new Blob([bin]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
 const materials={}, levels={brown_leather:[.038,.36],leather_white:[.289,.85],dirty_carpet:[.034,.8],polar_fleece:[.453,2.5],scuba_suede:[.094,1.4],poly_wool_herringbone:[.183,1],terlenka:[.448,1],walnut_veneer_02:[.279,2.85]}
 await Promise.all(Object.entries(meta.materials).map(async([name,d])=>{
 const c=new T.Color(...d.color),m=materials[name]=solid(c,{metalness:d.metal,roughness:d.rough,vertexColors:true,side:T.DoubleSide});
 if(d.tex==='walnut_veneer_02'){m.roughness=.205;m.color.multiplyScalar(.84)}
 if(name.includes('rim')&&d.tex==='brown_leather')m.roughness=.365
 if(d.lit){m.emissive.copy(c);m.emissiveIntensity=d.lit}
 if(d.tex){
 const [avg,gain]=levels[d.tex];
 [m.map,m.normalMap,m.roughnessMap]=await Promise.all([texture(d.tex+'_Diffuse.jpg'),texture(d.tex+'_nor_gl.jpg',false),texture(d.tex+'_Rough.jpg',false)])
 m.normalScale.setScalar(d.tex.includes('walnut')?.09:.52)
 m.onBeforeCompile=s=>{s.uniforms.levels={value:new T.Vector2(avg,gain)};s.fragmentShader='uniform vec2 levels;\n'+s.fragmentShader.replace('#include <map_fragment>','float shade=dot(texture2D(map,vMapUv).rgb,vec3(.2126,.7152,.0722));diffuseColor.rgb*=clamp(1.0+(shade/levels.x-1.0)*levels.y,0.24,1.85);').replace('#include <roughnessmap_fragment>','float roughnessFactor=roughness*mix(0.82,1.18,texture2D(roughnessMap,vRoughnessMapUv).g);')};
 m.customProgramCacheKey=()=>d.tex
 }
 }))
 const landscape=await texture('airfield.jpg',true,false);
 for(const [id,name,n,ni,off] of meta.parts){
 const data=new Int16Array(bin,off,n*9), pos=new Float32Array(3*n),nor=new Float32Array(3*n),col=new Float32Array(n*3),uv=new Float32Array(n*2),geo=new T.BufferGeometry();
 const tile=meta.materials[name].size||1;
 // The old vertex bake spreads pinpoints of contact shadow over entire
 // triangles. Use continuous skylight falloff instead, independent of mesh
 // density. The wheel moves as a unit and receives live hand shadows.
 const exterior=['exterior','outerGlass','windowTrim'].includes(id)
 for(let i=0;i<n;i++){
 const k=i*9,z=data[k+2]/10000
 const h=clamp((z-.32)/.72,0,1)
 const ambient=meta.materials[name].lit||exterior?1:id==='wheel'?.94:.43+.5*h*h*(3-2*h)
 for(let j=0;j<3;j++){pos[i*3+j]=data[k+j]/10000;nor[i*3+j]=data[k+j+3]/126;col[i*3+j]=ambient}
 uv[2*i]=data[k+6]/8192/tile;uv[2*i+1]=data[k+7]/8192/tile}
 for(const [a,b,t] of [['position',pos,3],['normal',nor,3],['color',col,3],['uv',uv,2]])geo.setAttribute(a,new T.BufferAttribute(b,t))
 const idx=off+n*18;geo.setIndex(new T.BufferAttribute(n>=65535?new Uint32Array(bin.slice(idx,idx+ni*4)):new Uint16Array(bin,idx,ni),1))
 if(!parts[id]){parts[id]=new T.Group();cab.add(parts[id])}
 let mat=materials[name];
 if(id==='outerGlass'||(id==='exterior'&&name.includes('silver pearl')))mat=mirrorFinish(mat,landscape,id==='outerGlass');
 if(id.startsWith('indicator'))mat=basic(0x171b1c,{side:T.DoubleSide})
 // The Blender export batches pedal faces and ribs by material.
 // Split those triangles so the shoe and its pedal share exactly one stroke.
 if(id==='body'&&(name==='EPDM weatherseal'||name==='Graphite ABS')){
  const groups=[[],[],[]],indices=geo.index.array
  for(let k=0;k<indices.length;k+=3){
   const j=indices[k]*3,x=pos[j],y=pos[j+1],z=pos[j+2]
   const slot=x>.51&&x<.625&&z>.33&&z<.48?(Math.abs(y-.296)<.035?1:Math.abs(y-.483)<.064?2:0):0
   groups[slot].push(indices[k],indices[k+1],indices[k+2])
  }
  geo.setIndex(groups[0])
  for(let i=0;i<2;i++)if(groups[i+1].length){
   const split=new T.BufferGeometry()
   for(const [key,val] of Object.entries(geo.attributes))split.setAttribute(key,val)
   split.setIndex(groups[i+1])
   const plate=put(pedals[i],split,mat);plate.castShadow=plate.receiveShadow=true
  }
 }
 const mesh=put(parts[id],geo,mat)
 const mirrorOnly=id==='exterior'||id==='outerGlass';
 mesh.castShadow=mesh.receiveShadow=!mirrorOnly;
 if(mirrorOnly)mesh.layers.set(1);
 if(id==='windowTrim')mesh.layers.enable(1);
 if(id==='driverBack')mesh.layers.set(2)
 }
 const pivot=(id,x,y,z)=>{let g=parts[id];g.position.set(x,y,z);for(let o of g.children)o.position.copy(g.position).negate()}
 pivot('wheel',.209,.38,.825);parts.wheel.position.z+=.034;pivot('tach',.4301,.457,.882);pivot('speed',.4301,.303,.882)
 inside=new T.HemisphereLight(0xe0edff,0xd3b49b,1.38);inside.position.copy(Z);cab.add(inside);
 // The carpet stops short of the door trim, leaving a slot along the sills to the outside: wall it off
 // just outboard of the trim. Layer 0 only, so the side mirrors (exterior layer) never see it.
 for(const side of [1,-1]){const sill=put(cab,new T.PlaneGeometry(2.14,.4),solid(0x1d1713,{roughness:.9,side:T.DoubleSide}),-.25,side*.815,.43);sill.rotation.x=PI/2;sill.receiveShadow=true}
 sun=new T.DirectionalLight();cab.add(sun);sun.castShadow=true;sun.layers.enable(1);inside.layers.enable(1);fitMirrors()
}

// Rings are swept along the optical axis. Negative X is the driver's side of the glass.
const mirrorRig=new T.Group();
function fitMirrors(){
 cab.add(mirrorRig);
 const outer=solid(0x28272a,{roughness:.43,side:T.DoubleSide}),lip=solid(0x464544,{roughness:.49,side:T.DoubleSide}),rubber=solid(0x111113,{roughness:.64,side:T.DoubleSide}),paint=solid(0xb6aea7,{roughness:.29,metalness:.27,side:T.DoubleSide});
 const edge=solid(0x788183,{roughness:.24,side:T.DoubleSide});
 for(const side of [1,-1,0]){
  const rear=!side,g=new T.Group();
  g.position.set(rear?.29:.512,rear?.012:side*.939,rear?1.248:1.074);
  g.rotation.z=rear?-.332:side>0?.25:-.42;
  mirrorRig.add(g);
  const W=rear?.115:.073,H=rear?.031:.037,segments=96;
  const pow=(x,p)=>Math.sign(x)*Math.abs(x)**p;
  function sweep(rows,material,isGlass=false){
   const verts=[],ix=[],uv=[];
   for(let j=0;j<rows.length;j++){
    const [depth,w,h,shift=0]=rows[j]
    for(let i=0;i<segments;i++){
     const a=i/segments*2*PI,u=pow(Math.cos(a),rear?.245:.605),v=pow(Math.sin(a),rear?.36:.57);
     const y=u*w+shift*side,z=v*h*(rear?1:1-.072*u*side)+(rear?0:.002*u*side*w/W);
     verts.push(depth,y,z)
     // Reflection reverses horizontal handedness. A slightly convex side lens opens the outer field.
     const r=(y/W)**2+(z/H)**2,k=rear?1:(.952+.046*r);
     uv.push(clamp(.5+y/W*.498*k,.002,.998),clamp(.5+z/H*.494*k,.002,.998));
     if(j){let b=(j-1)*segments+i,c=(j-1)*segments+(i+1)%segments;ix.push(b,c,b+segments,b+segments,c,c+segments)}
    }
   }
   const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(verts,3));geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));geo.setIndex(ix);geo.computeVertexNormals();
   const mesh=put(g,geo,material);mesh.receiveShadow=!isGlass;
   return mesh
  }
  const b=rear?.006:.010,outerW=W+b,outerH=H+b;
  if(!rear){
   sweep([[.115,0,0,-.013],[.109,.032,.016,-.012],[.096,.059,.03,-.01],[.072,.075,.04,-.008],[.043,.082,.046,-.005],[.009,.085,.05],[-.008,.084,.049],[-.011,.084,.048]],paint)
   sweep([[-.011,.084,.048],[-.012,outerW,outerH],[-.013,outerW-.001,outerH-.001]],outer)
  }else{
   sweep([[.041,0,0],[.039,.094,.022],[.028,.116,.034],[.014,.121,.037],[.001,.121,.037],[-.003,.12,.036]],outer)
   const arm=put(g,new T.CylinderGeometry(.009,.011,.078,24),outer,.023,0,.048);arm.rotation.z=-.42;arm.rotation.x=PI/2;
   const mount=put(g,new T.SphereGeometry(1,32,14),rubber,.039,0,.078);mount.scale.set(.028,.026,.015)
   const lever=put(g,new T.SphereGeometry(1,24,12),outer,.008,0,-.038);lever.scale.set(.013,.023,.006)
  }
  const d=rear?-.003:-.013;
  sweep([[d,outerW-.001,outerH-.001],[d-.001,outerW-.002,outerH-.002],[d-.001,W+.0025,H+.0025],[d,W+.0015,H+.0015]],lip)
  sweep([[d,W+.0015,H+.0015],[.002,W+.0007,H+.0007],[.003,W-.002,H-.002]],rubber)
  sweep([[0,W+.0004,H+.0004],[-.0005,W,H],[0,W-.001,H-.001]],edge)
  const aspect=W/H,res=rear?768:448,target=new T.WebGLRenderTarget(res,Math.round(res/aspect),{generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter,samples:2});
  const coating=basic(rear?0xeaf0f3:0xd9e6ef,{map:target.texture,side:T.DoubleSide});
  coating.onBeforeCompile=shader=>{shader.fragmentShader=shader.fragmentShader.replace('#include <map_fragment>',`
   vec2 m=vMapUv-0.5;
   vec3 reflection=texture2D(map,vMapUv,-.55).rgb;
   float fresnel=smoothstep(0.13,0.5,dot(m,m));
   diffuseColor.rgb*=reflection*(1.0-0.19*fresnel)+vec3(0.008,0.012,0.015)*(0.6+vMapUv.y);
  `)}
  sweep(Array.from({length:11},(_,i)=>{const a=i/10;return [rear?-.0003:-.0026*(1-a*a),a*W,a*H]}),coating,true);
  const fov=rear?14.8:side===1?22:26.5,camera=new T.PerspectiveCamera(fov,aspect,.07,2650);
  const local=new T.PerspectiveCamera(fov,aspect,rear?.36:.048,5);
  local.up.copy(Z);if(side)local.layers.set(1);else local.layers.enable(2);
  mirrors.push({side,target,camera,local,center:g.position.clone()})
 }
}
const projected=new V();
// count: how many of the three to redraw now; they take turns.
let nextMirror=0;
function reflect(count){
 paintYaw.value=car.a;
 eye.updateMatrixWorld();
 mirrorRig.visible=false;
 const old=renderer.shadowMap.autoUpdate;renderer.shadowMap.autoUpdate=false;
 for(;count>0;count--){
  const {side,target,camera,local,center}=mirrors[nextMirror=(nextMirror+1)%mirrors.length];
  projected.copy(center).project(eye);
  if(projected.z>1||projected.z< -1||Math.abs(projected.x)>1+.45/eye.aspect||Math.abs(projected.y)>1.38)continue;
  const shift=eye.position.y-.379,forward=eye.position.x+.169;
  const heading=side*(side>0?.264:.326)+shift*(side?-.24:-1.1)+forward*(side?side*.16:-.92);
  const slope=(side?-.084:-.052)-(eye.position.z-1.128)*(side?.86:1.55);
  local.position.copy(center);
  if(!side)local.position.x+=.145;
  else {
   // A virtual eye behind the convex glass keeps the window sill and door skin continuous.
   local.position.x+=.24;local.position.y+=side*.036;local.position.z+=.023
  }
  local.lookAt(aim.set(-Math.cos(heading),Math.sin(heading),slope).add(local.position));
  camera.position.copy(local.position);camera.position.x-=.1;camera.position.applyQuaternion(body).add(offset);
  camera.quaternion.copy(body).multiply(local.quaternion);
  sky.position.copy(camera.position);camera.updateMatrixWorld();scene.look?.(camera,false);renderer.setRenderTarget(target);renderer.clear();renderer.render(world,camera);
  renderer.clearDepth();renderer.render(cab,local);
 }
 renderer.setRenderTarget(null);renderer.shadowMap.autoUpdate=old;mirrorRig.visible=true;
}

// Sky, fill light, tyre marks and the chosen map.
async function ground(){
 const fine=!matchMedia('(pointer:coarse)').matches,sun=new V(...place.light.sun).normalize(),light=new T.Color(place.light.colour).multiplyScalar(place.light.strength);
 teachShadows(T);if(!place.sky){teachAir(T,sun.toArray());sky=clouds(T,renderer,sun.toArray(),fine);world.add(sky);cam.near=.3;cam.far=16000}
 else{sky=put(world,new T.SphereGeometry(1950,80,40),basic(0xffffff,{map:await texture(place.sky,true,false),side:T.BackSide,fog:false,depthWrite:false}));sky.rotation.x=PI/2;sky.rotateOnWorldAxis(Z,-.35);sky.scale.y=place.squash;sky.renderOrder=-5}
 world.fog=new T.FogExp2(place.fog,place.haze);
 fill=new T.HemisphereLight(0xe0edff,0xe5d6c4,1.8);fill.position.copy(Z);world.add(fill)
 scene=await (place.id==='town'?loadTown:loadProving)({T,renderer,url,world,texture,put,solid,batch,size:fine?1024:512,sky,sun:{dir:sun,light}});
 car.ground=scene.ground;car.reset()
 const g=new T.BufferGeometry();const data=new Float32Array(6000*18);g.setAttribute('position',new T.BufferAttribute(data,3).setUsage(T.DynamicDrawUsage));g.setDrawRange(0,0)
 const strips=put(world,g,basic(0x181818,{side:T.DoubleSide,transparent:true,opacity:.46,depthWrite:false}));strips.frustumCulled=false;track={g,data,cursor:0,count:0};
}
// The town's narrow streets: sun and sky reach the cabin and the car only where they reach the road.
const patch={sun:1,r:0,g:0,b:0};
function shade(dt){
 if(!scene.light)return
 const {x,y,h,a}=car,c=Math.cos(a),s=Math.sin(a),l=scene.light(x,y,{});let open=0;for(const d of [-1.2,0,1.2])open+=scene.sunlit(x+c*d,y+s*d,h+1.1)/3;
 const k=-Math.expm1(-dt*9);patch.sun+=(open-patch.sun)*k;for(const i of 'rgb')patch[i]+=(l[i]-patch[i])*k;
 fill.color.setRGB(patch.r,patch.g,patch.b).multiplyScalar(PI);fill.groundColor.copy(fill.color).multiplyScalar(.45);fill.intensity=1;
 lightRig.cabin(patch.sun,clamp((patch.r+patch.g+patch.b)/1.5,.22,1),inside)
}
function traces(){
 const c=Math.cos(car.a),s=Math.sin(car.a);
 for(let w of car.wheels){
 if(w.skid<.19){w.mark=null;continue}
 const x=car.x+c*w.x-s*w.y,y=car.y+s*w.x+c*w.y;
 if(w.mark&&Math.hypot(w.mark.x-x,w.mark.y-y)<.11)continue
 const z=w.road+.012,a=[x-.096*s,y+.096*c,z],b=[x+.096*s,y-.096*c,z]
 if(w.mark){let {data,g,cursor}=track;data.set([...w.mark.a,...a,...b,...w.mark.a,...b,...w.mark.b],cursor*18);track.cursor=(cursor+1)%6000;track.count=Math.min(6000,track.count+1);g.setDrawRange(0,track.count*6);g.attributes.position.needsUpdate=true}
 w.mark={x,y,a,b}
 }
}
let paused=false,muted=false,keys={},drag=null,lookX=0,lookY=0,yaw=0,pitch=0,motion=1,audio=null,master,engineFilter;
const recordings={},voice={},engineRPM=[760,1300,2030,2990,4350,6180],sourceHz=[42.8,60,64.5,69.8,72.9,76.2];
const effects=['rpm0','rpm1','rpm2','rpm3','rpm4','rpm5','road','skid','scrub','pull','release','impact'];
async function preloadSounds(){
 await Promise.all(effects.map(async id=>{
  const path=url(id+'.wav');const r=await get(path+(!path.startsWith('data:')?'?take=4':''));
  recordings[id]=await r.arrayBuffer();
  if(audio)decode(id)
 }))
}
async function decode(id){
 const buffer=await audio.decodeAudioData(recordings[id].slice(0));
 recordings[id]=buffer;
 if(['pull','release','impact'].includes(id))return;
 const src=audio.createBufferSource(),gain=audio.createGain();src.buffer=buffer;src.loop=true;
 gain.gain.value=0;src.connect(gain);gain.connect(id.startsWith('rpm')?engineFilter:master);
 voice[id]={src,gain};src.start();
}
function unlock(){
 if(audio){if(audio.state==='suspended')audio.resume();return}
 if(!window.AudioContext)return;
 audio=new AudioContext();
 master=audio.createGain();master.gain.value=0;
 const limit=audio.createDynamicsCompressor();limit.threshold.value=-10;limit.knee.value=7;limit.ratio.value=5;limit.attack.value=.005;limit.release.value=.15;
 limit.connect(audio.destination);crunch.attach(audio,master,limit)
 engineFilter=audio.createBiquadFilter();engineFilter.type='lowpass';engineFilter.Q.value=.5;
 const cut=audio.createBiquadFilter();cut.type='highpass';cut.frequency.value=28;cut.Q.value=.55;
 engineFilter.connect(cut);cut.connect(master);
 for(const id of Object.keys(recordings))decode(id)
 noises?.attach(audio,master)
}
function playOnce(id,level,rate){
 if(!audio||paused||muted||!(recordings[id] instanceof AudioBuffer))return;
 const source=audio.createBufferSource(),gain=audio.createGain();source.buffer=recordings[id];source.playbackRate.value=rate;
 gain.gain.value=level;source.connect(gain);gain.connect(master);source.start()
}
function thump(level){playOnce('impact',level*1.48,.69+Math.random()*.15)}
const crunch=crashSounds(car);
let lastHit=0,lastHand=false;
function sound(){
 if(!audio)return;
 const t=audio.currentTime;
 master.gain.setTargetAtTime(paused||muted?0:.73,t,.021);
 if(paused)return;
 const rpm=car.rpm,load=clamp(car.th*.8+Math.max(0,car.load)*.2,0,1.15);
 const layer=(name,volume,rate,release=.043)=>{
  const v=voice[name];if(!v)return;
  v.src.playbackRate.setTargetAtTime(rate,t,.024);
  v.gain.gain.setTargetAtTime(volume,t,release)
 };
 // Equal-power fades. Match adjacent loop harmonics to the six-cylinder firing frequency.
 let n=0;while(n<4&&rpm>engineRPM[n+1])n++;
 const f=clamp((rpm-engineRPM[n])/(engineRPM[n+1]-engineRPM[n]),0,1);
 const level=(.24+load*.52+rpm*.000033)*(1-.29*Math.sin(car.shift*PI/.315));
 engineFilter.frequency.setTargetAtTime(630+1750*load+rpm*.32,t,.061);
 for(let i=0;i<6;i++){
  const gain=i===n?Math.cos(f*PI/2):i===n+1?Math.sin(f*PI/2):0;
  const hz=rpm/(i<3?20:40);
  layer('rpm'+i,level*gain,clamp(hz/sourceHz[i],.58,2.4));
 }
 const rolling=clamp(car.speed/27,0,1.65);
 layer('road',.33*rolling**.86,.68+.35*rolling,.14);
 // Friction noise precedes a sustained squeal. No high-pitched chirp during minor wheelspin.
 // Only tyres touching the ground squeal.
 const sliding=car.wheels.reduce((v,w)=>w.fz>0?Math.max(v,Math.hypot(w.lat,car.speed*clamp(w.slip,-1,1))):v,0);
 const fade=x=>{x=clamp(x,0,1);return x*x*(3-2*x)};
 const rub=fade((sliding-.8)/4.3)*fade((car.speed-1.6)/5.5);
 const hard=fade((sliding-3.1)/6.7)*fade((car.speed-4)/8);
 const skidLevel=hard*tireVolume*.165,friction=rub*tireVolume*.43;
 layer('skid',skidLevel,.697+.09*clamp(rolling,0,1)+.026*hard,.105);
 layer('scrub',friction,.81+.32*clamp(rolling,0,1)+.07*rub,.072);
 if(car.impact>lastHit+.05)thump(car.impact);lastHit=car.impact;
 if((car.hand>.47)!==lastHand){lastHand=car.hand>.47;playOnce(lastHand?'pull':'release',lastHand?.76:1.04,.98+Math.random()*.04)}
}
function pause(value){
 lastTick=performance.now();paused=value;keys={};drag=null;lookX=lookY=0;sound()
}
function reset(){
 town?.reset();lightRig.refresh();car.reset();mp?.spawn();for(const key in gaze)gaze[key]=0;lookX=lookY=yaw=pitch=0;drag=null;lastMirror=-10;
 track.cursor=track.count=0;track.g.setDrawRange(0,0);
 pause(false)
}
// Mend the car where it stands. The road keeps the wreckage, and the damage of everyone else.
function repair(){
 advance();const others=[...(streets?.cars||[]).map(c=>[c,c.box]),...mp.present().map(p=>[p,GS_BOX])].filter(([o])=>Math.hypot(o.x-car.x,o.y-car.y)<9);
 car.repair(spot=>others.some(([o,box])=>overlap(spot,o,GS_BOX,box)));lightRig.refresh();if(paused)pause(false)
}
const compact=matchMedia('(max-width:709px)');
function saved(id,defaultValue){
 try{const v=localStorage.getItem('gsDrive.'+id);return v===null?defaultValue:Number(v)}catch{return defaultValue}
}
const fovKey=()=>compact.matches?'fov.compact':'fov.wide';
function readView(){return clamp(saved(fovKey(),compact.matches?99:88),60,110)}
let fieldOfView=readView(),tireVolume=clamp(saved('tires',45)/100,0,1);
motion=clamp(saved('motion',100)/100,0,1.25);
compact.addEventListener('change',()=>fieldOfView=readView())
function zoom(delta){
 fieldOfView=clamp(fieldOfView+delta,60,110);
 try{localStorage.setItem('gsDrive.'+fovKey(),String(fieldOfView))}catch{}
}
// The horn: pigeons take off and other drivers answer.
function honk(){
 if(!noises||paused)return
 noises.horn(0,0,1,false,true);streets.horn(car.x,car.y);town.honk(car.x,car.y)
}
async function fullscreen(){try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen()}catch{}}
const driving=['Space','KeyW','KeyS','KeyA','KeyD','ArrowLeft','ArrowRight','ArrowUp','ArrowDown','KeyQ','KeyE','KeyC','KeyV','KeyT']
addEventListener('keydown',e=>{
 if(e.ctrlKey||e.altKey||e.metaKey||!renderer)return
 if(driving.includes(e.code))e.preventDefault()
 if(e.code==='Equal'||e.code==='NumpadAdd')zoom(2)
 if(e.code==='Minus'||e.code==='NumpadSubtract')zoom(-2)
 if(e.repeat)return
 unlock()
 if(e.code==='Escape'||e.code==='KeyP'){pause(!paused);return}
 if(e.code==='KeyR'&&track.g){reset();return}
 if(e.code==='KeyX'&&mp){repair();return}
 if(e.code==='KeyM'){muted=!muted;sound()}
 if(e.code==='KeyF')fullscreen()
 if(e.code==='KeyH')honk()
 if(e.code==='KeyN'){panel?.toggle();return}
 if(e.code==='KeyB'){pause(true);desk.menu(MAPS.indexOf(place));return}
 if(e.code==='KeyV')switchView()
 if(e.code==='KeyT')switchTraffic()
 if(paused&&driving.includes(e.code))pause(false)
 if(!paused){advance();keys[e.code]=1}
})
addEventListener('keyup',e=>{advance();keys[e.code]=0})
addEventListener('blur',()=>{pads?.release();keys={};drag=null;lookX=lookY=0;if(car.speed>.3)pause(true)})
document.addEventListener('visibilitychange',()=>{if(document.hidden)pause(true)})
canvas.onpointerdown=e=>{
 unlock();if(paused)pause(false);canvas.setPointerCapture(e.pointerId)
 drag=[e.clientX,e.clientY,e.pointerId]
}
canvas.onpointermove=e=>{if(drag&&drag[2]===e.pointerId){
 const sensitivity=Math.max(.005,3.8/innerWidth)
 lookX=clamp((e.clientX-drag[0])*-sensitivity,-2.59,2.59);
 lookY=clamp((e.clientY-drag[1])*-.004,-.82,.8)
}}
canvas.onlostpointercapture=e=>{
 if(drag&&drag[2]===e.pointerId){drag=null;lookX=lookY=0}
}
// Circle honks, square repairs and triangle switches views on a controller (B, X and Y on an Xbox one).
const held=[];
function buttons(pad){
 for(const [i,act] of [[1,honk],[2,repair],[3,()=>switchView()]]){const on=!!pad?.buttons[i]?.pressed;if(on&&!held[i])act();held[i]=on}
}
function input(){
 let pad;try{pad=navigator.getGamepads?.()?.[0]}catch{}buttons(pad);const value=i=>pad?.buttons[i]?.value||0,axis=i=>{const x=pad?.axes[i]||0;return Math.sign(x)*clamp((Math.abs(x)-.1)/.9,0,1)}
 const shoulder=keys.ShiftLeft||keys.ShiftRight;
 const steer=+(keys.KeyA||keys.ArrowLeft||0)-(keys.KeyD||keys.ArrowRight||0),stick=axis(0)
 return {gas:keys.KeyW||keys.ArrowUp||value(7),back:keys.KeyS||keys.ArrowDown||value(6),hand:keys.Space||value(0),steer:steer||-stick*(.36+.64*stick**2)/(1+.002*car.speed**2),analog:!!stick&&!steer,look:clamp(lookX+(keys.KeyQ||0)*(shoulder?2.54:.68)-(keys.KeyE||0)*(shoulder?2.54:1.08)-axis(2)*2.4,-2.59,2.59),up:clamp(lookY-axis(3)*.74-(keys.KeyC ? .82 : 0),-.82,.8)}
}
const pixels=quality(()=>resize());
function resize(){
 ratio=Math.min(devicePixelRatio,1.55,Math.sqrt(2760000/innerWidth/innerHeight))*pixels.scale
 renderer.setPixelRatio(ratio);renderer.setSize(innerWidth,innerHeight,false);cam.aspect=eye.aspect=innerWidth/innerHeight
}
const rim=new V(-Math.cos(.326),0,Math.sin(.326)),needle=new V(-Math.cos(.103),0,Math.sin(.103)),body=new T.Quaternion(),offset=new V(),aim=new V(),euler=new T.Euler()
// The eye leads a glance. The slower rotation of the head and the neck
// pivot move the viewpoint without rolling the whole horizon with it.
const gaze={x:0,y:0,vx:0,vy:0,neck:0,nod:0}
function glance(dt,k,c,m){
 const tx=k.look+clamp(c.r*.061,-.106,.106)*m,ty=k.up
 const w=drag?32:17,decay=Math.exp(-w*dt)
 const x=gaze.x-tx,y=gaze.y-ty,a=gaze.vx+w*x,b=gaze.vy+w*y
 gaze.x=tx+(x+a*dt)*decay;gaze.vx=(gaze.vx-w*a*dt)*decay
 gaze.y=ty+(y+b*dt)*decay;gaze.vy=(gaze.vy-w*b*dt)*decay
 gaze.neck+=(gaze.x-gaze.neck)*(-Math.expm1(-10*dt))
 gaze.nod+=(gaze.y-gaze.nod)*(-Math.expm1(-11*dt))
}
// Third person: a camera trailing the heading with some lag, orbiting with the look controls,
// and your own car as the Blender exterior in your multiplayer paint.
const chase={on:saved('view',0)===1,ready:false,heading:0,free:1,lift:0,at:new V(),goal:new V(),model:null,paint:-1,loading:false};
const wrap=a=>Math.atan2(Math.sin(a),Math.cos(a));
// A chip in the top-right corner switches views on touch screens (V on a keyboard). It names the other view.
const fineChips=!matchMedia('(pointer:coarse)').matches;
const viewChip=Object.assign(document.createElement('button'),{className:'mp-chip',title:'Switch view (V)'});
viewChip.style.position='static';viewChip.classList.toggle('idle',fineChips);
viewChip.onclick=()=>{viewChip.blur();switchView()}
function switchView(on=!chase.on){
 chase.on=on;chase.ready=false;viewChip.textContent=on?'Cockpit':'Third person'
 try{localStorage.setItem('gsDrive.view',on?'1':'0')}catch{}
}
// A bent car can be mended on the spot (X) or swapped for a fresh one at the start (R); these two show up when it is needed.
const wreckChips=[['Repair','X','Repair the car right here',repair],['Restart','R','Start again with a fresh car',reset]].map(([name,key,title,act])=>{
 const chip=Object.assign(document.createElement('button'),{className:'mp-chip',title:`${title} (${key})`,textContent:name+(fineChips?` (${key})`:''),hidden:true,onclick(){chip.blur();act()}});chip.style.position='static';return chip
});
// Traffic can be switched off (T on a keyboard). The chip shows what is on the road now, wish is this driver's own choice.
// In a room it counts for everyone: the leader's browser runs the traffic, so the others ask it.
const trafficChip=Object.assign(document.createElement('button'),{className:'mp-chip',title:'Traffic on or off (T)'});
trafficChip.style.position='static';trafficChip.classList.toggle('idle',fineChips);
trafficChip.onclick=()=>{trafficChip.blur();if(paused)pause(false);switchTraffic()}
let wish=saved('traffic',1)===1,flowing=wish;
function flow(on){
 flowing=on;streets?.flow(on);trafficChip.textContent='Traffic: '+(on?'on':'off');trafficChip.ariaPressed=String(on);lightRig?.refresh()
}
function switchTraffic(){
 if(!streets)return
 wish=!flowing;try{localStorage.setItem('gsDrive.traffic',wish?'1':'0')}catch{}
 if(following())mp.flow(wish);else flow(wish)
}
function heardTraffic(data){
 if(!streets)return
 heard=performance.now();streets.apply(data);const on=data[0].length>0;if(on!==flowing)flow(on)
}
// The share of the way from a to b that keeps clear of every house and wall. Posts are too thin to count.
const AIR=.45;   // more than the near plane's reach, or the camera would look through the wall beside it
function openWay(ground,a,b){
 let free=1;const dx=b.x-a.x,dy=b.y-a.y,dz=b.z-a.z,go=dx*dx+dy*dy
 const hit=(s,w)=>{const z=a.z+dz*s;if(s<free&&z>w.bottom&&z<w.top+.3)free=Math.max(0,s)}
 for(const w of ground.walls(a.x,a.y,Math.sqrt(go)+AIR)){
  const len=Math.hypot(w.bx-w.ax,w.by-w.ay);if(len<.5)continue
  const from=(a.x-w.ax)*w.nx+(a.y-w.ay)*w.ny,to=(b.x-w.ax)*w.nx+(b.y-w.ay)*w.ny,side=Math.sign(from)||1
  if(to*side<AIR&&to*side<from*side){
   const s=Math.max(0,(from*side-AIR)/((from-to)*side)),along=((a.x+dx*s-w.ax)*(w.bx-w.ax)+(a.y+dy*s-w.ay)*(w.by-w.ay))/len;if(along>=0&&along<=len)hit(s,w)
  }
  for(const [x,y] of [[w.ax,w.ay],[w.bx,w.by]]){   // round the ends
   const px=a.x-x,py=a.y-y,half=px*dx+py*dy,root=half*half-go*(px*px+py*py-AIR*AIR);if(half<0&&root>0)hit((-half-Math.sqrt(root))/go,w)
  }
 }
 return free
}
// The share of it that no other car blocks with b lifted by up.
function pastCars(a,b,up){
 let free=1;const dx=b.x-a.x,dy=b.y-a.y,dz=b.z+up-a.z
 for(const o of streets?.cars||[]){
  if(Math.abs(o.x-a.x)+Math.abs(o.y-a.y)>16)continue
  // Clip the line against the car's box, with some air around it.
  const c=Math.cos(o.a),s=Math.sin(o.a),x=a.x-o.x,y=a.y-o.y,{nose,tail,side}=o.box,height=o.kind.box[3];let from=0,to=1;
  for(const [at,go,low,high] of [[c*x+s*y,c*dx+s*dy,-tail-.35,nose+.35],[c*y-s*x,c*dy-s*dx,-side-.25,side+.25],[a.z-o.z,dz,0,height+.6]]){
   const p=(low-at)/go,q=(high-at)/go;from=Math.max(from,Math.min(p,q));to=Math.min(to,Math.max(p,q))
  }
  if(from>0&&from<to)free=Math.min(free,from)
 }
 return free
}
// The car's own body in the world: all of it from outside, or just the folded bonnet as seen from the driver's seat.
function ownBody(dt,c,all){
 const paint=mp.me.paint;
 if(chase.paint!==paint&&!chase.loading){
  chase.loading=true;exteriorModel().then(make=>{
   chase.model?.dispose();chase.model&&world.remove(chase.model.car)
   chase.model=make(PAINTS[paint][1]);chase.paint=paint;chase.loading=false;world.add(chase.model.car)
  })
 }
 if(chase.model){
  const {car:shell}=chase.model;shell.visible=true;shell.position.copy(offset);shell.quaternion.copy(body)
  chase.model.show(all);chase.model.dent(c.shell);chase.model.pose(c.steer,c.u,c.br>.05,dt,c.ground)
 }
}
function chaseCamera(dt,c){
 ownBody(dt,c,true)
 if(!chase.ready){chase.heading=c.a;chase.ready=true}
 chase.heading+=wrap(c.a-chase.heading)*(-Math.expm1(-dt*3.2))
 const turn=chase.heading+yaw,tilt=clamp(.2-pitch*.8,-.15,1.2),reach=6.4;
 const target=aim.set(c.x,c.y,c.h+1.05);
 const goal=chase.goal.set(target.x-Math.cos(turn)*Math.cos(tilt)*reach,target.y-Math.sin(turn)*Math.cos(tilt)*reach,target.z+Math.sin(tilt)*reach);
 goal.z=Math.max(goal.z,c.ground.height(goal.x,goal.y,goal.z+2)+.5);
 if(chase.at.distanceToSquared(goal)>400)chase.at.copy(goal);else chase.at.lerp(goal,-Math.expm1(-dt*12))
 cam.fov=Math.min(fieldOfView,74)+Math.min(6,c.speed*.15);cam.updateProjectionMatrix()
 // With a wall behind the car the camera moves in, and up to keep seeing over the roof.
 // With another car right behind it rises to look over that one's roof.
 let up=0,past=pastCars(target,chase.at,0);while(past<1&&up<2.4)past=pastCars(target,chase.at,up+=.6);
 chase.lift+=(up-chase.lift)*-Math.expm1(-dt*(up>chase.lift?9:2));chase.at.z+=chase.lift
 const wall=openWay(c.ground,target,chase.at),free=Math.min(wall,Math.max(.4,past));chase.free=Math.max(.12,Math.min(wall,chase.free+(free-chase.free)*-Math.expm1(-dt*(free<chase.free?18:3))))
 cam.position.lerpVectors(target,chase.at,chase.free);cam.position.z+=(1-chase.free)*1.9;chase.at.z-=chase.lift;cam.up.copy(Z);cam.lookAt(target)
}
let exteriorModel;const probeAt=new V();
let gear=-5
function draw(dt,k){
 const now=performance.now(),c=car, t=c.time,m=motion;
 glance(dt,k,c,m)
 yaw=gaze.x;pitch=gaze.y
 const vibration=m*(Math.sin(t*84)*(.00012+.000011*c.speed)+Math.sin(t*37)*(.00032*c.slip+.003*c.shock+.006*c.impact))
 const pan=pitch-.115-c.nod*m*.84+vibration
 const turn=gaze.neck,down=clamp(-gaze.nod/.82,0,1),lean=clamp((Math.abs(turn)-.64)/1.8,0,1)
 const ahead=lean*lean*(3-2*lean),dip=down*down*(3-2*down)
 const forward=.077*dip+.062*ahead+.028*(1-Math.cos(turn))
 eye.position.set(-.169+clamp(c.hx*m+forward,-.012,.164),
  .379+clamp(c.hy*m+.054*Math.sin(turn)*(.84+.16*down),-.15,.15),
  1.128+c.hz*m+vibration-.013*dip+.006*ahead)
 eye.up.copy(Z);aim.set(Math.cos(yaw)*Math.cos(pan),Math.sin(yaw)*Math.cos(pan),Math.sin(pan)).add(eye.position);eye.lookAt(aim);eye.rotateZ(c.tilt*m*.68+.018*Math.sin(turn)*down+vibration*.3)
 eye.fov=cam.fov=fieldOfView+Math.min(3.2,c.speed*.069)*m;eye.updateProjectionMatrix();cam.updateProjectionMatrix()
 body.setFromEuler(euler.set(c.roll,-c.pitch,c.a,'ZYX'));offset.set(c.x,c.y,c.h)
 if(chase.on)chaseCamera(dt,c)
 else{
  if(c.shell.crush>.05)ownBody(dt,c,false);else if(chase.model)chase.model.car.visible=false
  cam.position.copy(eye.position);cam.position.x-=.10;cam.position.applyQuaternion(body).add(offset);cam.quaternion.copy(body).multiply(eye.quaternion)
 }
 parts.wheel.quaternion.setFromAxisAngle(rim,c.steer*18.3)
 if(!chase.on&&driver(c.steer*18.3,c,m,dt,gaze.neck,gaze.nod))sun.shadow.needsUpdate=true
 parts.tach.quaternion.setFromAxisAngle(needle,-4*PI/3*(c.rpm-810)/8000)
 parts.speed.quaternion.setFromAxisAngle(needle,-4*PI/3*c.speed*2.23694/160)
 if(gear!==c.gear){gear=c.gear;for(let i=0;i<6;i++)parts['indicator'+i].children[0].material.color.setHex(i===(gear<0?1:3)?0x63ff9c:0x151515)}
 dents.frame();shade(dt);lightRig.move(c);aftermath(dt)
 cam.updateMatrixWorld();scene.update?.(cam,now/1000);
 scene.mirror?.follow(probeAt.set(c.x,c.y,c.h+1.3),chase.model?.car,sky)
 if(mp.update(dt,cam.position))lightRig.refresh()
 if(fleet?.draw(streets.cars,cam,now/1000))lightRig.refresh()
 // Each mirror thirty times a second, one after the other; all at once while the head turns.
 if(!chase.on){
  const due=lastMirror>t||Math.abs(k.look-yaw)>.07?3:Math.min(3,Math.floor((t-lastMirror)*90));
  if(due){lastMirror=due<3?lastMirror+due/90:t;reflect(due)}
 }
 sky.position.copy(cam.position);scene.look?.(cam);lightRig.render(cam,!chase.on);
}
// What crashes left since the last frame, for every damaged car: bits, sparks, steam, sound and the airbags.
let litter,bags=[],fired=0;const linear=(hex,c=new T.Color(hex))=>[c.r,c.g,c.b];
function aftermath(dt){
 const c=car,cs=Math.cos(c.a),sn=Math.sin(c.a),since=c.bag?c.time-c.bag:-1;let power=0,slide=0;
 const bodies=[{x:c.x,y:c.y,h:c.h,a:c.a,vx:cs*c.u-sn*c.v,vy:sn*c.u+cs*c.v,shell:c.shell,paint:mp.me.paint,own:true,steam:c.leak*(c.life?clamp(c.heat*1.3,.45,1):.3)},...mp.crashed()];
 for(const o of streets?.cars||[])if(o.shell?.crush||o.shell?.work||o.shell?.rub)bodies.push({x:o.x,y:o.y,h:o.z,a:o.a,vx:o.vx+o.v*Math.cos(o.a),vy:o.vy+o.v*Math.sin(o.a),shell:o.shell,tint:linear(o.kind.colors[o.colour%o.kind.colors.length])});
 for(const b of bodies){
  const {shell}=b,hit=shell.hit;if(!shell.crush&&!hit)continue
  if(Math.hypot(b.x-c.x,b.y-c.y)<70){
   b.paint=b.tint||linear(PAINTS[b.paint][1]);if(litter.shed(b,dents.panes(shell),Math.max(dt,1e-3)))crunch.glass(b.x,b.y,b.own)
   if(hit){crunch.fold(hit.x,hit.y,shell.work,b.own);const near=b.own?1:1/(1+(Math.hypot(hit.x-c.x,hit.y-c.y)/9)**2);if(shell.rub*near>power){power=shell.rub*near;slide=hit.slide}}
  }
  shell.quiet()
 }
 crunch.hold(power/Math.max(dt,.008),slide,bodies[0].steam,paused||muted);if(c.bag&&c.bag!==fired)crunch.bag();fired=c.bag
 for(const move of bags)move(since);if(since>=0&&since<3)sun.shadow.needsUpdate=true
 lightRig.crack(dents.panes(c.shell)[0]);for(const chip of wreckChips)chip.hidden=c.shell.crush<.12
 litter.run(dt,c.ground,canvas.width,canvas.height)
}
let prev=0,acc=0,rest=0,lastTick=0;
// May a car turn up here without anyone seeing it? Far off, behind a house or behind a hill, for every driver in the room.
function unseen(x,y){
 const top=scene.ground.height(x,y)+1.3,p=cam.position,d=Math.hypot(x-p.x,y-p.y);
 if(d<25||d<930&&scene.visible(x,y,top)&&!scene.land.behind(p,x,y,top))return false;
 return !mp?.active||mp.present().every(o=>{const d=Math.hypot(x-o.x,y-o.y);return d>930||d>60&&scene.land.behind({x:o.x,y:o.y,z:(o.h??o.z??0)+2},x,y,top)})
}
// Traffic and street life for the time about to be simulated. In a room, the leader's traffic is everyone's.
// If the leader's window sleeps, everyone runs their own until it is back.
let shared=0,heard=-Infinity;
const following=()=>mp.active&&!mp.leads&&performance.now()-heard<2500;
function bustle(dt){
 streets.follow(following());if(mp.active&&mp.leads&&(shared+=dt)>.14){shared=0;mp.traffic(streets.state())}
 streets.run(dt,car,mp?.present()||[],!paused);town.settle(car);if(town.run(dt,car,GS_BOX,streets.cars))lightRig?.refresh()
 for(const e of streets.events.splice(0))if(e.type==='horn')noises.horn(e.x,e.y,e.pitch,e.long)
}
function advance(){
 const now=performance.now();
 if(!lastTick)lastTick=now;
 const dt=Math.min(1.1,(now-lastTick)*.001);lastTick=now;
 // The town lives on behind the pause and lobby screens while others are in it.
 if(paused){if(streets&&mp?.active)bustle(dt);return}
 const k=input();acc+=dt;
 let steps=0;if(streets)bustle(dt);const report=following()?mp.bump:null;
 while(acc>=DT){car.step(k);mp?.collide(DT,acc-DT);streets?.collide(car,report);acc-=DT;if(++steps===6){traces();steps=0}}
 if(steps)traces()
 if(car.h<(scene.floor??-40))reset()   // knocked out of the world
}
function frame(now){
 // A frame can be stamped before a long stall that ended just now, so time must not run backwards.
 const elapsed=clamp((now-prev)*.001,0,.15);if(!paused&&!rest)pixels.tick((now-prev)*.001);prev=now;
 // Other drivers keep moving behind the pause and lobby screens.
 const crowd=mp.active;
 if(!paused||crowd){
 advance();const k=input();
 const idle=!crowd&&!streets&&Math.abs(yaw)+Math.abs(pitch)+Math.abs(gaze.neck)<.001&&car.speed===0&&!k.gas&&!k.back&&!k.hand&&!k.steer&&!k.look&&!k.up&&!drag;
 if(!idle)rest=0;else rest+=elapsed;
 if(rest<1.6||now-(frame.last||0)>110){draw(elapsed,k);frame.last=now}
 }
 requestAnimationFrame(frame)
}
// Change maps with a fresh page: everything the old one held is gone for good. A room travels together.
function travel(index,together=true){
 remember(index);if(mp?.code&&together)mp.travel(MAPS[index].id)
 if(mp?.code)history.replaceState(null,'','#room='+mp.code+'&map='+MAPS[index].id);else if(location.hash)history.replaceState(null,'',location.pathname+location.search)
 setTimeout(()=>location.reload(),mp?.code&&together?250:0)
}
// Makes the shaders for a scene side by side, before its first picture needs them one by one.
async function warm(world,camera){
 const picture=new T.WebGLRenderTarget(1,1,{type:T.HalfFloatType});renderer.setRenderTarget(picture);const done=renderer.compileAsync(world,camera);
 renderer.setRenderTarget(null);await done;picture.dispose()
}
async function start(){
 let begin;const ticket=new Promise(done=>begin=done);
 desk=board(MAPS.map(m=>({...m,postcard:url(m.postcard)})),{pick:i=>place?travel(i):begin(i),onClose:()=>pause(false)});
 let index=chosen();if(index<0){desk.choose(0);index=await ticket;remember(index)}
 place=MAPS[index];desk.loading(index);let done=0;const part=(weight,job)=>job.then(v=>{desk.progress(Math.min(1,(done+=weight)/100));return v});
 renderer=new T.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance'});renderer.autoClear=false;renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFShadowMap;
 // Values that are the same for a whole triangle come from its first corner; the usual last one costs Windows an extra stage per triangle.
 const first=renderer.getContext().getExtension('WEBGL_provoking_vertex');first?.provokingVertexWEBGL(first.FIRST_VERTEX_CONVENTION_WEBGL);
 resize();addEventListener('resize',resize)
 await Promise.all([part(18,cockpit()),part(30,ground()),part(8,preloadSounds()),part(12,createDriver(T,cab,url).then(rig=>driver=rig))])
 lightRig=lighting(T,renderer,world,cab,eye,sky,sun,place.light);shade(1)
 cam.position.set(car.x,car.y,car.h+1.4);cam.updateMatrixWorld();const env=await scene.capture?.(cam,()=>warm(world,cam))??null
 if(place.id==='town'){
  const fine=!matchMedia('(pointer:coarse)').matches;fleet=await part(20,loadFleet({T,url,town:scene,world,fine,dents}));
  noises=townSounds(car);town=life({T,town:scene,sounds:noises,M,Izz});
  streets=traffic({meta:scene.meta,ground:scene.ground,kinds:fleet.kinds,count:fine?84:40,hidden:unseen})
 }
 litter=debris({T,world,envMap:env});bags=[[parts.wheel,[-.03,0,.01],[rim.x,0,rim.z],[.32,.32,.25]],[cab,[.44,-.37,.95],[-.86,0,.5],[.36,.28,.36]]].map(([parent,at,out,size])=>airbag(T,parent,{at,out,size,envMap:cab.environment}));
 cam.layers.enable(3)
 exteriorModel=()=>exterior??=loadExterior(T,url,renderer,sky,env,dents)
 mp=multiplayer({T,world,car,M,Izz,ring:RING,tag,paints:PAINTS,exterior:exteriorModel,map:place.id,onTravel:id=>{const i=MAPS.findIndex(m=>m.id===id);if(i>=0&&MAPS[i]!==place)travel(i,false)},onTraffic:heardTraffic,onFlow:flow,onBump:data=>streets?.bump(data)})
 panel=lobby(mp,PAINTS,{onOpen:()=>pause(true),onClose:()=>pause(false)})
 pads=touchControls((code,on)=>{advance();if(on){unlock();if(paused)pause(false)}keys[code]=on?1:0;if(on&&code==='KeyH')honk()})
 const corner=document.createElement('div'),mapChip=Object.assign(document.createElement('button'),{className:'mp-chip',title:'Change map (B)',textContent:'Maps'});
 corner.className='mp';corner.style.cssText='position:fixed;top:14px;right:14px;z-index:5;display:flex;flex-wrap:wrap;justify-content:flex-end;gap:8px;max-width:calc(100vw - 160px)';mapChip.style.position='static';mapChip.classList.toggle('idle',fineChips);mapChip.onclick=()=>{mapChip.blur();pause(true);desk.menu(index)};
 if(streets){corner.append(trafficChip);flow(wish);mp.subscribe(()=>{if(!mp.code&&flowing!==wish)flow(wish)})}
 corner.prepend(...wreckChips);corner.append(mapChip,viewChip);document.body.append(corner);switchView(chase.on)
 const invited=/^#room=(\w+)/.exec(location.hash);if(invited)mp.join(invited[1])
 // The car's own body: ready before the first outside view, or fetched quietly behind the wheel.
 const shell=exteriorModel();if(chase.on){await part(12,shell);ownBody(.01,car,true);await shell}
 await Promise.all([warm(world,cam),warm(cab,eye)]);
 draw(.01,input());renderer.getContext().finish();desk.arrive();prev=lastTick=performance.now();setInterval(()=>{advance();sound()},1000/60);requestAnimationFrame(frame)
}
start().catch(e=>{console.error(e);desk?.fail('RELOAD TO TRY AGAIN')})
