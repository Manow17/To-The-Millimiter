// Keeps the game smooth on phones: when frames take too long, the picture is drawn with fewer pixels.
// A computer always gets all of them; there it is mostly another program that slows things down for a moment.
const LEAST=.55,WINDOW=1.5,SLOW=1/46,QUICK=1/57;   // smallest share of the full width and height, seconds per measurement, seconds per frame

// change(): the scale has moved, so size the picture again.
export function quality(change){
 const phone=matchMedia('(pointer:coarse)').matches;let scale=1,time=0,frames=0,trial=null,calm=0,rest=0;
 const set=s=>{scale=Math.max(LEAST,Math.min(1,s));change()};
 return {
  get scale(){return scale},
  // dt: seconds since the last frame.
  tick(dt){
   if(!phone)return
   if(dt<=0||dt>.2){time=frames=0;return}   // a stall or a sleeping tab says nothing about the pace
   time+=dt;frames++;if(time<WINDOW)return;
   const pace=time/frames;time=frames=0;
   if(trial){
    if(pace<trial.pace*.93)trial=null;
    else if(trial.again){trial.again=false;set(scale*.85);return}
    // Fewer pixels did not help: something else sets the pace (a 30 Hz screen, a busy processor), so give them back.
    else{set(trial.scale);trial=null;rest=40;return}
   }
   if(rest>0){rest--;return}
   if(pace>SLOW&&scale>LEAST){trial={pace,scale,again:true};calm=0;set(scale*.85)}
   else if(pace<QUICK&&scale<1&&++calm>12){calm=0;set(scale/.92)}
  }
 }
}
