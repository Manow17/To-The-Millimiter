// Front airbags: sewn nylon cushions that burst out of the wheel and the dashboard in 30 ms, then go limp and hang.
const SHAPE=`
uniform float full,limp;uniform vec3 size,sag;varying vec2 cloth;
float ripple(vec2 p){return sin(p.x*7.+2.*sin(p.y*5.))*.5+sin(p.y*11.+1.7*sin(p.x*8.+1.))*.3+sin((p.x-p.y)*19.)*.2;}
vec3 cushion(vec3 n){
 float rho=length(n.xy),turn=atan(n.y,n.x),pleat=pow(rho,7.)*sin(turn*26.)*.035,tuck=exp(-pow((rho-.38)*9.,2.))*.09;
 vec3 p=vec3(n.xy*(1.+pleat*.6),(n.z*.5+.5)*(1.-tuck)+pleat*.25-.13*exp(-rho*rho*22.)*step(0.,n.z));
 p.z=mix(p.z,p.z*.16+.1+.05*ripple(n.xy*1.6)*(n.z*.5+.5),limp);p.xy*=mix(1.,.76+.05*ripple(n.yx*1.3),limp);
 p.z+=(1.-full)*.5*ripple(n.xy*2.3+3.);p*=mix(vec3(.25,.25,.1),vec3(1.),full);
 p=p*size;p+=sag*limp*(.07+.1*smoothstep(-.6,1.,dot(n.xy,normalize(sag.xy+1e-5)))+.05*n.z);return p;
}
`;
export function airbag(T,parent,{at,out,size,envMap}){
 const uniforms={full:{value:0},limp:{value:0},size:{value:new T.Vector3(...size)},sag:{value:new T.Vector3()}};
 const material=new T.MeshStandardMaterial({color:0xd9d5cb,roughness:.88,side:T.DoubleSide,envMap,envMapIntensity:.6});
 material.onBeforeCompile=s=>{
  Object.assign(s.uniforms,uniforms);
  s.vertexShader=SHAPE+s.vertexShader.replace('#include <beginnormal_vertex>',`#include <beginnormal_vertex>
   vec3 n0=normalize(position),t0=normalize(abs(n0.z)<.9?cross(n0,vec3(0.,0.,1.)):cross(n0,vec3(1.,0.,0.))),s0=cross(n0,t0),p0=cushion(n0);objectNormal=normalize(cross(cushion(normalize(n0+t0*.02))-p0,cushion(normalize(n0+s0*.02))-p0)+n0*1e-6);cloth=n0.xy*(n0.z<0.?-1.:1.);`).replace('#include <begin_vertex>','vec3 transformed=p0;');
  // Weave, seams and the maker's stitching.
  s.fragmentShader='varying vec2 cloth;\n'+s.fragmentShader.replace('#include <map_fragment>',`#include <map_fragment>
   float r_=length(cloth),a_=atan(cloth.y,cloth.x),w_=fwidth(r_)+.0008,stitch=max((1.-smoothstep(w_,w_*2.+.002,abs(r_-.38)))*step(.45,fract(a_*42.)),(1.-smoothstep(w_,w_*2.+.003,abs(r_-.965)))*step(.4,fract(a_*70.)));
   vec2 q_=cloth*520.;float weave=.5+.25*sin(q_.x)*sin(q_.y),fine=clamp(1.-length(fwidth(q_))*.5,0.,1.);diffuseColor.rgb*=mix(1.,.92+.16*weave,fine);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.33,.3,.25),stitch*.7);`)
 };
 const mesh=new T.Mesh(new T.SphereGeometry(1,72,48),material);mesh.castShadow=mesh.receiveShadow=true;mesh.visible=false;mesh.frustumCulled=false;mesh.position.set(...at);
 mesh.quaternion.setFromUnitVectors(new T.Vector3(0,0,1),new T.Vector3(...out).normalize());parent.add(mesh);const down=new T.Vector3(),tilt=new T.Quaternion();
 // t: seconds since it fired, negative for not at all.
 return t=>{
  mesh.visible=t>=0;if(t<0)return
  const f=Math.min(1,t/.03);uniforms.full.value=f*f*(3-2*f);const l=Math.min(1,Math.max(0,(t-.18)/1.9));uniforms.limp.value=1-(1-l)**2.2;
  mesh.updateWorldMatrix(true,false);uniforms.sag.value.copy(down.set(0,0,-1).applyQuaternion(mesh.getWorldQuaternion(tilt).invert()))
 }
}
