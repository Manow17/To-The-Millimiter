// The map selector: a split-flap departures board, a postcard of each place and a ticket to punch.
// It is also the loading screen, so a trip starts and ends on the same board.
const CSS=`
.pz{position:fixed;inset:0;z-index:9;display:grid;place-items:center;overflow:auto;touch-action:manipulation;color:#efe9da;font-family:"Bahnschrift","DIN Condensed","Roboto Condensed","Arial Narrow",system-ui,sans-serif;
 background:radial-gradient(ellipse 90% 70% at 50% -8%,rgba(255,206,138,.30),transparent 62%),linear-gradient(#171a1a,#0c0e0e);transition:opacity .5s .25s}
.pz.over{background:radial-gradient(ellipse 90% 70% at 50% -8%,rgba(255,206,138,.18),transparent 62%),rgba(8,10,10,.66);backdrop-filter:blur(7px)}
.pz[hidden]{display:none}.pz.gone{opacity:0;pointer-events:none}.pz *{box-sizing:border-box}
.pz-hall{width:min(1080px,calc(100vw - 28px));padding:18px 0 22px;transition:transform .75s cubic-bezier(.6,0,.75,.2)}
.pz.gone .pz-hall{transform:translateY(-105vh)}
.pz-board{position:relative;border-radius:10px;padding:0 16px 14px;background:linear-gradient(#3a3e40,#22262a 9%,#1b1e20);box-shadow:0 1px 0 #5d6264 inset,0 -2px 0 #0a0b0c inset,0 30px 60px rgba(0,0,0,.6)}
.pz-board::before,.pz-board::after{content:"";position:absolute;bottom:100%;width:10px;height:60vh;background:linear-gradient(90deg,#17191a,#4b5052 45%,#17191a)}.pz-board::before{left:14%}.pz-board::after{right:14%}
.pz-sign{display:flex;align-items:center;gap:16px;margin:0 -16px 12px;padding:11px 18px;border-radius:10px 10px 0 0;background:linear-gradient(#17529c,#0e3f7f);box-shadow:0 0 0 2px #e9ecee inset,0 0 0 5px #0e3f7f inset}
.pz-sign h1{margin:0;font-size:clamp(24px,4.4vw,42px);line-height:1;font-weight:700;letter-spacing:.05em}.pz-sign small{font-size:clamp(12px,1.7vw,17px);opacity:.82;letter-spacing:.04em}
.pz-sign svg{margin-left:auto;width:clamp(44px,6vw,62px);flex:none}
.pz-x{border:0;background:none;color:inherit;font:inherit;font-size:30px;line-height:1;cursor:pointer;opacity:.85;padding:4px 6px}.pz-x[hidden]{display:none}
.pz-rows{position:relative}.pz-rows canvas{display:block;width:100%;height:auto;cursor:inherit;background:none}
.pz-row{position:absolute;left:-7px;right:-7px;border:0;padding:0;border-radius:6px;background:none;cursor:pointer;outline:none;transition:box-shadow .2s}
.pz-row[aria-pressed=true]{box-shadow:0 0 0 2px #f4b73c,0 0 26px rgba(244,183,60,.28)}.pz-row:hover:not([aria-pressed=true]){box-shadow:0 0 0 1px rgba(255,255,255,.35)}.pz-row:focus-visible{box-shadow:0 0 0 3px #fff}
.pz-desk{display:grid;grid-template-columns:1.15fr 1fr;gap:26px;margin:22px 10px 0;align-items:center}
.pz-card{position:relative;perspective:1300px;transform:rotate(-2.2deg);aspect-ratio:3/2}
.pz-face{position:absolute;inset:0;border:9px solid #f6f0e1;border-radius:2px;background:#cdbf9f center/cover;box-shadow:0 18px 34px rgba(0,0,0,.5);backface-visibility:hidden;transition:transform .7s cubic-bezier(.4,.1,.2,1)}
.pz-face.back{transform:rotateY(180deg)}.pz-face.away{transform:rotateY(-180deg)}
.pz-face b{position:absolute;left:5%;bottom:5%;font:italic 700 clamp(19px,3vw,33px)/1.02 "Segoe Script","Snell Roundhand","Brush Script MT",cursive;color:#fff8e6;text-shadow:0 2px 0 rgba(120,30,10,.75),0 3px 12px rgba(0,0,0,.6)}.pz-face b span{display:block;font-size:.62em;font-weight:400}
.pz-ticket{position:relative;display:grid;grid-template-columns:1fr 92px;width:100%;min-height:168px;padding:0;border:0;color:#33261a;font:inherit;text-align:left;cursor:pointer;background:none;transform:rotate(1.4deg);filter:drop-shadow(0 14px 22px rgba(0,0,0,.45));transition:transform .2s}
.pz-ticket:hover{transform:rotate(.4deg) translateY(-3px)}.pz-ticket:focus-visible{outline:3px solid #f4b73c;outline-offset:5px}
.pz-ticket>span{display:block;padding:15px 17px;background:radial-gradient(circle at 0 50%,transparent 9px,#eadbb4 9.5px) left/100% 34px,#eadbb4;background-clip:padding-box;-webkit-mask:radial-gradient(circle 5px at 0 8px,transparent 96%,#000) left/100% 16px;mask:radial-gradient(circle 5px at 0 8px,transparent 96%,#000) left/100% 16px}
.pz-ticket em{display:block;font-style:normal;font-size:12px;letter-spacing:.14em;opacity:.66}.pz-ticket strong{display:block;margin:3px 0 8px;font-size:clamp(20px,2.5vw,27px);line-height:1.05}.pz-ticket p{margin:0;font-size:15px;line-height:1.38;max-width:34ch}
.pz-stub{position:relative;display:grid!important;place-items:center;border-left:2px dashed rgba(70,45,20,.4);font-size:21px;font-weight:700;letter-spacing:.08em;color:#a3261a;-webkit-mask:none!important;mask:none!important;transition:transform .5s cubic-bezier(.5,0,.8,.4),opacity .5s}
.pz-stub i{font-style:normal;writing-mode:vertical-rl;transform:rotate(180deg)}
.pz.busy .pz-stub{transform:translate(26px,70px) rotate(34deg);opacity:0}.pz.busy .pz-ticket,.pz.busy .pz-row{pointer-events:none}
@media (max-width:760px) and (orientation:portrait){.pz-desk{grid-template-columns:1fr;gap:18px;margin:16px 4px 0}.pz-card{aspect-ratio:16/8.4}.pz-ticket{min-height:120px}}
@media (max-height:560px) and (orientation:landscape){.pz-hall{padding:8px 0;width:min(820px,calc(100vw - 28px))}.pz-sign{padding:7px 14px;margin-bottom:8px}.pz-desk{margin-top:12px}.pz-card{aspect-ratio:auto;height:clamp(120px,46vh,230px)}.pz-ticket{min-height:110px}}
@media (prefers-reduced-motion:reduce){.pz,.pz-hall,.pz-face,.pz-ticket,.pz-stub{transition:none}}
`;
const REEL=" ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789:.-&%'!",WHITE='#f3eee0',AMBER='#ffc043',STEP=52;
const h=(tag,props={},...kids)=>{const e=Object.assign(document.createElement(tag),props);e.append(...kids);return e};

