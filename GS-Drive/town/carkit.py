"""Shared toolkit for the town's cars. Each cars/<id>.py models one car and calls finish().

Run one car:  blender -b --factory-startup --python GS-Drive/town/cars/<id>.py            (build + previews)
              blender -b --factory-startup --python GS-Drive/town/cars/<id>.py -- fast       (build only, a few seconds)
              blender -b --factory-startup --python GS-Drive/town/cars/<id>.py -- views 0,3  (only some views:
              0 front quarter, 1 rear quarter, 2 side, 3 front, 4 rear, 5 from above; skips the slow LOD export)

Frame: metres, X forward, Y left, Z up, road at z=0, origin midway between the axles.
Everything is named by MATERIAL: the game merges a car into one mesh and reads colour, roughness, metal,
paint mask and lamp function from the palette below, so never invent materials; pick the closest one.
Output: town/build/cars/<id>.npz (three levels of detail) and <id>.png (contact sheet).
"""
import bpy, bmesh, json, math, msvcrt, sys, time
import numpy as np
from pathlib import Path
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
BUILD=HERE/'build'/'cars'
# name: linear RGB, roughness, metalness, kind. Kinds: paint (tinted per car in traffic), glass, or a lamp.
PALETTE={
 'paint':((.55,.06,.04),.28,.25,'paint'),'paint2':((.80,.78,.72),.30,.15,''),     # paint2: fixed second tone / stripes
 'glass':((.018,.028,.030),.05,.0,'glass'),'chrome':((.78,.79,.80),.13,1.,''),'steel':((.42,.43,.44),.34,.9,''),
 'alloy':((.55,.56,.57),.26,.85,''),'iron':((.10,.095,.09),.55,.6,''),'trim':((.018,.018,.019),.55,.0,''),
 'gloss':((.008,.008,.009),.18,.0,''),'rubber':((.012,.012,.012),.75,.0,''),'tyre':((.016,.016,.016),.82,.0,''),
 'gap':((.002,.002,.002),.95,.0,''),'under':((.012,.012,.012),.95,.0,''),'cabin':((.045,.042,.040),.8,.0,''),
 'seat':((.17,.11,.07),.62,.0,''),'cloth':((.10,.11,.13),.9,.0,''),'cream':((.62,.55,.42),.5,.0,''),
 'wood':((.20,.09,.035),.5,.0,''),'canvas':((.055,.06,.05),.92,.0,''),'plate':((.74,.74,.72),.4,.0,''),
 'ink':((.012,.014,.03),.6,.0,''),'blue':((.012,.045,.22),.4,.0,''),'red':((.50,.012,.012),.35,.0,''),
 'yellow':((.80,.46,.02),.4,.0,''),'white':((.80,.80,.78),.35,.0,''),'reflector':((.80,.80,.78),.16,.9,''),
 'head':((.90,.92,.92),.08,.1,'head'),'tail':((.36,.008,.010),.16,.0,'tail'),'reverse':((.75,.75,.72),.16,.0,''),
 'left':((.85,.27,.012),.18,.0,'left'),'right':((.85,.27,.012),.18,.0,'right'),'beacon':((.03,.10,.55),.15,.0,'beacon'),
 'skin':((.52,.27,.17),.55,.0,''),'hair':((.030,.018,.012),.6,.0,''),'denim':((.035,.055,.11),.9,.0,''),'orange':((.80,.22,.012),.45,.0,''),
}
KINDS=['','paint','glass','head','tail','left','right','beacon']

