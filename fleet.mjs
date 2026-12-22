// Draws the traffic: every model instanced in three levels of detail, with turning wheels, working lamps and
// see-through glass up close, plus the sounds the drivers make.
import {surface} from './surface.mjs?v=20';
import {loadBin} from './town.mjs?v=15';
import {get} from './files.mjs?v=1'
import {bentWheel} from './crash.mjs?v=3'
import {heardAt} from './crunch.mjs?v=2'
const PER=[6,48,110],SHIRTS=[[.62,.60,.55],[.05,.12,.26],[.45,.06,.05],[.75,.52,.16],[.10,.24,.15],[.55,.70,.78],[.03,.03,.035]],clamp=(v,a,b)=>Math.min(b,Math.max(a,v)),linear=v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4;

// Expand packed vertices (16-bit positions, palette index) into the attributes of the town's surface.
function unpack(T,bin,m,step,palette){
 const g=new T.BufferGeometry(),q=new Int16Array(bin,m.p,m.n*4),f=new Int8Array(bin,m.q,m.n*4),pos=new Float32Array(m.n*3),tone=new Uint8Array(m.n*4),look=new Uint8Array(m.n*4),facing=new Int8Array(m.n*4);
 for(let i=0;i<m.n;i++){
  const c=palette[f[i*4+3]];for(let k=0;k<3;k++){pos[i*3+k]=q[i*4+k]*step;tone[i*4+k]=Math.round(Math.sqrt(c[k])*255);facing[i*4+k]=f[i*4+k]}
  look[i*4]=c[3]*255;look[i*4+1]=c[4]*255;facing[i*4+3]=c[5]
 }
 const both=new T.InterleavedBuffer(facing,4);g.setAttribute('position',new T.BufferAttribute(pos,3));g.setAttribute('uv',new T.BufferAttribute(new Float32Array(m.n*2),2));g.setAttribute('tone',new T.BufferAttribute(tone,4,true));g.setAttribute('look',new T.BufferAttribute(look,4,true));
 g.setAttribute('normal',new T.InterleavedBufferAttribute(both,3,0,true));g.setAttribute('kind',new T.InterleavedBufferAttribute(both,1,3,false));
 g.setIndex(new T.BufferAttribute(m.n>65535?new Uint32Array(bin,m.x,m.i):new Uint16Array(bin,m.x,m.i),1));return g
}

