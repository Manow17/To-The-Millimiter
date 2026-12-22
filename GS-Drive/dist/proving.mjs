// The proving ground: concrete ramps, a pit and a wave field from the Blender map, inside a painted barrier.
import {loadMap} from './terrain.mjs?v=4';
export async function loadProving({T,url,world,texture,put,solid,batch}){
 const [pave,map]=await Promise.all([texture('asphalt.jpg'),loadMap(url)]);
 // The Blender map: concrete tinted by its materials, textured in world metres along each face's main axis.
 const {pos,nor,mat,index,meta}=map,n=mat.length,uv=new Float32Array(n*2),color=new Float32Array(n*3);
 for(let i=0;i<n;i++){
  const [x,y,z]=pos.subarray(i*3,i*3+3),[a,b,c]=nor.subarray(i*3,i*3+3).map(Math.abs);
  const [u,v]=c>=a&&c>=b?[x,y]:a>=b?[y,z]:[x,z];uv[i*2]=u/4.4;uv[i*2+1]=v/4.4
  color.set(meta.materials[mat[i]].color.map(v=>v*34),i*3)
 }
 const shape=new T.BufferGeometry();shape.setIndex(new T.BufferAttribute(index,1));
 shape.setAttribute('position',new T.BufferAttribute(pos,3));shape.setAttribute('normal',new T.BufferAttribute(nor,3));shape.setAttribute('uv',new T.BufferAttribute(uv,2));shape.setAttribute('color',new T.BufferAttribute(color,3))
 const concrete=solid(0xffffff,{map:pave,vertexColors:true,roughness:.86,side:T.DoubleSide}),{step,width,material:ink}=meta.grid,f=v=>v.toFixed(5);
 // The floor's painted measuring grid, antialiased and averaged out with distance.
 concrete.onBeforeCompile=s=>{
  s.uniforms.ink={value:new T.Color(...meta.materials[ink].color.map(v=>v*34))};
  s.vertexShader='varying vec3 groundPos;\n'+s.vertexShader.replace('#include <project_vertex>','#include <project_vertex>\ngroundPos=(modelMatrix*vec4(transformed,1.)).xyz;')
  s.fragmentShader='varying vec3 groundPos;uniform vec3 ink;\n'+s.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
   if(abs(groundPos.z)<.003){
    vec2 aa=fwidth(groundPos.xy),d=abs(fract(groundPos.xy/${f(step)}+.5)-.5)*${f(step)};
    vec2 cover=1.-smoothstep(${f(width/2)}-aa*.5,${f(width/2)}+aa*.5,d);
    float line=mix(max(cover.x,cover.y),${f(2*width/step)},smoothstep(${f(width/2)},${f(width*3)},max(aa.x,aa.y)));
    diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*ink/max(vColor,vec3(.001)),line);
   }`)
 }
 const floor=put(world,shape,concrete);floor.castShadow=floor.receiveShadow=true
 // Apron to the horizon and a concrete barrier just inside the edge of the floor.
 const apron=pave.clone();apron.repeat.set(258,258);const field=solid(0x7d7b78,{map:apron,roughness:.9});field.color.multiplyScalar(7);   // the asphalt picture is very dark
 put(world,new T.PlaneGeometry(1140,1140),field,0,0,-.03).receiveShadow=true
 const [x0,y0,x1,y1]=meta.bounds,gray=[],red=[];
 for(const [ax,ay,bx,by] of [[x0,y0,x1,y0],[x1,y0,x1,y1],[x1,y1,x0,y1],[x0,y1,x0,y0]]){
  const len=Math.hypot(bx-ax,by-ay),count=Math.ceil(len/6),dx=(bx-ax)/len,dy=(by-ay)/len,ang=Math.atan2(dy,dx);
  for(let i=0;i<count;i++){
   const t=(i+.5)*len/count,x=ax+dx*t-dy*.21,y=ay+dy*t+dx*.21;
   gray.push([x,y,.44,len/count,.42,.88,ang]);if(i%2===0)red.push([x,y,.6,len/count,.436,.43,ang])
  }
 }
 const box=new T.BoxGeometry();batch(box,solid(0xd3cfc6),gray);batch(box,solid(0xbf351f),red)
 return {ground:map.ground}
}
