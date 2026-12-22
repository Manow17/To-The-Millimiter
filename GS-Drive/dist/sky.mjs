// Air and clouds. The haze that swallows distant hills has the colour of the sky right behind them, warm towards the sun and blue
// away from it. Clouds are marched through once while loading, into a panorama with more light in it than a picture could hold.
const f=v=>v.toFixed(5);
export const airColour=dir=>`
const vec3 SUN_DIR=vec3(${dir.map(f).join()});
vec3 hazeColour(vec3 d){
 float m=dot(d,SUN_DIR),flat_=.5+.5*dot(normalize(d.xy+1e-5),normalize(SUN_DIR.xy));
 return mix(vec3(.40,.53,.72),vec3(.86,.74,.60),flat_*flat_)+vec3(1.,.66,.36)*(.30*pow(max(m,0.),6.)+.35*pow(max(m,0.),40.));
}
vec3 clearSky(vec3 d){
 float h=max(d.z,0.);vec3 high=mix(vec3(.085,.20,.50),vec3(.16,.27,.50),.5+.5*dot(d,SUN_DIR));
 return mix(high,hazeColour(d),exp(-h*4.6)*.93+.03)+vec3(1.,.80,.52)*(.22*pow(max(dot(d,SUN_DIR),0.),18.)+.9*pow(max(dot(d,SUN_DIR),0.),420.));
}`;
// Every standard material sees distance through this air: thinner with height, blue going first.
export function teachAir(T,dir,density=.00023,depth=260){
 const C=T.ShaderChunk;
 C.fog_pars_vertex='#ifdef USE_FOG\n varying vec3 vAirRay;\n#endif';
 C.fog_vertex='#ifdef USE_FOG\n vAirRay=transpose(mat3(viewMatrix))*mvPosition.xyz;\n#endif';
 C.fog_pars_fragment=`#ifdef USE_FOG
 uniform vec3 fogColor;uniform float fogDensity;varying vec3 vAirRay;
 ${airColour(dir)}
 vec3 throughAir(vec3 c,vec3 ray){
  float d=length(ray),k=ray.z/${f(depth)},way=d*exp(-max(cameraPosition.z+75.,0.)/${f(depth)})*(abs(k)<.001?1.:(1.-exp(-k))/k);
  vec3 left=exp(-way*${density.toExponential(4)}*vec3(.72,1.,1.42));return c*left+hazeColour(ray/max(d,.001))*(1.-left);
 }
#endif`;
 C.fog_fragment='#ifdef USE_FOG\n gl_FragColor.rgb=throughAir(gl_FragColor.rgb,vAirRay);\n#endif'
}

const QUAD='varying vec2 st;void main(){st=uv;gl_Position=vec4(position.xy,0.,1.);}';
// Tileable noise in a cube: billows in red, finer cells in green and blue.
const NOISE=`varying vec2 st;uniform float depth;
vec3 hash(vec3 p){p=vec3(dot(p,vec3(127.1,311.7,74.7)),dot(p,vec3(269.5,183.3,246.1)),dot(p,vec3(113.5,271.9,124.6)));return fract(sin(p)*43758.5453);}
float cells(vec3 p,float n){p*=n;vec3 i=floor(p),q=p-i;float d=9.;for(int a=-1;a<=1;a++)for(int b=-1;b<=1;b++)for(int c=-1;c<=1;c++){vec3 o=vec3(float(a),float(b),float(c)),r=o+hash(mod(i+o,n))-q;d=min(d,dot(r,r));}return 1.-min(1.,sqrt(d));}
float perlin(vec3 p,float n){p*=n;vec3 i=floor(p),q=p-i,s=q*q*q*(q*(q*6.-15.)+10.);float r=0.;for(int k=0;k<8;k++){vec3 o=vec3(float(k&1),float(k>>1&1),float(k>>2&1)),g=hash(mod(i+o,n))*2.-1.;vec3 w=mix(1.-s,s,o);r+=w.x*w.y*w.z*dot(g,q-o);}return r;}
void main(){vec3 p=vec3(st,depth);float a=0.,m=1.;for(int o=0;o<5;o++){a+=m*perlin(p,4.*exp2(float(o)));m*=.5;}a=clamp(a*.9+.5,0.,1.);
 float w=.625*cells(p,4.)+.25*cells(p,8.)+.125*cells(p,16.);gl_FragColor=vec4(clamp(a+(1.-a)*(w-.45)*.9,0.,1.),.6*cells(p,8.)+.4*cells(p,16.),.6*cells(p,16.)+.4*cells(p,32.),1.);}`;
