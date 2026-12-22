// All distances in this rig are millimetres. The root converts once to cabin metres.
import {get} from './files.mjs?v=2'
const {sin,cos,PI,abs,min,max,sqrt,exp}=Math, tau=2*PI
const clip=(x,l=0,h=1)=>max(l,min(h,x)), smooth=x=>(x=clip(x),x*x*(3-2*x))
export function gripPose(rotation,side) {
 // Both hands track small corrections exactly. For longer turns the
 // upper hand feeds the rim back through its grip, then takes over.
 const d=-side*rotation, r=abs(d), sign=Math.sign(d)
 const initial=side>0 ? .347 : .402, limit=.447, stroke=.795-initial
 if(r<.29)return {angle:initial+d,loosen:0}
 const u=(r-limit)*1.62, phase=u+(sign<0?2.36:0)
 const target=initial+stroke*cos(phase)
 const mixed=initial+sign*(.29+.135*Math.tanh((r-.29)/.135))
 const release=smooth((r-.29)/.43)
 return {angle:mixed+(target-mixed)*release,
         loosen:release*(.5+.5*sign*Math.tanh(5*sin(phase)))}
}

export async function createDriver(T,scene,asset) {
 const V=T.Vector3, vec=(...a)=>new V(...a), group=new T.Group()
 group.scale.setScalar(.001);group.name='Driver';scene.add(group)
 let seed=33951
 const random=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296)
 function mesh(parent,g,m,name){
  const o=new T.Mesh(g,m);o.name=name;o.castShadow=o.receiveShadow=true;parent.add(o);return o
 }
 function material(color,extra={}){return new T.MeshStandardMaterial({color,roughness:.79,...extra})}
 function fabricMap(){
  const n=256, a=new Uint8Array(n*n*4)
  for(let y=0;y<n;y++)for(let x=0;x<n;x++){
   const k=4*(x+y*n),v=201+20*sin((x+y)*PI/4)+11*cos(x*PI*.5)+9*sin(y*PI*.5)+26*(random()-.5)
   a.set([v,v,v,255],k)
  }
  const t=new T.DataTexture(a,n,n);t.wrapS=t.wrapT=T.RepeatWrapping;t.generateMipmaps=true
  t.minFilter=T.LinearMipmapLinearFilter;t.magFilter=T.LinearFilter;t.anisotropy=4;t.needsUpdate=true
  return t
 }
 const twill=fabricMap()
 const cloth=c=>material(c,{map:twill,bumpMap:twill,bumpScale:.0019,roughness:.91,vertexColors:true,side:T.DoubleSide})
 const shirt=cloth(0x293342),denim=cloth(0x47566b),belt=cloth(0x4e443c)
 // Finer parallel warp yarns on the webbing, with a bound edge on both sides.
 belt.roughness=.69
 belt.onBeforeCompile=shader=>{
  shader.fragmentShader=shader.fragmentShader.replace('#include <map_fragment>',`
   #include <map_fragment>
   float u=vMapUv.x/.9;
   float border=min(u,1.-u);
   float thread=cos(u*6.283185*65.)*(1.-smoothstep(.003,.012,fwidth(u)));
   float selvedge=1.-smoothstep(.002,.012,abs(border-.047));
   diffuseColor.rgb*=1.+.13*thread+.45*selvedge-.14*(1.-smoothstep(0.,.04,border));
  `)
 }
 const skin=material(0xbb8061,{roughness:.55,vertexColors:true})
 // Mottling, pores and freckles are locked to the undeformed skin.
 const size=512,pixels=new Uint8Array(size*size*4)
 for(let i=0;i<pixels.length;i+=4)pixels.set([random()*255,random()*255,random()*255,255],i)
 const grain=new T.DataTexture(pixels,size,size);grain.wrapS=grain.wrapT=T.RepeatWrapping;grain.generateMipmaps=true;grain.minFilter=T.LinearMipmapLinearFilter;grain.magFilter=T.LinearFilter;grain.needsUpdate=true
 skin.onBeforeCompile=shader=>{
  shader.uniforms.pores={value:grain}
  shader.vertexShader='attribute vec3 rest; varying vec3 dermis;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n dermis=rest;')
  shader.fragmentShader='uniform sampler2D pores; varying vec3 dermis;\n'+shader.fragmentShader
   .replace('#include <color_fragment>',`#include <color_fragment>
    vec2 st=(dermis.xy+dermis.z*vec2(.51,-.71))*.001953125;
    vec3 n=texture2D(pores,st*1.52).rgb-.5;
    float marbling=texture2D(pores,st*.083).r-.5;
    float blood=texture2D(pores,st*.19).b-.5;
    float spots=smoothstep(.83,.99,texture2D(pores,st*.59).g);
    float hand=1.-smoothstep(54.,84.,dermis.z);
    float tendon=sin(dermis.z*.10+dermis.y*.062);
    float vessel=exp(-pow(abs(dermis.x-30.+3.*tendon+dermis.z*.08)/1.4,2.))*hand*smoothstep(29.,53.,dermis.z);
    diffuseColor.rgb*=1.-vessel*vec3(.118,.027,.014);
    diffuseColor.rgb*=1.+marbling*.17+blood*vec3(.023,.081,.099)+n.x*.16-spots*.42;`)
   .replace('#include <normal_fragment_maps>','#include <normal_fragment_maps>\nnormal=normalize(normal+n*.076);')
 }
 async function unpack(file){
  const path=asset(file)
  const bytes=await get(path.startsWith('data:')?path:path+'?v=11').then(r=>r.arrayBuffer())
  return new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
 }
 const data=await unpack('grip.bin')
 const [n,ni,nr]=new Uint32Array(data,0,3), raw=new Float32Array(data,12,n*6)
 const index=new Uint16Array(data,12+n*24,ni),ring=new Uint16Array(data,12+n*24+2*ni,nr)
 const attr=(g,name,a,k=3)=>g.setAttribute(name,new T.BufferAttribute(a,k))
 function geom(points,indices,colors,uv){
  let g=new T.BufferGeometry();attr(g,'position',new Float32Array(points));g.setIndex(indices)
  if(colors)attr(g,'color',new Float32Array(colors))
  if(uv)attr(g,'uv',new Float32Array(uv),2)
  g.computeVertexNormals();return g
 }
 function panel(parent,name,mat,rows,cols,fn){
  const pos=[],rgb=[],uv=[],faces=[]
  for(let i=0;i<=rows;i++)for(let j=0;j<=cols;j++){
   const [p,c=1,u=j/cols,v=i/rows]=fn(i/rows,j/cols)
   pos.push(...p);rgb.push(...(Array.isArray(c)?c:[c,c,c]));uv.push(u,v)
   const k=i*(cols+1)+j
   if(i<rows&&j<cols)faces.push(k,k+1,k+cols+1,k+1,k+cols+2,k+cols+1)
  }
  return mesh(parent,geom(pos,faces,rgb,uv),mat,name)
 }
 function cord(parent,points,r,color,name){
  const curve=new T.CatmullRomCurve3(points)
  return mesh(parent,new T.TubeGeometry(curve,points.length*2,r,6,false),material(color),name)
 }
 const nailMat=material(0xd69882,{vertexColors:true,roughness:.475,side:T.DoubleSide})
 function nail(parent,base,side){
  // Roll the nail bed toward the inside of the wheel. Cast obliquely to
  // follow the flank of the thumb all the way around the free edge.
  const roll=.415, nx=-sin(roll),nz=cos(roll)
  const a=vec(),b=vec(),c=vec(),triangles=[],ray=new T.Ray(vec(),vec(-nx,0,-nz)),hit=vec()
  for(let i=0;i<index.length;i+=3){
   a.fromArray(base,index[i]*3);b.fromArray(base,index[i+1]*3);c.fromArray(base,index[i+2]*3)
   if(max(a.y,b.y,c.y)<29||min(a.y,b.y,c.y)>60||min(a.x,b.x,c.x)>-13||
      max(a.x,b.x,c.x)<-48||max(a.z,b.z,c.z)<20)continue
   triangles.push([a.clone(),b.clone(),c.clone()])
  }
  return panel(parent,'Thumbnail',nailMat,26,20,(t,u)=>{
   const q=u*2-1,h=37.1+t*19.9+q*q*(2.65-4.8*t),y=h+(side>0?-4:1.3)
   const x=-27.2+.22*(h-39)+(side>0?-1.4:3.1)-y*y/348
   const w=q*(7.15-.64*q*q)*(1-.18*(2*t-1)**4)
   ray.origin.set(x+w*nz+nx*28,y,31-.105*(h-39)-w*nx+nz*28)
   let dist=Infinity
   for(const [a,b,c] of triangles)if(ray.intersectTriangle(a,b,c,false,hit))dist=min(dist,ray.origin.distanceTo(hit))
   if(!Number.isFinite(dist))throw Error('Nail projection missed its bed')
   const edge=smooth((t-.885+.026*q*q)*13),root=1-smooth((t+.1*q*q)*6)
   const fold=exp(-((t/.048)**2))+.72*q**12
   const light=.84+.139*(1-q*q)-.11*root+.06*sin(PI*t)+.014*cos(q*49)-.22*fold
   return [ray.at(dist-.19-.31*(1-q*q)*sin(t*PI),vec()),[light+.06*edge,light*.84+.30*edge+.11*root,light*.86+.31*edge+.12*root]]
  })
 }
 const center=vec(209,380,859),toward=vec(-cos(.326),0,sin(.326)),up=vec(sin(.326),0,cos(.326)),Z=vec(0,0,1)
 // A small steel field watch. Its strap is fitted to the same elliptical
 // sections as the forearm; the dial has a beveled crystal and inset indices.
 function wristwatch(parent) {
  const watch=new T.Group();watch.matrixAutoUpdate=false;parent.add(watch)
  const leather=material(0x39271f,{vertexColors:true,side:T.DoubleSide,roughness:.54})
  const metal=material(0xafb0aa,{metalness:.43,roughness:.26})
  const dial=material(0x172326,{roughness:.33}),light=material(0xe4ddbb)
  const base=new T.Group();watch.add(base)
  function disk(r,h,z,m){
   const o=mesh(base,new T.CylinderGeometry(r,r,h,64),m,'Watch')
   o.rotation.x=PI/2;o.position.z=z
  }
  function bezel(r,h,z,m){mesh(base,new T.TorusGeometry(r,h,10,64),m,'Bezel').position.z=z}
  const rx=26.75,ry=33.2
  panel(watch,'Leather strap',leather,8,72,(t,u)=>{
   const a=tau*u,edge=abs(t-.5)*2,k=1.6*edge**6
   return [vec((rx-k)*cos(a),(ry-k)*sin(a),(t-.5)*20),1-.4*edge**6]
  })
  for(const z of [-7.8,7.8]){
   const pts=Array.from({length:65},(_,j)=>vec(rx*cos(tau*j/64),ry*sin(tau*j/64),z))
   cord(watch,pts,.34,0x966d4b,'Saddle stitch')
  }
  base.rotation.y=.27;base.rotation.x=-PI/2
  base.position.set(6,31.4,0)
  disk(19.2,6.1,2.4,metal);disk(18.9,1,5.75,dial);bezel(18.55,1.35,6.34,metal)
  bezel(16.65,.43,6.48,light)
  const marks=new T.InstancedMesh(new T.BoxGeometry(1,1,1),light,60)
  const o=new T.Object3D()
  for(let i=0;i<60;i++){
   const a=i/60*tau,r=i%5?15.5:14.3
   o.position.set(r*cos(a),r*sin(a),6.48);o.rotation.z=a;o.scale.set(i%5?1:3.3,i%5?.4:1.13,.37);o.updateMatrix();marks.setMatrixAt(i,o.matrix)
  }
  base.add(marks)
  for(const side of [-1,1])for(const s of [-1,1]){
   const lug=mesh(base,new T.BoxGeometry(9,2.5,4),metal,'Strap lug')
   lug.position.set(side*17,s*10.4,.15);lug.rotation.y=side*.38
  }
  const ticks=[];base.scale.x=-1
  for(const [len,w,z,mat] of [[10,1.7,6.85,light],[14,1.12,7.15,light],[15,.53,7.43,material(0xd05e33)]]){
   const hand=mesh(base,new T.BoxGeometry(w,len,.26),mat,'Watch hand')
   ticks.push([hand,len,z])
  }
  disk(1.3,1.08,7,metal)
  disk(16.95,.16,7.81,material(0x9cc4d5,{transparent:true,opacity:.105,roughness:.11,depthWrite:false}))
  let last=-1
  watch.tick=()=>{
   const now=new Date()
   if(now.getSeconds()===last)return
   last=now.getSeconds()
   const angles=[now.getHours()/12+now.getMinutes()/720,now.getMinutes()/60+last/3600,last/60]
   ticks.forEach(([hand,len,z],i)=>{
    const a=angles[i]*tau
    hand.rotation.z=-a;hand.position.set(.4*len*sin(a),.4*len*cos(a),z)
   })
  }
  return watch
 }
 // A single fabric surface across the shoulders. Continue the two open rings
 // of the sculpt through the forearm to the rib-knit cuff.
 function garment(blob){
  const [nv,nt,nl,nr]=new Uint32Array(blob,0,4)
  const raw=new Float32Array(blob,16,6*nv)
  const tri=Array.from(new Uint16Array(blob,16+24*nv,nt))
  const positions=[],colors=[],uv=[],rings=[],rows=42
  for(let i=0;i<nv;i++){
   const j=i*6,x=raw[j],y=raw[j+1],z=raw[j+2],k=raw[j+3]
   positions.push(x,y,z);colors.push(k,k,k);uv.push((y+.57*x)/123,(z-.46*x)/123)
  }
  for(const s of [1,-1]){
   const count=s>0?nl:nr,offset=16+nv*24+nt*2+(s>0?0:2*nl)
   const cut=Array.from(new Uint16Array(blob,offset,count)),first=positions.length/3
   const info={cut,first,count,elbow:vec(),wrist:vec(),q:new T.Quaternion(),local:[],s}
   rings.push(info)
   for(let i=0;i<rows;i++){
    const t=(i+1)/rows
    for(let j=0;j<count;j++){
     const v=cut[j]*6,a=Math.atan2(raw[v+2]-686,raw[v+1]-383-s*256)
     const fold=.86*sin(17*t+2.7*cos(2*a+1.6*t)+s)+.33*sin(36*t+3.1*cos(3*a+t))+.26*sin(5*a+4*t)
     const cuff=smooth((t-.725)/.057),rib=.24*cos(a*36)
     const edge=exp(-(((t-.79)/.017)**2))+.9*exp(-(((t-.936)/.017)**2))
     const r=55.5-10*t-9*t*t+(1-cuff)*(1.55*fold+3*exp(-(((t-.69)/.07)**2)))
     const color=(.88+.055*fold)*(1-.13*cuff-.20*edge-.44*smooth((t-.954)/.046)+rib*cuff*.58)
     info.local.push([cos(a),sin(a),r,color])
     positions.push(0,0,0);colors.push(color,color,color);uv.push(a*.41,t*1.82)
     const b=first+i*count+j,c=first+i*count+(j+1)%count,k=i?b-count:cut[j],l=i?c-count:cut[(j+1)%count]
     tri.push(k,l,b,l,c,b)
    }
   }
  }
  const geo=geom(positions,tri,colors,uv),obj=mesh(group,geo,shirt,'Continuous long sleeve shirt')
  obj.frustumCulled=false
  const p=geo.attributes.position.array,U=vec(1,0,0),P=vec(),Q=vec(),R=vec(),D=vec(),B=vec()
  function pose(lean,sway){
   const dx=lean*.57,dy=sway*.56,dz=-lean*.11
   for(const r of rings){
    const {wrist,elbow,q}=r
    D.subVectors(wrist,elbow).normalize();q.setFromUnitVectors(U,D)
   }
   for(let i=0;i<nv;i++){
    const j=i*6,x=raw[j],y=raw[j+1],z=raw[j+2],w=raw[j+4],k=raw[j+5]
    const {elbow:e,q,s}=rings[y>383?0:1]
    P.set(x+dx+w*(e.x+54-dx),y+dy+w*(e.y-383-s*256-dy),z+dz+w*(e.z-686-dz))
    if(k>0)P.lerp(Q.set(x+54,y-383-s*256,z-686).applyQuaternion(q).add(e),k*.46)
    P.toArray(p,3*i)
   }
   for(const r of rings){
    const {elbow:e,wrist:w,s,first,count,q}=r
    D.subVectors(w,e);const length=D.length();D.normalize()
    Q.set(0,1,0).applyQuaternion(q);R.set(0,0,1).applyQuaternion(q)
    const end=s>0?.252:.071,stop=length*(1-end)
    const {basis,transform}=r,F=vec(),G=vec(),N=vec(),Y=vec(),H=vec(),rot=new T.Quaternion()
    for(let i=0;i<rows;i++){
     const t=(i+1)/rows,dist=62+(stop-62)*t
     const u=clip(1-dist/length),h=u*(basis.length-1)
     const j=min(basis.length-2,Math.floor(h)),v=h-j,f=basis[j],g=basis[j+1]
     const blend=smooth(t/.60)
     B.copy(e).addScaledVector(D,dist).lerp(P.copy(f.c).lerp(g.c,v).applyMatrix4(transform),blend)
     F.copy(f.x).lerp(g.x,v);G.copy(f.y).lerp(g.y,v)
     N.crossVectors(F,G).negate().transformDirection(transform)
     F.transformDirection(transform);G.transformDirection(transform)
     rot.setFromUnitVectors(D,N)
     Y.copy(Q).applyQuaternion(rot);H.copy(R).applyQuaternion(rot)
     const cuff=smooth((t-.647)/.155),hem=smooth((t-.95)/.05)
     const rx=22+10*u+12*exp(-(((u-.68)/.31)**2)),ry=29+8*u+10*exp(-(((u-.68)/.31)**2))
     for(let k=0;k<count;k++){
      const n=i*count+k,[ca,sa,radius]=r.local[n]
      P.copy(Y).multiplyScalar(ca).addScaledVector(H,sa)
      const skinR=1/sqrt((P.dot(F)/rx)**2+(P.dot(G)/ry)**2)
      const wall=skinR+5.9+.36*cos(k*PI)+.9*sin(t*34)-hem*8.9
      P.multiplyScalar(radius*(1-cuff)+wall*cuff).add(B)
      // Ease from the partially flexed inside elbow into the forearm.
      if(t<.51){
       const a=r.cut[k],u=raw[a*6+1]-383-s*256,v=raw[a*6+2]-686
       const pull=1-smooth(t/.51)
       const x=62*D.x+u*Q.x+v*R.x+e.x
       const y=62*D.y+u*Q.y+v*R.y+e.y
       const z=62*D.z+u*Q.z+v*R.z+e.z
       P.x+=pull*(p[3*a]-x);P.y+=pull*(p[3*a+1]-y);P.z+=pull*(p[3*a+2]-z)
      }
      P.toArray(p,3*(first+n))
     }
    }
   }
   geo.attributes.position.needsUpdate=true;geo.computeVertexNormals()
  }
  return {rings,pose,beltMesh:new Float32Array(blob.slice(16+24*nv+2*(nt+nl+nr)))}
 }
 const top=garment(await unpack('shirt.bin'))
 function arm(side){
  const hand=new T.Group();hand.matrixAutoUpdate=false;group.add(hand)
  const watch=side===1?wristwatch(hand):null
  const rows=42, pos=new Float32Array((n+nr*rows)*3), rest=pos.slice(),col=pos.slice(),tri=Array.from(index)
  const base=new Float32Array(n*3),bend=[]
  for(let i=0;i<n;i++){
   let [x,y,z,r,g,b]=raw.subarray(i*6,i*6+6)
   // Follow the toroidal rim across the breadth of the palm.
   // The left thumb lies inward over the spoke. The right lies slightly
   // farther up the inner leather, as in the two different reference grips.
   const opposed=smooth((-x+6)/24)*smooth((y+1)/26)*smooth((z-9)/13)
   if(side>0){x-=1.4*opposed;y-=4*opposed}else{x+=3.1*opposed;y+=1.3*opposed}
   const rad=Math.hypot(x,z), pad=smooth((31-rad)/10)
   const fit=max(19.08,rad-pad*3.1)
   x*=fit/rad;z*=fit/rad
   x-=y*y/348*(1-smooth((z-39)/38))
   // Leave clearance behind the swept spokes even while sliding the grip.
   if(z<-8&&x<19)z-=11.8*smooth((-z-8)/12)*smooth((19-x)/14)
   // Taut skin over the metacarpals, fine folds at the base of the thumb.
   const dorsum=smooth((x-16)/20)*smooth((z-9)/15)*(1-smooth((z-51)/23))
   const lane=(y+z*.55+3)*.31
   const relief=dorsum*(.63*cos(lane)+.28*cos(lane*2))
   x+=relief;z+=.52*relief
   const shadows=1+.07*relief-.11*exp(-(((y-28+x*.13)/1.2)**2))*smooth((2-x)/10)
   const flush=exp(-(((y-28)/6)**2))*smooth((5-x)/14)
   base.set([x,y,z],i*3);col.set([r*shadows,g*shadows*(1-.09*flush),b*shadows*(1-.08*flush)],i*3)
   if(z>44)bend.push(i)
  }
  const plate=nail(hand,base,side).geometry, nailPos=plate.attributes.position, nailRest=nailPos.array.slice()
  pos.set(base);rest.set(base)
  const angle=Array.from(ring,i=>Math.atan2((base[i*3+1]+44)/29,(base[i*3]-21)/22))
  for(let h=0;h<rows;h++)for(let j=0;j<nr;j++){
   const a=n+h*nr+j,b=n+h*nr+(j+1)%nr,i=h?a-nr:ring[j],k=h?b-nr:ring[(j+1)%nr]
   tri.push(i,k,a,k,b,a)
   const t=(h+1)/rows,q=angle[j]
   const vein=exp(-((cos(q)-.42-.14*sin(t*9))**2)/.003)*max(0,sin(q))*sin(PI*t)
   const shade=(watch?1-.44*exp(-(((t-.143)/.067)**4)):1)*(1-.12*smooth((t-.05)/.7))*(1-.31*smooth((t-.77)/.22))*(1-.078*cos(q)+.036*sin(4*q+t*7))
   col.set([shade*(1-.15*vein),shade*(1-.04*vein),shade*(1+.015*vein)],3*a)
   rest.set([21+cos(q)*(22+15*t),-44+sin(q)*(29+12*t),82+t*253],3*a)
  }
  const g=geom(pos,tri,col);attr(g,'rest',rest)
  const body=mesh(hand,g,skin,side>0?'Left hand and forearm':'Right hand and forearm');body.frustumCulled=false
  const p=g.attributes.position.array
  // Bend the distal thumb along an arc. Skin and nail share the same
  // deformation in rim coordinates, including the curve of the leather.
  const thumb=[],hinge=side>0?17:22.3
  for(let i=0;i<base.length;i+=3)if(base[i]<-10&&base[i+1]>hinge&&base[i+2]>16)thumb.push(i)
  function flex(dst,src,i,angle){
   const x=src[i],y=src[i+1],z=src[i+2],h=y-hinge
   const arc=min(22,h),a=angle*arc/22, r=22/angle
   const d=z-32,tip=h-arc
   const Y=hinge+(r+d)*sin(a)+tip*cos(a)
   const Z=32-r+(r+d)*cos(a)-tip*sin(a)
   const weight=smooth((-x-10)/10)*smooth((z-16)/5)
   dst[i]=x+weight*((y*y-Y*Y)/348-(side>0?2.65:4.15)*(a/.92)**2)
   dst[i+1]=y+weight*(Y-y);dst[i+2]=z+weight*(Z-z)
  }
  function curlThumb(angle){
   for(const i of thumb)flex(p,base,i,angle)
   for(let i=0;i<nailRest.length;i+=3)flex(nailPos.array,nailRest,i,angle)
   nailPos.needsUpdate=true;plate.computeVertexNormals()
  }
  // Recompute normals only for the moving parts of the hand and arm.
  const normals=g.attributes.normal.array,mutable=new Uint8Array(p.length/3),active=[],moving=[]
  for(const i of bend)mutable[i]=1
  for(const i of thumb)mutable[i/3]=1
  mutable.fill(1,n)
  for(let i=0;i<mutable.length;i++)if(mutable[i])active.push(i*3)
  for(let i=0;i<tri.length;i+=3){
   const a=tri[i],b=tri[i+1],c=tri[i+2]
   if(mutable[a]||mutable[b]||mutable[c])moving.push(a*3,b*3,c*3)
  }
  const faces=new Uint32Array(moving)
  function shadeMovingSkin(){
   for(let j=0;j<active.length;j++){
    const i=active[j];normals[i]=normals[i+1]=normals[i+2]=0
   }
   for(let j=0;j<faces.length;j+=3){
    const a=faces[j],b=faces[j+1],c=faces[j+2]
    const x=p[b]-p[a],y=p[b+1]-p[a+1],z=p[b+2]-p[a+2]
    const u=p[c]-p[a],v=p[c+1]-p[a+1],w=p[c+2]-p[a+2]
    const nx=y*w-z*v,ny=z*u-x*w,nz=x*v-y*u
    for(let k=j;k<j+3;k++){
     const i=faces[k];if(!mutable[i/3])continue
     normals[i]+=nx;normals[i+1]+=ny;normals[i+2]+=nz
    }
   }
   for(let j=0;j<active.length;j++){
    const i=active[j],x=normals[i],y=normals[i+1],z=normals[i+2]
    const len=1/sqrt(x*x+y*y+z*z+1e-20)
    normals[i]=x*len;normals[i+1]=y*len;normals[i+2]=z*len
   }
   g.attributes.normal.needsUpdate=true
  }
  const clothArm=top.rings[side>0?0:1]
  // Trim the hidden forearm beneath the knitted cuff.
  g.setDrawRange(0,ni+nr*6*(side>0?14:7))
  // Hair follows the same section frames as the skin, including wrist rotation.
  const hairs=[],lines=new T.BufferGeometry(),hairRGB=[]
  for(let i=0;i<3750;i++){
   const a=random()*tau,t=.018+.87*random()
   if(t>(watch?.24:.11)||(watch&&abs(t-.147)<.048))continue
   if(random()>.56+.36*cos(a)+.21*sin(a)||random()>(.48+t)*smooth(t/.36))continue
   const len=(2.4+random()*6.2)/250,drift=(random()-.35)*.24
   const value=.065+random()*.13
   hairs.push([t,a,len,drift,.25+random()*1.05])
   for(let j=0;j<4;j++)hairRGB.push(value,value*.61,value*.4)
  }
  attr(lines,'position',new Float32Array(hairs.length*12));attr(lines,'color',new Float32Array(hairRGB))
  const fuzz=new T.LineSegments(lines,new T.LineBasicMaterial({transparent:true,opacity:.224,depthWrite:false,vertexColors:true}))
  fuzz.frustumCulled=false;hand.add(fuzz)
  const qTurn=new T.Quaternion(),tmp=new V(),pivot=vec(21,-44,82.6),start=vec(21,-29,51)
  const wrist=new V(),elbow=new V(),rot=new T.Quaternion(),joint=new V(),axis=new V()
  const frames=Array.from({length:rows+1},()=>({c:new V(),x:new V(),y:new V()}))
  // Cache local section coordinates once. Only the supporting bones move.
  clothArm.basis=frames;clothArm.transform=hand.matrix
  function sample(h,a,extra=0){
   const t=h/rows,m=sin(PI*t),r=extra+m*(1.91*cos(3*a+1.2*t)+1.63*sin(2*a-3*t))+
    .65*exp(-(((cos(a)-.42-.14*sin(t*9))/.091)**2))*max(0,sin(a))*m
   const bump=exp(-(((t-.68)/.31)**2)),root=exp(-(((t-.065)/.038)**2)),end=1-.91*smooth((t-.895)/.105)
   return [frames[h],((22+10*t+12*bump+root*.53)*end+r)*cos(a),((29+8*t+10*bump+root*.44)*end+r)*sin(a)]
  }
  function surface(out,s){return out.copy(s[0].c).addScaledVector(s[0].x,s[1]).addScaledVector(s[0].y,s[2])}
  const sections=frames.map((_,i)=>angle.map(q=>sample(i,q)))
  function follicle(t,a,lift){
   const u=clip(t)*rows,h=min(rows-1,Math.floor(u))
   return [sample(h,a,lift),sample(h+1,a,lift),u-h]
  }
  const roots=hairs.map(([t,a,len,drift,lift])=>[follicle(t,a,-.18),follicle(t-len*.54,a+drift*.38,lift),follicle(t-len,a+drift,lift*.6)])
  function strand(s,buffer,i){surface(tmp,s[0]).lerp(surface(joint,s[1]),s[2]).toArray(buffer,i)}
  let prevAngle=Infinity,prevLoose=Infinity,prevLean=Infinity,prevSway=Infinity,prevCurl=Infinity
  return (turn,lean,sway)=>{
   watch?.tick()
   const {angle:a,loosen}=gripPose(turn,side)
   // Ease the thumb open as the two pairs of spokes sweep under its pad.
   const local=Math.asin(sin(a+side*turn+(side>0?.265:.305)))
   const clear=min(smooth((abs(local-.31)-.224)/.12),smooth((abs(local+.735)-.23)/.12))
   const shuffle=smooth((abs(turn)-.29)/.48)
   const curl=.155+.765*clear*(1-.42*shuffle-.16*loosen)
   if(abs(a-prevAngle)<.0008&&abs(loosen-prevLoose)<.008&&abs(lean-prevLean)<.45&&abs(sway-prevSway)<.45&&abs(curl-prevCurl)<.001)return false
   prevAngle=a;prevLoose=loosen;prevLean=lean;prevSway=sway
   const outward=vec(0,side*cos(a),0).addScaledVector(up,sin(a))
   const tangent=vec(0,-side*sin(a),0).addScaledVector(up,cos(a))
   const grip=center.clone().addScaledVector(outward,174+loosen*3).addScaledVector(toward,loosen*2.7)
   hand.matrix.makeBasis(outward,tangent,toward).setPosition(grip);hand.matrixWorldNeedsUpdate=true
   const inverse=hand.matrix.clone().invert()
   const shoulder=vec(-148+lean,383+side*178+sway,930-.20*lean)
   wrist.copy(pivot).applyMatrix4(hand.matrix)
   // Intersection of the upper arm and forearm reach spheres, with an
   // outward elbow pole and clearance for the centre console and thighs.
   const D=wrist.clone().sub(shoulder),d=D.length();D.normalize()
   const reach=clip((d*d+279**2-244**2)/(2*d),0,278)
   const pole=vec(.05,side*.44,-1);pole.addScaledVector(D,-pole.dot(D)).normalize()
   elbow.copy(shoulder).addScaledVector(D,reach).addScaledVector(pole,sqrt(279**2-reach**2))
   elbow.y=383+side*clip((elbow.y-383)*side,232,277)
   elbow.z=max(elbow.z,682);elbow.x=max(elbow.x,-94)
   clothArm.elbow.copy(elbow)
   elbow.applyMatrix4(inverse)
   axis.copy(elbow).sub(pivot).normalize()
   qTurn.setFromUnitVectors(Z,axis)
   // Blend rotation through the carpus. No individual rolling of finger joints.
   rot.identity().slerp(qTurn,.365)
   wrist.copy(pivot).sub(start).applyQuaternion(rot).add(start)
   clothArm.wrist.copy(wrist).applyMatrix4(hand.matrix)
   const delta=wrist.clone().sub(pivot)
   for(let j=0;j<bend.length;j++){
    const i=bend[j]*3
    tmp.fromArray(base,i)
    const w=smooth((tmp.z-44)/38)
    tmp.sub(pivot).applyQuaternion(rot).add(pivot).add(delta)
    p[i]=base[i]+w*(tmp.x-base[i]);p[i+1]=base[i+1]+w*(tmp.y-base[i+1]);p[i+2]=base[i+2]+w*(tmp.z-base[i+2])
   }
   if(curl!==prevCurl){curlThumb(curl);prevCurl=curl}
   axis.copy(elbow).sub(wrist).normalize();qTurn.setFromUnitVectors(Z,axis)
   for(let i=0;i<=rows;i++){
    const t=i/rows,f=frames[i]
    f.t=t;f.c.copy(wrist).lerp(elbow,t).addScaledVector(axis,22*smooth((t-.86)/.14))
    // Cubic wrist transition with an outgoing tangent normal to the wrist ring.
    const blend=t*(1-t)**3*min(270,wrist.distanceTo(elbow))
    joint.copy(Z).applyQuaternion(rot).sub(axis)
    f.c.addScaledVector(joint,blend)
    const turnQ=rot.clone().slerp(qTurn,smooth(t*3.4))
    f.x.set(1,0,0).applyQuaternion(turnQ);f.y.set(0,1,0).applyQuaternion(turnQ)
    if(i)for(let j=0;j<nr;j++)surface(tmp,sections[i][j]).toArray(p,(n+(i-1)*nr+j)*3)
   }
   if(watch){
    const f=frames[6]
    watch.matrix.makeBasis(f.x,f.y,joint.crossVectors(f.x,f.y)).setPosition(f.c)
    watch.matrixWorldNeedsUpdate=true
   }
   const out=lines.attributes.position.array
   for(let i=0;i<hairs.length;i++){
    const q=roots[i],k=i*12
    strand(q[0],out,k);strand(q[1],out,k+3)
    out[k+6]=out[k+3];out[k+7]=out[k+4];out[k+8]=out[k+5]
    strand(q[2],out,k+9)
   }
   lines.attributes.position.needsUpdate=true
   g.attributes.position.needsUpdate=true;shadeMovingSkin()
   return true
  }
 }
 const arms=[arm(1),arm(-1)]
 // The GS automatic uses one operating foot. Keep the heel close to the
 // carpet and lift the forefoot clear while crossing between pedal faces.
 const gas=vec(569,296,397),brake=vec(569,483,410),rest=vec(512,602,402)
 const normal=vec(-cos(.42),0,sin(.42)),along=vec(sin(.42),0,cos(.42))
 const rubber=material(0x1d1d1c),welt=material(0x494843)
 const footrest=new T.Group();group.add(footrest);footrest.position.copy(rest)
 footrest.rotation.y=.42
 mesh(footrest,new T.BoxGeometry(28,92,153),rubber,'Footrest')
 for(let j=-4;j<=4;j++)mesh(footrest,new T.BoxGeometry(3,4,137),welt,'Footrest ribs').position.set(-14,j*9,0)
 function leg(s){
  const left=s>0,boot=new T.Group();group.add(boot)
  // Basketball low-top built on a contoured last. Distances are in mm.
  // t runs from the heel to the toe, u runs across the shoe. The ball
  // of the rubber outsole remains the datum for pedal and floor contact.
  const cream=0xefece3,white=0xf6f5f0,ink=0x192638,scarlet=0xb43832
  const leather=(color,roughness=.54)=>{
   const m=material(color,{vertexColors:true,roughness,side:T.DoubleSide})
   m.onBeforeCompile=shader=>{
    shader.uniforms.leatherGrain={value:grain}
    shader.vertexShader='varying vec3 hidePosition;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n hidePosition=position;')
    shader.fragmentShader='uniform sampler2D leatherGrain; varying vec3 hidePosition;\n'+shader.fragmentShader
     .replace('#include <color_fragment>',`#include <color_fragment>
      vec2 uvHide=vec2(hidePosition.y+.24*hidePosition.z,hidePosition.z+.52*hidePosition.x)/512.;
      vec3 pore=texture2D(leatherGrain,uvHide*1.35).rgb-.5;
      float pebble=texture2D(leatherGrain,uvHide*.6+.0007*pore.xy).r-.5;
      diffuseColor.rgb*=1.+pore.y*.16+pebble*.105;`)
     .replace('#include <normal_fragment_maps>','#include <normal_fragment_maps>\n normal=normalize(normal+.11*pore);')
   }
   return m
  }
  const upper=leather(white),navy=leather(ink,.61),trim=leather(0xced0cc),foam=leather(cream,.83)
  const treadMat=leather(0x293342,.9), lining=cloth(0x273244),tongue=cloth(0xf6f4ee),red=leather(scarlet)
  const shoeName=left?'Left shoe':'Right shoe'
  const outline=t=>sqrt(max(.000025,1-clip(1-t/.142)**2-clip((t-.815)/.185)**2))
  const width=t=>outline(t)*(43.7-4.3*exp(-(((t-.37)/.14)**2))+9.4*exp(-(((t-.737)/.22)**2)))
  const axisPoint=(t,x,h)=>{
   const q=-132+193*t,b=min(q,0),tip=max(q,0)
   return vec(.40776*q-.0054*b*b-.0038*tip*tip-.91309*h,
    x-s*4.8*smooth((t-.62)/.33),.91309*q+.00236*b*b+.40776*h)
  }
  const soleH=t=>17+6*exp(-(((t-.20)/.22)**2))+1.2*sin(PI*t)
  const arch=t=>3.1*exp(-(((t-.392)/.114)**2))
  const outsole=(t,u)=>axisPoint(t,width(t)*u,1.35*u**4+arch(t)*abs(u)**3)
  const bottom=panel(boot,shoeName,treadMat,72,24,(t,u)=>[outsole(t,2*u-1),.64,u*1.6,t*3.1])
  // Layered rubber, foxing, foam midsole and a recessed stitch channel.
  for(const sign of [-1,1]){
   const band=(name,mat,start,end,lip,color)=>{
    panel(boot,name,mat,80,6,(t,u)=>{
     const h=soleH(t),lo=1.35+arch(t),y=start+u*(end-start)
     return [axisPoint(t,sign*(width(t)+outline(t)*(lip+.39*sin(PI*u)-1.5*y**4)),lo+(h-lo)*y),
      color*(.83+.17*sin(u*PI)),t*3,u*.6]
    })
   }
   band('Rubber sidewall',treadMat,0,.252,.24,.82)
   band('Cushioned midsole',foam,.252,.68,.5,.96)
   band('Recessed welt',trim,.68,.78,-.32,.68)
   band('Rolled top edge',foam,.78,1,.28,1)
  }
  // The toe box is low and broad. The instep rises into the padded tongue.
  const shell=(t,u,lift=0)=>{
   const a=clip(u,-1,1)*PI*.5,cap=outline(t)
   const height=26+34*exp(-(((t-.325)/.242)**2))+13*(1-smooth(t/.25))+7*exp(-(((t-.794)/.14)**2))
   const crease=exp(-(((t-.68-.02*cos(a*3))/.065)**2))*(.48*sin(t*134+2.7*sin(a))+.24*cos(193*t-4*a))
   const top=cap*((height+crease)*(max(0,cos(a))**.61)+2.4*sin(PI*t))
   const lateral=(width(t)-1.25*cap)*sin(a)
   const point=axisPoint(t,lateral+cap*lift*sin(a),soleH(t)+top+cap*lift*cos(a))
   return point
  }
  const guard=t=>(.53-.089*smooth((t-.61)/.163))*sqrt(max(0,1-clip((t-.763)/.152)**2))
  const eyeLine=t=>.338-.143*smooth((t-.25)/.405)
  const patch=(name,mat,start,end,sides,lift,shade=1,rows=36,cols=26)=>{
   panel(boot,name,mat,rows,cols,(v,u)=>{
    const t=start+v*(end-start),[l,r]=sides(t,v),x=l+u*(r-l)
    let ao=1
    if(mat===upper){
     ao*=1-.47*exp(-(((abs(x)-guard(t))/.057)**2))*smooth((t-.59)/.08)
     ao*=1-.39*exp(-(((abs(x)-eyeLine(t)-.18)/.074)**2))*(1-smooth((t-.61)/.075))
     ao*=1-.28*exp(-(((t-.671)/.038)**2))*(1-smooth(abs(x)/.39))
    }
    if(mat===tongue)ao*=.54+.12*cos(t*126+.44)+.12*cos(x*14)
    if(mat===navy)ao*=.92+.19*cos((t-.78)*7)-.13*exp(-((u-.04)**2)/.015)
    return [shell(t,x,typeof lift==='function'?lift(t,x):lift),
     shade*ao*(.71+.29*cos(x*PI*.88))*(.49+.51*smooth((t-.18)/.60)),x*1.6,t*3.5]
   })
  }
  patch('Tumbled leather upper',upper,0,1,()=>[-1,1],0,.89,106,68)
  const curve=(name,pts,r,color)=>cord(boot,pts,r,color,name)
  const line=(n,fn)=>Array.from({length:n},(_,i)=>fn(i/(n-1)))
  // Overlays wrap around the same surface as the grain and perforations.
  for(const side of [-1,1]){
   patch('Toe mudguard',navy,.6,1,t=>[side*guard(t),side],1.45,.99,91,24)
   patch('Heel counter',navy,.005,.35,(t,v)=>[side*(.04+.84*smooth(v)),side],1.5,.9)
   patch('Eyestay underlay',trim,.242,.679,t=>[side*(eyeLine(t)-.037),side*(eyeLine(t)+.23)],1.26)
   patch('Leather eyestay',navy,.255,.664,t=>[side*(eyeLine(t)-.027),side*(eyeLine(t)+.192)],2.04)
   // A tapered sweeping stripe and a contrasting heel tab.
   patch('Swept quarter accent',navy,.116,.61,(t,v)=>{
    const lower=.515+.298*sin(v*PI*.83),taper=.026+.154*sin(PI*v)**.62
    return [side*(lower-taper),side*(lower+.03)]
   },2.3,1,44,9)
   patch('Red heel detail',red,.034,.18,(t,v)=>[side*(.47+.25*v),side*(.54+.19*v)],2.82,.97,14,4)
   // Two rows of short, raised lockstitches follow the rounded vamp.
   for(const offset of [.023,.055]){
    const path=v=>{
     const angle=max(0,(v-.394)/.606)*PI/2
     const t=v<.394?.6+.163*v/.394:.763+(.152+offset*.29)*sin(angle)
     const u=(.53-.089*smooth((t-.61)/.163)+offset)*cos(angle)
     return shell(t,u*side,1.76)
    }
    const stitches=[]
    for(let i=0;i<32;i++)stitches.push(path(i/32),path((i+.72)/32))
    const thread=new T.LineSegments(new T.BufferGeometry().setFromPoints(stitches),new T.LineBasicMaterial({color:0x788496}))
    boot.add(thread)
   }
   curve('Eyestay thread',line(24,v=>{
    const t=.266+.389*v
    return shell(t,side*(eyeLine(t)+.157),2.44)
   }),.44,0x9ca5ae)
  }
  patch('Padded mesh tongue',tongue,.234,.671,t=>[-eyeLine(t),eyeLine(t)],
   (t,u)=>1.4+3.3*(1-(u/eyeLine(t))**2),.9)
  patch('Woven tongue label',navy,.299,.385,()=>[-.137,.137],5.4,1,10,12)
  patch('Embroidered tongue flash',red,.317,.36,(t,v)=>[-.096+.098*v,.005+.103*v],5.94,1,8,7)
  patch('Ankle collar',lining,.062,.28,t=>[-.60,.60],(t,u)=>1.1+4*sin(PI*(t-.062)/.218)**2,.66)
  // Small repeated details are batched below, including recessed vent holes
  // in the vamp, eyelet rings and woven flat laces.
  const dots=[],rings=[],recesses=[]
  function ornament(list,t,u,lift,r){
   const center=shell(t,u,lift)
   const A=shell(t+.001,u,lift).sub(center).normalize(),B=shell(t,u+.001,lift).sub(center).normalize()
   const N=vec().crossVectors(A,B).normalize()
   B.crossVectors(N,A).normalize()
   list.push(new T.Matrix4().makeBasis(A,B,N).scale(vec(r,r,r)).setPosition(center))
  }
  for(let row=0;row<5;row++){
   const count=9-row
   for(let j=0;j<count;j++){
    const u=(j-(count-1)*.5)*.084,t=.693+.0325*row+.061*u*u
    if(abs(u)<guard(t)-.055){ornament(recesses,t,u,.24,1.63);ornament(dots,t,u,.40,1.12)}
   }
  }
  const laceMaterial=cloth(0xf9f6ec)
  for(let row=0;row<6;row++){
   const t=.391+.0495*row
   for(const sign of [-1,1]){
    const x=sign*(eyeLine(t)+.071)
    ornament(rings,t,x,2.52,3.54);ornament(dots,t,x,2.78,2.48)
    if(row===5)continue
    panel(boot,'Woven flat lace',laceMaterial,19,6,(v,u)=>{
     const a=t+v*.0495+(u-.5)*.025
     const y=sign*(1-2*v)*(eyeLine(a)+.071)
     const lift=2.95+(4.37+sign*.94)*sin(PI*v)**.59+.47*sin(PI*u)
     return [shell(a,y,lift),(.56+.42*sin(PI*u))*(.65+.32*sin(PI*v))*(sign<0?.84:1),v*.8,u*.15]
    })
   }
  }
  function batch(items,g,color,name){
   const o=new T.InstancedMesh(g,material(color,{side:T.DoubleSide}),items.length)
   o.name=name;items.forEach((m,i)=>o.setMatrixAt(i,m));o.receiveShadow=true;boot.add(o)
  }
  batch(recesses,new T.CircleGeometry(1,12),0xa9a59e,'Punched edges')
  batch(dots,new T.CircleGeometry(1,12),0x27272a,'Vent and eyelet recesses')
  batch(rings,new T.TorusGeometry(.86,.14,6,16),0x9c9fa1,'Eyelets')
  const tread=bottom.geometry.attributes.position
  const support=Array.from({length:73},(_,i)=>vec().fromBufferAttribute(tread,i*25+12))
  // Loft a continuous hip, kneecap and shin. The seam follows the cloth,
  // with only a fraction of a millimetre of displacement on the thigh.
  const controls=[
   [-91,81,556,78,66],[-21,85,563,81,72],[105,100,571,79,71],
   [210,117,583,70,65],[285,124,588,64,61],[327,126,587,62,60],
   [359,126,569,59,57],[377,125,538,56,55],[392,122,493,53,52],
   [404,120,445,48,48],[416,119,399,44,43],[422,118,378,44,42]]
  const path=new T.CatmullRomCurve3(controls.map(([x,y,z])=>vec(x,383+s*y,z)))
  const shape=new T.CatmullRomCurve3(controls.map(([x,y,z,w,h])=>vec(w,h,0)))
  const rows=82,cols=56,anchors=[]
  for(let i=0;i<=rows;i++){
   const t=i/rows,c=path.getPoint(t),d=path.getTangent(t),r=shape.getPoint(t)
   const up=vec(-d.z,0,d.x).normalize()
   anchors.push({c,up,r})
  }
  const legMesh=panel(group,left?'Left trouser leg':'Right trouser leg',denim,rows,cols,(t,u)=>{
   const a=tau*u,{c,up,r}=anchors[Math.round(t*rows)]
   const atKnee=exp(-(((t-.59)/.093)**2)),hem=smooth((t-.78)/.22)
   const seam=exp(-(((cos(a)-s*.8467)/.027)**2))
   const fold=sin(72*t+2.9*cos(a)+s)*atKnee+sin(93*t+2*sin(3*a))*hem
   const height=fold*1.6+.32*seam
   const p=c.clone().addScaledVector(up,(r.y+height)*sin(a))
   p.y+=(r.x+height)*cos(a)
   const wash=max(0,sin(a))**4*(.36+.18*cos(9*a+2*t)+.06*sin(31*a+t))
   const light=(.63+.18*sin(a)+.11*fold+.055*seam)*(.61+.39*smooth(t*6))*(1-.45*smooth((t-.37)*3))
   return [p,[light*(1+.37*wash+.25*seam),light*(1+.26*wash+.085*seam),light*(1+.12*wash-.07*seam)],u*4,t*6]
  })
  const g=legMesh.geometry,pa=g.attributes.position,start=pa.array.slice()
  legMesh.frustumCulled=false
  const contact=vec(),ankle=vec(),probe=vec()
  return (mix,travel,lift)=>{
   contact.copy(left?rest:gas)
   if(!left)contact.lerp(brake,mix)
   contact.addScaledVector(normal,15.55-travel+lift)

   // Pitch from planted heel to contact. At full travel, the sole stays
   // tangent at the pedal and the back of the shoe stays above the mat.
   boot.rotation.y=clip((396-contact.z+lift*.48)/120,-.18,.08)
   for(let iteration=0;iteration<3;iteration++){
    let gap=Infinity,low=Infinity
    for(const point of support){
     probe.copy(point).applyQuaternion(boot.quaternion)
     gap=min(gap,probe.dot(normal));low=min(low,probe.z)
    }
    boot.position.copy(contact).addScaledVector(normal,-gap)
    if(iteration<2)boot.rotation.y+=clip((320.45+.40*lift-boot.position.z-low)/120,-.04,.04)
   }
   ankle.set(-138,0,-13).applyQuaternion(boot.quaternion).add(boot.position)
   const dx=ankle.x-422,dy=ankle.y-(383+s*118),dz=ankle.z-378
   for(let i=0;i<=rows;i++){
    const t=i/rows,bend=smooth((t-.50)/.48),spread=smooth(t/.52)
    const knee=left?6:51*mix
    for(let j=0;j<=cols;j++){
     const v=3*(i*(cols+1)+j)
     pa.array[v]=start[v]+bend*dx
     pa.array[v+1]=start[v+1]+bend*dy+(1-bend)*knee*spread
     pa.array[v+2]=start[v+2]+bend*dz+lift*.28*spread*(1-bend)
    }
   }
   pa.needsUpdate=true;g.computeVertexNormals()
  }
 }
 const leftLeg=leg(1),rightLeg=leg(-1)
 leftLeg(0,0,0)
 let transfer=0,previous=-1,lastTravel=-1
 function footwork(c,dt){
  const braking=(c.br||0)>.015
  const t=clip(transfer+(braking?1:-1)*dt/.175),mix=smooth(t)
  transfer=t
  const travel=18*(c.th||0)*(1-smooth(t*4))+23*(c.br||0)*smooth((t-.76)/.24)
  if(abs(mix-previous)<.00001&&abs(travel-lastTravel)<.025)return false
  previous=mix;lastTravel=travel
  rightLeg(mix,travel,37*sin(PI*mix))
  const pedals=scene.userData.driverPedals
  if(pedals)for(let i=0;i<2;i++)pedals[i].position.copy(normal).multiplyScalar(-.001*travel*(i?mix:1-mix))
  return true
 }
 // The belt follows the shirt on the chest and has two fixed fittings.
 // Dimensions match the tongue cross pin and pillar roller in trim_detail.py.
 const rows=144,cols=16,shoulder=73,freeEnd=128
 const shirtPoint=(row,col)=>vec().fromArray(top.beltMesh,3*(17*row+col))
 const beltWeights=new Float32Array(rows+1)
 const shoulderBelt=panel(group,'Shoulder belt',belt,rows,cols,(t,u)=>{
  const row=Math.round(t*rows),col=Math.round(u*cols),q=2*u-1
  let p,w=1
  if(row<15){
   // Fan out from the tongue into the full-width diagonal chest strap.
   const f=row/15,end=shirtPoint(15,col)
   const curve=new T.CubicBezierCurve3(vec(-62+18*q,152,581),vec(-29+20*q,169,585),
      vec(end.x+1,end.y-32,end.z-25),end)
   p=curve.getPoint(f);w=smooth(f)
  }else if(row<=shoulder){
   p=shirtPoint(row,col)
  }else if(row<freeEnd){
   // Turn the width axis from across the shoulder to along the roller.
   const f=(row-shoulder)/(freeEnd-shoulder)
   const a=shirtPoint(shoulder,8),edge=shirtPoint(shoulder,col).sub(a)
   const path=new T.CubicBezierCurve3(a,vec(-166,542,983),vec(-219,584,1084),vec(-223,594,1152))
   p=path.getPoint(f)
   const direction=path.getTangent(f)
   const angle=smooth(f)*PI/2
   const across=vec(sin(angle),cos(angle),0)
   across.addScaledVector(direction,-across.dot(direction)).normalize().multiplyScalar(23*q)
   p.add(edge.lerp(across,smooth(f*4)))
   w=1-smooth(f)
  }else{
   const a=PI*(row-freeEnd)/(rows-freeEnd)
   p=vec(-223+23*q,600-6*cos(a),1152+6*sin(a));w=0
  }
  beltWeights[row]=w
  const edge=abs(q)
  return [p,.99+.035*cos(PI*u*16)-.36*edge**14+(col===1||col===15?.21:0),u*.9,t*14]
 })
 shoulderBelt.frustumCulled=false
 const beltPoints=shoulderBelt.geometry.attributes.position
 const beltRest=beltPoints.array.slice()
 return (r,c,m,dt=.016,turn=0,nod=0)=>{
  const lean=clip(c.hx*m*430,-5,57)+12*(1-cos(turn))+8*max(0,-nod)
  const sway=clip(c.hy*m*270,-27,27)+11*sin(turn)
  const changed=arms[0](r,lean,sway)|arms[1](r,lean,sway)
  if(changed){
   top.pose(lean,sway)
   for(let i=0;i<beltPoints.count;i++){
    const w=beltWeights[Math.floor(i/(cols+1))]
    beltPoints.setXYZ(i,beltRest[i*3]+lean*.57*w,beltRest[i*3+1]+sway*.56*w,beltRest[i*3+2]-lean*.11*w)
   }
   beltPoints.needsUpdate=true;shoulderBelt.geometry.computeVertexNormals()
  }
  return changed|footwork(c,dt)
 }
}
