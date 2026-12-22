// The maps to choose from: how the board announces them, and the light each one is drawn with. Without a picture for the sky, sky.mjs makes one.
export const MAPS=[
 {id:'town',name:'Borgo Vespro',note:'TOWN & HILLS',line:'A walled hill town at rush hour, and 20 km of country road around it: hairpins, vineyards, a lake, a mountain pass. Take the long way.',postcard:'card_town.webp',
  fog:0xd8cdbb,haze:.0016,light:{sun:[.62,-.5,.6],colour:0xffd9b4,strength:5.2,bias:.1}},
 {id:'proving',name:'Proving Ground',note:'RAMPS & WAVES',line:'An empty airfield with ramps, a pit and a sea of concrete waves. Nothing to hit, plenty to jump.',postcard:'card_proving.webp',
  sky:'airfield.jpg',squash:.74,fog:0xc0cdd4,haze:.00165,light:{sun:[8.7,2.49,2.23],colour:0xffedce,strength:3.15}}
];
const KEY='gsDrive.map';
// The map this visit asks for, or -1 when it is still to be chosen. An invite link beats the last choice.
export function chosen(){
 let last;try{last=localStorage.getItem(KEY)}catch{}
 return MAPS.findIndex(m=>m.id===(/[#&]map=(\w+)/.exec(location.hash)?.[1]||last))
}
export function remember(index){try{localStorage.setItem(KEY,MAPS[index].id)}catch{}}
