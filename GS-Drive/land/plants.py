"""Model the countryside's plants: blender -b --factory-startup --python GS-Drive/land/plants.py [-- name,name]

A tree is built the way it grows: trunk, limbs, then branch masses made of pads, and every pad is a bouquet of leafy
sprays cut from the sprigs layer. Shade is baked from the density of the leaves themselves, so crowns are dark inside and
underneath and open at the shell. near and mid come from the same sprays, which keeps outline and tint when they swap.
Writes dist/assets/plants.json and plants.bin: {name: {near, mid, far, size, trunk}}, origin on the ground, z up, metres.
"""
import json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'town'))
from kit import *
sys.path.insert(0,str(Path(__file__).resolve().parent))
from plant_cells import CELLS, LEAVES, VINE
OUT=Path(__file__).resolve().parents[1]/'dist'/'assets'
UP=np.array((0,0,1.));TAU=2*np.pi
unit=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
rgb=lambda h:np.array(linear(h))
AT={k:(layer,np.array(v,float)) for layer,cells in CELLS.items() for k,v in cells.items()}
polar=lambda a,r=1.,z=0.:np.stack(np.broadcast_arrays(r*np.cos(a),r*np.sin(a),z),-1).astype(float)

def curve(a,b,ta,tb,n,rng,wobble=0.):
    """n+1 points from a to b, leaving along ta and arriving along tb, a little crooked."""
    t=np.linspace(0,1,n+1)[:,None];a,b,ta,tb=(np.asarray(v,float) for v in(a,b,ta,tb));l=np.linalg.norm(b-a)
    P=a*(2*t**3-3*t*t+1)+b*(3*t*t-2*t**3)+(ta*(t**3-2*t*t+t)+tb*(t**3-t*t))*l;return P+rng.normal(0,wobble*l,P.shape)*np.sin(np.pi*t)
def tube(P,R,n,tint,lump=None):
    """Bark-covered limb through P with radii R. The bark picture is mirrored back and forth, so it has no seams."""
    P=np.asarray(P,float);m=len(P);R=np.broadcast_to(R,m).astype(float);T=unit(np.gradient(P,axis=0));s=unit(np.cross(T[0],(0,1,0) if abs(T[0][1])<.9 else (1,0,0)));side=[]
    for t in T:s=unit(s-t*(s@t));side.append(s)
    side=np.array(side);up=np.cross(T,side);a=np.arange(n)*TAU/n;w=np.ones((m,n)) if lump is None else lump(a[None],np.linspace(0,1,m)[:,None])*np.ones((m,n))
    V=P[:,None]+(side[:,None]*np.cos(a)[None,:,None]+up[:,None]*np.sin(a)[None,:,None])*(R[:,None]*w)[...,None]
    N=unit(np.cross(np.roll(V,-1,1)-np.roll(V,1,1),np.gradient(V,axis=0)));N*=np.where((N*(V-P[:,None])).sum(-1,keepdims=True)<0,-1,1)
    layer,(x,y,W,H)=AT['bark'];k=np.arange(n+1);span=np.clip(np.pi*R/.65,.12,1)[:,None];u=np.abs((2*k/n+1)%2-1)[None]*span+(1-span)*.5;d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]/.8;v=np.abs((d+1)%2-1)[:,None]*np.ones((1,n+1))
    if np.diff(d).max()>.8:v=(np.arange(m)%2)[:,None]*np.ones((1,n+1))
    U=np.stack([(x+5+u*(W-10))/1024,(y+5+v*(H-10))/1024],-1);j=(np.arange(n)+1)%n;q=lambda A,B:np.stack([A[:-1],B[:-1],B[1:],A[1:]],2).reshape(-1,4,A.shape[-1])
    return quads(q(V,V[:,j]),q(N,N[:,j]),q(U[:,:-1],U[:,1:]),layer,tint,.95)

class Sprays:
    """Leafy cards by foot, axis and side, with what they belong to: branch mass, pad."""
    KEYS='F A S L W uv tint M Mr P layer'.split()
    def __init__(s):s.q=[]
    def add(s,rng,F,A,L,cell,tint,M,P,Mr=1.,roll=None,wide=1.,window=(0,0,1,1),side=None):
        """cell: picture name; window: part of it (x0, y0, x1, y1) with the foot at the middle of its lower edge. side: which way the card runs across."""
        F=np.asarray(F,float);n=len(F);A=unit(np.broadcast_to(A,(n,3)).astype(float));layer,(x,y,w,h)=AT[cell];x0,y0,x1,y1=window;x,y,w,h=x+x0*w,y+y0*h,(x1-x0)*w,(y1-y0)*h
        s0=unit(np.cross(A,np.where(abs(A[:,2:])<.95,[[0,0,1.]],[[1.,0,0]]))) if side is None else unit(np.array(side)-A*(A@np.array(side,float))[:,None]);a=rng.uniform(0,np.pi,n) if roll is None else np.broadcast_to(roll,n);S=s0*np.cos(a)[:,None]+np.cross(A,s0)*np.sin(a)[:,None]
        L=np.broadcast_to(L,n).astype(float);uv=np.array([(x+1,y+h-1),(x+w-1,y+h-1),(x+w-1,y+1),(x+1,y+1)])/1024;uv=np.repeat(uv[None],n,0);k=rng.random(n)<.5;uv[k]=uv[k][:,[1,0,3,2]]
        full=lambda v,c:np.broadcast_to(np.asarray(v,float),(n,c)).copy();s.q.append(dict(F=F,A=A,S=S,L=L,W=L*w/h*wide,uv=uv,tint=full(tint,3),M=full(M,3),Mr=full(Mr,3),P=full(P,3),layer=np.full(n,LAYER[layer])));return s
    def all(s):return {k:np.concatenate([q[k] for q in s.q]) for k in s.KEYS}