const CLOUDS=dir=>`precision highp sampler3D;varying vec2 st;uniform sampler3D noise;uniform float steps;
${airColour(dir)}
const float LOW=780.,HIGH=2350.;
float density(vec3 p,bool fine){
 float h=(p.z-LOW)/(HIGH-LOW);if(h<0.||h>1.)return 0.;
 float field=texture(noise,vec3(p.xy/21000.+.13,.37)).r*.62+texture(noise,vec3(p.xy/7600.+.41,.71)).r*.38;   // where clouds gather
 float cover=smoothstep(.525,.71,field),shape=texture(noise,p/vec3(3900.,3900.,3300.)).r;
 float round_=smoothstep(0.,.07,h)*(1.-smoothstep(.25+.7*cover,.42+.75*cover,h)),d=shape*round_-(1.-cover*.86);
 if(d<=0.)return 0.;
 if(fine){vec4 a=texture(noise,p/vec3(930.)),b=texture(noise,p/vec3(330.));d-=((1.-a.g)*.24+(1.-b.g)*.13+(1.-b.b)*.06)*(1.-clamp(d*1.9,0.,.7));}
 return max(0.,d)*.075;
}
float phase(float c,float g){return (1.-g*g)/pow(1.+g*g-2.*g*c,1.5)*.0796;}
void main(){
 float a=(st.x-.5)*6.2831853,e=st.y*st.y*1.5707963;vec3 d=vec3(cos(a)*cos(e),sin(a)*cos(e),sin(e)),sky=clearSky(d);
 // High thin streaks first, the cumulus in front of them.
 vec2 q=d.xy/max(d.z+.08,.02);float wisp=texture(noise,vec3(q*vec2(.055,.16)+.2,.2)).r*.6+texture(noise,vec3(q*vec2(.13,.5)+.6,.6)).r*.4;wisp=smoothstep(.50,.86,wisp)*smoothstep(.03,.30,d.z)*.5;
 sky=mix(sky,vec3(1.12,1.02,.92)*(.75+.7*pow(max(dot(d,SUN_DIR),0.),4.)),wisp);
 float seen=1.;vec3 light=vec3(0.);
 float near=LOW/max(d.z,.001),far=min(HIGH/max(d.z,.001),46000.);
 if(near<far){
  float n=steps,len=(far-near)/n,c=dot(d,SUN_DIR),glow=mix(phase(c,.72),phase(c,-.18),.45)*9.;float jitter=fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453);
  for(float i=0.;i<n;i+=1.){
   float t=near+(i+jitter)*len;vec3 p=d*t;float k=density(p,true);if(k<=0.)continue;
   float shade=0.,s=45.;vec3 l=p;for(int j=0;j<6;j++){l+=SUN_DIR*s;shade+=density(l,j<3)*s;s*=1.75;}
   float h=(p.z-LOW)/(HIGH-LOW),sun=max(exp(-shade*1.15),.30*exp(-shade*.24))*(1.-.65*exp(-k*70.));
   vec3 lit=vec3(1.,.80,.57)*sun*glow*4.4+mix(vec3(.34,.37,.42),vec3(.50,.62,.84),h)*(.62+.5*h);
   float step_=exp(-k*len),air=exp(-t/16000.);lit=mix(hazeColour(d),lit,air);light+=seen*(1.-step_)*lit;seen*=step_;if(seen<.01)break;
  }
 }
 gl_FragColor=vec4(sky*seen+light,seen*(1.-wisp*.7));
}`;

// The dome with its clouds; drawn first and always centred on the camera.
export function clouds(T,renderer,dir,fine){
 const scene=new T.Scene(),camera=new T.OrthographicCamera(-1,1,1,-1,0,1),quad=new T.Mesh(new T.PlaneGeometry(2,2));quad.frustumCulled=false;scene.add(quad);
 const n=fine?128:64,noise=new T.WebGL3DRenderTarget(n,n,n);noise.depthBuffer=false;Object.assign(noise.texture,{wrapS:T.RepeatWrapping,wrapT:T.RepeatWrapping,wrapR:T.RepeatWrapping,minFilter:T.LinearFilter,magFilter:T.LinearFilter,generateMipmaps:false});
 const auto=renderer.autoClear,plain={depthTest:false,depthWrite:false,toneMapped:false},grain=new T.ShaderMaterial({uniforms:{depth:{value:0}},vertexShader:QUAD,fragmentShader:NOISE,...plain});renderer.autoClear=false;quad.material=grain;
 for(let i=0;i<n;i++){grain.uniforms.depth.value=(i+.5)/n;renderer.setRenderTarget(noise,i);renderer.render(scene,camera)}
 const w=fine?4096:2048,h=w/4,pano=new T.WebGLRenderTarget(w,h,{type:T.HalfFloatType,depthBuffer:false,wrapS:T.RepeatWrapping,generateMipmaps:false,minFilter:T.LinearFilter}),march=new T.ShaderMaterial({uniforms:{noise:{value:noise.texture},steps:{value:fine?150:56}},vertexShader:QUAD,fragmentShader:CLOUDS(dir),...plain});quad.material=march;
 // In tiles, so that no single piece of work holds the graphics card for long.
 pano.scissorTest=true;for(let y=0;y<4;y++)for(let x=0;x<8;x++){pano.scissor.set(x*w/8,y*h/4,w/8,h/4);renderer.setRenderTarget(pano);renderer.render(scene,camera);renderer.getContext().flush()}
 pano.scissorTest=false;renderer.setRenderTarget(null);renderer.autoClear=auto;noise.dispose();grain.dispose();march.dispose();
 const material=new T.ShaderMaterial({uniforms:{pano:{value:pano.texture},drift:{value:0}},side:T.BackSide,depthWrite:false,depthTest:false,fog:false,
  vertexShader:'varying vec3 way;void main(){way=mat3(modelMatrix)*position;gl_Position=projectionMatrix*viewMatrix*vec4((modelMatrix*vec4(position,1.)).xyz,1.);}',
  fragmentShader:`varying vec3 way;uniform sampler2D pano;uniform float drift;${airColour(dir)}
   void main(){vec3 d=normalize(way);float a=atan(d.y,d.x)/6.2831853+.5,e=asin(clamp(d.z,0.,1.))/1.5707963;vec4 c=textureLod(pano,vec2(a+drift,sqrt(e)),0.);
    vec3 sky=mix(clearSky(d),c.rgb,smoothstep(0.,.02,d.z));float sun=smoothstep(.99992,.99997,dot(d,SUN_DIR));gl_FragColor=vec4(sky+vec3(1.,.82,.55)*sun*46.*smoothstep(.3,1.,c.a),1.);
   }`});
 const dome=new T.Mesh(new T.SphereGeometry(1950,48,24),material);dome.renderOrder=-5;dome.frustumCulled=false;return dome
}
