// What grows and stands in the country: trees, vineyards, grass, farms, signs and walls. Each thing has a detailed version close
// by, a light one further out, and trees a picture of themselves up to the horizon; the versions fade into each other, never pop.
import {geometry,surface,leafShadow,KIND,PLACE_GLSL} from './surface.mjs?v=21';
import {tag} from './cascades.mjs?v=1';
import {get,loadBin} from './files.mjs?v=2'
const TAU=2*Math.PI,VIEWS=8,CELL=192,FAR=[2600,3600];

export const wildModels=url=>Promise.all(['plants','country'].map(n=>Promise.all([get(url(n+'.json')).then(r=>r.json()),loadBin(url(n+'.bin'))]).then(([meta,bin])=>({...meta,bin}))));

// What a camera sees, as the four sides of its view (the far end and the near one hardly matter).
function sight(T){
 const f=new T.Frustum(),m=new T.Matrix4();
 return camera=>{const p=f.setFromProjectionMatrix(m.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse.copy(camera.matrixWorld).invert())).planes;return (x,y,z,r)=>{for(let i=0;i<4;i++){const {normal:n,constant:c}=p[i];if(n.x*x+n.y*y+n.z*z+c<-r)return false}return true}}
}
// One version of a model, drawn for whichever copies stand within its band. shadow: how many of the shadow maps it reaches.
// What is near is drawn first (order), so that it hides the rest before that costs anything.
// list(count, fill) takes the copies around the eye, look(sees) sorts those in view to the front; only they are drawn.
function version(T,root,g,material,shadow,depth,size,order){
 const middle=(size[2]+size[5])/2,radius=Math.hypot(Math.max(-size[0],size[3]),Math.max(-size[1],size[4]),(size[5]-size[2])/2)+.3;let room=0,count=0,mesh=null,tint,mats,tints;
 const grow=n=>{
  if(mesh){root.remove(mesh);mesh.dispose()}room=Math.ceil(n*1.4)+8;mats=new Float32Array(room*16);tints=new Float32Array(room*4);tint=new T.InstancedBufferAttribute(new Float32Array(room*4),4).setUsage(T.DynamicDrawUsage);g.setAttribute('tint',tint);
  mesh=new T.InstancedMesh(g,material,room);mesh.instanceMatrix.setUsage(T.DynamicDrawUsage);mesh.customDepthMaterial=depth;mesh.castShadow=shadow>0;mesh.receiveShadow=true;mesh.frustumCulled=false;mesh.renderOrder=order;tag(mesh,shadow-1);root.add(mesh)
 };
 return {
  list(n,fill){if(n>room)grow(n);if(!mesh)return;count=mesh.userData.all=n;mesh.visible=n>0;if(n)fill(mats,tints)},
  look(sees){
   if(!count)return;const out=mesh.instanceMatrix.array,hue=tint.array;let front=0,back=count;
   for(let i=0;i<count;i++){
    const o=i*16,s=Math.max(Math.hypot(mats[o],mats[o+1],mats[o+2]),mats[o+10]),k=sees&&!sees(mats[o+12],mats[o+13],mats[o+14]+middle*mats[o+10],radius*s)?--back:front++;
    for(let j=0;j<16;j++)out[k*16+j]=mats[o+j];for(let j=0;j<4;j++)hue[k*4+j]=tints[i*4+j]
   }
   mesh.count=front;for(const a of [mesh.instanceMatrix,tint]){a.clearUpdateRanges?.();a.addUpdateRange?.(0,count*a.itemSize);a.needsUpdate=true}
  }}
}

