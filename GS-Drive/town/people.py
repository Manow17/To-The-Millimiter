"""The people at the wheel: two seated drivers, modelled once and tinted per car (their shirt takes the paint slot).
blender -b --factory-startup --python people.py            writes build/people/*.npz and a preview sheet."""
import sys;from pathlib import Path;sys.path.insert(0,str(Path(__file__).resolve().parent))
import carkit;from carkit import *
from carkit import _gather,_reduce
OUT=HERE/'build'/'people'

def organic(name,parts,mat,voxel=.012,smooth=10):
    """Fuse balls and limbs into one smooth skin. parts: (centre, radii) or (a, b, radius a, radius b)."""
    b=bmesh.new()
    for q in parts:
        if len(q)==2:
            m=Matrix.Translation(q[0])@Matrix.Diagonal((*q[1],1));bmesh.ops.create_icosphere(b,subdivisions=3,radius=1,matrix=m)
        else:
            a,c,r0,r1=Vector(q[0]),Vector(q[1]),q[2],q[3];n=max(2,int((c-a).length/(min(r0,r1)*.35)))
            for i in range(n+1):
                t=i/n;bmesh.ops.create_icosphere(b,subdivisions=2,radius=r0+(r1-r0)*t,matrix=Matrix.Translation(a.lerp(c,t)))
    o=from_bmesh(name,b,mat);modifier(o,'REMESH',mode='VOXEL',voxel_size=voxel,use_smooth_shade=True);modifier(o,'SMOOTH',factor=.5,iterations=smooth);return apply(o)
def driver(cap):
    """Origin at the hips, facing +X, hands on a wheel 0.42 m ahead."""
    organic('shirt',[((-.02,0,.10),(.13,.165,.13)),((-.03,0,.20),(.128,.166,.15)),((-.045,0,.33),(.125,.176,.17)),((-.05,0,.462),(.088,.18,.078)),((-.03,0,.52),(.062,.075,.035)),
        *[p for s in(-1,1) for p in(((-.045,s*.178,.462),(.03,s*.238,.25),.056,.047),((.03,s*.238,.25),(.24,s*.18,.28),.047,.036))]],'paint')
    organic('trousers',[p for s in(-1,1) for p in(((-.02,s*.09,.02),(.40,s*.12,.07),.088,.066),((.40,s*.12,.07),(.52,s*.12,-.24),.062,.045))],'denim')
    organic('skin',[((-.045,0,.50),(-.02,0,.60),.056,.053),((-.005,0,.70),(.092,.074,.112)),((.022,0,.655),(.066,.054,.06)),((.092,0,.688),(.017,.012,.017)),((.05,0,.622),(.036,.034,.024)),
        *[p for s in(-1,1) for p in(((-.012,s*.076,.69),(.018,.010,.028)),((.24,s*.18,.27),(.335,s*.165,.30),.030,.027),((.365,s*.16,.315),(.040,.024,.034)))]],'skin',.008,6)
    if cap:
        organic('hair',[((-.035,0,.715),(.078,.077,.085)),((-.058,0,.665),(.05,.066,.05))],'hair',.008,4);organic('cap',[((-.012,0,.782),(.108,.090,.042)),((.062,0,.768),(.062,.066,.016))],'cloth',.008,5)
        organic('moustache',[((.090,0,.660),(.012,.032,.009))],'hair',.004,2)
    else:
        organic('hair',[((-.018,0,.745),(.096,.090,.086)),((-.062,0,.665),(.062,.088,.10)),((-.075,0,.58),(.045,.082,.08)),*[((-.02,s*.074,.67),(.036,.022,.075)) for s in(-1,1)]],'hair',.008,5)
        for s in(-1,1):cylinder('lens',.023,.006,(.088,s*.030,.706),'gloss','X',14);box('arm',(.09,.004,.006),(.045,s*.074,.708),'gloss',0)
        box('bridge',(.006,.03,.005),(.090,0,.709),'gloss',0)
OUT.mkdir(parents=True,exist_ok=True)
for name,cap in(('uomo',True),('donna',False)):
    start();driver(cap);P,N,M=_gather(False);data={}
    for lod,target in enumerate((2600,900,250)):
        p,n,m=_reduce(P,N,M,target);data.update({f'body{lod}_p':p.astype(np.float32),f'body{lod}_n':n.astype(np.float32),f'body{lod}_m':m.astype(np.uint8)})
    np.savez_compressed(OUT/f'{name}.npz',**data);print('PERSON',name,len(P),[len(data[f'body{k}_p']) for k in range(3)])
    s=bpy.context.scene;cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam'));s.collection.objects.link(cam);s.camera=cam;cam.data.lens=60;cam.location=(1.9,1.2,.75);cam.rotation_euler=(Vector((.08,0,.38))-cam.location).to_track_quat('-Z','Y').to_euler()
    s.render.engine='BLENDER_WORKBENCH';s.display.shading.light='STUDIO';s.display.shading.color_type='MATERIAL';s.render.resolution_x=500;s.render.resolution_y=560;s.render.filepath=str(OUT/f'{name}.png');bpy.ops.render.render(write_still=True)