def start():
    """Empty scene. Call first."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name,(c,r,m,kind) in PALETTE.items():
        mat=bpy.data.materials.new(name);mat.use_nodes=True;mat.diffuse_color=(*c,1)
        p=mat.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*c,1)
        p.inputs['Roughness'].default_value=r;p.inputs['Metallic'].default_value=m
        if kind=='paint':p.inputs['Coat Weight'].default_value=1;p.inputs['Coat Roughness'].default_value=.04
        if kind=='glass':p.inputs['Alpha'].default_value=.62
        if kind in('head','tail','left','right','beacon'):p.inputs['Emission Color'].default_value=(*c,1);p.inputs['Emission Strength'].default_value=.25

def link(o):bpy.context.scene.collection.objects.link(o);return o
def mesh(name,verts,faces,mat,smooth=True,wheel=False):
    """Object from raw verts/faces. mat: one palette name, or a list plus per-face ints via o.data.polygons[i].material_index."""
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(v) for v in verts],[],[tuple(f) for f in faces]);me.validate()
    for m in ([mat] if isinstance(mat,str) else mat):me.materials.append(bpy.data.materials[m])
    me.polygons.foreach_set('use_smooth',[smooth]*len(me.polygons))
    o=link(bpy.data.objects.new(name,me));o['wheel']=wheel;return o
def from_bmesh(name,b,mat,smooth=True,wheel=False):
    me=bpy.data.meshes.new(name);b.to_mesh(me);b.free()
    for m in ([mat] if isinstance(mat,str) else mat):me.materials.append(bpy.data.materials[m])
    me.polygons.foreach_set('use_smooth',[smooth]*len(me.polygons))
    o=link(bpy.data.objects.new(name,me));o['wheel']=wheel;return o
def modifier(o,kind,**kw):
    m=o.modifiers.new(kind.lower(),kind)
    for k,v in kw.items():setattr(m,k,v)
    return m
def subdivide(o,levels=2):modifier(o,'SUBSURF',levels=levels,render_levels=levels);return o
def mirror(o):
    """Mirror across the car's centreline (y=0), welding the seam."""
    modifier(o,'MIRROR',use_axis=(False,True,False),use_clip=True,merge_threshold=.0015);return o
def thicken(o,t=.012,offset=-1):modifier(o,'SOLIDIFY',thickness=t,offset=offset);return o
def bevel(o,w=.006,segments=2,angle=35):modifier(o,'BEVEL',width=w,segments=segments,limit_method='ANGLE',angle_limit=math.radians(angle));return o
def sharpen(o,angle=35):
    """Split normals at edges sharper than angle (call after apply)."""
    apply(o);b=bmesh.new();b.from_mesh(o.data)
    for e in b.edges:
        if len(e.link_faces)==2 and e.calc_face_angle(0)>math.radians(angle):e.smooth=False
    b.to_mesh(o.data);b.free();return o
def apply(o):
    """Bake modifiers into the mesh."""
    if not o.modifiers:return o
    bpy.context.view_layer.update();e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me=bpy.data.meshes.new_from_object(e);o.modifiers.clear();o.data=me;return o
def cut(o,cutter,keep=False):
    """Boolean difference (exact). The cutter's material is used on the cut faces."""
    apply(o);apply(cutter);modifier(o,'BOOLEAN',object=cutter,operation='DIFFERENCE',solver='EXACT');apply(o)
    if not keep:bpy.data.objects.remove(cutter)
    return o
def box(name,size,at,mat,r=.01,segments=2,smooth=True,wheel=False):
    """Rounded box: size (x,y,z), centre at."""
    b=bmesh.new();bmesh.ops.create_cube(b,size=1)
    for v in b.verts:v.co=Vector((v.co.x*size[0],v.co.y*size[1],v.co.z*size[2]))+Vector(at)
    if r:bmesh.ops.bevel(b,geom=b.edges[:],offset=min(r,min(size)*.49),segments=segments,profile=.5,affect='EDGES')
    return from_bmesh(name,b,mat,smooth,wheel)
def cylinder(name,r,length,at,mat,axis='Y',n=32,r2=None,wheel=False):
    b=bmesh.new();bmesh.ops.create_cone(b,cap_ends=True,segments=n,radius1=r,radius2=r if r2 is None else r2,depth=length)
    m={'X':Matrix.Rotation(math.pi/2,4,'Y'),'Y':Matrix.Rotation(-math.pi/2,4,'X'),'Z':Matrix()}[axis]
    b.transform(Matrix.Translation(at)@m);o=from_bmesh(name,b,mat,True,wheel);return sharpen(o,40)
