"""Town kit for Blender: materials, picture panels, leaf cards and the mesh packer, on top of carkit's modelling helpers."""
import carkit
from carkit import *
from layers import LAYERS, SHOPS

LAYER={n:i for i,(n,_) in enumerate(LAYERS)};TILE=np.array([t for _,t in LAYERS])
KINDS=carkit.KINDS+['leaf','lamp','window']
# name: sRGB colour, roughness, metalness, texture layer, kind. 'paint' takes the colour of each placed copy.
SURFACES={
 'tint':('ffffff',.55,0,'plain','paint'),'tint wood':('ffffff',.6,0,'planks','paint'),'tint cloth':('ffffff',.9,0,'fabric','paint'),'tint wall':('ffffff',.9,0,'plaster','paint'),
 'stone':('d9cfba',.8,0,'travertine',''),'pietra':('b9ab92',.9,0,'ashlar',''),'white':('efeae0',.6,0,'plain',''),'stucco':('e6dcc6',.9,0,'plaster',''),
 'wood':('7a5230',.6,0,'planks',''),'dark wood':('4b3222',.6,0,'planks',''),'pale wood':('b89468',.7,0,'planks',''),'timber':('6b4a30',.75,0,'plain',''),
 'iron':('1d1f20',.5,.6,'plain',''),'steel':('8d9091',.38,.9,'plain',''),'copper':('7d4b34',.45,.8,'plain',''),'brass':('b58a45',.3,.9,'plain',''),'zinc':('9aa0a0',.55,.6,'plain',''),
 'aluminium':('b4b8b8',.6,.2,'plain',''),'window':('10171a',.06,0,'plain','window'),'shade':('0b0a0a',.95,0,'plain',''),'terracotta':('b8623c',.85,0,'plain',''),'tile':('ffffff',.9,0,'roof',''),'soil':('3a2a1e',1,0,'plain',''),
 'cloth white':('f2efe6',.95,0,'fabric',''),'cloth red':('b3302a',.9,0,'fabric',''),'cloth blue':('5b7fa6',.95,0,'fabric',''),'cloth yellow':('d9b04a',.95,0,'fabric',''),'cloth green':('3f6b4a',.95,0,'fabric',''),'cloth pink':('d99aa0',.95,0,'fabric',''),
 'black':('151515',.5,0,'plain',''),'rubber':('121212',.85,0,'plain',''),'red':('a8201d',.4,0,'plain',''),'yellow':('d8a21c',.45,0,'plain',''),'blue':('1f4d8c',.4,0,'plain',''),'green':('2c5a3c',.45,0,'plain',''),'orange':('d9641c',.5,0,'plain',''),
 'lemon':('ecc62a',.5,0,'plain',''),'fruit orange':('e2761b',.55,0,'plain',''),'tomato':('b8241c',.35,0,'plain',''),'apple':('7f9e2f',.4,0,'plain',''),'aubergine':('2c1630',.3,0,'plain',''),'bread':('b57a3c',.8,0,'plain',''),'cheese':('e0bd62',.6,0,'plain',''),
 'paper':('e9e4d6',.8,0,'plain',''),'lamp':('ffd9a0',.4,0,'plain','lamp'),'bark':('5d4c3c',.95,0,'plain',''),'pale bark':('9a8f78',.9,0,'plain',''),'water':('3d6a6c',.05,0,'plain','window'),'moss':('6b7146',1,0,'plain',''),'chrome':('d5d7d8',.15,1,'plain',''),'cream':('e8dcbc',.4,0,'plain',''),
}
linear=lambda h:tuple((v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for v in(int(h[i:i+2],16)/255 for i in(0,2,4)))
LOOK={k:(c,r,m,0,KINDS.index(kind)) for k,(c,r,m,kind) in carkit.PALETTE.items()}   # the cars' palette, kept apart
TOWN={k:(linear(c),r,m,LAYER[l],KINDS.index(kind)) for k,(c,r,m,l,kind) in SURFACES.items()}

def begin():
    """Empty scene holding the town's materials."""
    bpy.ops.wm.read_factory_settings(use_empty=True);carkit.PALETTE.clear()
    for k,(c,r,m,l,kind) in TOWN.items():carkit.PALETTE[k]=(c,r,m,'');bpy.data.materials.new(k).diffuse_color=(*c,1)
def clear():
    for o in list(bpy.data.objects):bpy.data.objects.remove(o)
    for m in list(bpy.data.meshes):bpy.data.meshes.remove(m)

FIELDS=('p','n','uv','c','look','k')   # triangles x 3 corners x components; look = roughness, metalness, layer; k = kind
# A soup may also carry 'more': baked ambient occlusion (1..255, 0 = none) and wind sway (0..255) per corner.
def join(parts):
    out={f:np.concatenate([q[f] for q in parts]) for f in FIELDS}
    if any('more' in q for q in parts):out['more']=np.concatenate([q.get('more',np.zeros((*q['p'].shape[:2],2))) for q in parts])
    return out
def box_uv(P,layer):
    """Metres along each face's main axis, over the layer's tile size. v runs down, like the pictures."""
    n=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]);a=abs(n).argmax(1);i=np.where(a==0,1,0);j=np.where(a==2,1,2);t=np.arange(len(P))[:,None];k=np.arange(3)[None]
    return np.stack([P[t,k,i[:,None]],-P[t,k,j[:,None]]],-1)/TILE[layer][:,None,None]
