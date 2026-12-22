// The maps to choose from: how the board announces them, and the sky and light each one is drawn with.
export const MAPS=[
 {id:'town',name:'Borgo Vespro',note:'DENSE TRAFFIC',line:'Narrow cobbled streets, ten kinds of local car, a market, a church, and nobody with any patience. Lean on the horn.',postcard:'card_town.webp',
  sky:'town_sky.webp',squash:1,fog:0xd8cdbb,haze:.0016,light:{sun:[.62,-.5,.6],colour:0xffd9b4,strength:5.2,bias:.1}},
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