def lathe(name,profile,at,mat,axis='Y',n=48,wheel=False):
    """Revolve [(radius, along axis), ...] about an axis through at. Seals no ends: start/end at radius 0 for caps."""
    V,F=[],[]
    for r,t in profile:
        for i in range(n):
            a=2*math.pi*i/n;c,s=r*math.cos(a),r*math.sin(a)
            V.append(Vector(at)+Vector({'X':(t,c,s),'Y':(s,t,c),'Z':(c,s,t)}[axis]))
    for j in range(len(profile)-1):
        for i in range(n):k=(i+1)%n;F.append((j*n+i,j*n+k,(j+1)*n+k,(j+1)*n+i))
    o=mesh(name,V,F,mat,True,wheel);b=bmesh.new();b.from_mesh(o.data)
    bmesh.ops.remove_doubles(b,verts=b.verts,dist=1e-5);bmesh.ops.recalc_face_normals(b,faces=b.faces);b.to_mesh(o.data);b.free()
    return sharpen(o,32)
def tube(name,points,r,mat,n=10,closed=False,wheel=False):
    """Pipe through points (bumpers, rails, wipers, mirrors' stalks, chrome strips)."""
    P=[Vector(p) for p in points];V,F=[],[];up=None;m=len(P)
    for i,p in enumerate(P):
        t=((P[(i+1)%m] if closed or i<m-1 else p)-(P[i-1] if closed or i else p)).normalized()
        if up is None:up=(Vector((0,0,1)) if abs(t.z)<.9 else Vector((1,0,0)))
        side=t.cross(up).normalized();up=side.cross(t).normalized()
        V+=[p+(side*math.cos(a)+up*math.sin(a))*r for a in(2*math.pi*k/n for k in range(n))]
    for i in range(m if closed else m-1):
        for k in range(n):l=(k+1)%n;j=(i+1)%m;F.append((i*n+k,i*n+l,j*n+l,j*n+k))
    if not closed:F+=[tuple(range(n))[::-1],tuple((m-1)*n+k for k in range(n))]
    o=mesh(name,V,F,mat,True,wheel);b=bmesh.new();b.from_mesh(o.data);bmesh.ops.recalc_face_normals(b,faces=b.faces);b.to_mesh(o.data);b.free();return sharpen(o,50)
def surface(o):
    """Ray target of an object with its modifiers applied: use with project()/seam()."""
    bpy.context.view_layer.update();e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
    t=BVHTree.FromPolygons([o.matrix_world@v.co for v in me.vertices],[p.vertices[:] for p in me.polygons]);e.to_mesh_clear();return t
def project(tree,point,direction):
    """First hit from point along direction: (position, outward normal) or None."""
    d=Vector(direction).normalized();hit,n,_,_=tree.ray_cast(Vector(point),d)
    if hit is None:return None
    return hit,(n if n.dot(d)<0 else -n)
def seam(name,tree,points,direction,width=.005,mat='gap',lift=.0007,step=.02,both=True,closed=False):
    """Draw a strip on a surface: shut lines, trim strips, badges' outlines. points are projected along direction
    (e.g. (0,-1,0) onto the left flank from y=2). both also draws the mirrored strip on the other side."""
    P=[Vector(p) for p in points]+([Vector(points[0])] if closed else []);dense=[]
    for a,b in zip(P,P[1:]):
        k=max(1,int((b-a).length/step));dense+=[a.lerp(b,i/k) for i in range(k)]
    dense.append(P[-1]);hits=[h for h in(project(tree,p,direction) for p in dense) if h]
    V,F=[],[]
    for i,(p,n) in enumerate(hits):
        t=(hits[min(i+1,len(hits)-1)][0]-hits[max(i-1,0)][0]).normalized();s=n.cross(t).normalized()*width/2
        V+=[p+s+n*lift,p-s+n*lift]
    F=[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(hits)-1) if (hits[i+1][0]-hits[i][0]).length<step*4]
    if not F:return None
    o=mesh(name,V,F,mat)
    b=bmesh.new();b.from_mesh(o.data)
    for f in b.faces:
        near=hits[f.verts[0].index//2][1]
        if f.normal.dot(near)<0:f.normal_flip()
    b.to_mesh(o.data);b.free()
    if both:
        q=mesh(name+' R',[(v.co.x,-v.co.y,v.co.z) for v in o.data.vertices],[p.vertices[::-1] for p in o.data.polygons],mat)
    return o
def text(name,body,at,size,mat,facing='-X',depth=.0015):
    """Lettering lying on a vertical plane whose outward side is facing (X, -X, Y or -Y); reads correctly from outside."""
    c=bpy.data.curves.new(name,'FONT');c.body=body;c.size=size;c.align_x='CENTER';c.align_y='CENTER';c.extrude=depth;c.resolution_u=2
    o=link(bpy.data.objects.new(name,c));z={'X':90,'-X':-90,'Y':180,'-Y':0}[facing]
    o.matrix_world=Matrix.Translation(at)@Matrix.Rotation(math.radians(z),4,'Z')@Matrix.Rotation(math.pi/2,4,'X')
    bpy.context.view_layer.update();me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));me.transform(o.matrix_world)
    bpy.data.objects.remove(o);me.materials.clear();me.materials.append(bpy.data.materials[mat]);q=link(bpy.data.objects.new(name,me));q['wheel']=False;return q
