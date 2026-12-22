// What flies off in a crash: glass crumbs, lamp shards, plastic and paint that stay on the road, sparks, dust and steam.
// Everything is driven by the energy crash.mjs reports, so a tap leaves nothing and a wreck leaves a mess.
const BITS=900,SPARKS=420,PUFFS=170,G=9.81;
const clamp=(v,a,b)=>Math.min(b,Math.max(a,v)),{random,cos,sin,PI,min,max,hypot}=Math,spread=v=>(random()-.5)*2*v;
const GLASS=[.62,.76,.71],CLEAR=[.82,.86,.88],AMBER=[.85,.36,.03],RED=[.55,.02,.02],PLASTIC=[.05,.05,.052];

const SPARK_VERTEX=`attribute vec3 head,tail;attribute float heat;uniform vec2 px;varying float glow,across;
void main(){vec4 a=projectionMatrix*viewMatrix*vec4(head,1.),b=projectionMatrix*viewMatrix*vec4(tail,1.);vec2 d=(a.xy/a.w-b.xy/b.w)/px;d=length(d)>.01?normalize(d):vec2(1.,0.);
 float wide=max(1.3,.008*projectionMatrix[1][1]/a.w/px.y);gl_Position=mix(b,a,position.x);gl_Position.xy+=vec2(-d.y,d.x)*position.y*wide*px*gl_Position.w*step(.001,heat);glow=heat*(.25+.75*position.x);across=position.y;}`;
const SPARK_FRAGMENT=`varying float glow,across;void main(){float k=glow*(1.-across*across);gl_FragColor=vec4(mix(vec3(1.,.28,.04),vec3(1.,.86,.55),glow)*k*3.2,1.);}`;
const PUFF_VERTEX=`attribute vec4 spot,tone;attribute vec3 way;varying vec2 st;varying vec4 shade;varying vec3 own;varying float up,far;
void main(){vec4 p=viewMatrix*vec4(spot.xyz,1.);float c=cos(way.y),s=sin(way.y);vec2 q=mat2(c,s,-s,c)*position.xy;p.xy+=position.xy*spot.w;st=q;shade=tone;own=vec3(way.x,way.x*1.7,0.);far=-p.z;
 up=spot.z+dot(vec2(viewMatrix[2][1],0.),vec2(position.y*spot.w,0.))-way.z;gl_Position=projectionMatrix*p;}`;
const PUFF_FRAGMENT=`varying vec2 st;varying vec4 shade;varying vec3 own;varying float up,far;
float hash(vec2 p){return fract(sin(dot(p,vec2(41.3,289.1)))*43758.5);}
float noise(vec2 p){vec2 i=floor(p),f=p-i;f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1.,0.)),f.x),mix(hash(i+vec2(0.,1.)),hash(i+vec2(1.,1.)),f.x),f.y);}
void main(){float r=length(st),n=noise(st*2.1+own.xy)*.5+noise(st*4.7+own.yx)*.3+noise(st*9.+own.xy)*.2,a=smoothstep(1.,.15,r+(n-.5)*.9);
 a*=shade.a*(.45+.8*n)*smoothstep(0.,.35,up)*smoothstep(.35,1.6,far);if(a<.003)discard;gl_FragColor=vec4(shade.rgb*(.8+.35*n+.12*st.y),a);
 #include <colorspace_fragment>
}`;

