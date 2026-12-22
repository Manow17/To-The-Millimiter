// Multiplayer lobby: a corner chip plus a small panel. Keys typed here never reach the car.
const CSS=`
.mp{--ink:#eceae4;--dim:#9aa0a2;--line:rgba(255,255,255,.1);--accent:#ff6a1f;font:14px/1.4 system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--ink)}
.mp *{box-sizing:border-box}
.mp-chip{position:fixed;top:14px;left:14px;z-index:5;display:flex;gap:8px;align-items:center;padding:7px 13px;border:1px solid var(--line);border-radius:99px;
 background:rgba(14,17,18,.55);backdrop-filter:blur(10px);color:var(--ink);font:inherit;font-size:12.5px;letter-spacing:.02em;cursor:pointer;opacity:.82;transition:opacity .4s}
.mp-chip.idle{opacity:.28}.mp-chip:hover{opacity:1}
.mp-dot{width:8px;height:8px;border-radius:50%;background:#7b8285}.mp-dot.on{background:#56e48f;box-shadow:0 0 8px #56e48f}.mp-dot.wait{background:#f3b94a;animation:mp-pulse 1s infinite}
@keyframes mp-pulse{50%{opacity:.3}}
.mp-veil{position:fixed;inset:0;z-index:6;display:grid;place-items:center;background:rgba(6,8,9,.42);backdrop-filter:blur(3px)}
.mp-veil[hidden],.mp-chip[hidden]{display:none}
.mp-card{width:min(380px,calc(100vw - 28px));padding:22px;border:1px solid var(--line);border-radius:18px;background:rgba(18,21,23,.92);box-shadow:0 24px 60px rgba(0,0,0,.45)}
.mp-head{display:flex;justify-content:space-between;align-items:baseline;margin-bottom:16px}
.mp h2{margin:0;font-size:19px;font-weight:650;letter-spacing:.01em}
.mp-x{border:0;background:none;color:var(--dim);font-size:22px;cursor:pointer;line-height:1}
.mp label{display:block;margin:0 0 6px;color:var(--dim);font-size:12px;letter-spacing:.06em;text-transform:uppercase}
.mp input{width:100%;padding:10px 12px;border:1px solid var(--line);border-radius:10px;background:rgba(255,255,255,.05);color:var(--ink);font:inherit;outline:none}
.mp input:focus{border-color:var(--accent)}
.mp-paints{display:flex;gap:8px;margin:12px 0 18px}
.mp-paint{width:26px;height:26px;border-radius:50%;border:2px solid transparent;outline:1px solid var(--line);cursor:pointer;padding:0}
.mp-paint[aria-pressed=true]{border-color:var(--ink)}
.mp-btn{width:100%;padding:11px;border:0;border-radius:10px;background:var(--accent);color:#170a03;font:inherit;font-weight:650;cursor:pointer}
.mp-btn.ghost{background:rgba(255,255,255,.07);color:var(--ink)}
.mp-btn:disabled{opacity:.5;cursor:default}
.mp-row{display:flex;gap:8px;margin-top:10px}.mp-row input{flex:1;text-transform:uppercase;letter-spacing:.2em}.mp-row .mp-btn{width:auto;padding:0 18px}
.mp-or{margin:14px 0 4px;color:var(--dim);font-size:12px;text-align:center}
.mp-code{font:650 34px/1 ui-monospace,Consolas,monospace;letter-spacing:.18em;text-align:center;margin:4px 0 14px}
.mp-list{list-style:none;margin:14px 0;padding:0;border-top:1px solid var(--line)}
.mp-list li{display:flex;gap:10px;align-items:center;padding:8px 2px;border-bottom:1px solid var(--line)}
.mp-list i{width:10px;height:10px;border-radius:50%}.mp-list small{margin-left:auto;color:var(--dim)}
.mp-note{min-height:18px;margin-top:12px;color:var(--dim);font-size:12.5px}.mp-note.err{color:#ff8a7a}
`
const h=(tag,props={},...kids)=>{const e=Object.assign(document.createElement(tag),props);e.append(...kids.flat());return e}
const hex=n=>'#'+n.toString(16).padStart(6,'0')