def plates(front,rear,number,size=(.36,.11)):
    """Front/rear number plates at (x,z) positions."""
    for x,z,face in ((*front,'X'),(*rear,'-X')):
        s=1 if face=='X' else -1
        box('plate '+face,(.008,*size),(x,0,z),'plate',.003);text('number '+face,number,(x+s*.0045,0,z),size[1]*.55,'ink',face)
def tyre(radius,width,rim,n=56):
    """A tyre centred on the origin: axle along Y, outer face at +Y, with grooved tread. rim: rim radius."""
    w=width/2;h=radius-rim
    prof=[(rim-.012,-w*.80),(rim+.006,-w*.92),(rim+h*.35,-w*1.0),(rim+h*.68,-w*.985),(radius-h*.10,-w*.88),(radius-.003,-w*.74)]
    for g in(-.42,0,.42):prof+=[(radius,g*w-w*.075),(radius-.007,g*w-w*.055),(radius-.007,g*w+w*.055),(radius,g*w+w*.075)]
    prof+=[(radius-.003,w*.74),(radius-h*.10,w*.88),(rim+h*.68,w*.985),(rim+h*.35,w*1.0),(rim+.006,w*.92),(rim-.012,w*.80)]
    return lathe('tyre',prof,(0,0,0),'tyre','Y',n,True)

# ---- export -------------------------------------------------------------------------------------------------
def _gather(wheel):
    """All corners of the scene's meshes: positions, normals, material ids, as triangles."""
    P,N,M=[],[],[];names=list(PALETTE);dg=bpy.context.evaluated_depsgraph_get()
    for o in bpy.context.scene.objects:
        if o.type not in('MESH','CURVE','FONT') or bool(o.get('wheel'))!=wheel or o.get('preview'):continue
        e=o.evaluated_get(dg);me=e.to_mesh()
        if not me or not me.polygons:continue
        me.calc_loop_triangles();n=len(me.loop_triangles)
        co=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',co);co=co.reshape(-1,3)
        R=np.array(o.matrix_world,np.float64);co=co@R[:3,:3].T+R[:3,3]
        ln=np.empty(len(me.loops)*3,np.float32);me.corner_normals.foreach_get('vector',ln);ln=ln.reshape(-1,3)@np.linalg.inv(R[:3,:3])
        tv=np.empty(n*3,np.int32);me.loop_triangles.foreach_get('vertices',tv);tl=np.empty(n*3,np.int32);me.loop_triangles.foreach_get('loops',tl)
        mi=np.empty(n,np.int32);me.loop_triangles.foreach_get('material_index',mi)
        slot=[names.index(m.name) if m and m.name in names else names.index('trim') for m in me.materials] or [names.index('trim')]
        t=tv.reshape(-1,3);l=tl.reshape(-1,3)
        if np.linalg.det(R[:3,:3])<0:t,l=t[:,::-1],l[:,::-1]
        P.append(co[t]);N.append(ln[l]);M.append(np.array(slot)[np.clip(mi,0,len(slot)-1)]);e.to_mesh_clear()
    P=np.concatenate(P);N=np.concatenate(N);M=np.concatenate(M);N/=np.maximum(np.linalg.norm(N,axis=2,keepdims=True),1e-9)
    area=np.linalg.norm(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]),axis=1);ok=area>1e-9;return P[ok],N[ok],M[ok]