export async function loadFleet({T,url,town,world,fine,dents}){
 const [meta,far,near]=await Promise.all([get(url('traffic.json')).then(r=>r.json()),loadBin(url('traffic.bin')),fine&&loadBin(url('traffic_near.bin'))]);
 const shared=town.shared,flags=['PLACED','SIGNALS'],paint=surface(T,shared,flags,{},dents),clear=surface(T,shared,[...flags,'CLEAR'],{},dents),glass=surface(T,shared,[...flags,'GLASS'],{transparent:true,opacity:.3,depthWrite:false},dents),shade=dents.shadow(),group=new T.Group();world.add(group);
 for(const m of [paint,clear,glass])m.envMap=shared.sky
 const models=meta.cars.map(kind=>{
  const colours=kind.colors.map(c=>[1,3,5].map(i=>linear(parseInt(c.slice(i,i+2),16)/255))),lods=[0,1,2].map(l=>{
   if(l===0&&!near)return null
   const bin=l?far:near,make=(m,part,material,shadow)=>{
    const o=new T.InstancedMesh(part,material,PER[l]*(m===kind.wheel[l]?kind.wheels.length:1)),n=o.count;
    part.setAttribute('tint',new T.InstancedBufferAttribute(new Float32Array(n*4),4).setUsage(T.DynamicDrawUsage));part.setAttribute('signals',new T.InstancedBufferAttribute(new Float32Array(n*4),4).setUsage(T.DynamicDrawUsage));
    if(m!==kind.wheel[l]){part.setAttribute('wreck',new T.InstancedBufferAttribute(new Float32Array(n*4),4).setUsage(T.DynamicDrawUsage));o.customDepthMaterial=shade}
    o.instanceMatrix.setUsage(T.DynamicDrawUsage);o.frustumCulled=false;o.castShadow=shadow;o.receiveShadow=true;o.count=0;o.visible=false;group.add(o);return o
   };
   const body=unpack(T,bin,kind.body[l],meta.step,meta.palette),parts=[make(kind.body[l],body,l?paint:clear,true)];
   if(!l){const pane=new T.BufferGeometry();for(const k in body.attributes)pane.setAttribute(k,body.attributes[k]);pane.setIndex(body.index);pane.setDrawRange(kind.body[0].g,Infinity);body.setDrawRange(0,kind.body[0].g);const o=make(kind.body[0],pane,glass,false);o.renderOrder=2;parts.push(o)}
   return {parts,wheels:make(kind.wheel[l],unpack(T,bin,kind.wheel[l],meta.step,meta.palette),paint,l<2)}
  });
  return {kind,colours,lods}
 });
 const people=meta.people.map(set=>[0,1].map(l=>{const o=new T.InstancedMesh(unpack(T,far,set[l],meta.step,meta.palette),paint,24);for(const [name,n] of [['tint',4],['signals',4]])o.geometry.setAttribute(name,new T.InstancedBufferAttribute(new Float32Array(24*n),n).setUsage(T.DynamicDrawUsage));o.instanceMatrix.setUsage(T.DynamicDrawUsage);o.frustumCulled=false;o.castShadow=o.receiveShadow=true;o.count=0;o.visible=false;group.add(o);return o}));
 const by=new Map(models.map(m=>[m.kind,m])),frustum=new T.Frustum(),view=new T.Matrix4(),ball=new T.Sphere(new T.Vector3(),3.4),frame=new T.Matrix4(),hub=new T.Matrix4(),spot=new T.Matrix4(),place=new T.Vector3(),turn=new T.Quaternion(),one=new T.Vector3(1,1,1),euler=new T.Euler();
 // Show the cars that matter from here. Returns whether any shadow on screen moved.
 function draw(cars,camera,clock){
  frustum.setFromProjectionMatrix(view.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse.copy(camera.matrixWorld).invert()));
  for(const m of models)for(const l of m.lods)if(l){for(const p of l.parts)p.count=0;l.wheels.count=0}
  for(const p of people)for(const o of p)o.count=0
  const e=camera.position;let busy=false;
  for(const c of cars){c.far=Math.hypot(c.x-e.x,c.y-e.y);ball.center.set(c.x,c.y,c.z+.9);c.shown=c.far<34||c.far<240&&frustum.intersectsSphere(ball)}
  const order=cars.filter(c=>c.shown).sort((a,b)=>a.far-b.far);let detailed=0;
  for(const c of order){
   const m=by.get(c.kind);let l=c.far<13&&detailed<7&&m.lods[0]?0:c.far<(fine?42:20)?1:2;let set=m.lods[l];while(set.parts[0].count>=PER[l]){if(++l>2)break;set=m.lods[l]}if(l>2)continue
   if(!l)detailed++;busy||=c.far<40&&(c.v>.05||c.vx||c.vy)
   turn.setFromEuler(euler.set(c.roll,-c.pitch+c.dive,c.a,'ZYX'));frame.compose(place.set(c.x,c.y,c.z),turn,one);
   const [nose,tail,side,height]=c.kind.box,slot=dents.slot(c.shell,height),wreck=[slot?slot+height/10:0,nose,-tail,side];
   const blink=c.blink&&clock%.7<.38,colour=m.colours[c.colour%m.colours.length],on=c.parked?0:1,put=(o,matrix,lift=0)=>{const i=o.count++;matrix.toArray(o.instanceMatrix.array,i*16);const {tint,signals}=o.geometry.attributes;tint.setXYZW(i,...colour,lift);signals.setXYZW(i,on&&c.brake?1:0,blink&&c.blink&1?1:0,blink&&c.blink&2?1:0,on*(c.flash>.1?1.6:.3));o.geometry.attributes.wreck?.setXYZW(i,...wreck)};
   if(set.parts[1]){put(set.parts[0],frame);const o=set.parts[1];frame.toArray(o.instanceMatrix.array,(o.count++)*16);const {tint,signals}=o.geometry.attributes;tint.setXYZW(o.count-1,...colour,0);signals.setXYZW(o.count-1,0,0,0,0);o.geometry.attributes.wreck.setXYZW(o.count-1,...wreck)}else put(set.parts[0],frame)
   // Somebody at the wheel, wherever the glass is clear or there is no roof.
   if(!c.parked&&(!l||c.kind.id==='rondine'&&l===1)){
    const o=people[c.person%2][l],[x,y,z,s]=c.kind.seat;if(o.count<24){hub.compose(place.set(x,y,z),turn.identity(),one).scale(place.set(s,s,s));const i=o.count++;spot.multiplyMatrices(frame,hub).toArray(o.instanceMatrix.array,i*16);o.geometry.attributes.tint.setXYZW(i,...SHIRTS[c.person%SHIRTS.length],z)}
   }
   for(const w of c.kind.wheels){
    // A bent wheel leans in and points its own way.
    place.set(w.x,w.y,w.r);const bent=slot?bentWheel(c.shell,w.x,w.y):0;if(slot){dents.shift(c.shell,height,place);place.z=w.r;place.y-=Math.sign(w.y)*bent*.08}
    turn.setFromEuler(euler.set(-bent*.5*Math.sign(w.y)*(w.y<0?-1:1),c.spin/w.r*(w.y<0?-1:1),(w.steer?c.steer:0)+(w.y<0?Math.PI:0)+Math.sign(w.y)*bent*.35,'ZYX'));hub.compose(place,turn,one);const s=w.r/c.kind.wheels[0].r;hub.scale(place.set(s,w.w,s));put(set.wheels,spot.multiplyMatrices(frame,hub),w.r)
   }
  }
  for(const m of models)for(const l of m.lods)if(l)for(const o of [...l.parts,l.wheels])flush(o)
  for(const p of people)for(const o of p)flush(o)
  return busy
 }
 function flush(o){o.visible=o.count>0;if(o.count){o.instanceMatrix.needsUpdate=true;const {wreck}=o.geometry.attributes;if(wreck)wreck.needsUpdate=true;o.geometry.attributes.tint.needsUpdate=true;o.geometry.attributes.signals.needsUpdate=true}}
 return {kinds:meta.cars,draw}
}

