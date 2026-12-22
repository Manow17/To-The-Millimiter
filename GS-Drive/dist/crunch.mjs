// The sound of a crash, made from scratch: a body blow, sheet metal folding, glass, scraping, the airbag and steam.
// Each frame of a crash plays what its energy deserves, so long hits groan and short ones crack.
const RATE=44100,{random,sin,cos,exp,PI,min,max,hypot,sqrt}=Math,noise=()=>random()*2-1,span=(a,b)=>a*(b/a)**random();

// A stereo place for something happening at x,y, as heard from the car: [node, loudness].
export function heardAt(ctx,out,car,x,y){
 const dx=x-car.x,dy=y-car.y,d=hypot(dx,dy),p=ctx.createStereoPanner();p.pan.value=(sin(car.a)*dx-cos(car.a)*dy)/max(1,d)*.8;p.connect(out);return [p,1/(1+(d/9)**2)]
}

export function crashSounds(car){
 let ctx,out,ears,made,rasp,vent;
 function bake(length,write){const d=new Float32Array(length*RATE|0);write(d,RATE);let top=0;for(const v of d)top=max(top,Math.abs(v));for(let i=0;i<d.length;i++)d[i]/=top||1;return d}
 // Ringing pieces of metal or glass, each struck at its own moment.
 function pings(d,rate,count,when,low,high,slow,fast,level){for(let n=0;n<count;n++){const from=when()*rate|0,f=span(low,high)*2*PI/rate,k=span(slow,fast)/rate,g=level*random()**2,p=random()*6;for(let i=0;i<min(d.length-from,7/k);i++)d[from+i]+=g*exp(-k*i)*sin(f*i+p)}}
 // Noise through a few resonances, looping without a seam.
 function hum(d,rate,tones,rough){
  const n=d.length,tail=rate*.1|0,w=new Float32Array(n+tail);for(const [f,q,g] of tones){const r=exp(-PI*f/q/rate),a=2*r*cos(2*PI*f/rate);let y1=0,y2=0,grip=1;for(let i=0;i<w.length;i++){if(random()<rough/rate)grip=.25+random();const y=noise()*grip*(1-r)+a*y1-r*r*y2;y2=y1;y1=y;w[i]+=y*g}}
  for(let i=0;i<n;i++){const f=i<tail?i/tail:1;d[i]=w[i]*f+(i<tail?w[n+i]*(1-f):0)}
 }
 // Baked once, a moment after loading, so the first key press does not stutter.
 const bakeAll=()=>made??={
  blow:bake(.5,(d,r)=>{let l=0;for(let i=0;i<d.length;i++){const t=i/r;l+=(noise()-l)*.045;d[i]=sin(2*PI*(41*t+2.6*(1-exp(-t*24))))*exp(-t*9)+l*2.2*exp(-t*15)}}),
  crunch:[0,1,2].map(()=>bake(.75,(d,r)=>{for(let g=0;g<46;g++){const from=random()**1.7*.4*r|0,len=span(.002,.02)*r,k=random();let l=0;for(let i=0;i<len*4&&from+i<d.length;i++){l+=(noise()-l)*(.15+.6*k);d[from+i]+=l*exp(-i/len)*random()**.3*(1-from/d.length)}}pings(d,r,70,()=>random()**1.6*.42,150,2700,14,70,.55)})),
  glass:bake(1.6,(d,r)=>{for(let i=0;i<.07*r;i++)d[i]+=noise()*exp(-i/r*55);pings(d,r,130,()=>random()**2*.7,2300,9800,24,95,.6);pings(d,r,50,()=>.35+random()*1.1,3200,9000,40,120,.16)}),
  bang:bake(.9,(d,r)=>{for(let i=0;i<d.length;i++){const t=i/r;d[i]=noise()*(exp(-t*75)+.11*exp(-t*6))+1.1*sin(2*PI*62*t)*exp(-t*19)}}),
  scrape:bake(1.7,(d,r)=>hum(d,r,[[410,9,.9],[930,16,.8],[1720,22,.6],[2950,20,.5],[5200,6,.35]],90)),
  steam:bake(1.3,(d,r)=>hum(d,r,[[3600,1.6,1],[6400,1.4,.8]],12))
 };
 setTimeout(bakeAll,1200);
 function attach(context,master,limiter){
  if(ctx||!context)return;ctx=context;out=master;
  // After a hard hit the ears close for a few seconds.
  ears=ctx.createBiquadFilter();ears.type='lowpass';ears.frequency.value=20000;ears.Q.value=.3;master.connect(ears);ears.connect(limiter);
  bakeAll();const buffer=d=>{const b=ctx.createBuffer(1,d.length,RATE);b.copyToChannel(d,0);return b};for(const id in made)made[id]=Array.isArray(made[id])?made[id].map(buffer):buffer(made[id]);
  const loop=b=>{const s=ctx.createBufferSource(),g=ctx.createGain();s.buffer=b;s.loop=true;g.gain.value=0;s.connect(g);g.connect(out);s.start();return {s,g}};rasp=loop(made.scrape);vent=loop(made.steam)
 }
 function play(buffer,level,rate,to){const s=ctx.createBufferSource(),g=ctx.createGain();s.buffer=buffer;s.playbackRate.value=rate;g.gain.value=level;s.connect(g);g.connect(to);s.start()}
 return {attach,
  // Joules that went into bending metal since the last call, at x,y.
  fold(x,y,work,own){
   if(!ctx||work<60)return;const [to,near]=own?[out,1]:heardAt(ctx,out,car,x,y),level=min(1.1,sqrt(work/30000))*near;if(level<.01)return
   play(made.crunch[random()*3|0],level*.75,.8+random()*.45-.2*min(1,work/40000),to);if(work>900)play(made.blow,level*.95,.8+random()*.3,to)
  },
  glass(x,y,own){if(!ctx)return;const [to,near]=own?[out,1]:heardAt(ctx,out,car,x,y);play(made.glass,.5*near,.9+random()*.25,to)},
  // Watts of rubbing, loudest contact around the car; steam 0 to 1.
  hold(power,slide,steam,quiet){
   if(!ctx)return;const t=ctx.currentTime;rasp.g.gain.setTargetAtTime(quiet?0:min(.55,sqrt(power/70000)),t,.03);rasp.s.playbackRate.setTargetAtTime(.65+min(.7,slide/22),t,.05);vent.g.gain.setTargetAtTime(quiet?0:steam*.085,t,.3)
  },
  bag(){
   if(!ctx)return;const t=ctx.currentTime;play(made.bang,1,1,out);ears.frequency.cancelScheduledValues(t);ears.frequency.setValueAtTime(620,t+.04);ears.frequency.exponentialRampToValueAtTime(20000,t+4.5);
   const o=ctx.createOscillator(),g=ctx.createGain();o.frequency.value=3150;g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(.022,t+.15);g.gain.exponentialRampToValueAtTime(.0002,t+5);o.connect(g);g.connect(ears);o.start(t);o.stop(t+5.1)
  }}
}