export function lobby(mp,paints,{onOpen,onClose}){
 document.head.append(h('style',{textContent:CSS}))
 const root=h('div',{className:'mp'}),dot=h('span',{className:'mp-dot'}),text=h('span')
 const chip=h('button',{className:'mp-chip',title:'Multiplayer (N)'},dot,text)
 const body=h('div'),veil=h('div',{className:'mp-veil',hidden:true},h('div',{className:'mp-card',role:'dialog',ariaLabel:'Multiplayer'},
  h('div',{className:'mp-head'},h('h2',{textContent:'Drive together'}),h('button',{className:'mp-x',textContent:'×',ariaLabel:'Close',onclick:()=>close()})),body))
 root.append(chip,veil);document.body.append(root)
 let note='',copied=0,idle=false
 const name=h('input',{maxLength:24,value:mp.me.name,autocomplete:'off',spellcheck:false})
 name.onchange=()=>mp.profile({name:name.value.trim()||mp.me.name})
 const code=h('input',{maxLength:8,placeholder:'CODE',autocomplete:'off',spellcheck:false})
 const join=()=>mp.join(code.value)
 code.onkeydown=e=>{if(e.key==='Enter')join()}

 function render(){
  const {state}=mp,count=mp.drivers.length+1
  dot.className='mp-dot'+(state==='online'?' on':state==='connecting'?' wait':'')
  chip.classList.toggle('idle',idle&&state==='offline')
  text.textContent=state==='online'?mp.code+' · '+count+(count>1?' drivers':' driver'):state==='connecting'?'Connecting…':'Multiplayer'
  if(veil.hidden)return
  const focus=document.activeElement
  const paintsRow=h('div',{className:'mp-paints'},paints.map(([label,color],i)=>h('button',{className:'mp-paint',title:label,ariaLabel:label,
   style:'background:'+hex(color),ariaPressed:String(i===mp.me.paint),onclick:()=>mp.profile({paint:i})})))
  const message=h('div',{className:'mp-note'+(mp.error?' err':''),textContent:mp.error||note})
  const you=[h('label',{textContent:'Your name'}),name,paintsRow]
  if(state==='online'){
   const list=h('ul',{className:'mp-list'},
    h('li',{},h('i',{style:'background:'+hex(paints[mp.me.paint][1])}),mp.me.name,h('small',{textContent:'you'})),
    mp.drivers.map(d=>h('li',{},h('i',{style:'background:'+hex(paints[d.paint][1])}),d.name,h('small',{textContent:d.live?'on track':'joining…'}))))
   body.replaceChildren(...you,h('label',{textContent:'Room code'}),h('div',{className:'mp-code',textContent:mp.code}),
    h('button',{className:'mp-btn',textContent:Date.now()-copied<2000?'Invite link copied':'Copy invite link',onclick:copy}),
    list,h('button',{className:'mp-btn ghost',textContent:'Leave room',onclick:()=>{note='';mp.leave()}}),message)
  }else{
   const busy=state==='connecting'
   body.replaceChildren(...you,h('button',{className:'mp-btn',textContent:busy?'Connecting…':'Create a room',disabled:busy,onclick:()=>{note='';mp.host()}}),
    h('div',{className:'mp-or',textContent:'or join a friend'}),h('div',{className:'mp-row'},code,h('button',{className:'mp-btn ghost',textContent:'Join',disabled:busy,onclick:join})),
    message)
  }
  if(focus===name||focus===code)focus.focus()
 }
 async function copy(){
  try{await navigator.clipboard.writeText(mp.invite());copied=Date.now();setTimeout(render,2100)}catch{note=mp.invite()}
  render()
 }
 function open(){veil.hidden=false;render();onOpen?.();(mp.state==='online'?null:name)?.focus()}
 function close(){if(veil.hidden)return;name.blur();code.blur();veil.hidden=true;onClose?.()}
 chip.onclick=()=>{chip.blur();veil.hidden?open():close()}
 veil.onpointerdown=e=>{if(e.target===veil)close()}
 veil.onkeydown=e=>{e.stopPropagation();if(e.key==='Escape')close()}
 veil.onkeyup=e=>e.stopPropagation()
 mp.subscribe(render)
 setTimeout(()=>{idle=true;render()},9000)
 render()
 return {open,close,toggle:()=>veil.hidden?open():close(),get isOpen(){return !veil.hidden}}
}