export function debris({T,world,envMap}){
 const dynamic=(array,size)=>new T.InstancedBufferAttribute(array,size).setUsage(T.DynamicDrawUsage);
 // One crooked wedge, scaled and tumbled into every shard there is.
 const wedge=new T.BufferGeometry(),c=[[-.5,-.4,-.5],[.55,-.3,-.5],[.05,.6,-.5],[-.35,-.3,.5],[.45,-.2,.4],[0,.4,.5]],faces=[[0,2,1],[3,4,5],[0,1,4],[0,4,3],[1,2,5],[1,5,4],[2,0,3],[2,3,5]];
 wedge.setAttribute('position',new T.BufferAttribute(new Float32Array(faces.flat().flatMap(i=>c[i])),3));wedge.computeVertexNormals();
 const bits=new T.InstancedMesh(wedge,new T.MeshStandardMaterial({roughness:.22,metalness:.05,envMap,envMapIntensity:1.1}),BITS);
 bits.count=0;bits.frustumCulled=false;bits.receiveShadow=true;bits.instanceMatrix.setUsage(T.DynamicDrawUsage);world.add(bits);
 const flying=[],place=new T.Matrix4(),at=new T.Vector3(),turn=new T.Quaternion(),size=new T.Vector3(),euler=new T.Euler(),color=new T.Color(),slope={};let next=0,barrier=null;
 function shard(x,y,z,vx,vy,vz,tint,l,w,h){
  const i=next++%BITS,old=flying.findIndex(b=>b.i===i);if(old>=0)flying.splice(old,1);
  bits.count=min(BITS,next);bits.setColorAt(i,color.setRGB(...tint));if(bits.instanceColor)bits.instanceColor.needsUpdate=true;
  flying.push({i,barrier,x,y,z,vx,vy,vz,l,w,h,a:random()*6,b:random()*6,c:random()*6,s:spread(22),t:spread(18)})
 }
 // Sparks: glowing streaks, always at least a pixel wide.
 const quad=(cx,geo=new T.InstancedBufferGeometry())=>{geo.setAttribute('position',new T.BufferAttribute(new Float32Array(cx?[0,-1,0,1,-1,0,1,1,0,0,1,0]:[-1,-1,0,1,-1,0,1,1,0,-1,1,0]),3));geo.setIndex([0,1,2,0,2,3]);return geo};
 const head=dynamic(new Float32Array(SPARKS*3),3),tail=dynamic(new Float32Array(SPARKS*3),3),heat=dynamic(new Float32Array(SPARKS),1),streak=quad(true).setAttribute('head',head).setAttribute('tail',tail).setAttribute('heat',heat),px={value:new T.Vector2()};
 const sparks=new T.Mesh(streak,new T.ShaderMaterial({uniforms:{px},vertexShader:SPARK_VERTEX,fragmentShader:SPARK_FRAGMENT,transparent:true,blending:T.AdditiveBlending,depthWrite:false,side:T.DoubleSide}));
 sparks.frustumCulled=false;sparks.visible=false;sparks.renderOrder=8;world.add(sparks);let live=[];
 // Dust and steam: soft puffs that grow, drift and thin out.
 const spot=dynamic(new Float32Array(PUFFS*4),4),tone=dynamic(new Float32Array(PUFFS*4),4),way=dynamic(new Float32Array(PUFFS*3),3),cloud=quad(false).setAttribute('spot',spot).setAttribute('tone',tone).setAttribute('way',way);
 const smoke=new T.Mesh(cloud,new T.ShaderMaterial({vertexShader:PUFF_VERTEX,fragmentShader:PUFF_FRAGMENT,transparent:true,depthWrite:false}));smoke.frustumCulled=false;smoke.visible=false;smoke.renderOrder=7;world.add(smoke);let puffs=[];
 function puff(x,y,z,vx,vy,vz,tint,alpha,from,to,life,ground){if(puffs.length>=PUFFS)puffs.shift();puffs.push({x,y,z,vx,vy,vz,tint,alpha,from,to,life,ground,age:0,seed:random()*90,r:random()*6,s:spread(.5)})}
 const known=new WeakMap();

 // body: {x,y,a,h,vx,vy,shell,paint,steam}. panes: damage to its glass from dents.mjs.
 // Returns true when a window went.
 function shed(body,panes,dt){
  const {shell,x,y,a,h}=body,k=cos(a),n=sin(a),{nose,tail,side}=shell.ring.box,world=(lx,ly)=>[x+k*lx-n*ly,y+n*lx+k*ly];let past=known.get(shell),broke=false;
  if(!past||shell.crush<past.crush-.05)known.set(shell,past={panes:[0,0,0,0],lamps:[0,0,0,0],crush:0,steam:0,owe:0});past.crush=shell.crush;
  const hit=shell.hit;barrier=hit&&{x:hit.x,y:hit.y,nx:hit.nx,ny:hit.ny};   // whatever was hit also stops the bits
  if(hit&&shell.work>400){   // metal folding: plastic, paint and dust
   const power=min(1,shell.work/26000),low=h+.3;
   for(let i=min(34,shell.work/800);i>random();i--){
    const paint=random()<.45,s=paint?.01+random()*.03:.025+random()*random()*.15,out=1+4*random()*power+hit.speed*.18;
    shard(hit.x+spread(.4),hit.y+spread(.4),low+random()*.5,body.vx*.3+hit.nx*out*.6+spread(2.4),body.vy*.3+hit.ny*out*.6+spread(2.4),random()*2.6+power*1.6,paint?body.paint:PLASTIC,s,s*(.4+random()*.5),paint?.0012:.003+random()*.004)
   }
   for(let i=power*2.4;i>random();i--)puff(hit.x+spread(.5),hit.y+spread(.5),low+random()*.5,body.vx*.15+spread(1.6),body.vy*.15+spread(1.6),.3+random()*.5,[.52,.49,.45],.26*(.4+power),.25,1.1+random(),1+random()*1.1,h)
  }
  if(hit&&hit.slide>1.8&&shell.rub>60)for(let i=min(34,shell.rub/dt/6000);i>random();i--){   // steel dragged along stone
   const v=hit.slide*(.1+random()*.65),tx=-hit.ny,ty=hit.nx,s=Math.sign(body.vx*tx+body.vy*ty)||1;if(live.length<SPARKS)live.push({x:hit.x,y:hit.y,z:h+.35+random()*.35,vx:tx*s*v+hit.nx*random()*4+spread(1.3),vy:ty*s*v+hit.ny*random()*4+spread(1.3),vz:spread(2.2)+1.7,life:.2+random()*.55,age:0})
  }
  // Lamps burst as their corner folds, windows as their frame bends.
  [[1,1],[1,-1],[-1,1],[-1,-1]].forEach(([f,s],i)=>{
   if(past.lamps[i]||shell.worst((px,py)=>(f>0?px>nose-.35:px<.35-tail)&&py*s>.25)<.13)return;past.lamps[i]=1;
   for(let j=0;j<34;j++){const [px,py]=world(f>0?nose-.1:.1-tail,s*(side*.35+random()*side*.5)),amber=random()<.22,l=.008+random()*random()*.05;shard(px,py,h+.55+random()*.15,body.vx*.7+k*f*random()*3+spread(1.4),body.vy*.7+n*f*random()*3+spread(1.4),random()*2,amber?AMBER:f>0?CLEAR:RED,l,l*.6,.003)}
  });
  panes.forEach((v,i)=>{
   if(!i||past.panes[i]||v<=.5)return;past.panes[i]=1;broke=true;
   for(let j=0;j<120;j++){
    const [px,py]=i===3?world(-tail*.62+spread(.2),spread(side*.7)):world(spread(1)-.25,(i===1?1:-1)*side*.86),s=.006+random()*.007,out=i===3?-1.2*random():0,o=i===3?0:(i===1?1:-1)*random()*1.6;
    shard(px,py,h+.95+random()*.35,body.vx*.85+k*out-n*o+spread(.7),body.vy*.85+n*out+k*o+spread(.7),random()*.9,GLASS,s,s*.9,s*.8)
   }
  });
  // A torn radiator boils off its coolant.
  const steam=body.steam??(shell.worst((px,py)=>px>nose-.3&&Math.abs(py)<.45)>.3?Math.exp(-(past.steam+=dt)/28):0);
  if(steam>.04){past.owe+=dt*steam*15;while(past.owe>1){past.owe--;const [px,py]=world(nose-.75+spread(.25),spread(.45)),w=.86+.12*random();puff(px,py,h+.92,body.vx*.55+spread(.3)+.25,body.vy*.55+spread(.3)+.15,.8+random()*.7,[w,w,w],.13+.12*steam,.14,1+random()*.9,2+random()*1.7,h)}}
  return broke
 }
 // Move it all. ground: height(x,y,top,slope). Returns true while something is in the air.
 function run(dt,ground,w,h){
  const busy=flying.length||live.length||puffs.length;px.value.set(2/w,2/h);if(!dt)return busy>0
  for(let j=flying.length-1;j>=0;j--){
   const b=flying[j];b.vz-=G*dt;b.x+=b.vx*dt;b.y+=b.vy*dt;b.z+=b.vz*dt;b.a+=b.s*dt;b.b+=b.t*dt;
   const w=b.barrier,past=w&&(b.x-w.x)*w.nx+(b.y-w.y)*w.ny;if(past<0){const v=b.vx*w.nx+b.vy*w.ny;b.x-=past*w.nx;b.y-=past*w.ny;if(v<0){b.vx-=1.35*v*w.nx;b.vy-=1.35*v*w.ny}}
   const floor=ground.height(b.x,b.y,b.z+.4,slope)+b.h*.5+.002;
   if(b.z<floor){b.z=floor;const fast=-b.vz;b.vz=fast>.7?fast*(.2+random()*.15):0;b.vx*=.62;b.vy*=.62;b.s*=.5;b.t*=.5;if(!b.vz&&hypot(b.vx,b.vy)<.25){b.a=b.b=0;b.done=true}}
   place.compose(at.set(b.x,b.y,b.z),turn.setFromEuler(euler.set(b.a,b.b,b.c)),size.set(b.l,b.w,b.h));bits.setMatrixAt(b.i,place);if(b.done||b.z<-60)flying.splice(j,1);bits.instanceMatrix.needsUpdate=true
  }
  live=live.filter(s=>(s.age+=dt)<s.life);
  live.forEach((s,i)=>{s.vz-=G*dt;s.x+=s.vx*dt;s.y+=s.vy*dt;s.z+=s.vz*dt;if(s.vz<0){const f=ground.height(s.x,s.y,s.z+.3,slope);if(s.z<f+.01){s.z=f+.01;s.vz*=-.45}}head.setXYZ(i,s.x,s.y,s.z);tail.setXYZ(i,s.x-s.vx*.018,s.y-s.vy*.018,s.z-s.vz*.018);heat.setX(i,(1-s.age/s.life)**.7)});
  streak.instanceCount=live.length;sparks.visible=live.length>0;head.needsUpdate=tail.needsUpdate=heat.needsUpdate=true;
  puffs=puffs.filter(p=>(p.age+=dt)<p.life);
  puffs.forEach((p,i)=>{const f=p.age/p.life,drag=Math.exp(-dt*1.6);p.vx*=drag;p.vy*=drag;p.vz*=Math.exp(-dt*.5);p.x+=p.vx*dt;p.y+=p.vy*dt;p.z+=p.vz*dt;spot.setXYZW(i,p.x,p.y,p.z,p.from+(p.to-p.from)*Math.sqrt(f));tone.setXYZW(i,...p.tint,p.alpha*min(1,f*9)*(1-f)**1.4);way.setXYZ(i,p.seed,p.r+p.s*p.age,p.ground)});
  cloud.instanceCount=puffs.length;smoke.visible=puffs.length>0;spot.needsUpdate=tone.needsUpdate=way.needsUpdate=true;return busy>0
 }
 return {shed,run}
}
