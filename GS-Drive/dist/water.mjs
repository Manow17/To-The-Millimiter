// The lake and the river: waves, the sky and the hills mirrored in them, a green depth and a wet, soft shore.
import {PLACE_GLSL} from './surface.mjs?v=21';
import {airColour} from './sky.mjs?v=1';
export function water({T,world,land,shared,dome,sun}){
 const pos=[],flow=[],idx=[],{lake}=land.meta,quad=(a,b,c,d)=>idx.push(a,b,d,a,d,c),X=[-215,585],Y=[-1290,-680];
 for(const y of Y)for(const x of X){pos.push(x,y,lake);flow.push(0,0)}quad(0,1,2,3);
 for(const path of land.meta.river)path.forEach(([x,y,z],i)=>{
  const a=path[Math.max(0,i-1)],b=path[Math.min(path.length-1,i+1)],l=Math.hypot(b[0]-a[0],b[1]-a[1]),tx=(b[0]-a[0])/l,ty=(b[1]-a[1])/l,n=pos.length/3;for(const s of [-19,19]){pos.push(x-ty*s,y+tx*s,z);flow.push(tx,ty)}if(i)quad(n-2,n,n-1,n+1)
 });
 const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setAttribute('flow',new T.Float32BufferAttribute(flow,2));g.setIndex(idx);
 const m=new T.ShaderMaterial({fog:true,transparent:true,side:T.DoubleSide,uniforms:{...T.UniformsUtils.clone(T.UniformsLib.fog),...shared.uniforms,pano:dome.material.uniforms.pano,drift:dome.material.uniforms.drift,sunDir:{value:sun.dir},sunLight:{value:sun.light}},
  vertexShader:`#include <fog_pars_vertex>
   attribute vec2 flow;varying vec3 vSpot;varying vec2 vFlow;void main(){vSpot=position;vFlow=flow;vec4 mvPosition=viewMatrix*vec4(position,1.);gl_Position=projectionMatrix*mvPosition;
   #include <fog_vertex>
   }`,
  fragmentShader:`${PLACE_GLSL}
   #include <fog_pars_fragment>
   uniform sampler2D pano;uniform float drift,clock;uniform vec3 sunDir,sunLight;varying vec3 vSpot;varying vec2 vFlow;
   float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
   vec3 swell(vec2 p){vec2 i=floor(p),f=p-i,u=f*f*(3.-2.*f),d=6.*f*(1.-f);float a=hash(i),b=hash(i+vec2(1.,0.)),c=hash(i+vec2(0.,1.)),e=hash(i+1.);return vec3(d*(vec2(b-a,c-a)+(a-b-c+e)*u.yx),a+(b-a)*u.x+(c-a)*u.y+(a-b-c+e)*u.x*u.y);}
   vec3 skyAt(vec3 d){float a=atan(d.y,d.x)/6.2831853+.5,e=asin(clamp(d.z,0.,1.))/1.5707963;return mix(clearSky(d),textureLod(pano,vec2(a+drift,sqrt(e)),0.).rgb,smoothstep(0.,.02,d.z));}
   void main(){
    bool river=dot(vFlow,vFlow)>.1;if(river&&vSpot.x>${X[0]}.&&vSpot.x<${X[1]}.)discard;
    float deep=vSpot.z-landZ(vSpot.xy);if(deep<0.)discard;float d=length(vAirRay),calm=1./(1.+d*.010);vec3 eye=vAirRay/d;vec2 p=vSpot.xy,run=river?-vFlow*1.1:vec2(.35,.2),n=vec2(0.);
    // Waves too small for a pixel do not glitter; they only soften the picture.
    float px=max(length(dFdx(p)),length(dFdy(p)));vec4 seen=1.-smoothstep(.35,1.6,px*vec4(.35,1.1,3.1,7.3));
    n+=swell(p*.35+run*clock*.35).xy*.030*seen.x;n+=swell(p*mat2(.8,.6,-.6,.8)*1.1-run.yx*clock*.6).xy*.045*seen.y;n+=swell(p*mat2(.3,.95,-.95,.3)*3.1+run*clock*1.5).xy*.040*seen.z;n+=swell(p*7.3-run*clock*2.4).xy*.028*seen.w;n*=mix(.35,1.,smoothstep(0.,1.2,deep))*mix(.55,1.,calm);
    vec3 N=normalize(vec3(-n,1.)),R=reflect(eye,N);R.z=abs(R.z)+.05*(2.-seen.x-seen.y);R=normalize(R);   // waves too far to see still tilt the mirror towards the eye
    float fresnel=.02+.98*pow(1.-clamp(dot(-eye,N),0.,1.),5.);fresnel=mix(fresnel,min(fresnel,.72),.6);
    // The far shore and the hills stand in the mirror wherever the reflected ray runs into them.
    vec3 mirror=skyAt(R),shore=vec3(0.);float t=2.5,most=0.;vec2 light=texture2D(landLight,landAt(p)).rg;
    for(int i=0;i<34;i++){vec3 q=vSpot+R*t;if(max(abs(q.x),abs(q.y))>2040.||q.z>380.)break;vec4 c=texture2D(landCover,landAt(q.xy));float z=landZ(q.xy)+c.b*11.;float w=smoothstep(-.035,.02,(z-q.z)/t);if(w>most){vec4 l=texture2D(landLight,landAt(q.xy));vec3 up=landUp(q.xy),k=texture2D(landTint,landAt(q.xy)).rgb*mix(1.,.55,c.b);k*=sunLight*.3183*l.g*mix(1.,l.b,.6)*max(0.,dot(up,sunDir))+SKYLIGHT*l.r;shore=throughAir(k,R*t);most=w;if(w>=1.)break;}t=t*1.13+.4;}mirror=mix(mirror,shore,most);
    float sun=pow(max(dot(R,sunDir),0.),mix(60.,900.,seen.y*seen.z))*mix(2.4,26.,seen.y*seen.z)+pow(max(dot(R,sunDir),0.),90.)*.5;
    vec3 bed=texture2D(landTint,landAt(p)).rgb*vec3(.55,.62,.45),green=vec3(.020,.052,.046),lit=sunLight*.3183*light.g*max(0.,sunDir.z)+SKYLIGHT*light.r;vec3 body=mix(green,bed*exp(-deep*vec3(1.5,.8,1.1)),exp(-deep*.9))*lit;
    vec3 c=mix(body,mirror,fresnel)+sunLight*sun*light.g*fresnel;float foam=smoothstep(.16,.02,deep)*swell(p*2.3+run*clock*.5).z*.35;c=mix(c,vec3(.75,.74,.68)*lit,foam);
    gl_FragColor=vec4(clamp(c,0.,60.),smoothstep(0.,.22,deep));
    #include <fog_fragment>
   }`});
 const o=new T.Mesh(g,m);o.frustumCulled=false;o.renderOrder=1;world.add(o);return o
}
