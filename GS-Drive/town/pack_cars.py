"""Pack the modelled cars (build/cars/*.npz) into dist/assets: traffic.json, traffic.bin and traffic_near.bin (the finest models).
Vertices hold 16-bit positions, 8-bit normals and a palette index; fleet.mjs expands them. Run inside Blender."""
import sys,json;from pathlib import Path;sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from kit import LOOK,Bin,KINDS

ORDER=['pulcino','scatola','berlina','marea','falcata','calabrone','bottega','navetta','vigile','rondine']
# Where the driver sits: hips x, y, z, and body scale.
SEAT={'pulcino':(-.14,.28,.42,.93),'scatola':(-.05,.32,.52,1),'berlina':(0,.37,.50,1),'marea':(-.02,.39,.50,1),'falcata':(-.42,.36,.30,.95),'calabrone':(.18,0,.60,.95),'bottega':(.52,.42,.92,1.02),'navetta':(1.72,.44,1.16,1.05),'vigile':(-.02,.38,.50,1),'rondine':(-.34,.36,.33,.98)}
ASSETS=Path(__file__).resolve().parent.parent/'dist'/'assets'
GLASS=[i for i,v in enumerate(LOOK.values()) if v[4]==KINDS.index('glass')]
STEP=2.**-13*2   # metres per position unit: a quarter of a millimetre, reaching 8 m

far,close=Bin(),Bin();cars=[]
def pack(out,P,N,M):
    """Weld corners, put the glass last so it can be drawn on its own."""
    order=np.argsort(np.isin(M,GLASS),kind='stable');P,N,M=P[order],N[order],M[order];clear=int(np.isin(M,GLASS).sum())*3
    key=np.concatenate([np.round(P.reshape(-1,3)/STEP),np.round(N.reshape(-1,3)*127),np.repeat(M,3)[:,None]],1).astype(np.int64)
    u,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);inv=inv.ravel();rank=np.empty(len(u),int);seq=np.argsort(first);rank[seq]=np.arange(len(u));v=key[first[seq]];index=rank[inv]
    return {'n':len(u),'i':len(index),'g':len(index)-clear,'p':out.raw(np.c_[v[:,:3],np.zeros(len(v),int)].astype('<i2')),'q':out.raw(np.c_[v[:,3:6],v[:,6]].astype('i1')),'x':out.raw(index.astype('<u4' if len(u)>65535 else '<u2'))}
for id in ORDER:
    path=Path(__file__).resolve().parent/'build'/'cars'/f'{id}.npz'
    if not path.exists():print('MISSING',id);continue
    z=np.load(path);meta=json.loads(str(z['meta']))
    for part in('body','wheel'):meta[part]=[pack(close if l==0 else far,z[f'{part}{l}_p'],z[f'{part}{l}_n'],z[f'{part}{l}_m'].astype(int)) for l in range(3)]
    meta['seat']=SEAT[id];cars.append(meta);print('CAR',id,[b['i']//3 for b in meta['body']],[b['n'] for b in meta['body']])
people=[]
for name in('uomo','donna'):
    z=np.load(Path(__file__).resolve().parent/'build'/'people'/f'{name}.npz');people.append([pack(far,z[f'body{l}_p'],z[f'body{l}_n'],z[f'body{l}_m'].astype(int)) for l in range(3)])
palette=[[*([1,1,1] if v[4]==1 else [round(float(c),5) for c in v[0]]),v[1],v[2],v[4]] for v in LOOK.values()]   # paint takes each car's own colour
(ASSETS/'traffic.json').write_text(json.dumps({'step':STEP,'palette':palette,'cars':cars,'people':people},separators=(',',':')))
print('TRAFFIC',far.save(ASSETS/'traffic.bin')//1024,'KB, near models',close.save(ASSETS/'traffic_near.bin')//1024,'KB')