// The flaps: a grid of cells that rattle through their reel until they show the wanted letter.
function flaps(canvas,click){
 const calm=matchMedia('(prefers-reduced-motion:reduce)').matches;let cells=[],cols=0,rows=0,sprites={},W=0,H=0,running=false;
 function glyph(ch,ink){
  const k=ch+ink;if(sprites[k])return sprites[k]
  const s=sprites[k]=h('canvas',{width:W,height:H}),c=s.getContext('2d'),r=W*.09,half=H/2;
  const face=(y,a,b)=>{const g=c.createLinearGradient(0,y,0,y+half);g.addColorStop(0,a);g.addColorStop(1,b);c.fillStyle=g;c.beginPath();c.roundRect(W*.04,y+(y?H*.008:H*.03),W*.92,half-H*.038,r);c.fill()};
  face(0,'#2c2f31','#202325');face(half,'#1a1c1e','#242729');c.fillStyle=ink;c.font='600 '+H*.74+'px Bahnschrift,"DIN Condensed","Roboto Condensed","Arial Narrow",sans-serif';c.textAlign='center';c.textBaseline='middle';
  const w=c.measureText(ch).width,fit=Math.min(1,W*.8/w);c.translate(W/2,H*.53);c.scale(fit,1);c.fillText(ch,0,0);c.setTransform(1,0,0,1,0,0);c.fillStyle='rgba(0,0,0,.85)';c.fillRect(0,half-H*.009,W,H*.018);return s
 }
 function layout(c,r){
  cols=c;rows=r;const px=Math.min(2,devicePixelRatio||1),width=Math.max(300,canvas.clientWidth||900)*px;W=Math.floor(width/cols);H=Math.floor(W*1.52);sprites={};canvas.width=W*cols;canvas.height=(H+Math.round(H*.26))*rows-Math.round(H*.26);
  const old=cells;cells=Array.from({length:cols*rows},(_,i)=>old.length===cols*rows?{...old[i],t:0}:{at:' ',to:' ',next:' ',ink:WHITE,t:0});paint(true)
 }
 const y=r=>r*(H+Math.round(H*.26));
 function one(i,now){
  const c=cells[i],g=canvas.getContext('2d'),x=i%cols*W,top=y(Math.floor(i/cols)),half=H/2,k=c.t?Math.min(1,(now-c.t)/c.pace):0,a=glyph(c.at,c.ink),b=glyph(c.next,c.ink);
  g.clearRect(x,top,W,H);if(!k){g.drawImage(a,x,top);return}
  g.drawImage(b,0,0,W,half,x,top,W,half);g.drawImage(a,0,half,W,half,x,top+half,W,half);
  if(k<.5){const q=Math.cos(k*Math.PI)*half;g.drawImage(a,0,0,W,half,x,top+half-q,W,q);g.fillStyle='rgba(0,0,0,'+k*.9+')';g.fillRect(x,top+half-q,W,q)}
  else{const q=-Math.cos(k*Math.PI)*half;g.drawImage(b,0,half,W,half,x,top+half,W,q);g.fillStyle='rgba(255,240,210,'+(1-k)*.22+')';g.fillRect(x,top+half,W,q)}
 }
 function paint(all){const now=performance.now();cells.forEach((c,i)=>{if(all||c.t)one(i,now)})}
 function turn(){
  const now=performance.now();let busy=0,landed=0;
  cells.forEach((c,i)=>{
   if(!c.t)return
   if(now-c.t>=c.pace){c.at=c.next;landed++;if(c.at===c.to)c.t=0;else{c.next=REEL[(REEL.indexOf(c.at)+1)%REEL.length];c.t=now}}
   if(c.t)busy++;one(i,now)
  });
  if(landed)click(landed);if(busy)requestAnimationFrame(turn);else running=false
 }
 function write(row,col,text,ink=WHITE){
  const now=performance.now();
  [...text].forEach((ch,k)=>{const i=row*cols+col+k,c=cells[i];if(!c||col+k>=cols)return;if(!REEL.includes(ch))ch=' ';if(c.ink!==ink&&ch!==' ')c.ink=ink;if(c.to===ch&&!(c.at!==ch&&!c.t)){if(!c.t)one(i,now);return}
   c.to=ch;if(calm){c.at=c.next=ch;c.t=0;one(i,now);return}
   const n=REEL.length,far=(REEL.indexOf(ch)-REEL.indexOf(c.at)+n)%n,most=5+Math.floor(Math.random()*9);if(far>most)c.at=REEL[(REEL.indexOf(ch)-most+n)%n];
   c.next=REEL[(REEL.indexOf(c.at)+1)%n];c.pace=STEP*(.8+Math.random()*.5);c.t=now+col*4+k*14});
  if(!running&&!calm){running=true;requestAnimationFrame(turn)}
 }
 return {layout,write,row:r=>[y(r)/canvas.height,H/canvas.height],get cols(){return cols}}
}