def _reduce(P,N,M,target):
    """Decimate to about target triangles, keeping the dense model's shading by sampling its normals per material."""
    if len(P)<=target:return P,N,M
    b=bmesh.new();V={};lay=None
    me=bpy.data.meshes.new('lod');flat=P.reshape(-1,3);key=np.round(flat*2e4).astype(np.int64)
    _,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);inv=inv.reshape(-1,3)
    good=(inv[:,0]!=inv[:,1])&(inv[:,1]!=inv[:,2])&(inv[:,0]!=inv[:,2])
    me.from_pydata(flat[first].tolist(),[],inv[good].tolist())
    for name in PALETTE:me.materials.append(bpy.data.materials[name])
    me.polygons.foreach_set('material_index',M[good].astype(np.int32));me.validate();b.free()
    o=link(bpy.data.objects.new('lod',me));mod=o.modifiers.new('d','DECIMATE');mod.ratio=target/len(P);mod.use_collapse_triangulate=True
    bpy.context.view_layer.update();e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());q=e.to_mesh();q.calc_loop_triangles()
    co=np.array([v.co for v in q.vertices],np.float64);t=np.array([x.vertices for x in q.loop_triangles]);m=np.array([x.material_index for x in q.loop_triangles])
    e.to_mesh_clear();bpy.data.objects.remove(o)
    p=co[t];fn=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);fn/=np.maximum(np.linalg.norm(fn,axis=1,keepdims=True),1e-12);n=np.repeat(fn[:,None],3,1)
    for mat in np.unique(m):
        src=np.where(M==mat)[0];tree=BVHTree.FromPolygons(P[src].reshape(-1,3).tolist(),np.arange(len(src)*3).reshape(-1,3).tolist())
        for i in np.where(m==mat)[0]:
            c=p[i].mean(0)
            for k in range(3):
                hit,_,j,_=tree.find_nearest(Vector(p[i,k]*.97+c*.03))
                if hit is None:continue
                T=P[src[j]];a,bb,cc=T;h=np.array(hit);v0,v1,v2=bb-a,cc-a,h-a;d00,d01,d11,d20,d21=v0@v0,v0@v1,v1@v1,v2@v0,v2@v1
                den=d00*d11-d01*d01
                if abs(den)<1e-16:continue
                v=(d11*d20-d01*d21)/den;w=(d00*d21-d01*d20)/den;s=N[src[j]];nn=s[0]*(1-v-w)+s[1]*v+s[2]*w;L=np.linalg.norm(nn)
                if L>1e-6 and nn@fn[i]>0:n[i,k]=nn/L
    return p,n,m
def finish(id,title,wheels,box_size,budget=(42000,9000,1800),wheel_budget=(3200,700,200),colors=()):
    """Export the car. wheels: list of dicts {x,y,r,w,steer}: hub position, radius, width scale and whether it steers.
    Model ONE wheel with wheel=True, centred on the origin, axle along Y, outside facing +Y, radius = r of wheels[0].
    box_size: (nose x, tail x (negative), half width, height) of the solid body for collisions, without mirrors.
    colors: paint choices for traffic as '#rrggbb' in sRGB."""
    BUILD.mkdir(parents=True,exist_ok=True);data={};info={}
    if 'views' in sys.argv:return preview(id,wheels,only=[int(v) for v in sys.argv[sys.argv.index('views')+1].split(',')])
    for part,wheel,targets in(('body',False,budget),('wheel',True,wheel_budget)):
        P,N,M=_gather(wheel);dense=len(P)
        for lod,target in enumerate(targets):
            p,n,m=_reduce(P,N,M,target);data[f'{part}{lod}_p']=p.astype(np.float32);data[f'{part}{lod}_n']=n.astype(np.float32);data[f'{part}{lod}_m']=m.astype(np.uint8)
            info[f'{part}{lod}']=len(p)
        lo,hi=P.reshape(-1,3).min(0),P.reshape(-1,3).max(0);info[part+' dense']=dense;info[part+' bounds']=[[round(float(v),3) for v in lo],[round(float(v),3) for v in hi]]
    meta={'id':id,'title':title,'wheels':wheels,'box':list(box_size),'colors':list(colors)}
    np.savez_compressed(BUILD/f'{id}.npz',meta=json.dumps(meta),**data)
    print('CAR',id,json.dumps(info))
    lo,hi=info['body bounds']
    for ok,why in((abs(lo[1]+hi[1])<.03,'body is not symmetric about y=0'),(lo[2]>.05,'body reaches below 5 cm'),(info['wheel bounds'][1][1]<.2,'wheel is wider than expected'),
                  (abs(info['wheel bounds'][1][2]-wheels[0]['r'])<.01,'wheel radius differs from wheels[0].r')):
        if not ok:print('CHECK FAILED:',why)
    if 'fast' not in sys.argv:preview(id,wheels)