def soup(P,N,M,table):
    keys=list(table);look=np.array([(*table[k][0],table[k][1],table[k][2],table[k][3],table[k][4]) for k in keys],float)[M]
    each=lambda v:np.repeat(v[:,None],3,1);return dict(p=P,n=N,uv=box_uv(P,look[:,5].astype(int)),c=each(look[:,:3]),look=each(look[:,3:6]),k=each(look[:,6]))
def scene_soup():P,N,M=carkit._gather(False);return P,N,M
def quads(corners,normals,uvs,layer,colour=(1,1,1),rough=.6,kind=''):
    """Free quads with their own picture coordinates. corners: m x 4 x 3, normals: m x 3 or m x 4 x 3, uvs: m x 4 x 2."""
    C=np.asarray(corners,float);m=len(C);N=np.asarray(normals,float);N=np.repeat(N[:,None],4,1) if N.ndim==2 else N;U=np.asarray(uvs,float);t=[0,1,2,0,2,3]
    pick=lambda a:a[:,t].reshape(m*2,3,-1);col=np.asarray(colour,float);col=np.repeat(col[:,None],4,1) if col.ndim==2 else np.broadcast_to(col,(m,4,3))
    return dict(p=pick(C),n=pick(N),uv=pick(U),c=pick(col),look=np.broadcast_to([rough,0,LAYER[layer]],(m*2,3,3)).astype(float),k=np.full((m*2,3,1),float(KINDS.index(kind)))[...,0])
def panel(at,size,face,layer,cell,rough=.5):
    """A picture on a vertical plane facing X, -X, Y or -Y. cell: (u0, v0, u1, v1), v down."""
    n=np.array({'X':(1,0,0),'-X':(-1,0,0),'Y':(0,1,0),'-Y':(0,-1,0)}[face],float);right=np.cross((0,0,1),n);a=np.array(at,float);w,h=right*size[0]/2,np.array((0,0,size[1]/2))
    u0,v0,u1,v1=cell;return quads([[a-w-h,a+w-h,a+w+h,a-w+h]],[n],[[(u0,v1),(u1,v1),(u1,v0),(u0,v0)]],layer,rough=rough)
