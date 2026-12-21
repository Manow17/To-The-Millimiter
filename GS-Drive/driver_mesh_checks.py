"""Run in Blender background mode. Check actual triangles in representative poses."""
from pathlib import Path
import subprocess, gzip, json, numpy as np
from mathutils.bvhtree import BVHTree
here=Path(__file__).parent
assets=here/'dist/assets'
cabin=gzip.decompress((assets/'cabin.bin').read_bytes())
meta=json.loads((assets/'cabin.json').read_text())
rim,faces=[],[]
for part,name,n,ni,off in meta['parts']:
 if part!='wheel':continue
 data=np.frombuffer(cabin,dtype='<i2',offset=off,count=n*9).reshape(-1,9)
 idx=np.frombuffer(cabin,dtype='<u2',offset=off+n*18,count=ni)
 faces.extend((idx.reshape(-1,3)+len(rim)).tolist())
 rim.extend((data[:,:3].astype(float)/10-[209,380,825]).tolist())
wheel=BVHTree.FromPolygons(rim,faces,all_triangles=True)
script="""
import * as T from './dist/three.mjs'
import {createDriver} from './dist/driver.mjs'
import {readFileSync,writeSync} from 'node:fs'
const scene=new T.Scene()
const step=await createDriver(T,scene,f=>'data:application/octet-stream;base64,'+readFileSync('./dist/assets/'+f).toString('base64'))
const cloth=process.argv[1]==='shirt'
for(const side of cloth?['Left']:['Left','Right']){
const hand=scene.getObjectByName(cloth?'Continuous long sleeve shirt':side+' hand and forearm')
const g=hand.geometry, p=g.attributes.position
const idx=new Uint32Array(g.index.array)
if(side==="Left")writeSync(1,new Uint32Array([p.count,idx.length]))
if(side==="Left")writeSync(1,idx)
for(let i=-40;i<=40;i++){
 const turn=i/40*.555*18.3
 step(turn,{hx:turn>1?.145:0,hy:.1*Math.cos(turn)},1)
 scene.updateMatrixWorld(true)
 const rot=new T.Matrix4().makeRotationAxis(new T.Vector3(-Math.cos(.326),0,Math.sin(.326)),-turn)
 const mat=rot.multiply(new T.Matrix4().makeTranslation(-209,-380,-859)).multiply(new T.Matrix4().makeScale(1000,1000,1000)).multiply(hand.matrixWorld)
 const data=p.clone().applyMatrix4(mat)
 writeSync(1,new Float32Array([turn]))
 writeSync(1,data.array)
}}
"""
for mode in ('hand','shirt'):
    b=subprocess.check_output(['node','--input-type=module','-e',script,mode],cwd=here)
    n,ni=map(int,np.frombuffer(b,dtype='<u4',count=2))
    tri=np.frombuffer(b,dtype='<u4',count=ni,offset=8).reshape(-1,3)
    t=tri.tolist()
    frames=np.frombuffer(b,dtype='<f4',offset=8+4*ni).reshape(-1,3*n+1)
    issues=0
    for frame in frames:
     xyz=frame[1:].reshape(-1,3)
     mesh=BVHTree.FromPolygons(xyz.tolist(),t,all_triangles=True)
     clip=mesh.overlap(wheel)
     overlap=[(i,j) for i,j in mesh.overlap(mesh) if i<j and not set(t[i]).intersection(t[j])]
     if clip:
      pts=xyz[tri[np.unique([i for i,j in clip])]].mean(axis=1)
      depth=-.9473*pts[:,0]+.3203*pts[:,2]
      radius=np.hypot(.3203*pts[:,0]+.9473*pts[:,2],pts[:,1])-174
      print("   radius,depth,radial length ranges",[(round(float(v.min()),2),round(float(v.max()),2)) for v in [radius,depth,np.hypot(radius,depth)]])
     if clip or overlap:issues+=1;print(round(float(frame[0]),2), 'self',len(overlap),'wheel',len(clip), 'sample',[(t[i],t[j]) for i,j in overlap[:1]], 'contacts',[(i,xyz[t[i][0]].round(1).tolist()) for i,j in clip[:1]])
    
    print(len(frames),mode,"poses scanned")
    assert not issues,f"Overlaps in {issues} {mode} poses"
