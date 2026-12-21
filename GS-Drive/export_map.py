"""Export the driving map: dist/assets/map.json + map.bin.

Run: blender -b "Proving ground.blend" --factory-startup --python GS-Drive/export_map.py
Merges every visible mesh, dissolves the flat subdivisions and shifts the main floor to z=0.
The floor's painted measuring grid (thin strips every GRID m) is drawn by the game's shader instead.
Vertex layout: float32 position, int8 normal (1/127), uint8 material: 16 bytes.
The game builds both the visible mesh and the drivable surface and walls from these triangles.
"""
import bpy, bmesh, gzip, json, math, struct
from pathlib import Path

OUT=Path(__file__).resolve().parent/'dist'/'assets'
FLOOR=.562   # Height of the main floor in Blender. Faces are two-sided: many face down.
GRID,LINE,PAINT=.5,.0262,'Material.011'   # Floor grid spacing, line width and line material.

dg=bpy.context.evaluated_depsgraph_get()
b=bmesh.new();mats=[]
for o in bpy.context.scene.objects:
    if o.type!='MESH' or o.hide_render:continue
    e=o.evaluated_get(dg);m=e.to_mesh();part=bmesh.new();part.from_mesh(m);e.to_mesh_clear()
    part.transform(o.matrix_world)
    if o.matrix_world.determinant()<0:bmesh.ops.reverse_faces(part,faces=part.faces)
    slots=[mats.index(s.material) if s.material in mats else mats.append(s.material) or len(mats)-1 for s in o.material_slots]
    for f in part.faces:f.material_index=slots[f.material_index] if slots else 0
    tmp=bpy.data.meshes.new('tmp');part.to_mesh(tmp);part.free();b.from_mesh(tmp);bpy.data.meshes.remove(tmp)
before=len(b.faces)
b.normal_update()
level=lambda f:abs(f.normal.z)>.99 and abs(f.calc_center_median().z-FLOOR)<.002
def strip(f):
    xs=[v.co.x for v in f.verts];ys=[v.co.y for v in f.verts]
    return min(max(xs)-min(xs),max(ys)-min(ys))<.03 and mats[f.material_index].name==PAINT
bmesh.ops.delete(b,geom=[f for f in b.faces if level(f) and strip(f)],context='FACES')
# Floor panels face down and leave hairline gaps where the grid lines covered them:
# flip them up and snap their corners to 5 cm so neighbours meet and merge.
bmesh.ops.reverse_faces(b,faces=[f for f in b.faces if level(f) and f.normal.z<0])
for v in b.verts:
    if abs(v.co.z-FLOOR)<.002:v.co.x,v.co.y,v.co.z=round(v.co.x*20)/20,round(v.co.y*20)/20,FLOOR
bmesh.ops.remove_doubles(b,verts=b.verts,dist=.0005)
bmesh.ops.dissolve_limit(b,angle_limit=math.radians(.5),verts=b.verts,edges=b.edges,delimit={'MATERIAL'})
bmesh.ops.triangulate(b,faces=b.faces,quad_method='BEAUTY',ngon_method='BEAUTY')
b.normal_update()

verts,index,seen=[],[],{}
for f in b.faces:
    for v in f.verts:
        n=v.normal if f.smooth else f.normal
        key=(round(v.co.x,4),round(v.co.y,4),round(v.co.z-FLOOR,4),round(n.x*127),round(n.y*127),round(n.z*127),f.material_index)
        if key not in seen:seen[key]=len(verts);verts.append(key)
        index.append(seen[key])
xs=[v[0] for v in verts];ys=[v[1] for v in verts]

def shading(m):
    p=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None) if m and m.node_tree else None
    c=p.inputs['Base Color'].default_value if p else (m.diffuse_color if m else (.5,.5,.5,1))
    return {'name':m.name if m else '','color':[round(c[i],4) for i in range(3)],'rough':round(p.inputs['Roughness'].default_value if p else .5,3)}

blob=bytearray()
for x,y,z,a,c,d,k in verts:blob+=struct.pack('<3f3bB',x,y,z,a,c,d,k)
wide=len(verts)>65535
blob+=struct.pack('<%d%s'%(len(index),'I' if wide else 'H'),*index)
meta={'bounds':[min(xs),min(ys),max(xs),max(ys)],'grid':{'step':GRID,'width':LINE,'material':[m.name for m in mats].index(PAINT)},'materials':[shading(m) for m in mats],'vertices':len(verts),'indices':len(index),'wide':wide}
(OUT/'map.bin').write_bytes(gzip.compress(bytes(blob),9,mtime=0))
(OUT/'map.json').write_text(json.dumps(meta,separators=(',',':')))
print('MAP',before,'->',len(index)//3,'triangles',len(verts),'vertices',meta['bounds'])
