"""Export the S140 exterior for other drivers in multiplayer: dist/assets/car.json + car.bin.

Run: blender -b "Lexus GS 300 - S140.blend" --factory-startup --python GS-Drive/export_car.py
Decimates the Blender model, merges it per material and stores one wheel (front right),
relative to its hub, for the game to reuse at all four corners.
Vertex layout: int16 position (1/10000 m) and int8 normal (1/127), padded to 10 bytes.
Positions are in the game's vehicle frame: the Blender origin sits midway between the
axles, the game's origin 0.1 m ahead of it (front axle at 1.29, rear at -1.49).
"""
import bpy, bmesh, gzip, json, struct
from pathlib import Path
from mathutils import Vector

OUT=Path(__file__).resolve().parent/'dist'/'assets'
SHIFT=Vector((-.1,0,0))
BODY=['01   Coachwork','02   Brightwork and shut lines','03   Glasshouse','04   Grille and lighting','05   Cabin','06   Chassis and wheels']
WHEEL='Front  /  R'
KEEP={'05   Cabin':.12,WHEEL:.22}   # Decimation ratio by collection; the rest uses DEFAULT.
DEFAULT=.16

dg=bpy.context.evaluated_depsgraph_get()
col=lambda name:bpy.data.collections[name]
hub=next(o for o in col(WHEEL).objects if o.name.endswith('hub')).matrix_world.translation.copy()

def shading(m):
    p=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None) if m.use_nodes else None
    get=lambda k,d:p.inputs[k].default_value if p and k in p.inputs else d
    c=get('Base Color',m.diffuse_color)
    e=get('Emission Strength',0)
    return {'color':[round(c[0],4),round(c[1],4),round(c[2],4)],'metal':round(get('Metallic',0),3),'rough':round(get('Roughness',.5),3),
            'glass':round(get('Transmission Weight',0),3),'lit':round(e,3) if e else 0}

def gather(objects,ratio,origin):
    """Triangles per material, decimated, in the vehicle frame relative to origin."""
    out={}
    for o in objects:
        if o.type not in ('MESH','CURVE','SURFACE','FONT'):continue
        e=o.evaluated_get(dg);m=e.to_mesh()
        if not m or not m.polygons:e.to_mesh_clear();continue
        b=bmesh.new();b.from_mesh(m);e.to_mesh_clear()
        bmesh.ops.triangulate(b,faces=b.faces)
        if ratio<1 and len(b.faces)>400:
            tmp=bpy.data.meshes.new('tmp');b.to_mesh(tmp);b.free()
            ob=bpy.data.objects.new('tmp',tmp);bpy.context.scene.collection.objects.link(ob)
            mod=ob.modifiers.new('d','DECIMATE');mod.ratio=ratio;mod.use_collapse_triangulate=True
            dg.update();ev=ob.evaluated_get(dg);b=bmesh.new();b.from_mesh(ev.to_mesh());ev.to_mesh_clear()
            bpy.data.objects.remove(ob);bpy.data.meshes.remove(tmp)
        b.transform(o.matrix_world);bmesh.ops.triangulate(b,faces=b.faces)
        b.normal_update()
        slots=[s.material for s in o.material_slots]
        for f in b.faces:
            mat=slots[f.material_index] if f.material_index<len(slots) else None
            if not mat:continue
            verts,index,seen=out.setdefault(mat.name,([],[],{}))
            for v in f.verts:
                n=v.normal if f.smooth else f.normal
                p=v.co-origin+SHIFT if origin is not None else v.co-hub
                key=(round(p.x*1e4),round(p.y*1e4),round(p.z*1e4),round(n.x*127),round(n.y*127),round(n.z*127))
                if key not in seen:seen[key]=len(verts);verts.append(key)
                index.append(seen[key])
        b.free()
    return out

parts=[]
body={}
for name in BODY:
    c=col(name)
    for mat,(v,i,_) in gather(c.objects,KEEP.get(name,DEFAULT),Vector()).items():
        V,I,_=body.setdefault(mat,([],[],None));I.extend(x+len(V) for x in i);V.extend(v)
parts+=[('body',k,v,i) for k,(v,i,_) in body.items()]
parts+=[('wheel',k,v,i) for k,(v,i,_) in gather(col(WHEEL).objects,KEEP[WHEEL],None).items()]

blob=bytearray();meta={'hub':[round(hub.x-.1,4),round(hub.y,4),round(hub.z,4)],'materials':{},'parts':[]}
for part,mat,verts,index in parts:
    meta['materials'][mat]=shading(bpy.data.materials[mat])
    off=len(blob)
    for x,y,z,a,b,c in verts:blob+=struct.pack('<3h3bx',x,y,z,a,b,c)
    wide=len(verts)>65535
    blob+=struct.pack('<%d%s'%(len(index),'I' if wide else 'H'),*index)
    while len(blob)%4:blob+=b'\0'
    meta['parts'].append([part,mat,len(verts),len(index),off])
(OUT/'car.bin').write_bytes(gzip.compress(bytes(blob),9,mtime=0))
(OUT/'car.json').write_text(json.dumps(meta,separators=(',',':')))
print('CAR',sum(len(p[3]) for p in parts)//3,'triangles',len(blob),'bytes raw')
