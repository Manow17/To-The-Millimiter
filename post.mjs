// From the rendered light to the picture: soft shade where things meet, glow, sunbeams, and a film-like roll-off of the highlights.
// The cockpit is drawn over the world with its own camera; third person shows the world alone.
export function finishing(T,renderer,{eye,light}){
 const fine=!matchMedia('(pointer:coarse)').matches,size=new T.Vector2(),high=renderer.capabilities.isWebGL2&&renderer.extensions.has('EXT_color_buffer_float'),scene=new T.Scene(),camera=new T.OrthographicCamera(-1,1,1,-1,0,1),LEVELS=6;
 const color=new T.WebGLRenderTarget(1,1,{type:high?T.HalfFloatType:T.UnsignedByteType,samples:high?Math.min(fine?4:2,renderer.capabilities.maxSamples):0,depthTexture:new T.DepthTexture(1,1,T.UnsignedIntType)});
 const flat=o=>new T.WebGLRenderTarget(1,1,{depthBuffer:false,...o}),half={type:high?T.HalfFloatType:T.UnsignedByteType},occlusion=flat(),soft=flat(),beams=flat(half),down=Array.from({length:LEVELS},()=>flat(half)),up=Array.from({length:LEVELS-1},()=>flat(half));
 const uniforms={beauty:{value:color.texture},depthMap:{value:color.depthTexture},occlusion:{value:occlusion.texture},glow:{value:null},wide:{value:null},shafts:{value:beams.texture},
  px:{value:new T.Vector2()},from:{value:new T.Vector2()},lens:{value:new T.Vector2()},limits:{value:new T.Vector2()},reach:{value:3.5},sunAt:{value:new T.Vector3()},cabin:{value:1}};
 const vertexShader='varying vec2 st;void main(){st=uv;gl_Position=vec4(position.xy,0.,1.);}',shared=`
 varying vec2 st;uniform sampler2D beauty,depthMap,occlusion,glow,wide,shafts;uniform vec2 px,from,lens,limits;uniform float reach,cabin;uniform vec3 sunAt;
 float distanceAt(vec2 uv){float d=textureLod(depthMap,uv,0.).r;return limits.x*limits.y/(limits.y-d*(limits.y-limits.x));}
 vec3 pointAt(vec2 uv){return vec3((2.*uv-1.)*lens,-1.)*distanceAt(uv);}
 float hash(vec2 p){return fract(52.982*.99996*fract(dot(p,vec2(.06711056,.00583715))));}
 vec3 nearestDelta(vec3 p,vec2 delta){vec3 a=pointAt(st+delta)-p,b=p-pointAt(st-delta);return abs(a.z)<abs(b.z)?a:b;}`;
 const pass=code=>new T.ShaderMaterial({uniforms,vertexShader,fragmentShader:shared+code,depthTest:false,depthWrite:false});
 // Shade in the cabin: seat seams, the wheel over the dash.
 const contact=pass(`
 void main(){
  vec3 p=pointAt(st);float z=-p.z;if(z>3.5){gl_FragColor=vec4(1.);return;}
  vec3 n=normalize(cross(nearestDelta(p,vec2(px.x,0.)),nearestDelta(p,vec2(0.,px.y))));
  float angle=hash(gl_FragCoord.xy)*6.283185,radius=min(.145,.065+.08*z),sum=0.;vec2 dir=vec2(cos(angle),sin(angle)),span=.5*radius/(lens*z);
  for(int i=0;i<18;i++){
   float t=(float(i)+.7)/18.;vec3 v=pointAt(st+dir*span*(.023+.977*t*t))-p;float len=max(length(v),.0001),cosine=max(0.,(dot(n,v)-.00065)/len-.083);
   sum+=cosine*(1.-smoothstep(.001,radius,len));dir=mat2(-.73737,.67549,-.67549,-.73737)*dir;
  }
  gl_FragColor=vec4(max(.24,exp(-sum*.32)),min(1.,z/3.5),0.,1.);
 }`);
 // Shade outdoors: under cars, along walls, between trunks. Wider with distance, gone before it could shimmer.
 const ground=pass(`
 void main(){
  vec3 p=pointAt(st);float z=-p.z;if(z>150.){gl_FragColor=vec4(1.);return;}
  vec3 n=normalize(cross(nearestDelta(p,vec2(px.x,0.)),nearestDelta(p,vec2(0.,px.y))));vec2 cell=mod(floor(gl_FragCoord.xy),4.);
  float turn=(mod(cell.x*4.+cell.y*7.+floor(cell.x*.5)*2.,16.)+.5)/16.,angle=turn*6.283185,radius=.55+.022*z,sum=0.;vec2 dir=vec2(cos(angle),sin(angle)),span=.5*radius/(lens*z);span=min(span,vec2(.11,.16));
  for(int i=0;i<14;i++){
   float t=(float(i)+turn)/14.;vec3 v=pointAt(st+dir*span*(.03+.97*t))-p;float len=max(length(v),.0001),cosine=max(0.,(dot(n,v)-.004*z)/len-.12);
   sum+=cosine*(1.-smoothstep(.3*radius,radius,len));dir=mat2(-.73737,.67549,-.67549,-.73737)*dir;
  }
  gl_FragColor=vec4(mix(max(.3,exp(-sum*.36)),1.,smoothstep(70.,150.,z)),min(1.,z/150.),0.,1.);
 }`);
 // The sixteen directions of a 4 x 4 block of pixels add up to a smooth result.
 const smooth_=pass(`
 void main(){
  vec2 c=texture2D(occlusion,st).rg;float total=0.,weight=0.;
  for(int j=-2;j<2;j++)for(int i=-2;i<2;i++){vec2 a=textureLod(occlusion,st+(vec2(float(i),float(j))+.5)*from,0.).rg;float w=.0001+max(0.,1.-abs(a.g-c.g)/(.012+c.g*.10));total+=w*a.r;weight+=w;}
  gl_FragColor=vec4(total/weight,c.g,0.,1.);
 }`);
 const first=pass(`
 void main(){vec3 sum=vec3(0.);float all=0.;for(int j=0;j<2;j++)for(int i=0;i<2;i++){vec3 c=min(texture2D(beauty,st+(vec2(float(i),float(j))-.5)*from*2.).rgb,vec3(60.));float l=max(c.r,max(c.g,c.b)),w=1./(1.+l);sum+=c*smoothstep(.75,1.9,l)*w;all+=w;}gl_FragColor=vec4(sum/all,1.);}`);
 const shrink=pass(`
 void main(){vec3 c=texture2D(glow,st).rgb*.25;for(int j=0;j<2;j++)for(int i=0;i<2;i++){vec2 s=vec2(float(i),float(j))*2.-1.;c+=texture2D(glow,st+s*from).rgb*.125+texture2D(glow,st+vec2(s.x,0.)*from*float(j)*2.+vec2(0.,s.x)*from*(1.-float(j))*2.).rgb*.0625;}gl_FragColor=vec4(c,1.);}`);
 const spread=pass(`
 void main(){vec3 c=texture2D(wide,st).rgb*4.;for(int i=0;i<4;i++){vec2 s=vec2(i<2?-1.:1.,i==0||i==2?-1.:1.);c+=texture2D(wide,st+s*from).rgb+texture2D(wide,st+(i<2?vec2(s.y,0.):vec2(0.,s.y))*from).rgb*2.;}gl_FragColor=vec4(texture2D(glow,st).rgb+c/16.*.85,1.);}`);
 const rays=pass(`
 void main(){if(sunAt.z<=0.){gl_FragColor=vec4(0.);return;}vec2 way=(sunAt.xy-st)/28.,p=st+way*hash(gl_FragCoord.xy);vec3 c=vec3(0.);float k=1.;for(int i=0;i<28;i++){c+=min(texture2D(glow,p).rgb,vec3(5.))*k;k*=.955;p+=way;}
  vec2 off=(st-sunAt.xy)*vec2(lens.x/lens.y,1.);gl_FragColor=vec4(c/28.*sunAt.z*exp(-dot(off,off)*2.6),1.);}`);
 const finish=pass(`
 vec3 shoulder(vec3 c){   // highlights roll off by brightness, which leaves gauge colours and deep leather intact, then drift towards white
  float peak=max(max(c.r,c.g),c.b),excess=max(peak-.58,0.),k=(min(.58,peak)+.42*(1.-exp(-excess/.62)))/max(peak,.00001);vec3 s=c*k;return mix(s,vec3(max(max(s.r,s.g),s.b)),smoothstep(1.2,9.,peak)*.55);
 }
 void main(){
  vec3 c=texture2D(beauty,st).rgb;float d=distanceAt(st);
  if(cabin>.5){
   if(d<reach){
    // Nine whole texels with equal weight: together they cancel the pattern of the sampling directions.
    float total=0.,weight=0.;vec2 centre=(floor(gl_FragCoord.xy*.5)+.5)*2.*px;
    for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec2 a=textureLod(occlusion,centre+vec2(float(i),float(j))*px*2.,0.).rg;float w=exp(-abs(a.g*3.5-d)*33.);total+=w*a.r;weight+=w;}
    float ao=weight<.001?1.:total/weight;c*=mix(ao,1.,smoothstep(.25,1.1,max(c.r,max(c.g,c.b))));
   }
  }else if(d<150.){vec2 a=texture2D(occlusion,st).rg;c*=mix(a.r,1.,smoothstep(.5,2.2,max(c.r,max(c.g,c.b))));}
  c+=texture2D(glow,st).rgb*.085+texture2D(shafts,st).rgb*vec3(1.,.84,.6)*.55;
  vec2 v=st-.5;float luma=dot(c,vec3(.2126,.7152,.0722));c=mix(vec3(luma),c,1.09);
  c*=mix(vec3(.965,.99,1.05),vec3(1.03,1.,.955),smoothstep(.02,.75,luma));   // cool shade, warm light
  c*=1.10-.30*dot(v,v);c=shoulder(max(c,vec3(0.)));c=mix(c,c*c*(3.-2.*c),.16);
  gl_FragColor=vec4(c,1.);
  #include <colorspace_fragment>
  gl_FragColor.rgb+=(hash(gl_FragCoord.xy)-.5)/255.;
 }`);
 const clear=new T.DataTexture(new Uint8Array([255,255,0,255]),1,1);clear.needsUpdate=true;
 const quad=new T.Mesh(new T.PlaneGeometry(2,2),contact);quad.frustumCulled=false;scene.add(quad);
 // Have the shaders made while the rest still loads.
 const all=new T.Scene();for(const m of [contact,ground,smooth_,first,shrink,spread,rays])all.add(new T.Mesh(quad.geometry,m));renderer.setRenderTarget(color);renderer.compile(all,camera);renderer.setRenderTarget(null);
 const run=(material,target,from)=>{if(from)uniforms.from.value.set(1/from.width,1/from.height);renderer.setRenderTarget(target);quad.material=material;renderer.render(scene,camera)},at=new T.Vector3();
 return (world,cab,cam,cockpit)=>{
  if(!renderer.capabilities.isWebGL2){renderer.clear();renderer.render(world,cam);if(cockpit){renderer.clearDepth();renderer.render(cab,eye)}return}
  renderer.getDrawingBufferSize(size);
  if(color.width!==size.x||color.height!==size.y){
   color.setSize(size.x,size.y);for(const o of [occlusion,soft])o.setSize(Math.ceil(size.x/2),Math.ceil(size.y/2));beams.setSize(Math.ceil(size.x/4),Math.ceil(size.y/4));
   for(let i=0;i<LEVELS;i++){const k=2<<i;down[i].setSize(Math.ceil(size.x/k),Math.ceil(size.y/k));up[i]?.setSize(Math.ceil(size.x/k),Math.ceil(size.y/k))}uniforms.px.value.set(1/size.x,1/size.y)
  }
  const view=cockpit?eye:cam,f=Math.tan(view.fov*Math.PI/360);uniforms.lens.value.set(f*view.aspect,f);uniforms.limits.value.set(view.near,view.far);uniforms.reach.value=cockpit?3.5:0;uniforms.cabin.value=cockpit?1:0;
  renderer.setRenderTarget(color);renderer.clear();renderer.render(world,cam);if(cockpit){renderer.clearDepth();renderer.render(cab,eye)}
  // Where the sun stands in the picture, and how strongly its beams show.
  at.copy(light).transformDirection(cam.matrixWorldInverse);const front=-at.z,g=Math.tan(cam.fov*Math.PI/360);uniforms.sunAt.value.set(front>.05?.5+.5*at.x/front/(g*cam.aspect):0,front>.05?.5+.5*at.y/front/g:0,Math.max(0,Math.min(1,(front-.25)*2.2)));
  uniforms.occlusion.value=occlusion.texture;if(cockpit||fine)run(cockpit?contact:ground,occlusion);else uniforms.occlusion.value=clear;   // phones do without the shade outdoors
  if(!cockpit&&fine){run(smooth_,soft,occlusion);uniforms.occlusion.value=soft.texture}
  run(first,down[0],color);for(let i=1;i<LEVELS;i++){uniforms.glow.value=down[i-1].texture;run(shrink,down[i],down[i-1])}
  let last=down[LEVELS-1];for(let i=LEVELS-2;i>=0;i--){uniforms.glow.value=down[i].texture;uniforms.wide.value=last.texture;run(spread,up[i],last);last=up[i]}
  uniforms.glow.value=down[1].texture;run(rays,beams);uniforms.glow.value=last.texture;run(finish,null);renderer.setRenderTarget(null)
 }
}