def corners(q):w=q['S']*q['W'][:,None]/2;t=q['A']*q['L'][:,None];return np.stack([q['F']-w,q['F']+w,q['F']+t+w,q['F']+t-w],1)
def thin(q,k,grow):
    """One spray for every k, larger, its tip kept at the crown's shell."""
    q={f:v[k//2::k].copy() for f,v in q.items()};tip=q['F']+q['A']*(q['L']*(1+.10*(grow-1)))[:,None];q['F']=tip-q['A']*(q['L']*grow)[:,None]
    q['F'][:,2]=np.maximum(q['F'][:,2],np.minimum(0,tip[:,2]-.1));d=tip-q['F'];q['L']=np.linalg.norm(d,axis=1);q['A']=unit(d);q['S']=unit(q['S']-q['A']*(q['S']*q['A']).sum(1,keepdims=True));q['W']*=grow;return q

RAYS=(lambda i:np.stack([np.sqrt(1-(z:=1-1.42*(i+.5)/56)**2)*np.cos(i*2.39996),np.sqrt(1-z*z)*np.sin(i*2.39996),z],1))(np.arange(56.))   # sky and a little below the horizon
class Shade:
    """Leaf density on a grid; asks how much sky a point still sees through it."""
    def __init__(s,q,cell,k):
        C=corners(q);t=np.array([(a,b) for a in(.2,.5,.8) for b in(.25,.5,.75,.95)]);P=(C[:,0,None]+(C[:,1]-C[:,0])[:,None]*t[None,:,:1]+(C[:,3]-C[:,0])[:,None]*t[None,:,1:]).reshape(-1,3);w=np.repeat(q['L']*q['W']*.42*k/len(t),len(t))
        s.h=cell;s.lo=P.min(0)-2*cell;s.n=np.ceil((P.max(0)+2*cell-s.lo)/cell).astype(int)+1;g=np.zeros(s.n);np.add.at(g,tuple(((P-s.lo)/cell).astype(int).T),w/cell**3)
        for a in(0,1,2,0,1,2):g=(np.roll(g,1,a)+2*g+np.roll(g,-1,a))/4
        s.g=g;s.top=None;s.top=np.quantile(s(C[::3].reshape(-1,3)),.93)
    def __call__(s,P,N=None):
        P=np.asarray(P,float).reshape(-1,3);far=np.linalg.norm(s.n*s.h);d=s.h*np.array([.8*1.32**i for i in range(24)]);d=d[d<far];step=np.diff(np.r_[0,d]);w=(.30+.70*RAYS[:,2]).clip(0)[None];w=w if N is None else w*np.clip(N@RAYS.T+.25,0,1);sky=np.zeros((len(P),len(RAYS)))
        for x,dx in zip(d,step):
            i=((P[:,None]+RAYS[None]*x-s.lo)/s.h).astype(int);ok=((i>=0)&(i<s.n)).all(-1);i=np.where(ok[...,None],i,0);sky+=np.where(ok,s.g[i[...,0],i[...,1],i[...,2]],0)*dx
        a=(np.exp(-sky)*w).sum(1)/np.maximum(w.sum(1)*np.ones(len(P)),1e-6);return a if s.top is None else np.clip(a/s.top,0,1)

class Plant:
    """Collects one plant's sprays and wood and turns them into the near, mid and far meshes."""
    def __init__(s,seed,H,R,centre=None,flat=.18):s.rng=np.random.default_rng(seed);s.H,s.R=H,R;s.C=np.array(centre if centre is not None else (0,0,H*.55),float);s.flat=flat;s.sp=Sprays();s.near,s.mid,s.far,s.wind=[],[],[],s.rng.uniform(0,6.28,(3,3))
    def limb(s,P,R,n,tint,m=3,skip=2,lump=None):
        """A piece of wood; m sides and every skip-th ring in the middle distance (m=0: gone by then)."""
        P=np.asarray(P);R=np.broadcast_to(R,len(P));s.near.append(tube(P,R,n,tint,lump))
        if m:i=np.r_[0,min(1,skip-1):len(P)-1:skip,len(P)-1] if skip>1 else np.arange(len(P));i=np.unique(i);s.mid.append(tube(P[i],R[i],m,tint,lump))
    def sway(s,P):
        """Wind: nothing at the foot, most at the outer tips, and neighbouring branches out of step."""
        z=np.clip(P[...,2]/s.H,0,1);r=np.linalg.norm(P[...,:2],axis=-1)/s.R;n=sum(np.sin(P@(f*k)+f[0]*9) for f,k in zip(unit(np.cos(s.wind)),(2.1,1.3,.8)))/3;return 255*np.clip(z**1.4*.55+.45*np.clip(r,0,1.2)*z**.6,0,1)*(.72+.38*n)
    def leaves(s,q,shade,floor,power,flat=None):
        C=corners(q);n=unit(.45*unit((C-q['M'][:,None])/q['Mr'][:,None])+.40*unit(C-q['P'][:,None])+.40*unit((C-s.C)/[s.R,s.R,s.H*.5])+(s.flat if flat is None else flat)*UP);a=floor+(1-floor)*shade(C).reshape(-1,4)**power
        out=[]
        for l in np.unique(q['layer']):
            i=q['layer']==l;x=quads(C[i],n[i],q['uv'][i],LAYERS[int(l)][0],np.clip(q['tint'][i],0,1),.74,'leaf');x['more']=np.stack([a[i]*255,s.sway(C[i])],-1)[:,[0,1,2,0,2,3]].reshape(-1,3,2);out.append(x)
        return out
    def solid(s,parts,shade,floor):
        for x in parts:a=floor+(1-floor)*shade(x['p'],x['n'].reshape(-1,3)).reshape(-1,3);a=a*(.55+.45*np.clip(x['p'][...,2]/.35,0,1));x['more']=np.stack([np.clip(a*255,1,255),s.sway(x['p'])],-1)
        return parts
    def build(s,k=5,grow=2.0,cell=.35,dense=.25,floor=.10,power=1.25,trunk=None,tone=1.,far=(.4,.6)):
        """tone: measured correction that gives the mid mesh the average colour of the near one; far: its darkest shade and upward lean of normals."""
        q=s.sp.all();shade=Shade(q,cell,dense);m=thin(q,k,grow);m['tint']*=tone;near=join(s.leaves(q,shade,floor,power)+s.solid(s.near,shade,.25));mid=join(s.leaves(m,shade,floor,power)+s.solid(s.mid,shade,.25))
        far=join(s.leaves(s.far[0].all(),shade,far[0],1.,far[1])+s.solid(s.far[1:],shade,.25)) if s.far else None;P=near['p'].reshape(-1,3);return dict(near=near,mid=mid,far=far,size=[round(float(v),2) for v in(*P.min(0),*P.max(0))],trunk=trunk)

# ---- trees ----
def spread(rng,n,low=-.5):
    """n directions spread evenly over a ball, without its underside."""
    D=np.zeros((0,3))
    while len(D)<n:
        c=unit(rng.normal(0,1,(40,3)));c=c[c[:,2]>low];D=np.r_[D,c[[np.argmin((c@D.T).max(1)) if len(D) else 0]]]
    return D
def crown(p,masses,trunk,cell,size,pads,cards,tint,wood,splay=.75,lift=.25,droop=0.,fork=.8,low=-.5,wide=1.,open_=.62,twigs=1.,top=.97,stout=1.):
    """Limbs from the trunk to every mass (x, y, z, radius, height), pads of sprays all over it."""
    rng=p.rng;masses=np.array(masses,float);tz=trunk[:,2]
    for i,(x,y,z,r,h) in enumerate(masses):
        c=np.array((x,y,z));reach=np.hypot(x,y);t=np.clip(z-reach*fork-h*.5,tz[1]*.8,tz[-1]*top);a=np.array([np.interp(t,tz,trunk[:,j]) for j in range(3)]);tr=np.interp(t,tz,p.radii);out=unit(np.array((x,y,.05)));end=c-UP*h*.30
        L=curve(a,end,unit(out*.8+UP*.9),unit(out+UP*.5),6,rng,.022);R=np.linspace(min(tr*.78,(.045+.028*r*np.linalg.norm(end-a)**.5+tr*.18)*stout),.028,7);p.limb(L,R,5,wood,3,3);hue=1+rng.normal(0,.05)+rng.normal(0,.03,3)
        for d in spread(rng,pads,low):
            f=c+d*[r,r,h]*open_*rng.uniform(.85,1.12)
            if (np.linalg.norm((f-masses[:,:3])/masses[:,3:4],axis=1)<.52).sum()>(np.linalg.norm(d*open_)<.52):continue
            j=rng.integers(3,7)
            if rng.random()<twigs:b=L[j];p.limb(curve(b,f+d*.15*r,unit(L[j]-L[j-1])+d*.3,d+UP*.2,2 if d[2]<.35 else 1,rng,.03),np.linspace(R[j]*.6,.012,3 if d[2]<.35 else 2),3,wood,0)
            n=int(cards*rng.uniform(.75,1.25));v=unit(rng.normal(0,1,(n,3)));A=unit(d*.85+v*splay+UP*lift);A[:,2]-=droop*rng.random(n)**2;stray=rng.random(n)<.10;F=f+v*[r,r,h]*.13+d*np.where(stray,.18*r,0)[:,None]-A*size*.18
            tone=tint[rng.integers(len(tint))]*hue*(1+rng.normal(0,.07,(n,1)))*(1+rng.normal(0,.025,(n,3)));p.sp.add(rng,F,A,size*rng.uniform(.72,1.18,n),cell,tone,c-UP*h*.25,f-d*.35*r,(r,r,h),wide=wide)
def bole(p,P,R,n,wood,m=5,lump=None):p.radii=R;p.limb(P,R,n,wood,m,2,lump);return P
flare=lambda n,twist=0.:lambda a,t:1+.55*np.exp(-t*16)*(.55+.45*np.cos(n*a))+.05*np.cos(n*a+twist*t*6)+.03*np.cos(7*a+2)

def oak(seed,H,masses,lean,r,tints,tone):
    p=Plant(seed,H,max(np.hypot(m[0],m[1])+m[3] for m in masses),(np.mean([m[0] for m in masses]),np.mean([m[1] for m in masses]),H*.52));z=np.array((0,.35,1.1,2.0,2.9,4.2,5.8,H*.74));t=z/z[-1]
    P=np.stack([lean[0]*t**1.3+.10*np.sin(z*1.7),lean[1]*t**1.3+.10*np.cos(z*1.3)-.1,z],1);P[0,:2]=0;T=bole(p,P,r*np.array((1.12,1,.92,.86,.80,.52,.30,.09)),9,rgb('c4b9a8'),5,flare(5));crown(p,masses,T,'oak',1.10,12,12,tints,rgb('b8ad9c'),splay=.72,lift=.24,low=-.55,open_=.68)
    return p.build(4,1.85,.36,.20,trunk=[round(r*1.02,2),3.],tone=tone)
OAK=[rgb('f2f6d8'),rgb('fbf4cc'),rgb('e2eec6'),rgb('fffbd8')]
def oak_a():
    low=[(3.5*np.cos(a),3.4*np.sin(a),4.7+.75*np.sin(a*2.3+1),1.65+.22*np.cos(a*3),1.20) for a in np.arange(7)*TAU/7+.2];high=[(2.35*np.cos(a),2.25*np.sin(a),7.3+.45*np.sin(3*a),1.70,1.30) for a in np.arange(5)*TAU/5+.55]
    return oak(31,11,low+high+[(.75,-.4,9.05,1.55,1.20),(-.9,.55,8.85,1.50,1.15),(.1,.1,6.6,1.3,1.1)],(.35,.2),.40,OAK,.96)
def oak_b():return oak(37,9,[(3.0,.3,4.0,1.7,1.25),(2.2,2.1,4.9,1.55,1.2),(1.9,-1.9,4.6,1.6,1.25),(-.6,2.4,5.0,1.5,1.2),(-2.1,.9,4.5,1.45,1.15),(-1.5,-1.7,5.1,1.5,1.2),(.9,.4,6.3,1.6,1.3),(-.6,-.3,7.4,1.45,1.3),(3.9,-.8,5.2,1.15,.95),(.8,-.2,4.9,1.3,1.1)],(.5,-.1),.33,OAK,.92)
def olive(seed,H,masses,stems):
    """Two or three stems wound round each other from one swollen, hollowed foot."""
    p=Plant(seed,H,max(np.hypot(m[0],m[1])+m[3] for m in masses),(0,0,H*.55),.22);rng=p.rng;wood=rgb('cfc8ba');knot=lambda a,t:1+.20*np.cos(3*a+t*7)+.13*np.cos(5*a-t*5+1)+.45*np.exp(-t*9)*(.6+.4*np.cos(4*a))
    for i,(a,top,r) in enumerate(stems):
        z=np.linspace(0,top,9);s=z/top;b=a+s*1.05;q=.17*(1-s*.4)+.36*s**1.8;P=np.stack([q*np.cos(b),q*np.sin(b),z],1);p.radii=r*np.array((1.15,1.02,.92,.84,.77,.70,.62,.48,.16));p.limb(P,p.radii,9 if i==0 else 7,wood,4,2,knot);T=P
        crown(p,[m[:5] for m in masses if m[5]==i],T,'olive',.72,13,7,[rgb('f0f4e2'),rgb('ffffff'),rgb('dfe8cf')],wood,splay=.72,lift=.28,droop=.8,fork=.55,low=-.6,open_=.78,top=.76,stout=1.45)
    return p.build(4,1.86,.24,.15,.14,1.1,[.30,1.6],.92)
def olive_a():return olive(41,5.4,[(1.25,.2,3.2,.92,.78,0),(.5,1.1,3.7,.90,.80,0),(.9,.5,4.45,.80,.70,0),(-1.2,.6,3.1,.95,.80,1),(-.6,-.3,4.35,.90,.78,1),(-1.5,-.6,3.7,.75,.68,1),(.2,-1.35,3.2,.92,.80,2),(1.1,-.9,3.95,.75,.65,2)],[(-.6,1.9,.25),(2.0,2.0,.22),(4.1,1.7,.18)])
def olive_b():return olive(43,4.6,[(1.3,-.3,2.6,.90,.72,0),(.7,.7,3.3,.88,.72,0),(1.55,.8,2.75,.66,.58,0),(-1.0,-.7,2.7,.92,.76,1),(-.4,.25,3.65,.82,.70,1),(-1.35,.65,2.95,.78,.66,1),(-.1,-1.4,2.75,.70,.62,1)],[(-.7,1.5,.27),(2.4,1.6,.23)])
def forest(seed,H,masses,r,lean,tints):
    p=Plant(seed,H,max(np.hypot(m[0],m[1])+m[3] for m in masses),(lean[0]*.6,lean[1]*.6,H*.62));z=np.array((0,.4,1.6,3.2,5.0,7.0,9.2,H*.86));t=z/z[-1];P=np.stack([lean[0]*t**1.4+.09*np.sin(z*.9),lean[1]*t**1.4+.08*np.cos(z*1.1)-.08,z],1);P[0,:2]=0
    T=bole(p,P,r*np.array((1.15,1,.92,.86,.76,.56,.34,.07)),8,rgb('c6bcab'),5,flare(4));crown(p,masses,T,'broad',1.16,12,12,tints,rgb('b9af9e'),splay=.72,lift=.35,fork=1.0,low=-.55,open_=.68);return p.build(4,1.85,.38,.20,trunk=[round(r*1.02,2),4.],tone=.97)
WOODS=[rgb('eef4d2'),rgb('dfeac4'),rgb('fbf6cc'),rgb('d2e2be')]
def forest_a():return forest(47,14.6,[(1.9,.4,6.6,1.55,1.4),(-1.5,1.4,7.0,1.6,1.45),(-.6,-2.0,6.4,1.5,1.35),(1.6,-1.5,8.6,1.6,1.5),(1.2,1.8,9.0,1.6,1.5),(-1.9,-.2,9.2,1.65,1.55),(.2,-.9,10.9,1.7,1.6),(-.6,1.1,11.6,1.5,1.5),(.5,.2,13.0,1.35,1.5),(.2,.3,8.0,1.4,1.5)],.27,(.3,.2),WOODS)
def forest_b():return forest(53,13.2,[(-2.0,.5,6.1,1.6,1.3),(1.4,1.7,6.0,1.5,1.3),(1.5,-1.8,6.8,1.65,1.4),(-1.2,-1.6,7.9,1.6,1.4),(2.2,.3,8.6,1.55,1.4),(-1.0,1.7,8.8,1.65,1.45),(.5,-.6,10.2,1.75,1.5),(-.9,.2,11.5,1.4,1.4),(.6,.9,11.3,1.3,1.3)],.25,(-.35,.25),[t*[.93,1.,.90] for t in WOODS])

def column(seed,H,R,shape,cell,size,plumes,cards,tints,wood,r,lean=.22,core=None,wide=1.,start=.4,build={}):
    """A tree that is all upright plumes round one stem: cypress, poplar. shape(h) = radius 0..1 over the height."""
    p=Plant(seed,H,R,(0,0,H*.45),.10);rng=p.rng;z=np.array((0,.3,1.2,H*.3,H*.5,H*.68,H*.82));P=np.stack([.05*np.sin(z*.8),.05*np.cos(z*.6)-.05,z],1);P[0,:2]=0;p.limb(P,r*np.array((1.2,1,.92,.7,.5,.25,.06)),7,wood*1.5,4,2,flare(4));gold=2.39996
    for i in range(plumes):
        u=(i+.5)/plumes;h=u**.92;zc=start+h*(H-start-size*.9);a=i*gold+rng.normal(0,.3);ro=R*shape((zc+size*.55)/H)*rng.uniform(.70,1.20);d=polar(a);f=d*ro*.50+UP*zc;n=int(cards*rng.uniform(.8,1.2)*(.6+.4*min(1,ro/R*1.4)));v=rng.normal(0,1,(n,3))
        F=f+v*[ro*.28,ro*.28,size*.42];F[:,2]=np.maximum(F[:,2],start*.9);far=np.linalg.norm(F[:,:2],axis=1);F[:,:2]*=np.minimum(1,(R*shape((F[:,2]+size*.3)/H)*.80+.06)/far)[:,None];out=unit(F*[1,1,0]+d*.05);A=unit(UP+out*lean*rng.uniform(.3,1.7,(n,1))+rng.normal(0,.11,(n,3)));L=size*rng.uniform(.65,1.15,n)*np.clip(.5+.5*ro/R*1.3,.55,1)
        p.sp.add(rng,F,A,L,cell,tints[rng.integers(len(tints))]*(1+rng.normal(0,.06))*(1+rng.normal(0,.06,(n,1))),np.c_[np.zeros((n,2)),F[:,2]+L*.3],f-d*ro*.35,(R,R,2*R),wide=wide)
        if core is None and i%2==0:p.limb(curve((0,0,max(.6,zc-ro*1.2)),f+UP*size*.3,UP*.8+d*.6,UP,3,rng,.01),np.linspace(.05*r/.25,.012,4),3,wood,0)
    if core is not None:                                                             # the sunless heart, seen only through chinks
        for parts,n,m in((p.near,7,8),(p.mid,5,5)):
            z=np.linspace(start+.25,H*.90,m);taper=np.clip((z-z[0])/1.6,0,1)          # starts as a point: no plug to look into from below
            x=tube(np.c_[np.zeros((m,2)),z],np.maximum(.02,R*.50*shape(z/H)*taper),n,core);x['look'][...,2]=LAYER['plain'];parts.append(x)
    return p.build(trunk=[round(r*1.05,2),H*.8 if core is not None else 4.],**build)
CYP=[rgb('eaf0d4'),rgb('d6e2c4'),rgb('fbf8d8')]
spindle=lambda h:np.sin(np.pi*np.clip(h*.90+.085,0,1)**.72)**.75
def cypress_a():return column(59,13,.98,spindle,'cypress',1.35,92,23,CYP,rgb('8a7a68'),.17,.20,rgb('141c10'),1.15,.35,dict(k=5,grow=1.95,cell=.22,dense=.16,floor=.12))
def cypress_b():return column(61,9,.86,lambda h:np.sin(np.pi*np.clip(h*.88+.10,0,1)**.80)**.70,'cypress',1.15,68,23,CYP,rgb('8a7a68'),.13,.22,rgb('141c10'),1.15,.30,dict(k=5,grow=1.93,cell=.20,dense=.16,floor=.12,tone=1.05))
def poplar():return column(67,17,1.55,lambda h:np.sin(np.pi*np.clip(h*.93+.05,0,1)**.62)**.8,'broad',1.30,66,30,[rgb('f6fad2'),rgb('e8f2c2'),rgb('fffcd0')],rgb('b8ae9c'),.24,.30,None,.78,1.5,dict(k=5,grow=1.88,cell=.30,dense=.20,floor=.10,tone=1.04))
def pine():
    """Umbrella pine: a bare leaning stem, a fan of heavy limbs, a flat roof of needle clouds."""
    p=Plant(71,13,5.2,(.5,.2,7.6),.30);rng=p.rng;wood=rgb('d8b496');z=np.array((0,.4,1.8,3.6,5.6,7.4,8.8,9.8));t=z/z[-1];P=np.stack([.55*t**1.5+.06*np.sin(z),.2*t**1.5+.05*np.cos(z*.8)-.05,z],1);P[0,:2]=0;R=.31*np.array((1.15,1,.93,.88,.82,.74,.60,.34));p.limb(P,R,9,wood,5,2,flare(5));top=P[-2]
    for i in range(9):
        a=i*TAU/9+rng.normal(0,.16);l=rng.uniform(2.9,4.0) if i%3 else 1.7;e=P[-1]+polar(a)*l+UP*(1.95-.22*l+rng.normal(0,.12));L=curve(P[5+i%3]if i%3 else top,e,polar(a)*.7+UP*.75,polar(a)+UP*.12,7,rng,.018);Q=np.linspace(.135,.045,8);p.limb(L,Q,5,wood,3,3)
        for j in range(7 if i%3 else 4):
            b=a+rng.normal(0,.42)+(j-3)*.12;m=l*(.50+.62*rng.random()) if j else l*1.22;f=P[-1]+polar(b)*m+UP*(2.0*np.sqrt(max(.05,1-(m/5.3)**2))+.05+rng.normal(0,.13));k=rng.integers(3,7);p.limb(curve(L[k],f,L[k]-L[k-1]+UP*.2,UP*.8+polar(b)*.4,3,rng,.03),np.linspace(.05,.018,4),3,wood,3 if j<2 else 0,3)
            n=42;v=unit(rng.normal(0,1,(n,3)));v[:,2]=abs(v[:,2])*.9-.12;s=rng.uniform(.74,1.08);F=f+v*[.50*s,.50*s,.34*s];A=unit(v*[.85,.85,.6]+UP*.62+polar(b)*.10);p.sp.add(rng,F,A,rng.uniform(.66,1.02,n)*s,'pine',(rgb('fdfcd6'),rgb('ecf4c8'))[j%2]*(1+rng.normal(0,.05))*(1+rng.normal(0,.06,(n,1))),f-UP*.55,f-UP*.35,(1.2,1.2,.7),wide=1.25)
    return p.build(5,1.95,.34,.11,.16,1.05,[.32,8.],.97)

# ---- shrubs ----
def bush(seed,H,masses,cells,tints,size):
    p=Plant(seed,H,max(np.hypot(m[0],m[1])+m[3] for m in masses),(0,0,H*.30),.25);rng=p.rng
    for i,(x,y,z,r,h) in enumerate(masses):
        c=np.array((x,y,z));wood=rgb('7d7060')
        for d in spread(rng,10,-.35):
            f=c+d*[r,r,h]*.55;f[2]=max(f[2],.10);n=int(15*rng.uniform(.7,1.3));v=unit(rng.normal(0,1,(n,3)));A=unit(d*.8+v*.75+UP*.45);F=f+v*r*.14-A*size*.2;F[:,2]=np.maximum(F[:,2],.0);A[:,2]=np.maximum(A[:,2],-.05-F[:,2]/size)
            p.sp.add(rng,F,A,size*rng.uniform(.65,1.25,n),cells[i%len(cells)],tints[i%len(tints)]*(1+rng.normal(0,.05))*(1+rng.normal(0,.07,(n,1))),c-UP*h*.4,f-d*.3*r,(r,r,h),wide=1.3 if cells[i%len(cells)]=='cypress' else 1.)
        p.limb(curve((x*.2,y*.2,0),c+UP*h*.3,UP+unit(np.array((x,y,.1)))*.5,UP,3,rng,.03),np.linspace(.035,.012,4),3,wood,0)
    far=Sprays();q=p.sp.all();u,v,w,h=AT['cypress'][1]/1024;q={k:a[(q['uv'][:,:,0].max(1)>u+w)&(q['F'][:,2]+q['A'][:,2]*q['L']>.25)] for k,a in q.items()};far.q=[thin(q,len(q['L'])//19+1,3.0)];p.far=[far];return p.build(5,1.93,.17,.30,.12,1.2,far=(.5,.9))
def bush_a():return bush(73,1.6,[(.05,0,.85,.72,.62),(.75,.25,.55,.60,.48),(-.7,.3,.60,.62,.50),(-.15,-.65,.52,.60,.46),(.5,-.5,.42,.45,.36)],['oak','broad','oak'],[rgb('d2dcb6'),rgb('c6d6b0'),rgb('e2e4ba')],.52)
def bush_b():return bush(79,2.2,[(0,.1,1.25,.75,.85),(.7,-.3,.75,.68,.62),(-.65,-.35,.85,.66,.68),(.1,.75,.65,.62,.55),(-.75,.5,.45,.5,.4)],['broad','cypress','oak','broad'],[rgb('ccd8b0'),rgb('e6ecca'),rgb('c4d2a8'),rgb('dae0b4')],.58)
def broom():
    p=Plant(83,1.6,.95,(0,0,.5),.30);rng=p.rng;gold=2.39996
    def fan(n,L,lean,low):
        i=np.arange(n);a=i*gold+rng.normal(0,.2,n);s=np.sqrt((i+.5)/n);F=polar(a,.20*s);A=unit(polar(a)*(s*lean)[:,None]+UP+rng.normal(0,.06,(n,3)));return F,A,L*(1-.22*s**2)*rng.uniform(low,1.06,n)
    F,A,L=fan(190,1.58,.70,.66);p.sp.add(rng,F,A,L,'broom',np.array((1,.98,.92))*(.95+rng.normal(0,.05,(190,1))),(0,0,.35),(0,0,.6),(.9,.9,1),wide=.95);far=Sprays();F,A,L=fan(15,1.62,.62,.88);far.add(rng,F,A,L,'broom',np.array((1,.98,.92)),(0,0,.35),(0,0,.6),(.9,.9,1),wide=1.7);p.far=[far];return p.build(5,1.75,.16,.22,.10,1.3,far=(.40,.45))
def blades(F,A,L,w,tint,rng,bend,parts=2):
    """Reed leaves: ribbons of a few pieces that arch over and taper to a point."""
    n=len(F);S=unit(np.cross(A,UP)+rng.normal(0,.25,(n,3)));w=np.broadcast_to(w,n)[:,None];tint=np.broadcast_to(tint,(n,3));C,N,P,D=[],[],F,A;half=lambda u:.5*np.sin(np.pi*(.18+.80*u)**.8)+.02
    for i in range(parts):
        E=unit(D-UP*(bend/parts*(.4+i))[:,None]) if i else D;Q=P+E*(L/parts)[:,None];a,b=half(i/parts),half((i+1)/parts);C.append(np.stack([P-S*w*a,P+S*w*a,Q+S*w*b,Q-S*w*b],1));N.append(unit(np.cross(S,E)+UP*.4+unit(F*[1,1,0])*.6));P,D=Q,E
    return quads(np.concatenate(C),np.concatenate(N),np.full((parts*n,4,2),.5),'plain',np.concatenate([tint*(.9+.12*i) for i in range(parts)]),.7,'leaf')
def reeds():
    """Giant reed: canes with arching leaves up both sides and pale plumes."""
    p=Plant(89,2.4,.95,(0,0,.6),.25);rng=p.rng;g=[rgb('71834a'),rgb('869454'),rgb('9a9c62'),rgb('607840')];straw=rgb('c4ae88')
    canes=[(polar(rng.uniform(0,TAU),.55*rng.random()**.6),rng.uniform(1.45,2.02)) for _ in range(36)];out={}
    for key,step,m,parts,wide in(('near',1,8,3,1.),('mid',2,7,2,2.7)):
        x=[]
        for i,(f,h) in list(enumerate(canes))[::step]:
            q=np.random.default_rng(900+i);top=f*1.6+UP*h;lit=1 if key=='near' else 1.13;c=tube([f,(f+top)/2-f*.08,top] if key=='near' else [f,top],np.array((.012,.010,.006) if key=='near' else (.015,.010)),3,g[i%4]*.9*lit);c['look'][...,2]=LAYER['plain'];x.append(c)
            z=np.linspace(.12,.96,8)[np.linspace(0,7,m).astype(int)];a=q.uniform(0,TAU)+np.arange(m)*np.pi+q.normal(0,.5,m);x.append(blades(f+(top-f)*z[:,None],unit(polar(a)*.62+UP*q.uniform(.6,1.2,(m,1))),(.80-.30*abs(z-.45))*q.uniform(.8,1.15,m),.050*wide*q.uniform(.85,1.2,m),np.array([g[k]*lit*q.uniform(.85,1.15) for k in q.integers(4,size=m)]),q,q.uniform(.7,1.7,m),parts))
            if i%4<2:k=5 if key=='near' else 2;b=np.arange(k)*2.4+i;x.append(blades(top-UP*.06+np.linspace(0,.10,k)[:,None]*UP,unit(polar(b)*.22+UP),np.full(k,.42)*q.uniform(.8,1.15,k),.055*wide,straw*q.uniform(.85,1.1),q,np.full(k,.5),2 if key=='near' else 1))
        out[key]=join(x)
    f=polar(np.arange(7)*2.4,np.r_[.05,np.full(6,.34)]);far=Sprays().add(rng,f,unit(f*.45+UP),rng.uniform(1.75,2.0,7),'olive',np.array([(1,1,.48),(1,.96,.46)]*3+[(1,1,.5)]),(0,0,.4),(0,0,.8),(.9,.9,1.2),wide=.66,roll=np.arange(7)*.9);out['far']=join(p.leaves(far.all(),lambda C:np.ones(C.size//3),0,1,1.6)+[blades(f[1:6]*1.2+UP*.1,unit(f[1:6]*.6+UP),np.full(5,1.9),.20,g[2]*1.5,rng,np.full(5,.4),1),blades(f[:6]*1.5+UP*1.6,unit(f[:6]*.3+UP),np.full(6,.80),.13,straw*.9,rng,np.full(6,.2),1)])
    P=out['near']['p'];q=dict(F=P[:,0],A=np.tile(UP,(len(P),1)),S=np.tile((1.,0,0),(len(P),1)),L=np.full(len(P),.12),W=np.full(len(P),.10));shade=Shade(q,.16,1.1)
    for x in out.values():a=shade(x['p']).reshape(-1,3);x['more']=np.stack([255*(.12+.88*a**1.2),p.sway(x['p'])],-1)
    P=P.reshape(-1,3);return dict(**out,size=[round(float(v),2) for v in(*P.min(0),*P.max(0))],trunk=None)

# ---- fields ----
def vines():
    """Five metres of trellised vines along X: posts, three wires, five old stocks, a ragged hedge of leaves, grapes in its foot."""
    p=Plant(97,2.05,.9,(0,0,1.0),.20);rng=p.rng;wood=rgb('c0ae96');post=rgb('d8ccb6')
    for x in(-1.25,1.25):p.limb([(x,0,0),(x+.01,.01,1.0),(x+.015,.01,1.92)],[.045,.043,.04],6,post,4)
    for z in(.62,1.10,1.60):x=tube([(-2.5,0,z),(2.5,0,z)],.0035,3,rgb('9a9a94'));p.near.append(x)
    for i,x in enumerate(np.arange(5)-2.):
        s=rng.choice((-1,1));P=np.array([(x,0,0),(x+.03*s,.02,.16),(x-.02*s,-.02,.34),(x+.03*s,.01,.52),(x+.16*s,0,.62),(x+.42*s,.01,.63),(x+.68*s,0,.63)])+rng.normal(0,.008,(7,3));P[0,2]=0;p.limb(P,np.array((.042,.032,.030,.032,.024,.017,.009)),5,wood,3,2,lambda a,t:1+.22*np.cos(3*a+9*t))
    tint=[rgb('fafcd8'),rgb('ecf4ca'),rgb('fffad0')];leafy=(0,0,1,VINE/512)
    def hedge(sp,n,L,wide,depth,seed,grape):
        r=np.random.default_rng(seed);x=(np.arange(n)+r.random(n))/n*5-2.5;x=np.clip(x[r.permutation(n)],-2.2,2.2);u=r.random(n);z=.50+u**.9*(.86+.16*np.sin(x*6.3+1)*np.sin(x*2.1));s=np.where(np.arange(n)%2,1,-1);bulge=.6+.4*np.sin(np.pi*np.clip(u*.8+.15,0,1));y=s*depth*bulge*r.uniform(.15,1,n);F=np.c_[x,y,z]
        A=unit(np.c_[r.normal(0,.42,n),s*r.uniform(-.1,.55,n),np.abs(r.normal(.9,.4,n))+.1]);sp.add(r,F-A*.12,A,L*r.uniform(.75,1.15,n),'vine',np.array([tint[k] for k in r.integers(3,size=n)])*(1+r.normal(0,.06,(n,1))),np.c_[x,np.zeros(n),z*.4+.55],np.c_[x,y*.2,z-.12],(.6,.32,.7),wide=wide,window=leafy,roll=r.normal(0,.42,n),side=(1.,0,0))
        g=grape;x=(np.arange(g)+r.random(g))/g*4.7-2.35;s=np.where(np.arange(g)%2,1,-1);F=np.c_[x,s*depth*.62,r.uniform(.40,.52,g)];A=unit(np.c_[r.normal(0,.10,g),s*.16,np.ones(g)]);sp.add(r,F,A,L*1.35*r.uniform(.85,1.1,g),'vine',tint[1]*np.ones((g,3)),np.c_[x,np.zeros(g),np.full(g,.8)],np.c_[x,s*.05,np.full(g,.8)],(.6,.32,.7),wide=wide,roll=r.normal(0,.2,g),side=(1.,0,0))
    hedge(p.sp,650,.50,.86,.33,7,76);far=Sprays();r=np.random.default_rng(8);n=13;i=np.arange(n);x=np.linspace(-2.05,2.05,n);s=np.where(i%2,1.,-1.);far.add(r,np.c_[x,s*.10,r.uniform(.42,.62,n)],np.c_[r.normal(0,.10,n),s*r.uniform(.05,.35,n),np.ones(n)],r.uniform(1.18,1.55,n),'vine',np.array([tint[k%3] for k in i]),np.c_[x,0*x,0*x+.9],np.c_[x,s*.02,0*x+.8],(.6,.32,.7),window=leafy,roll=r.normal(0,.22,n),wide=1.05,side=(1.,0,0))
    far.add(r,[(-1.7,.12,.38),(-.2,-.12,.38),(1.4,.12,.38)],UP,.8,'vine',tint[1],(0,0,.8),(0,0,.8),(1,.32,.7),roll=0,wide=1.7,side=(1.,0,0));x=tube([(-1.25,0,0),(-1.25,0,1.9)],.05,3,post);p.far=[far,x];return p.build(4,1.52,.17,.20,.20,1.05,tone=1.07,far=(.28,.16))
def sunflowers():
    """Three staggered rows of plants with drooping leaves, all faces turned to +Y."""
    p=Plant(101,1.75,2.6,(0,0,.2),.55);rng=p.rng;stem=rgb('8ba052');plants=[(-1.78+.51*i+.25*(j%2)+rng.normal(0,.05),-.76+.76*j+rng.normal(0,.05)) for j in range(3) for i in range(8)];leaf,mid,face=[],[],[];tint=[rgb('d6deba'),rgb('c6d4ac'),rgb('e2e0ba')];cx,cy,cw,ch=AT['stalk'][1]
    for x,y in plants:
        h=rng.uniform(1.42,1.70);d=unit(np.array((rng.normal(0,.28),1,rng.normal(-.12,.12))));q=unit(np.array((rng.normal(0,.05),rng.normal(.02,.05),1)));top=np.array((x,y,0))+q*(h-.10);P=np.array([(x,y,0),(x,y,0)+q*h*.55,top,top+d*.07+UP*.045]);t=tube(P,[.017,.015,.011,.010],3,stem);t['look'][...,2]=LAYER['plain'];p.near.append(t)
        for part,R,n in((leaf,0,10),(face,.165*rng.uniform(.88,1.12),0)):
            if n:
                a=rng.uniform(0,TAU)+np.arange(n)*2.4+rng.normal(0,.2,n);u=np.linspace(.14,.84,n);F=np.array((x,y,0))+q*(h*u)[:,None];A=unit(polar(a)+UP*rng.uniform(.35,.95,(n,1)));part.append((F+A*.09,A,np.c_[np.sin(np.pi*(u*.75+.15))*.58*rng.uniform(.8,1.12,n)],np.full(n,x),np.full(n,y)))
            else:part.append((P[-1]+d*.05,d,R,x,y))
        a0=rng.uniform(0,np.pi)
        for k in range(2):A=q+rng.normal(0,.05,3);p.sp.add(rng,[(x,y,-.02)],[A],h*.97,'stalk',tint[k]*1.1,(x,y,.4),(x,y,.6),(.6,.6,1),roll=a0+k*np.pi/2,wide=.64)
    def drawn(leaves,shade):
        F,A,L=(np.concatenate([q[i] for q in leaves]) for i in range(3));n=len(F);L=L[:,0];S=unit(np.cross(A,UP));w=(L*.46)[:,None];bend=rng.uniform(.25,.75,(n,1));fx,fy,g,l=np.array(LEAVES,float)[rng.integers(len(LEAVES),size=n)].T;g=np.radians(g);U=np.stack([np.cos(g),np.sin(g)],1);V=np.stack([-U[:,1],U[:,0]],1)*(l*.46)[:,None];c=np.array([tint[k] for k in rng.integers(3,size=n)])*(1+rng.normal(0,.08,(n,1)))
        P,D,N,T=[F],A,[],[]
        for i in range(3):D=unit(D-UP*bend*(.5+.45*i));P.append(P[-1]+D*(L*1.04/3)[:,None]);T.append(D)
        rows=[unit(np.cross(S,d)+UP*.35) for d in(T[0],unit(T[0]+T[1]),unit(T[1]+T[2]),T[2])];at=lambda i:np.stack([fx,fy],1)+U*(l*1.04*i/3-1)[:,None]
        C=np.concatenate([np.stack([P[i]-S*w,P[i]+S*w,P[i+1]+S*w,P[i+1]-S*w],1) for i in range(3)]);N=np.concatenate([np.stack([rows[i],rows[i],rows[i+1],rows[i+1]],1) for i in range(3)]);uv=np.concatenate([np.stack([at(i)-V,at(i)+V,at(i+1)+V,at(i+1)-V],1) for i in range(3)])
        return quads(C,N,(uv+[cx,cy])/1024,'crops',np.r_[c,c,c],.74,'leaf')
    def heads(faces,full):
        out=[]
        for i,(c,d,R,x,y) in enumerate(faces):
            s=unit(np.cross(UP,d));u=np.cross(d,s);K=c+R*np.array([-s-u,s-u,s+u,-s+u]);U=np.array([(0,1),(1,1),(1,0),(0,0)],float)
            for cell,depth,sign in((('flower_a','flower_b')[i%2],.035,1),('flower_back',.075,-1)):
                bx,by,w,h=AT[cell][1];uv=(np.array((bx,by))+3+U*(w-6))/1024;o=c-d*depth
                if full:                                                              # a shallow funnel, so a face has depth from the side
                    for a in range(4):b=(a+1)%4;out.append(quads([[K[a],K[b],o,o]],[[unit(d*sign+.5*(K[a]-c)/R),unit(d*sign+.5*(K[b]-c)/R),d*sign,d*sign]],[[uv[a],uv[b],uv.mean(0),uv.mean(0)]],'crops',(1,1,1),.74,'leaf'))
                else:out.append(quads([K-d*(.0 if sign>0 else .05)],[d*sign],[uv],'crops',(1,1,1),.74,'leaf'))
        x=join(out);ok=np.linalg.norm(np.cross(x['p'][:,1]-x['p'][:,0],x['p'][:,2]-x['p'][:,0]),axis=1)>1e-9;return {k:v[ok] for k,v in x.items()}
    q=p.sp.all();shade=Shade(q,.17,.55);a=lambda x,f=.22:dict(x,more=np.stack([255*(f+(1-f)*shade(x['p']).reshape(-1,3)**1.15),p.sway(x['p'])],-1));wood=p.solid(p.near,shade,.2);near=join([a(drawn(leaf,shade)),a(heads(face,True),.4)]+wood);mid=join(p.leaves(q,shade,.35,1.,1.2)+[a(heads(face,False),.4)])
    far=Sprays();r=np.random.default_rng(5);X=np.array([(x+r.normal(0,.05),y) for y in(-.75,0,.75) for x in np.linspace(-1.62,1.62,5)]);n=len(X);far.add(r,np.c_[X,np.zeros(n)],UP+np.c_[r.normal(0,.03,(n,2)),np.zeros(n)],r.uniform(1.62,1.76,n),'row',np.ones((n,3)),np.c_[X[:,:1],X[:,1:]-.4,np.full(n,.4)],np.c_[X[:,:1],X[:,1:]-.4,np.full(n,.6)],(.6,.6,1),roll=np.where(np.arange(n)%2,.45,-.45)+r.normal(0,.12,n),wide=1.1,side=(1.,0,0))
    far.add(r,[(-1.6,-.4,0),(1.7,.4,0),(-.5,.4,0),(.6,-.4,0)],UP,1.66,'row',1.,(0,0,.4),(0,0,.6),(2,1,1),roll=np.pi/2,wide=1.2,side=(1.,0,0));far=join(p.leaves(far.all(),shade,.40,1.,.60))
    P=near['p'].reshape(-1,3);return dict(near=near,mid=mid,far=far,size=[round(float(v),2) for v in(*P.min(0),*P.max(0))],trunk=None)
def lavender():
    p=Plant(103,.75,2.2,(0,0,.1),.35);rng=p.rng;tint=np.array((.93,.92,.93))
    for x in np.linspace(-1.76,1.76,8):
        n=64;i=np.arange(n);a=i*2.39996;s=np.sqrt((i+.5)/n);h=rng.uniform(.62,.74);c=np.array((x+rng.normal(0,.03),rng.normal(0,.03),0));F=c+polar(a,.10*s);A=unit(polar(a)*(s*.80)[:,None]+UP+rng.normal(0,.07,(n,3)));p.sp.add(rng,F,A,h*(1-.12*s*s)*rng.uniform(.8,1.03,n),'lavender',tint*(1+rng.normal(0,.05,(n,1))),c+UP*.05,c+UP*.25,(.4,.4,.5),wide=1.05)
    far=Sprays();r=np.random.default_rng(3);n=19;i=np.arange(n);x=(i+.5)/n*3.7-1.85;s=np.where(i%2,1.,-1.);far.add(r,np.c_[x,s*.05,np.zeros(n)],unit(np.c_[r.normal(0,.15,n),s*.42,np.ones(n)]),r.uniform(.70,.78,n),'lavender',1.,np.c_[x,0*x,0*x+.05],np.c_[x,0*x,0*x+.25],(.4,.4,.5),roll=r.normal(0,.25,n),wide=2.0,side=(1.,0,0));p.far=[far];return p.build(5,1.7,.10,.30,.14,1.2,tone=1.075,far=(.28,.55))

PLANTS=[cypress_a,cypress_b,olive_a,olive_b,oak_a,oak_b,forest_a,forest_b,pine,poplar,bush_a,bush_b,broom,reeds,vines,sunflowers,lavender]
if __name__=='__main__':
    only=sys.argv[sys.argv.index('--')+1].split(',') if '--' in sys.argv else None;store=Bin();out={}
    for f in PLANTS:
        if only and f.__name__ not in only:continue
        m=f();n=[len(m[k]['p']) if m[k] else 0 for k in('near','mid','far')];out[f.__name__]={**{k:store.mesh(m[k]) if m[k] else None for k in('near','mid','far')},'size':m['size'],'trunk':m['trunk']};print('PLANT',f.__name__,*n,m['size'],m['trunk'],flush=True)
    where=OUT if not only else Path(__file__).resolve().parent/'build';size=store.save(where/'plants.bin');(where/'plants.json').write_text(json.dumps({'plants':out},separators=(',',':')));print('SAVED',where,size)
