// All markings and wear use world metres, independent of the camera or car.
export function pavement(T,asphalt) {
 const base=new T.MeshStandardMaterial({map:asphalt,roughness:.83})
 base.onBeforeCompile=s=>{
  s.fragmentShader=s.fragmentShader.replace('#include <map_fragment>',`
  vec2 ground=(vMapUv-129.)*(1140./258.);
  vec3 fine=texture2D(map,vMapUv).rgb;
  vec3 mid=texture2D(map,mat2(.091,-.067,.067,.091)*vMapUv).rgb;
  vec3 large=texture2D(map,vMapUv*.021).rgb;
  float grain=dot(fine,vec3(.27,.58,.15));
  float patches=clamp((large.r-.056)*8.,-.18,.23);
  float nearWeight=1.-smoothstep(20.,100.,length(vViewPosition));
  float across=ground.y,along=ground.x;
  vec2 footprint=max(fwidth(ground),vec2(.0001));
  float wear=abs(abs(across+.085*sin(along*.2)+.18*sin(along*.054))-.78);
  float rubber=exp(-wear*wear*3.)*.25+.087*exp(-across*across*.16);
  // Rubber darkening follows the approach to the braking markers.
  float pull=across+.041*sin(along*.42)+.18*sin(along*.079);
  float start=exp(-pow(abs((along+395.)*.042),2.));
  rubber+=.29*start*(1.-smoothstep(.064,.142+footprint.y,abs(abs(pull)-.79)));
  float band=abs(across-2.85+.003*along+.04*sin(along*.22));
  rubber+=.19*exp(-band*band*9.)*exp(-pow(abs((along+371.)*.037),2.));
  // Discrete asphalt passes, narrow binder seams and occasional repairs.
  float run=across+.016*sin(along*.53)+.042*(mid.g-.06);
  float stripe=abs(fract((run+2.55)/5.1)-.5)*5.1;
  float joint=(1.-smoothstep(.009,.028+footprint.y,stripe))*min(1.,.04/footprint.y);
  float drift=sin(floor((run+2.55)/5.1)*34.4)*.042;
  float crosscut=abs(fract((along+4.4+.22*mid.r+.004*across)/32.5)-.5)*32.5;
  float repair=(1.-smoothstep(.012,.035+footprint.x,crosscut))*min(1.,.08/footprint.x);
  float curb=1.-smoothstep(.5,1.8,abs(abs(across)-4.5));
  float cracks=nearWeight*(.34*joint+.31*repair);
  vec3 aggregate=1.96*(.90*fine+.27*mid+.12*large)+vec3(.008,.010,.014);
  diffuseColor.rgb=aggregate*(1.+patches+drift+curb*.06-rubber)*(1.-cracks);
  `).replace('#include <roughnessmap_fragment>',`
  float roughnessFactor=clamp(.79+.75*(mid.r-.065)+.52*(grain-.06)-.18*rubber-.37*cracks,.48,.96);
  `).replace('#include <normal_fragment_maps>',`
  // Fine aggregate only perturbs specular response at close range.
  vec3 slope=vec3(dFdx(grain),dFdy(grain),0.);
  normal=normalize(normal+slope*nearWeight*.82);
  `)
 }
 function trafficPaint(color){
  const m=new T.MeshStandardMaterial({color,map:asphalt,roughness:.74,polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-1})
  m.onBeforeCompile=s=>{
   s.vertexShader='varying vec2 roadUV;\n'+s.vertexShader.replace('#include <project_vertex>',`
    vec4 paintPosition=vec4(transformed,1.);
    #ifdef USE_INSTANCING
     paintPosition=instanceMatrix*paintPosition;
    #endif
    roadUV=(modelMatrix*paintPosition).xy;
    #include <project_vertex>
   `)
   s.fragmentShader='varying vec2 roadUV;\n'+s.fragmentShader.replace('#include <map_fragment>',`
    float grit=texture2D(map,roadUV*.43).g;
    float stain=texture2D(map,roadUV*.067).r;
    float damage=smoothstep(.018,.056,grit*.75+stain*.25);
    diffuseColor.rgb*=mix(.32,.89,damage)*clamp(.82+1.9*grit,.79,1.16);
   `)
  }
  return m
 }
 return {base,white:trafficPaint(0xe4e4dd),yellow:trafficPaint(0xffb52b)}
}

// Arcs left on the skid pads by past runs. One transparent mesh for the
// whole facility, with worn tread shoulders and a feathered start and end.
export function rubberMarks(T,scene,asphalt){
 const pos=[],uv=[],faces=[]
 let seed=362
 const next=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296)
 function arc(x,y,r,offset,start,end,w){
  const count=Math.ceil(r*(end-start)/.65)
  for(let i=0;i<=count;i++){
   const t=i/count,a=start+t*(end-start),m=pos.length/3
   const drift=offset+Math.sin(4*a)*.09+.26*Math.sin(2*a)+.3*t
   for(let j=0;j<=1;j++){
    const d=r+drift+(j-.5)*w
    pos.push(x+d*Math.cos(a),y+d*Math.sin(a),.0025);uv.push(j,t)
   }
   if(i<count)faces.push(m,m+1,m+2,m+2,m+1,m+3)
  }
 }
 for(const x of [-270,120,385])for(const y of [-115,115])for(let i=0;i<17;i++){
  const r=39+next()*4,a=next()*6.283,b=a+next()*3+.4
  for(const s of [-1,1])arc(x,y,r,s*.78,a,b,.215)
 }
 for(const s of [-1,1])for(let j=0;j<4;j++){
  const y=s*(16+j*1.9),x=-362+3*j
  for(const side of [-1,1])arc(x,y,13+j*1.32,.78*side,-2.36+(s<0?Math.PI:0),-.4+(s<0?Math.PI:0),.21)
 }
 const geo=new T.BufferGeometry()
 geo.setAttribute('position',new T.Float32BufferAttribute(pos,3))
 geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));geo.setIndex(faces)
 const mat=new T.ShaderMaterial({transparent:true,side:T.DoubleSide,depthWrite:false,uniforms:{pave:{value:asphalt}},
 vertexShader:`varying vec2 coord,xy;void main(){coord=uv;xy=position.xy;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}`,
 fragmentShader:`varying vec2 coord,xy;uniform sampler2D pave;
 void main(){
  float g=texture2D(pave,xy*.34).r;
  float tread=1.-smoothstep(.29,.50,abs(coord.x-.5));
  float fade=smoothstep(0.,.14,min(coord.y,1.-coord.y));
  float a=clamp(.26-1.6*g,.04,.22)*tread*fade;
  gl_FragColor=vec4(.019,.017,.016,a*(.91+.09*cos(coord.x*25.)));
  #include <colorspace_fragment>
 }`})
 mat.forceSinglePass=true
 scene.add(new T.Mesh(geo,mat))
}