function clock(){
 const box=h('div');box.innerHTML='<svg viewBox="-50 -50 100 100"><circle r="48" fill="#f5f3ea" stroke="#14181a" stroke-width="4"/>'+Array.from({length:12},(_,i)=>`<path d="M0-${i%3?39:35}V-44" stroke="#15181a" stroke-width="${i%3?3:5}" transform="rotate(${i*30})"/>`).join('')+'<path id="h" d="M0 8V-24" stroke="#15181a" stroke-width="7"/><path id="m" d="M0 10V-37" stroke="#15181a" stroke-width="5"/><g id="s"><path d="M0 14V-26" stroke="#c4231a" stroke-width="2"/><circle cy="-29" r="5" fill="#c4231a"/></g></svg>';
 const svg=box.firstChild,set=(id,a)=>svg.querySelector('#'+id).setAttribute('transform','rotate('+a+')');
 return {svg,tick(){const d=new Date(),s=d.getSeconds()+d.getMilliseconds()/1000,m=d.getMinutes();set('s',Math.min(360,s*6.2));set('m',m*6);set('h',(d.getHours()%12)*30+m/2)}}
}

// maps: {id, name, note, line, postcard}. pick(index) is told when a ticket has been punched.
export function board(maps,{pick,onClose}){
 document.head.append(h('style',{textContent:CSS}));
 let ctx,last=0,chosen=0,here=-1,mode='closed',tick=0,wide=true;
 const sound=(f,level,len,q=1.2)=>{
  try{ctx??=new AudioContext();if(ctx.state!=='running'){ctx.resume();return}
   const n=ctx.sampleRate*len|0,b=ctx.createBuffer(1,n,ctx.sampleRate),d=b.getChannelData(0);for(let i=0;i<n;i++)d[i]=(Math.random()*2-1)*(1-i/n)**3;
   const s=ctx.createBufferSource(),p=ctx.createBiquadFilter(),g=ctx.createGain();s.buffer=b;p.type='bandpass';p.frequency.value=f*(.85+Math.random()*.3);p.Q.value=q;g.gain.value=level;s.connect(p).connect(g).connect(ctx.destination);s.start()}catch{}
 };
 const click=n=>{const t=performance.now();if(t-last<16)return;last=t;sound(2300,Math.min(.34,.09+n*.012),.028)};
 const canvas=h('canvas'),grid=flaps(canvas,click),dial=clock(),leave=h('button',{className:'pz-x',textContent:'×',ariaLabel:'Back to the car',onclick:()=>close()});
 const rows=maps.map((m,i)=>h('button',{className:'pz-row',ariaLabel:m.name+', '+m.note,onclick:()=>i===chosen?depart():select(i),ondblclick:()=>depart()}));
 const faces=[0,1].map(i=>h('div',{className:'pz-face'+(i?' back':'')}));let front=0;
 const title=h('strong'),line=h('p'),stub=h('i'),ticket=h('button',{className:'pz-ticket',onclick:()=>depart()},h('span',{},h('em',{textContent:'BIGLIETTO · ONE WAY'}),title,line),h('span',{className:'pz-stub'},stub));
 const area=h('div',{className:'pz-rows'},canvas,...rows),hall=h('div',{className:'pz-hall'},
  h('div',{className:'pz-board'},h('div',{className:'pz-sign'},h('h1',{textContent:'PARTENZE'}),h('small',{textContent:'Departures'}),dial.svg,leave),area),h('div',{className:'pz-desk'},h('div',{className:'pz-card'},...faces),ticket));
 const root=h('div',{className:'pz',hidden:true,role:'dialog',ariaLabel:'Choose a map'},hall);document.body.append(root);
 const text=(s,n)=>s.toUpperCase().slice(0,n).padEnd(n),soon=i=>{const d=new Date(Date.now()+(i*13+4)*6e4);return String(d.getHours()).padStart(2,'0')+':'+String(d.getMinutes()).padStart(2,'0')};
 // Wide: time, destination, platform, remark on one line. Narrow: destination above its remark.
 function layout(){
  wide=innerWidth>760||innerWidth>innerHeight;grid.layout(wide?40:18,wide?maps.length+1:maps.length*2+1);
  rows.forEach((b,i)=>{const [a]=grid.row(wide?i:i*2),[z,t]=grid.row(wide?i:i*2+1);b.style.top='calc('+a*100+'% - 5px)';b.style.height='calc('+((wide?a:z)+t-a)*100+'% + 10px)'});
 }
 function show(){maps.forEach((m,i)=>{if(wide){grid.write(i,0,soon(i));grid.write(i,6,text(m.name,15));grid.write(i,22,String(i+1))}else grid.write(i*2,0,text(m.name,18));remark(i,i===here?'YOU ARE HERE':m.note)})}
 const remark=(i,s)=>wide?grid.write(i,24,text(s,16),AMBER):grid.write(i*2+1,0,text(s,18),AMBER),message=s=>grid.write(wide?maps.length:maps.length*2,0,text(s,grid.cols),AMBER);
 function select(i,quiet){
  const m=maps[i];if(i!==chosen||quiet){
   const next=quiet?front:1-front;faces[next].style.backgroundImage='url("'+m.postcard+'")';faces[next].replaceChildren(h('b',{},h('span',{textContent:'Saluti da'}),m.name));
   if(!quiet){faces[next].className='pz-face';faces[front].className='pz-face away';const old=faces[front];setTimeout(()=>{if(old!==faces[front])old.className='pz-face back'},720);front=next;sound(900,.3,.12,.6)}
  }
  chosen=i;rows.forEach((b,k)=>b.ariaPressed=String(k===i));title.textContent=m.name;line.textContent=m.line;stub.textContent=i===here&&mode==='menu'?'BACK':'PUNCH'
 }
 function open(next,at){
  mode=next;root.hidden=false;root.classList.remove('gone','busy');root.classList.toggle('over',next==='menu');leave.hidden=next!=='menu';layout();select(at,true);show();
  message(next==='loading'?'':matchMedia('(pointer:coarse)').matches?'TAP THE TICKET':wide?'PICK A PLACE & PUNCH THE TICKET':'PUNCH THE TICKET');clearInterval(tick);dial.tick();tick=setInterval(dial.tick,250);if(next!=='loading')ticket.focus({preventScroll:true})
 }
 function close(){if(mode!=='menu')return;hide();onClose?.()}
 function hide(){mode='closed';root.classList.add('gone');clearInterval(tick);document.activeElement?.blur?.();setTimeout(()=>{if(mode==='closed')root.hidden=true},1000)}
 function depart(){
  if(mode==='loading'||mode==='closed'||root.classList.contains('busy'))return
  if(mode==='menu'&&chosen===here){close();return}
  sound(420,.9,.07,2);setTimeout(()=>sound(1500,.5,.05),70);root.classList.add('busy');remark(chosen,'ALL ABOARD!');message('HAVE A GOOD TRIP');setTimeout(()=>pick(chosen),900)
 }
 addEventListener('resize',()=>{if(mode!=='closed'){layout();show()}});
 root.onkeydown=e=>{
  e.stopPropagation();if(mode==='loading')return
  const d={ArrowDown:1,KeyS:1,ArrowUp:-1,KeyW:-1}[e.code];if(d){e.preventDefault();select((chosen+d+maps.length)%maps.length);ticket.focus({preventScroll:true})}
  if(e.code==='Enter'&&e.target!==leave){e.preventDefault();depart()}if(e.code==='Escape'||e.code==='KeyB')close()
 };
 root.onkeyup=e=>e.stopPropagation();
 return {
  menu(at){here=at;open('menu',at)},choose(at=0){here=-1;open('choose',at)},close,toggle(at){mode==='closed'?this.menu(at):close()},
  // Loading: the chosen row counts up, then the board is hoisted away.
  loading(at){here=-1;if(mode==='closed')open('loading',at);mode='loading';root.classList.add('busy');leave.hidden=true;remark(at,'LOADING    0%')},
  progress(k){remark(chosen,'LOADING  '+String(Math.round(k*100)).padStart(3)+'%')},
  arrive(){remark(chosen,'DEPARTED');setTimeout(hide,420)},
  fail(why){remark(chosen,'CANCELLED');message(why)},
  get isOpen(){return mode!=='closed'}
 }
}