export function wild({T,renderer,world,land,shared,models:[plants,country],fine,sun}){
 const root=new T.Group(),depth=leafShadow(T,shared),jobs=[],versions=[],see=sight(T);world.add(root);shared.uniforms.sunDir={value:sun.dir};shared.uniforms.sunLight={value:sun.light};
 const reach=fine?1:.46;
 // A job looks through its copies again once the eye has moved step metres; its band is wider by that much.
 const job=(step,run)=>jobs.push({step,run,x:1e9,y:0});
 const list=new Int32Array(120000),make=(...a)=>{const v=version(T,root,...a);versions.push(v);return v};
 const planted=(p,k,m,o,t,h)=>{const s=p.spot[k*4+3],a=p.look[k*2],w=p.look[k*2+1],c=Math.cos(a)*s,v=Math.sin(a)*s,l=1+w*.13;m.set([c,v,0,0,-v,c,0,0,0,0,s,0,p.spot[k*4],p.spot[k*4+1],p.spot[k*4+2],1],o);t.set([l*(1+w*.05),l,l*(1-w*.05),0],h)};
 function plantVersion(p,mesh,size,[a,b,c,d],shadow,step){
  const draw=make(geometry(T,plants.bin,mesh),surface(T,shared,['PLACED','PLANT','BANDS'],{band:new T.Vector4(a,b,c,d),envMapIntensity:.35}),shadow,depth,size,a<0?0:1),near=Math.max(0,a-step),far=d+step;
  job(step,(x,y)=>{
   let n=0;const i0=Math.floor((x-far+2048)/128),i1=Math.floor((x+far+2048)/128),j0=Math.floor((y-far+2048)/128),j1=Math.floor((y+far+2048)/128);
   for(let j=Math.max(0,j0);j<=Math.min(31,j1);j++)for(let i=Math.max(0,i0);i<=Math.min(31,i1);i++){const span=p.tiles.get(j*32+i);if(span)for(let k=span[0];k<span[1];k++){const dx=p.spot[k*4]-x,dy=p.spot[k*4+1]-y,q=dx*dx+dy*dy;if(q<far*far&&q>=near*near&&n<list.length)list[n++]=k}}
   const far2=k=>(p.spot[k*4]-x)**2+(p.spot[k*4+1]-y)**2;list.subarray(0,n).sort((a,b)=>far2(a)-far2(b));
   draw.list(n,(m,t)=>{for(let q=0;q<n;q++)planted(p,list[q],m,q*16,t,q*4)})
  })
 }
 // Rows and bushes further out stand still in their squares of the land; a whole square is either in view or not.
 function plantSquares(p,mesh,size,[a,b,c,d]){
  const g=geometry(T,plants.bin,mesh),m=surface(T,shared,['PLACED','PLANT','BANDS'],{band:new T.Vector4(a,b,c,d),envMapIntensity:.35}),squares=[],plots=new Map();
  for(const [t,span] of p.tiles){const k=(t>>6)*16+(t%32>>1);plots.has(k)||plots.set(k,[]);plots.get(k).push(span)}
  for(const [t,spans] of plots){
   const n=spans.reduce((s,[from,to])=>s+to-from,0),part=new T.BufferGeometry(),tint=new Float32Array(n*4);for(const k in g.attributes)part.setAttribute(k,g.attributes[k]);part.setIndex(g.index);part.setAttribute('tint',new T.InstancedBufferAttribute(tint,4));
   const o=new T.InstancedMesh(part,m,n);let low=1e9,high=-1e9,i=0;for(const [from,to] of spans)for(let k=from;k<to;k++,i++){planted(p,k,o.instanceMatrix.array,i*16,tint,i*4);const z=p.spot[k*4+2];low=Math.min(low,z);high=Math.max(high,z)}
   const x=(t%16+.5)*256-2048,y=((t>>4)+.5)*256-2048;o.boundingSphere=new T.Sphere(new T.Vector3(x,y,(low+high+size[5])/2),Math.hypot(182,(high-low+size[5])/2)+3);o.receiveShadow=true;o.renderOrder=2;o.matrixAutoUpdate=o.matrixWorldAutoUpdate=false;o.visible=false;root.add(o);squares.push([x,y,o])
  }
  job(20,(x,y)=>{for(const [u,v,o] of squares){const e=Math.hypot(u-x,v-y);o.visible=e<d+205&&e>a-205}})
 }
 const trees=[],CROP={vines:[26,36,95,120,520,640],sunflowers:[24,34,120,150,420,520],lavender:[20,28,80,105,330,420],reeds:[30,40,100,130,420,520],bush_a:[30,42,130,160,900,1150],bush_b:[30,42,130,160,900,1150],broom:[28,40,120,150,700,900]};
 for(const [name,p] of Object.entries(land.plants)){
  const m=plants.plants[name];if(!m)continue;
  if(CROP[name]){const [a,b,c,d,e,f]=CROP[name].map(v=>v*reach);plantVersion(p,m.near,m.size,[-1,-1,a,b],2,6);plantVersion(p,m.mid,m.size,[a,b,c,d],2,12);plantSquares(p,m.far,m.size,[c,d,e,f])}
  else{const s=Math.max(.8,(m.size[5]-m.size[2])/11)*reach;plantVersion(p,m.near,m.size,[-1,-1,38*s,48*s],3,6);plantVersion(p,m.mid,m.size,[38*s,48*s,120*s,142*s],3,12);trees.push({name,p,m,from:[120*s,142*s]})}
 }

 // Trees far away: eight pictures of each kind, taken here from its own model, on one quad per tree.
 {
  const w=CELL*VIEWS,h=CELL*trees.length,shot=()=>new T.WebGLRenderTarget(w,h,{generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter}),colour=shot(),shape=shot(),scene=new T.Scene(),eye=new T.OrthographicCamera(-1,1,1,-1,.1,80),auto=renderer.autoClear,keep=new T.Color(),alpha=renderer.getClearAlpha();renderer.getClearColor(keep);
  const snap=new T.ShaderMaterial({side:T.DoubleSide,uniforms:{albedoSet:shared.uniforms.albedoSet,mode:{value:0}},
   vertexShader:`attribute vec4 tone,look;attribute float kind;varying vec3 vTone,vUp;varying vec2 vTile;varying float vOpen;flat varying int vLayer,vKind;void main(){vTone=tone.rgb*tone.rgb;vLayer=int(tone.a*255.+.5);vKind=int(kind+.5);vTile=uv;vUp=normal;vOpen=look.z>0.?look.z:1.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
   fragmentShader:`precision highp sampler2DArray;uniform sampler2DArray albedoSet;uniform float mode;varying vec3 vTone,vUp;varying vec2 vTile;varying float vOpen;flat varying int vLayer,vKind;
    void main(){vec4 c=texture(albedoSet,vec3(vTile,float(vLayer)));if(vKind==${KIND.leaf}&&c.a<.36)discard;vec3 n=normalize(vUp);if(vKind!=${KIND.leaf}&&!gl_FrontFacing)n=-n;gl_FragColor=mode<.5?vec4(sqrt(vTone*c.rgb),1.):vec4(n.xy*.5+.5,vOpen,1.);}`});
  renderer.autoClear=false;renderer.setClearColor(0,0);
  trees.forEach((t,row)=>{
   const [x0,y0,z0,x1,y1,z1]=t.m.size,wide=Math.max(-x0,-y0,x1,y1)*1.03,tall=z1*1.015,low=-.25,mesh=new T.Mesh(geometry(T,plants.bin,t.m.near),snap);mesh.frustumCulled=false;scene.add(mesh);t.box=[wide,low,tall];
   Object.assign(eye,{left:-wide/.94,right:wide/.94,bottom:-(tall-low)/2/.94,top:(tall-low)/2/.94});eye.updateProjectionMatrix();eye.up.set(0,0,1);
   for(const [mode,target] of [[0,colour],[1,shape]]){
    snap.uniforms.mode.value=mode;target.scissorTest=true;
    for(let v=0;v<VIEWS;v++){const a=v/VIEWS*TAU;eye.position.set(Math.cos(a)*40,Math.sin(a)*40,(tall+low)/2+3);eye.lookAt(0,0,(tall+low)/2);target.viewport.set(v*CELL,row*CELL,CELL,CELL);target.scissor.set(v*CELL,row*CELL,CELL,CELL);renderer.setRenderTarget(target);renderer.clear();renderer.render(scene,eye)}
   }
   scene.remove(mesh);mesh.geometry.dispose()
  });
  renderer.setRenderTarget(null);renderer.autoClear=auto;renderer.setClearColor(keep,alpha);snap.dispose();
  const total=trees.reduce((s,t)=>s+t.p.count,0),spot=new Float32Array(total*4),look=new Float32Array(total*4),order=[];trees.forEach((t,row)=>{for(let i=0;i<t.p.count;i++)order.push([row,i])});
  order.forEach(([row,i],k)=>{const {spot:s,look:l}=trees[row].p;spot.set(s.subarray(i*4,i*4+4),k*4);look.set([row,l[i*2],l[i*2+1],0],k*4)});
  const g=new T.InstancedBufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute([-1,0,0,1,0,0,1,1,0,-1,1,0],3));g.setIndex([0,1,2,0,2,3]);g.setAttribute('spot',new T.InstancedBufferAttribute(spot,4));g.setAttribute('look',new T.InstancedBufferAttribute(look,4));g.instanceCount=total;
  const rows=trees.length,boxes=trees.map(t=>new T.Vector4(...t.box,0)),bands=trees.map(t=>new T.Vector2(...t.from)),m=new T.ShaderMaterial({fog:true,alphaToCoverage:true,side:T.DoubleSide,defines:{ROWS:rows},uniforms:{...T.UniformsUtils.clone(T.UniformsLib.fog),...shared.uniforms,pictures:{value:colour.texture},shapes:{value:shape.texture},boxes:{value:boxes},bands:{value:bands}},
   vertexShader:`${PLACE_GLSL}
    #include <fog_pars_vertex>
    attribute vec4 spot,look;uniform vec4 boxes[ROWS];uniform vec2 bands[ROWS];uniform vec3 focus;varying vec2 vAt;varying vec3 vLit;varying float vFade,vTurn,vHigh;flat varying vec2 vCell;
    void main(){
     int row=int(look.x+.5);vec4 box=boxes[row];float off_=distance(spot.xy,focus.xy);vFade=smoothstep(bands[row].x,bands[row].y,off_);
     if(vFade<=0.){gl_Position=vec4(2.,2.,2.,1.);return;}
     vec2 to=normalize(cameraPosition.xy-spot.xy),side=vec2(-to.y,to.x);float a=atan(to.y,to.x)-look.y,view=floor(a/6.2831853*${VIEWS}.+.5);
     vTurn=look.y;vCell=vec2(mod(view,${VIEWS}.),float(row));vAt=vec2(position.x*.47+.5,position.y*.94+.03);vHigh=position.y;
     vec3 p=vec3(spot.xy+side*position.x*box.x*spot.w,spot.z+mix(box.y,box.z,position.y)*spot.w);
     vec4 l=texture2D(landLight,landAt(spot.xy));vLit=vec3(l.rg,1.+look.z*.13);
     vec4 mvPosition=viewMatrix*vec4(p,1.);gl_Position=projectionMatrix*mvPosition;
     #include <fog_vertex>
    }`,
   fragmentShader:`uniform sampler2D pictures,shapes;uniform vec3 sunDir,sunLight;varying vec2 vAt;varying vec3 vLit;varying float vFade,vTurn,vHigh;flat varying vec2 vCell;
    #include <fog_pars_fragment>
    const vec3 SKYLIGHT_=vec3(.36,.45,.62),EARTHLIGHT_=vec3(.20,.16,.10);
    void main(){
     vec2 at=(vCell+vAt)/vec2(${VIEWS}.,float(ROWS)),dx=dFdx(vAt)*${CELL}.,dy=dFdy(vAt)*${CELL}.;float lod=clamp(.5*log2(max(dot(dx,dx),dot(dy,dy))),0.,4.5);
     vec4 c=textureLod(pictures,at,lod),s=textureLod(shapes,at,lod);float grain=fract(52.9829189*fract(dot(floor(gl_FragCoord.xy),vec2(.06711056,.00583715))));if(vFade<=1.-grain)discard;
     float a=c.a*(1.+.25*lod);a=(a-.40)/max(fwidth(a),.08)+.5;if(a<=.03)discard;vec3 tone=c.rgb/max(c.a,.02),q=s.rgb/max(s.a,.02);tone*=tone*vLit.z;
     vec2 n=q.xy*2.-1.;float up=sqrt(max(0.,1.-dot(n,n))),co=cos(vTurn),si=sin(vTurn);vec3 N=vec3(n.x*co-n.y*si,n.x*si+n.y*co,up);float open_=q.z*mix(.62,1.,smoothstep(0.,.7,vHigh));
     float face=dot(N,sunDir),sun=max(0.,face*.85+.15)*mix(.18,1.,open_*open_)+max(0.,.35-face*.65)*.16*open_;vec3 eye=normalize(vAirRay);
     vec3 light=sunLight*vLit.y*(sun+.32*open_*pow(max(dot(eye,sunDir),0.),5.))*vec3(1.,.98,.86)*.3183+(SKYLIGHT_*vLit.x*(.55+.45*N.z)+EARTHLIGHT_*vLit.y*.5)*open_*1.1;
     gl_FragColor=vec4(tone*light,min(a,1.));
     #include <fog_fragment>
    }`});
  m.uniforms.fogDensity={value:0};const far=new T.Mesh(g,m);far.frustumCulled=false;far.renderOrder=4;root.add(far)
 }

 // Grass, stubble and flowers around the eye, in patches of 8 x 8 tufts. Every tuft follows from its place in the world alone.
 const lawns=[];
 function lawn(apart,blades,[near,far],height,width){
  const g=new T.InstancedBufferGeometry(),pos=[],cell=[],idx=[],side=apart*8,room=Math.ceil((far*2/side+3)**2),spots=new T.InstancedBufferAttribute(new Float32Array(room*2),2).setUsage(T.DynamicDrawUsage);
  for(let c=0;c<64;c++)for(let b=0;b<blades;b++){const o=pos.length/3;for(let v=0;v<5;v++){pos.push(b,v>>1,v===4?0:v&1?1:-1);cell.push(c%8,c>>3)}idx.push(o,o+1,o+2,o+1,o+3,o+2,o+2,o+3,o+4)}
  g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setAttribute('cell',new T.Float32BufferAttribute(cell,2));g.setAttribute('plot',spots);g.setIndex(idx);g.instanceCount=0;
  const m=new T.MeshStandardMaterial({side:T.DoubleSide,roughness:.9});
  m.onBeforeCompile=s=>{
   Object.assign(s.uniforms,shared.uniforms);
   s.vertexShader=`${PLACE_GLSL}#define APART ${apart.toFixed(3)}\nattribute vec2 cell,plot;uniform vec3 focus;uniform float clock;varying vec3 vPaint,vSky;varying float vHigh,vHill,vTree;
    vec4 dice(vec2 p){vec4 q=fract(vec4(p.xyxy)*vec4(.1031,.1030,.0973,.1099));q+=dot(q,q.wzxy+33.33);return fract((q.xxyz+q.yzzw)*q.zywx);}
    `+s.vertexShader.replace('#include <beginnormal_vertex>',`
    vec2 grid=cell+plot;vec4 r=dice(grid+4096.),q=dice(grid+4096.+37.*(position.x+1.));vec2 at=(grid+r.xy)*APART;
    vec4 cover=texture2D(landCover,landAt(at)),tint=texture2D(landTint,landAt(at)),light=texture2D(landLight,landAt(at));float edge=cover.a*32.-16.,off_=distance(at,focus.xy);
    float stubble=smoothstep(.5,.8,cover.g),green=clamp((tint.g-tint.r)*9.+.62,0.,1.),wild=wild_(at),steep=1.-landUp(at).z;
    float tall=mix(mix(.20,.62,wild),.34,green*.6)*(1.-.5*cover.b);tall=mix(tall,.13,stubble);tall*=mix(.55,1.45,q.x)*smoothstep(.05,1.1,edge)*(1.-smoothstep(.15,.42,cover.r*(1.-.4*wild)))*(1.-smoothstep(.22,.4,steep));
    if(max(abs(at.x),abs(at.y))>2040.||r.w<cover.b*.6)tall=0.;
    float show=(1.-smoothstep(${(far*.72).toFixed(1)},${far.toFixed(1)},off_))*${near?`smoothstep(${(near*.6).toFixed(1)},${near.toFixed(1)},off_)`:'1.'};tall*=show*${height.toFixed(2)};
    float ang=q.y*6.2831853,lean=(.18+.5*q.z)*(1.-stubble*.7),v=position.y*.5,wide=${width.toFixed(4)}*mix(1.,.62,stubble)*(1.-v*.55)*position.z*(1.+off_*.045);vec2 dir=vec2(cos(ang),sin(ang)),foot=at+(q.zw-.5)*APART*.95;
    float gust=.5+.5*sin(clock*.8+dot(at,vec2(.11,.07)))+.35*sin(clock*2.9+q.x*9.+dot(at,vec2(.6,.4)));vec2 bow=dir*lean*v*v+vec2(.8,.45)*gust*.26*v*v*(1.-stubble*.8);
    vec3 shaped=vec3(foot+bow*tall+vec2(-dir.y,dir.x)*wide,landZ(foot)-.02+tall*v*(1.-.25*dot(bow,bow)));
    // Poppies and yellow flowers among the taller grass.
    float bloom=step(.985,q.w)*step(.3,wild)*(1.-stubble)*step(3.,position.y*2.);
    vHigh=v;vHill=light.g;vTree=light.b;vSky=SKYLIGHT*light.r;vPaint=tint.rgb*mix(vec3(1.),mix(vec3(1.16,1.08,.80),vec3(.86,1.02,.70),green),.7)*(.72+.56*q.x);vPaint=mix(vPaint,r.z>.45?vec3(.62,.035,.02):vec3(.75,.55,.05),bloom);if(tall<.015)shaped=vec3(0.,0.,-900.);
    vec3 objectNormal=normalize(landUp(at)+vec3(-dir.y,dir.x,0.)*position.z*.35+vec3(dir,0.)*.25);`).replace('#include <begin_vertex>','vec3 transformed=shaped;')
    .replace('void main() {',`float mixed_(vec2 p){vec2 i=floor(p),f=p-i;f=f*f*(3.-2.*f);return mix(mix(dice(i).x,dice(i+vec2(1.,0.)).x,f.x),mix(dice(i+vec2(0.,1.)).x,dice(i+1.).x,f.x),f.y);}
    float wild_(vec2 p){return smoothstep(.35,.75,mixed_(p*.045+512.)*.6+mixed_(p*.31+512.)*.4);}
    void main() {`);
   s.fragmentShader='varying vec3 vPaint,vSky;varying float vHigh,vHill,vTree;\n#define SUN_FAR vTree\n#define SUN_GRAZE vHill\n#define SUN_FACES\nfloat sunHere=0.;\n'+s.fragmentShader.replace('#include <map_fragment>','diffuseColor.rgb=vPaint*mix(.42,1.12,vHigh);').replace('#include <normal_fragment_begin>','vec3 normal=normalize(vNormal),nonPerturbedNormal=normal;float faceDirection=1.;')
    .replace('#include <lights_fragment_maps>',`#include <lights_fragment_maps>
     irradiance=(vSky*1.05+EARTH*vHill)*PI*mix(.45,1.,vHigh);iblIrradiance=vec3(0.);vec3 L=directionalLights[0].direction;
     reflectedLight.directDiffuse+=directionalLights[0].color*sunHere*vHill*vHigh*(.22+.9*pow(max(dot(-geometryViewDir,L),0.),4.))*diffuseColor.rgb*RECIPROCAL_PI;`).replace('void main() {','const vec3 EARTH=vec3(.20,.16,.10);\nvoid main() {')
  };
  m.customProgramCacheKey=()=>'lawn'+[apart,near,far].join();const o=new T.Mesh(g,m);o.frustumCulled=false;o.receiveShadow=true;o.renderOrder=near?3:1;root.add(o);
  lawns.push((x,y,sees)=>{
   let n=0;const i0=Math.floor((x-far)/side),i1=Math.floor((x+far)/side),j0=Math.floor((y-far)/side),j1=Math.floor((y+far)/side),r=side*.71+.8;
   if(sees)for(let j=j0;j<=j1;j++)for(let i=i0;i<=i1;i++){const u=(i+.5)*side,v=(j+.5)*side,d=Math.hypot(u-x,v-y);if(d>far+side*.71||d<near*.6-side*.71||land.inside(u,v,-side)||!sees(u,v,land.bare(u,v)+.3,r))continue;spots.setXY(n++,i*8,j*8)}
   o.visible=n>0;g.instanceCount=n;if(n){spots.clearUpdateRanges?.();spots.addUpdateRange?.(0,n*2);spots.needsUpdate=true}
  })
 }
 if(fine){lawn(.27,7,[0,25],1,.0052);lawn(.62,6,[25,72],1.12,.010)}else lawn(.5,5,[0,24],1,.009);

 // Farms, walls, signs and poles.
 for(const [name,list_] of Object.entries(land.props)){
  const a=country.assets[name];if(!a)continue;const count=list_.length/7,big=Math.hypot(a.size[3]-a.size[0],a.size[4]-a.size[1],a.size[5]-a.size[2]),mats=new Float32Array(count*16),tints=new Float32Array(count*4),o=new T.Object3D();
  for(let i=0;i<count;i++){
   const [x,y,z,yaw,sx,sz,pitch]=list_.subarray(i*7,i*7+7);o.position.set(x,y,z);o.rotation.set(0,-pitch,yaw,'ZYX');o.scale.set(sx,1,sz);o.updateMatrix();o.matrix.toArray(mats,i*16);
   const r=Math.abs(Math.sin(x*12.9898+y*78.233)*43758.5453)%1,k=[[.24,.30,.20],[.34,.17,.10],[.20,.26,.30],[.46,.34,.20],[.52,.47,.38],[.30,.32,.25]][Math.floor(r*6)];tints.set([...k,0],i*4)
  }
  const near=(big>8?95:big>2.5?48:30)*reach,far=Math.min(4200,Math.max(near*1.6,big/.0042*reach)),fade=near*1.2;
  const layer=(mesh,[p,q,r,s],shadow,step)=>{const draw=make(geometry(T,country.bin,mesh),surface(T,shared,['PLACED','BANDS'],{band:new T.Vector4(p,q,r,s)}),shadow,depth,a.size,p<0?0:1);
   job(step,(x,y)=>{let n=0;for(let i=0;i<count;i++){const d=Math.hypot(mats[i*16+12]-x,mats[i*16+13]-y);if(d<s+step&&d>p-step)list[n++]=i}draw.list(n,(m,t)=>{for(let j=0;j<n;j++){const i=list[j];m.set(mats.subarray(i*16,i*16+16),j*16);t.set(tints.subarray(i*4,i*4+4),j*4)}})})};
  layer(a.near,[-1,-1,near,fade],big>8?3:2,8);layer(a.far||a.near,[near,fade,far*.85,far],big>8?3:0,14)
 }
 // Wires from pole to pole, never thinner than a pixel but paler instead.
 if(country.assets.palo){
  const {wires}=country.assets.palo,list_=land.props.palo,pos=[],nxt=[],side=[],idx=[],at=(i,[u,v,w])=>{const [x,y,z,yaw]=list_.subarray(i*7,i*7+4);return [x+u*Math.cos(yaw)-v*Math.sin(yaw),y+u*Math.sin(yaw)+v*Math.cos(yaw),z+w]};
  for(const chain of land.meta.wires)for(let i=1;i<chain.length;i++)for(const w of wires){
   let a=at(chain[i-1],w),b=at(chain[i],w);const span=Math.hypot(b[0]-a[0],b[1]-a[1]);let start=pos.length/3;const p=t=>[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,a[2]+(b[2]-a[2])*t-span*.085*t*(1-t)];
   for(let k=0;k<=9;k++){const q=p(k/9),r=p(k/9+.01);for(const s of [-1,1]){pos.push(...q);nxt.push(...r);side.push(s)}if(k){const o=start+k*2;idx.push(o-2,o-1,o,o-1,o+1,o)}}
  }
  const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setAttribute('nxt',new T.Float32BufferAttribute(nxt,3));g.setAttribute('side',new T.Float32BufferAttribute(side,1));g.setIndex(idx);
  const m=new T.ShaderMaterial({fog:true,transparent:true,depthWrite:false,side:T.DoubleSide,uniforms:{...T.UniformsUtils.clone(T.UniformsLib.fog),lines:{value:900}},vertexShader:`#include <fog_pars_vertex>
   attribute vec3 nxt;attribute float side;uniform float lines;varying float vThin;void main(){vec4 mvPosition=viewMatrix*vec4(position,1.),b=viewMatrix*vec4(nxt,1.);float px=max(.1,-mvPosition.z)*2./(projectionMatrix[1][1]*lines),w=max(.011,px*.62);vThin=.011/w;vec3 t=normalize(b.xyz-mvPosition.xyz);mvPosition.xyz+=normalize(cross(t,mvPosition.xyz))*side*w;gl_Position=projectionMatrix*mvPosition;
   #include <fog_vertex>
   }`,fragmentShader:`#include <fog_pars_fragment>
   varying float vThin;void main(){gl_FragColor=vec4(.02,.02,.022,min(1.,vThin*1.3));
   #include <fog_fragment>
   }`});const o=new T.Mesh(g,m);o.frustumCulled=false;o.renderOrder=3;root.add(o)
 }
 let next=0;
 return {root,jobs,
  // Work through stale jobs a few at a time; all of them when the eye has jumped.
  update(camera,all=false){
   const {x,y}=camera.position;let budget=all?1e9:5;
   for(let k=0;k<jobs.length&&budget>0;k++){const j=jobs[next=(next+1)%jobs.length],d=Math.hypot(j.x-x,j.y-y);if(d>j.step*.55||all&&d>.1){j.run(x,y);j.x=x;j.y=y;budget--}}
  },
  // Leave out what this camera does not see.
  look(camera,grass=true){const sees=see(camera),e=camera.matrixWorld.elements;for(const v of versions)v.look(sees);for(const l of lawns)l(e[12],e[13],grass&&sees)}
 }
}