def render_turn():
    """Wait for the GPU: one car renders at a time. Windows frees the lock when the process ends."""
    f=open(BUILD/'render.lock','w')
    while True:
        try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1);return f
        except OSError:time.sleep(.5)
def preview(id,wheels,views=((35,14,1.),(145,14,1.),(90,3,1.),(0,6,.8),(180,6,.8),(50,48,1.)),size=(900,560),only=None):
    """Contact sheet of six Cycles renders with all wheels fitted: build/cars/<id>.png."""
    s=bpy.context.scene
    for o in [o for o in s.objects if o.get('wheel')]:
        apply(o)
        for i,w in enumerate(wheels):
            q=link(bpy.data.objects.new(f'{o.name} {i}',o.data));q['preview']=True;k=w['r']/wheels[0]['r']
            q.matrix_world=Matrix.Translation((w['x'],w['y'],w['r']))@Matrix.Rotation(0 if w['y']>=0 else math.pi,4,'Z')@Matrix.Diagonal((k,w.get('w',1),k,1))
        o.hide_render=True
    ground=mesh('ground',[(-30,-30,0),(30,-30,0),(30,30,0),(-30,30,0)],[(0,1,2,3)],'cloth');ground['preview']=True
    g=bpy.data.materials.new('floor');g.use_nodes=True;g.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.32,.31,.29,1);g.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.8;ground.data.materials[0]=g
    w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True;bg=w.node_tree.nodes['Background'];bg.inputs[0].default_value=(.62,.74,.92,1);bg.inputs[1].default_value=.75
    sun=bpy.data.lights.new('sun','SUN');sun.energy=3.6;sun.angle=.02;sun.color=(1,.93,.82);so=link(bpy.data.objects.new('sun',sun));so.rotation_euler=(math.radians(42),math.radians(12),math.radians(50))
    s.render.engine='CYCLES';s.cycles.samples=28;s.cycles.use_denoising=True;s.cycles.max_bounces=5
    try:
        pr=bpy.context.preferences.addons['cycles'].preferences;pr.compute_device_type='OPTIX';pr.get_devices()
        for d in pr.devices:d.use=d.type!='CPU'
        s.cycles.device='GPU'
    except Exception as e:print('GPU render unavailable',e)
    s.render.resolution_x,s.render.resolution_y=size;s.view_settings.view_transform='AgX'
    cam=bpy.data.cameras.new('c');cam.lens=70;co=link(bpy.data.objects.new('c',cam));s.camera=co
    body=[o for o in s.objects if o.type=='MESH' and not o.get('preview') and not o.get('wheel')]
    pts=[o.matrix_world@Vector(c) for o in body for c in o.bound_box];lo=Vector(map(min,zip(*pts)));hi=Vector(map(max,zip(*pts)));mid=(lo+hi)/2;L=(hi-lo).x
    tiles=[];turn=render_turn()
    views=[views[i] for i in only] if only else views
    for i,(az,el,zoom) in enumerate(views):
        a,e=math.radians(az),math.radians(el);d=Vector((math.cos(a)*math.cos(e),math.sin(a)*math.cos(e),math.sin(e)))
        co.location=mid+d*L*2.5*zoom;co.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler();f=BUILD/f'_{id}{i}.png';s.render.filepath=str(f);bpy.ops.render.render(write_still=True);tiles.append(f)
    turn.close();W,H=size;rows=(len(tiles)+1)//2;sheet=np.zeros((H*rows,W*2,4),np.float32)
    for i,f in enumerate(tiles):
        im=bpy.data.images.load(str(f));a=np.array(im.pixels[:],np.float32).reshape(H,W,4);sheet[(rows-1-i//2)*H:(rows-i//2)*H,(i%2)*W:(i%2+1)*W]=a;bpy.data.images.remove(im);f.unlink()
    im=bpy.data.images.new('sheet',W*2,H*rows);im.pixels=sheet.ravel();out=BUILD/f"{id}{'_views' if only else ''}.png";im.filepath_raw=str(out);im.file_format='PNG';im.save();print('PREVIEW',out)