poster=lambda k:((k%4)/4+.004,(k//4)/4+.004,(k%4+1)/4-.004,(k//4+1)/4-.004)
board=lambda k:((k%2)/2+.001,(k//2)*102/1024+.001,(k%2+1)/2-.001,(k//2*102+101)/1024)
def clump(rng,n,spread,centre):
    """Leaf positions in a soft ball, without strays floating beside the crown."""
    v=rng.normal(0,1,(n,3));return v*np.minimum(1,1.75/np.linalg.norm(v,axis=1,keepdims=True))*spread+centre
def foliage(points,size,quadrant,rng,centre=None,tilt=1.,colour=(1,1,1),spread=.3):
    """Leaf cards at points. Normals lean away from centre so a crown shades as one volume."""
    P=np.asarray(points,float);m=len(P);c=P.mean(0) if centre is None else np.asarray(centre,float);out=P-c;out/=np.maximum(np.linalg.norm(out,axis=1,keepdims=True),1e-6)
    d=out*tilt+rng.normal(0,.6,(m,3));d/=np.linalg.norm(d,axis=1,keepdims=True);h=np.where(abs(d[:,2:])<.9,[[0,0,1.]],[[1.,0,0]]);a=np.cross(h,d);a/=np.linalg.norm(a,axis=1,keepdims=True);b=np.cross(d,a)
    s=size*rng.uniform(1-spread,1+spread,(m,1))/2;r=rng.uniform(0,6.28,(m,1));a,b=a*np.cos(r)+b*np.sin(r),b*np.cos(r)-a*np.sin(r);q=np.array([(quadrant%2)/2,(quadrant//2)/2]);uv=q+np.array([(0,.5),(.5,.5),(.5,0),(0,0)])
    n=out*.8+[0,0,.45];n/=np.linalg.norm(n,axis=1,keepdims=True);v=rng.uniform(.75,1.15,(m,1))*np.asarray(colour)
    return quads(np.stack([P-a*s-b*s,P+a*s-b*s,P+a*s+b*s,P-a*s+b*s],1),n,np.broadcast_to(uv,(m,4,2)),'leaves',v,.7,'leaf')

class Bin:
    """One binary file of indexed meshes. Colours are stored as square roots: 8 bits then hold dark tones well."""
    def __init__(self):self.data=bytearray()
    def raw(self,a):
        at=len(self.data);self.data+=np.ascontiguousarray(a).tobytes();self.data+=bytes(-len(self.data)%4);return at
    def mesh(self,s,bake=None):
        """Weld a soup and append it: position f32x3, normal+kind i8x4, uv f32x2, colour+layer u8x4, look u8x4, [baked light u8x4]."""
        byte=lambda v:np.clip(np.round(v),0,255);flat=lambda f:s[f].reshape(-1,s[f].shape[2]) if s[f].ndim==3 else s[f].reshape(-1,1)
        cols=[np.round(flat('p')*2e4),np.round(flat('n')*127),flat('k'),np.round(flat('uv')*4096),byte(np.sqrt(np.clip(flat('c'),0,1))*255),flat('look')[:,2:],byte(flat('look')[:,:2]*255)]
        cols.append(byte(flat('more')) if 'more' in s else np.zeros((len(cols[0]),2)))
        if bake is not None:cols.append(byte(bake.reshape(-1,4)))
        key=np.concatenate(cols,1).astype(np.int64);u,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);inv=inv.ravel();order=np.argsort(first);rank=np.empty(len(order),int);rank[order]=np.arange(len(order));idx=rank[inv];v=first[order];n=len(v)
        head={'n':n,'i':len(idx),'p':self.raw(flat('p')[v].astype('<f4')),'q':self.raw(np.concatenate([key[v,3:6],key[v,6:7]],1).astype('i1')),'u':self.raw(flat('uv')[v].astype('<f4')),'c':self.raw(key[v,9:13].astype('u1')),
              'm':self.raw(key[v,13:17].astype('u1'))}
        if bake is not None:head['b']=self.raw(key[v,17:21].astype('u1'))
        head['x']=self.raw(idx.astype('<u4' if n>65535 else '<u2'));return head
    def save(self,path):
        import gzip;path.write_bytes(gzip.compress(bytes(self.data),9,mtime=0));return path.stat().st_size