// Horns, bells and wings, made from oscillators and noise.
export function townSounds(car){
 let ctx,out,noise;
 const pan=(x,y)=>heardAt(ctx,out,car,x,y);
 function tone(target,freq,type,t,length,level,attack=.012,release=.06){const o=ctx.createOscillator(),g=ctx.createGain();o.type=type;o.frequency.value=freq;g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(level,t+attack);g.gain.setValueAtTime(level,t+Math.max(attack,length-release));g.gain.exponentialRampToValueAtTime(1e-4,t+length+release);o.connect(g).connect(target);o.start(t);o.stop(t+length+release+.05)}
 function horn(x,y,pitch=1,long=false,own=false){
  if(!ctx)return;const [p,near]=own?[out,.55]:pan(x,y),f=ctx.createBiquadFilter();f.type='bandpass';f.frequency.value=1250*pitch;f.Q.value=.7;f.connect(p);
  const beeps=long?[[0,.75]]:[[0,.13],[.2,.22]];for(const [at,len] of beeps)for(const k of [1,1.26])tone(f,(own?330:405)*pitch*k,'sawtooth',ctx.currentTime+at,len,.2*near)
 }
 function bell(x,y,z,strikes){
  if(!ctx)return;const [p,near]=pan(x,y);for(let i=0;i<strikes;i++)for(const [k,level,len] of [[.5,.5,4.5],[1,1,3.4],[1.19,.55,2.6],[1.5,.35,1.8],[2,.45,1.5],[2.74,.18,.8]]){const t=ctx.currentTime+i*2.1,o=ctx.createOscillator(),g=ctx.createGain();o.frequency.value=262*k;g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(level*.11*Math.sqrt(near+.04),t+.004);g.gain.exponentialRampToValueAtTime(1e-5,t+len);o.connect(g).connect(p);o.start(t);o.stop(t+len)}
 }
 const hiss=()=>noise??=(()=>{const b=ctx.createBuffer(1,ctx.sampleRate,ctx.sampleRate),d=b.getChannelData(0);for(let i=0;i<d.length;i++)d[i]=Math.random()*2-1;return b})();
 function wings(x,y){
  if(!ctx)return;const [p,near]=pan(x,y),s=ctx.createBufferSource(),f=ctx.createBiquadFilter(),g=ctx.createGain(),t=ctx.currentTime;s.buffer=hiss();f.type='bandpass';f.frequency.value=1700;f.Q.value=.8;g.gain.value=0;for(let i=0;i<9;i++){g.gain.setValueAtTime(.22*near*(1-i/10),t+i*.085);g.gain.linearRampToValueAtTime(.001,t+i*.085+.06)}s.connect(f).connect(g).connect(p);s.start(t);s.stop(t+.85)
 }
 // Something light bounces off the bumper: a dull knock, brighter for smaller things.
 function knock(mass,speed){
  if(!ctx)return;const s=ctx.createBufferSource(),f=ctx.createBiquadFilter(),g=ctx.createGain(),t=ctx.currentTime;s.buffer=hiss();f.type='bandpass';f.frequency.value=clamp(2600/Math.sqrt(mass),260,1500);f.Q.value=2.4;g.gain.setValueAtTime(Math.min(.8,speed*.09),t);g.gain.exponentialRampToValueAtTime(1e-3,t+.16);s.connect(f).connect(g).connect(out);s.start(t,Math.random()*.5);s.stop(t+.2)
 }
 return {horn,bell,wings,knock,attach(context,target){if(ctx||!context)return;ctx=context;out=target}}
}
