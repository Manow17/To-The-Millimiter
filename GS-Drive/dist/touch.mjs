// On-screen driving controls for touch screens: steering on the left, pedals and handbrake on the right.
// Each finger drives whichever control it is over, so a thumb can slide from one to the next.
const CSS=`
.tc{position:fixed;inset:auto 0 0 0;z-index:4;pointer-events:none;display:none;justify-content:space-between;align-items:flex-end;
 padding:0 max(14px,env(safe-area-inset-right)) max(14px,env(safe-area-inset-bottom)) max(14px,env(safe-area-inset-left));
 font:600 13px system-ui,-apple-system,"Segoe UI",sans-serif;color:#eceae4;user-select:none;-webkit-user-select:none;touch-action:none}
@media (pointer:coarse){.tc{display:flex}}
.tc-side{display:flex;gap:12px;align-items:flex-end}
.tc button{pointer-events:auto;touch-action:none;display:grid;place-items:center;border:1px solid rgba(255,255,255,.16);color:inherit;font:inherit;
 background:rgba(14,17,18,.38);backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px);transition:background .08s,transform .08s,box-shadow .08s}
.tc button.on{background:rgba(255,106,31,.55);border-color:rgba(255,170,120,.7);box-shadow:0 0 18px rgba(255,106,31,.45);transform:scale(.96)}
.tc-steer{width:76px;height:76px;border-radius:50%}
.tc-steer svg{width:30px;height:30px;fill:currentColor}
.tc-pedals{display:flex;gap:10px;align-items:flex-end}
.tc-brake{width:70px;height:84px;border-radius:14px}
.tc-gas{width:62px;height:118px;border-radius:14px}
.tc-hand{width:62px;height:40px;border-radius:99px;font-size:11px;letter-spacing:.04em;margin-bottom:10px}
.tc-stack{display:flex;flex-direction:column;align-items:center}
@media (max-height:420px){.tc-steer{width:64px;height:64px}.tc-gas{height:96px}.tc-brake{height:70px}}
`
const arrow=d=>`<svg viewBox="0 0 24 24"><path d="${d}"/></svg>`
const LAYOUT=`
<div class="tc-side">
 <button class="tc-steer" data-code="KeyA" aria-label="Steer left">${arrow('M15.5 4 6.5 12l9 8z')}</button>
 <button class="tc-steer" data-code="KeyD" aria-label="Steer right">${arrow('M8.5 4l9 8-9 8z')}</button>
</div>
<div class="tc-pedals">
 <div class="tc-stack"><button class="tc-hand" data-code="KeyH" aria-label="Horn">HORN</button><button class="tc-hand" data-code="Space" aria-label="Handbrake">HAND</button>
 <button class="tc-brake" data-code="KeyS" aria-label="Brake or reverse">BRAKE</button></div>
 <button class="tc-gas" data-code="KeyW" aria-label="Accelerate">GAS</button>
</div>`

export function touchControls(press){
 document.head.append(Object.assign(document.createElement('style'),{textContent:CSS}))
 const root=Object.assign(document.createElement('div'),{className:'tc',innerHTML:LAYOUT})
 document.body.append(root)
 const fingers=new Map(),buttons=[...root.querySelectorAll('button')]
 const under=(x,y)=>document.elementFromPoint(x,y)?.closest?.('.tc button')?.dataset.code||null
 // Hold every code some finger is on; release the rest.
 function sync(){
  const held=new Set(fingers.values())
  for(const b of buttons){const on=held.has(b.dataset.code);if(b.classList.contains('on')!==on){b.classList.toggle('on',on);press(b.dataset.code,on)}}
 }
 root.addEventListener('pointerdown',e=>{
  const button=e.target.closest('button'),code=button?.dataset.code;if(!code)return
  // Touch captures the finger to the first button; free it so moves reach the others.
  e.preventDefault();if(button.hasPointerCapture(e.pointerId))button.releasePointerCapture(e.pointerId)
  fingers.set(e.pointerId,code);sync()
 })
 addEventListener('pointermove',e=>{if(fingers.has(e.pointerId)){fingers.set(e.pointerId,under(e.clientX,e.clientY));sync()}})
 const lift=e=>{if(fingers.delete(e.pointerId))sync()}
 addEventListener('pointerup',lift);addEventListener('pointercancel',lift)
 root.addEventListener('contextmenu',e=>e.preventDefault())
 return {release(){fingers.clear();sync()}}
}
