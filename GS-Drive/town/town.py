"""Build the town of Borgo Vespro: blender -b --factory-startup --python GS-Drive/town/town.py [-- draft]

Streets are a warped grid of curved lanes on a hill; every block is cut into lots and every lot becomes a house with
its own height, plaster, windows, shops and roof. Around it runs the town wall with its towers and three gates, where
the roads of land/ take over (see land/LAYOUT.md). Cycles then bakes sky light, bounced sunlight and far sun shadows
into the vertices. Writes dist/assets/town.json + town.bin (meshes, placed copies, light grid) for town.mjs.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit import *
import assets, random, hashlib, os
from collections import defaultdict
OUT=HERE.parent/'dist'/'assets';DRAFT='draft' in sys.argv
R=random.Random(1957);PI=math.pi;lin=linear
SUN=Vector((.62,-.50,.60)).normalized();SUNLIGHT=np.array((1.,.80,.56))*5.2;SKY=np.array((.62,.74,1.))*1.9

# ---- the hill ----
smooth=lambda t:(lambda q:q*q*(3-2*q))(np.clip(t,0,1))
def hill(x,y):return 6.5*smooth((y+75)/150)+.9*np.sin(x/38+.6)+.5*np.sin(y/27+x/60)
def height(x,y):
    z=hill(x,y)
    for cx,cy,r0,r1 in((0,16,20,52),(38,-16.5,14,34)):w=smooth((r1-np.hypot(x-cx,y-cy))/(r1-r0));z=z+(hill(cx,cy)-z)*w
    return z
zat=lambda p:float(height(p[0],p[1]))

# ---- streets: node (i,j), rows j run west-east, columns i south-north ----
NX,NY=6,5
WARP={(0,0):(2,1),(1,0):(-3,-1),(2,0):(1,2),(3,0):(2,-1),(4,0):(-2,1),(5,0):(-1,3),(0,1):(-3,2),(1,1):(2,-3),(2,1):(-2,1),(3,1):(1,3),(4,1):(3,-2),(5,1):(2,-1),
      (0,2):(1,-1),(1,2):(-2,2),(2,2):(0,0),(3,2):(1,0),(4,2):(-3,2),(5,2):(-2,-2),(0,3):(-2,1),(1,3):(3,-2),(2,3):(0,1),(3,3):(0,0),(4,3):(2,3),(5,3):(3,-1),(0,4):(3,-2),(1,4):(-1,1),(2,4):(2,-2),(3,4):(-3,1),(4,4):(1,-1),(5,4):(-3,-3)}
NODE={k:np.array((-95+38*k[0]+d[0],-66+33*k[1]+d[1]),float) for k,d in WARP.items()}
WIDTH_H=[7.6,6.6,11,6.8,7.2];WIDTH_V=[7.2,6.2,6.8,6.8,6.2,7.2]
# Travel direction: +1 along the row or column, -1 against it, 0 both ways.
WAY_H=[1,-1,0,1,-1];WAY_V=[-1,1,-1,1,-1,1]
OPEN={(2,2):'piazza',(3,1):'mercato'}
WIDE=2   # the Corso: raised pavements, two lanes
class Street:
    def __init__(s,a,b,w,way,bulge,row=None,col=None):
        s.a,s.b,s.w,s.way,s.row,s.col=a,b,w,way,row,col;A,B=NODE[a],NODE[b];t=B-A;n=np.array((-t[1],t[0]))/np.hypot(*t);m=(A+B)/2+n*bulge*2;q=np.linspace(0,1,9)[:,None]
        s.p=(1-q)**2*A+2*q*(1-q)*m+q*q*B;s.parking=w>6.5 and way!=0 or row==WIDE
    def at(s,u,off=0):
        """Point u metres along, off metres to the left, with its direction."""
        d=np.hypot(*np.diff(s.p,axis=0).T);c=np.r_[0,np.cumsum(d)];u=np.clip(u,0,c[-1]);i=min(int(np.searchsorted(c,u,'right'))-1,len(d)-1);t=(s.p[i+1]-s.p[i])/d[i];return s.p[i]+t*(u-c[i])+np.array((-t[1],t[0]))*off,t
    @property
    def length(s):return float(np.hypot(*np.diff(s.p,axis=0).T).sum())
ROW={(i,j):Street((i,j),(i+1,j),WIDTH_H[j],WAY_H[j],R.uniform(-1.6,1.6) if j!=WIDE else R.uniform(-.7,.7),row=j) for j in range(NY) for i in range(NX-1)}
COL={(i,j):Street((i,j),(i,j+1),WIDTH_V[i],WAY_V[i],R.uniform(-1.8,1.8),col=i) for i in range(NX) for j in range(NY-1)}
STREETS=[*ROW.values(),*COL.values()]

def offset_side(pts,d):
    """Polyline moved d to its left."""
    t=np.gradient(pts,axis=0);t/=np.hypot(*t.T)[:,None];return pts+np.c_[-t[:,1],t[:,0]]*d
def crossing(p,t,q,s):k=np.linalg.solve(np.c_[t,-s],q-p);return p+t*k[0]
def outline(sides,cut):
    """Closed boundary from offset side polylines: trims each side at its neighbours and cuts the corners back."""
    n=len(sides);X=[crossing(sides[k][-1],sides[k][-1]-sides[k][-2],sides[(k+1)%n][0],sides[(k+1)%n][1]-sides[(k+1)%n][0]) for k in range(n)];pts,kind=[],[]
    for k in range(n):
        s=sides[k];a,b=X[k-1],X[k];t=(b-a)/np.hypot(*(b-a));L=(b-a)@t;inner=[p for p in s if cut+1.5<(p-a)@t<L-cut-1.5]
        first=inner[0] if inner else b;last=inner[-1] if inner else a;ta=(first-a)/np.hypot(*(first-a));tb=(b-last)/np.hypot(*(b-last));row=[a+ta*cut,*inner,b-tb*cut] if cut else [*inner,b]
        pts+=row;kind+=[k]*len(row)
    return np.array(pts),X
class Ring:
    """A closed front line with buildings on its left."""
    def __init__(s,pts,corners,cut):
        s.p=pts;s.corners=corners;s.cut=cut;q=np.roll(pts,-1,0);s.len=np.hypot(*(q-pts).T);s.s=np.r_[0,np.cumsum(s.len)];t=(q-pts)/s.len[:,None];s.t=t;s.n=np.c_[-t[:,1],t[:,0]]
    def cutout(s,a,b):
        """Points from arc length a to b (b may pass the end), with the bevelled corners between."""
        T=s.s[-1];out=[(a%T,s.point(a),s.normal(a))]
        for lap in(0,1):
            for i,q in enumerate(s.s[:-1]):
                if a+.05<q+lap*T<b-.05:out.append((q,s.p[i],None,i))
        return out+[(b%T,s.point(b),s.normal(b))]
    def seg(s,a):return min(int(np.searchsorted(s.s,a%s.s[-1],'right'))-1,len(s.p)-1)
    def point(s,a):i=s.seg(a);return s.p[i]+s.t[i]*(a%s.s[-1]-s.s[i])
    def normal(s,a):return s.n[s.seg(a)]
    def inward(s,item,d):
        """The front point moved d into the block; both ends of a cut corner meet in one point."""
        if item[2] is not None:return item[1]+item[2]*d
        i=item[3];a,b=s.n[i-1],s.n[i];bend=a[0]*b[1]-a[1]*b[0]
        if s.cut and bend>.35:
            j=i if s.len[i]<s.cut*2 and (s.t[i-1]@s.t[(i+1)%len(s.p)])<.6 else i-1   # the cut edge
            u,v=(j-1)%len(s.p),(j+1)%len(s.p);return crossing(s.p[j]+s.n[u]*d,s.t[u],s.p[v]+s.n[v]*d,s.t[v])
        m=a+b;m/=m@m/2 if m@m>.3 else .3;return item[1]+m*d
BLOCKS={}
for i in range(NX-1):
    for j in range(NY-1):
        S=[(ROW[i,j],1),(COL[i+1,j],1),(ROW[i,j+1],-1),(COL[i,j],-1)];BLOCKS[i,j]=Ring(*outline([offset_side(s.p[::d],s.w/2) for s,d in S],2.3),2.3)
walk=[(ROW[i,0],-1) for i in range(NX-2,-1,-1)]+[(COL[0,j],1) for j in range(NY-1)]+[(ROW[i,NY-1],1) for i in range(NX-1)]+[(COL[NX-1,j],-1) for j in range(NY-2,-1,-1)]
def joined(group):
    p=[offset_side(s.p[::d],s.w/2) for s,d in group];q=[p[0]]
    for r in p[1:]:q[-1]=q[-1][:-1];q.append(r)
    return np.concatenate(q)
OUTER=Ring(*outline([joined(walk[:5]),joined(walk[5:9]),joined(walk[9:14]),joined(walk[14:])],0),0)
def inside(poly,x,y):
    r=np.zeros(np.shape(x),bool);q=np.roll(poly,-1,0)
    for (ax,ay),(bx,by) in zip(poly,q):r^=((ay>y)!=(by>y))&(x<(bx-ax)*(y-ay)/(by-ay if by!=ay else 1e-9)+ax)
    return r

# ---- geometry collectors ----
class Shell:
    def __init__(s,stone=False):s.q=defaultdict(list);s.models=[];s.stone=stone   # models: big ones that join the mesh; stone: weathered masonry
    def quad(s,pts,uv,layer,colour,rough=.9,n=None,kind=''):
        p=np.asarray(pts,float)
        if n is None:n=np.cross(p[1]-p[0],p[2]-p[0]);l=np.linalg.norm(n);n=np.cross(p[2]-p[0],p[3]-p[0]) if l<1e-9 else n;n=n/max(np.linalg.norm(n),1e-9)
        s.q[layer,rough,kind].append((p,np.broadcast_to(n,(4,3)),uv,np.broadcast_to(colour,(4,3))))
    def sweep(s,line,profile,layer,colour,rough=.85,close=True):
        """Run a profile [(out, z)...] along a line of (point, outward vector, base z)."""
        T=TILE[LAYER[layer]];u=0
        for (p,n,z),(q,m,w) in zip(line,line[1:]):
            l=np.hypot(*(q-p));v=0
            for (a,h),(b,k) in zip(profile,profile[1:]):
                e=math.hypot(b-a,k-h);s.quad([(*(p+n*a),z+h),(*(q+m*a),w+h),(*(q+m*b),w+k),(*(p+n*b),z+k)],[(u/T,-v/T),((u+l)/T,-v/T),((u+l)/T,-(v+e)/T),(u/T,-(v+e)/T)],layer,colour,rough);v+=e
            u+=l
        if close:
            for (p,n,z),f in((line[0],1),(line[-1],-1)):
                P=[(*(p+n*a),z+h) for a,h in profile][::f]
                for i in range(1,len(P)-1):s.quad([P[0],P[i+1],P[i],P[i]],[(0,0)]*4,layer,colour,rough)
    def box(s,c,t,size,layer,colour,rough=.8):
        """Box at centre c, length along the plan direction t."""
        c=np.asarray(c,float);x=np.array((*t,0.))*size[0]/2;y=np.array((-t[1],t[0],0.))*size[1]/2;z=np.array((0,0,size[2]/2));T=TILE[LAYER[layer]]
        for a,b,d,w,h in((x,z,-y,size[0],size[2]),(-x,z,y,size[0],size[2]),(y,z,x,size[1],size[2]),(-y,z,-x,size[1],size[2]),(x,y,z,size[0],size[1]),(x,-y,-z,size[0],size[1])):s.quad([c+d-a-b,c+d+a-b,c+d+a+b,c+d-a+b],[(0,0),(w/T,0),(w/T,-h/T),(0,-h/T)],layer,colour,rough)
    def picture(s,c,t,n,size,layer,cell,rough):
        """A cell of a picture layer on the wall: t runs to the viewer's right, n towards the viewer."""
        c=np.asarray(c,float);x=np.array((*t,0.))*size[0]/2;z=np.array((0,0,size[1]/2));u0,v0,u1,v1=cell;s.quad([c-x-z,c+x-z,c+x+z,c-x+z],[(u0,v1),(u1,v1),(u1,v0),(u0,v0)],layer,np.ones(3),rough,n=np.array((*n,0.)))
    def pipe(s,pts,r,colour,rough=.45,n=6):
        P=np.asarray(pts,float)
        for a,b in zip(P,P[1:]):
            t=(b-a)/np.linalg.norm(b-a);h=np.array((0,0,1.)) if abs(t[2])<.9 else np.array((1.,0,0));u=np.cross(t,h);u/=np.linalg.norm(u);v=np.cross(u,t);N=[u*math.cos(q)+v*math.sin(q) for q in np.arange(n+1)*2*PI/n]
            for i in range(n):s.q['plain',rough,''].append((np.array([a+N[i]*r,b+N[i]*r,b+N[i+1]*r,a+N[i+1]*r]),np.array([N[i],N[i],N[i+1],N[i+1]]),[(0,0)]*4,np.broadcast_to(colour,(4,3))))
    def soup(s):
        q=join([quads([q[0] for q in v],[q[1] for q in v],[q[2] for q in v],l,np.array([q[3] for q in v]),r,k) for (l,r,k),v in s.q.items()]+[settle(*m) for m in s.models])
        return dict(q,c=q['c']*weather(q['p'])) if s.stone else q
def weather(p):
    """Age of masonry at points: broad patches, damp and moss towards the foot."""
    x,y,z=np.moveaxis(p,-1,0);a=np.sin(.33*x+1.4*np.sin(.21*y+.35*z))*np.sin(.29*y+1.2*np.sin(.17*x)+.5*z);b=np.sin(1.3*x+2*np.sin(.9*z+.4*y))*np.sin(1.1*y+1.7*np.sin(.8*x-.6*z));f=1+.13*a+.07*b
    damp=np.clip((height(x,y)-z+.6*a)/6,0,1);return f[...,None]*(1-damp[...,None]*np.array((.34,.25,.40)))
def settle(name,p,yaw,z,size=2.7):
    """A model turned and moved into the world, long triangles halved until they can carry baked light. Both sides of an edge halve it alike."""
    q=LIB[name][0];c,s=math.cos(yaw),math.sin(yaw);m=np.array(((c,-s,0),(s,c,0),(0,0,1.)));q=dict(q,p=q['p']@m.T+(*p,z),n=q['n']@m.T)
    for _ in range(5):
        P=q['p'];long=np.stack([np.linalg.norm(P[:,(k+1)%3]-P[:,k],axis=1)>size for k in range(3)],1);n=long.sum(1)
        if not n.any():break
        parts=[{f:q[f][n==0] for f in FIELDS}]
        for count in(1,2,3):   # turn each triangle so that its first edges are the long ones
            for r in range(3):
                e=np.roll(long,-r,1);pick=(n==count)&((e==[(1,0,0),(1,1,0),(1,1,1)][count-1]).all(1))&(count<3 or r==0)
                if not pick.any():continue
                T={f:np.roll(q[f][pick],-r,1) if q[f].ndim>1 and q[f].shape[1]==3 else q[f][pick] for f in FIELDS};half={f:(T[f]+np.roll(T[f],-1,1))/2 if T[f].ndim>1 else T[f] for f in FIELDS}
                for tri in [((0,0),(1,0),(0,2)),((1,0),(0,1),(0,2))] if count==1 else [((1,0),(0,1),(1,1)),((0,0),(1,0),(0,2)),((1,0),(1,1),(0,2))] if count==2 else [((0,0),(1,0),(1,2)),((1,0),(0,1),(1,1)),((1,2),(1,1),(0,2)),((1,0),(1,1),(1,2))]:
                    parts.append({f:np.stack([(half if h else T)[f][:,k] for h,k in tri],1) for f in FIELDS})
        q=join(parts)
    q['n']=q['n']/np.maximum(np.linalg.norm(q['n'],axis=-1,keepdims=True),1e-9);return q
PLACED=defaultdict(list);SOLIDS=[];WALLS=[];FRONTS=[]
SOLID={'lamp_post':(.17,4),'bollard_stone':(.2,.72),'statue':(1.05,4),'kiosk':(1.45,3),'phone_box':(.55,2.4),'postbox':(.3,1.5),'well':(1,1.2),'plane_tree':(.25,4),'pine':(.26,5),'cypress':(.3,4),'orange_tree':(.14,2),'nasone':(.24,1.1),'sign_no_entry':(.06,2.6),'sign_one_way':(.06,2.6),'sign_limit':(.06,2.6),'sign_parking':(.06,2.6),'sign_no_parking':(.06,2.6),'mirror_post':(.07,2.6)}
def place(name,p,yaw=0,z=None,colour='ffffff',size=(1,1,1)):
    z=zat(p) if z is None else z;PLACED[name].append((p[0],p[1],z,yaw,*size,*lin(colour)))
    if SOLID.get(name):r,t=SOLID[name];SOLIDS.append((float(p[0]),float(p[1]),r,z+t))
facing=lambda n:math.atan2(n[1],n[0])-PI/2   # yaw that points an asset's +Y along n

# ---- houses ----
PLASTER=['e3b063','d99a4e','e8c98f','d98a63','c96f4a','e6d3ad','efe2c4','d9a08a','c98467','b9a97c','e9d08c','cf9d58','dcb9a0','a8a686','e2c2a8','d47f55']
PAINT_WOOD=['33523f','2f4a3a','5b3a26','6b4b30','3e5f72','7f8f7a','8a3b2c','49616b','2e4d5c','a59a7d']
CLOTH=['2f6b46','a8332c','2c4f7c','c98a2e','7c2f3b','d8c9a0'];VEHICLE_TINT=['7fb3b0','d8d2bc','b23a2e','6f8f6a','e0b84a','35506b']
shopnames=list(range(len(SHOPS)));R.shuffle(shopnames)
SHOP_KIND={'PANIFICIO RICCI':'shop_bakery','ALIMENTARI':'shop_grocer','MACELLERIA':'shop_grocer','PESCHERIA':'shop_grocer','ENOTECA':'shop_wine','LIBRERIA':'shop_books','CARTOLERIA':'shop_books','SARTORIA':'shop_fashion'}
def masonry(shell,P,Q,levels,holes,paint,step=1.25,run=0.):
    """A wall from P to Q cut around its openings. levels: heights that need a seam, foot and top included; paint(z) gives layer and colour."""
    L=float(np.hypot(*(Q-P)));t=(Q-P)/L;us=sorted({0.,L,*(v for h in holes for v in h[:2])});zs=sorted({*levels,*(v for h in holes for v in h[2:])})
    fine=lambda v,s:[x for p,q in zip(v,v[1:]) if q-p>1e-4 for x in np.linspace(p,q,max(1,math.ceil((q-p)/s))+1)[:-1]]+[v[-1]]
    us,zs=fine(us,step),fine(zs,step)
    for u0,u1 in zip(us,us[1:]):
        for z0,z1 in zip(zs,zs[1:]):
            cu,cz=(u0+u1)/2,(z0+z1)/2
            if any(h[0]<cu<h[1] and h[2]<cz<h[3] for h in holes):continue
            lay,col,base=paint(cz);T=TILE[LAYER[lay]];U=lambda x:(x+run)/T;grime=[1-.22*max(0,1-(z-base)/1.1) if z-base<1.1 else 1 for z in(z0,z0,z1,z1)]
            shell.quad([(*(P+t*u0),z0),(*(P+t*u1),z0),(*(P+t*u1),z1),(*(P+t*u0),z1)],[(U(u0),-z0/T),(U(u1),-z0/T),(U(u1),-z1/T),(U(u0),-z1/T)],lay,col*np.array(grime)[:,None],.9)
def reveals(shell,P,Q,holes):
    """The sides of plain openings, a hand's breadth deep."""
    t=(Q-P)/np.hypot(*(Q-P));n=np.array((t[1],-t[0]));spot=lambda u,out=0.:P+t*u+n*out
    for u0,u1,z0,z1 in holes:
        c=[(*spot(u0),z0),(*spot(u1),z0),(*spot(u1),z1),(*spot(u0),z1)];d=[(*spot(u0,-.2),z0),(*spot(u1,-.2),z0),(*spot(u1,-.2),z1),(*spot(u0,-.2),z1)]
        for i in range(4):j=(i+1)%4;shell.quad([c[i],c[j],d[j],d[i]],[(0,0),(0,.3),(.05,.3),(.05,0)],'plain',np.array(lin('8f8878')),.9)
unit=lambda v:v/max(np.hypot(*v),1e-9)
def outer_plan(ring,a,b,depth,ends):
    """Front, ridge and back of a lot in the outer ring, point for point, and how far its eaves lean out at each. The back runs straight. At an
    opening the front corner is cut off and the ridge stops short, so the roof ends in a hip over a real side."""
    items=ring.cutout(a,b);front=[np.array(q[1]) for q in items];ridge=[ring.inward(q,depth*.5) for q in items];back=[ring.inward(q,depth) for q in items]
    turn=[k for k in range(1,len(items)-1) if ring.n[items[k][3]-1]@ring.n[items[k][3]]<.93]
    for e,end in enumerate(ends):
        if not end:continue
        q,d,m,cut=end;i,o=(0,turn[0] if turn else -1) if e==0 else (-1,turn[-1] if turn else 0);K=crossing(q,d,back[i],unit(back[o]-back[i]));S=crossing(q+m*depth/2,d,ridge[i],unit(ridge[o]-ridge[i]))
        ridge=[S if (r-q)@m<depth/2+.4 else r for r in ridge];back[i]=K;ridge[i]=S
        if cut:at=0 if e==0 else len(front);front.insert(at,q+d*cut);ridge.insert(at,S);back.insert(at,K);turn=[k+(e==0) for k in turn]
    run=[0,*turn,len(front)-1];s=np.r_[0,np.cumsum(np.hypot(*np.diff(front,axis=0).T))]
    for i,j in zip(run,run[1:]):
        lo,hi=i+(i==0 and bool(ends[0] and ends[0][3])),j-(j==run[-1] and bool(ends[1] and ends[1][3]))
        for k in range(lo,hi+1):back[k]=back[i]+(back[j]-back[i])*(s[k]-s[lo])/max(s[hi]-s[lo],1e-9)
    normal=lambda p,q:(lambda t:np.array((t[1],-t[0])))(unit(q-p));miter=lambda N:sum(N)/(sum(N)@sum(N))*len(N);sides=[normal(back[0],front[0]) if ends[0] else None,normal(front[-1],back[-1]) if ends[1] else None];last=len(front)-1
    lean=[miter([normal(front[m],front[m+1]) for m in(k-1,k) if 0<=m<last]+[v for v,at in zip(sides,(0,last)) if v is not None and at==k]) for k in range(last+1)];rear=[normal(back[j],back[i]) for i,j in zip(run,run[1:])];off=[]
    for k in range(last+1):N=[v for v,i,j in zip(rear,run,run[1:]) if i<=k<=j]+[v for v,at in zip(sides,(0,last)) if v is not None and np.hypot(*(back[k]-back[at]))<.01];off.append(miter(N))
    edges=[(p,q,'front') for p,q in zip(front,front[1:])]+([(front[-1],back[-1],'side')] if ends[1] else [])+[(back[j],back[i],'rear') for i,j in list(zip(run,run[1:]))[::-1]]+([(back[0],front[0],'side')] if ends[0] else [])
    return front,ridge,back,lean,off,edges
def house(shell,ring,a,b,where,corner,ends=(None,None)):
    """One lot from arc length a to b. where: 'wide' (Corso, squares), 'narrow' or 'outer'. ends: where an outer lot borders an opening in the
    ring, (point on the line of its side, direction, unit vector into the lot, corner cut)."""
    outer=where=='outer';depth=9.2 if not outer else R.uniform(8.9,10.1)
    if outer:front,ridge,back,outward,off,edges=outer_plan(ring,a,b,depth,ends)
    else:items=ring.cutout(a,b);front=[np.array(q[1]) for q in items];ridge=[ring.inward(q,depth*.5) for q in items];back=[ring.inward(q,depth) for q in items];edges=[(p,q,'front') for p,q in zip(front,front[1:])]
    zs=[zat(p) for p in front];base=max(zs);low=min(zs+[zat(p) for p in back]*outer)-.6;floors=R.choice([3,3,3,4] if where=='wide' else [2,3,3,3,4] if not outer else [2,3,3,4,4,4]) if not corner else R.choice([3,3,4]);first=R.uniform(3.95,4.3);storey=R.uniform(3.2,3.5);eave=first+storey*(floors-1)+.35;top=base+eave
    skin=R.choices(['plaster','peeling','ashlar','brick'],[72,13,11,4])[0];paint=np.array(lin(R.choice(PLASTER)));tone=dict(plaster=paint,peeling=paint*.95,ashlar=np.array((.93,.88,.80))*R.uniform(.8,1),brick=np.array((1,.95,.9)))[skin]
    ground_skin=('ashlar',np.array((.80,.74,.66))) if skin=='plaster' and R.random()<.3 else (skin,tone*.94);trim=np.array(lin(R.choice(['e6dcc6','d8cdb4','cbbfa8','efe8d8'])));wood=R.choice(PAINT_WOOD);window=R.choice(['window_plain','window_plain','window_cornice','window_arch']);cloth=R.choice(CLOTH)
    if not outer:
        outward=[]
        for k in range(len(front)):
            N=[np.array((t[1],-t[0])) for t in [(front[m+1]-front[m])/np.hypot(*(front[m+1]-front[m])) for m in(k-1,k) if 0<=m<len(front)-1]];m=sum(N);outward.append(m/(m@m)*len(N) if len(N)>1 else N[0])
    shown=list(zip(front,outward));rear=[]   # the line that cornices and gutters follow, and the one round the back
    if outer:shown=([(back[0],off[0])] if ends[0] else [])+shown+([(back[-1],off[-1])] if ends[1] else []);rear=[(p,off[int(np.argmin([np.hypot(*(p-q)) for q in back]))]) for p in [e[0] for e in edges if e[2]=='rear']+[back[0]]]
    path=lambda z,line=shown:[(p,n,z) for p,n in line]
    shift=R.random()*4;run=0;has_balcony=R.random()<.55
    def face(P,Q,style):
        """One wall from P to Q, the house on its left: its bays with all that is in and on them, then the masonry around the openings."""
        nonlocal run
        L=float(np.hypot(*(Q-P)));t=(Q-P)/L;n=np.array((t[1],-t[0]));yaw=facing(n);low=min(zs if style=='front' else (zat(P),zat(Q)))-.6;holes=[];lined=set();bays=max(1,int(L/2.75)) if L>2.2 else 0;pitch=L/bays if bays else L;hidden=style=='rear'
        if not hidden:FRONTS.append([*P,*Q,top]);WALLS.append([*P,*Q,low,top])
        spot=lambda u,out=0.:P+t*u+n*out
        def fit(name,u,z,colour='ffffff',size=(1,1,1),out=0.):place(name,spot(u,out),yaw,z,colour,size)
        gallery=hidden and L>6.4 and floors>2 and R.random()<.24
        if gallery:z=base+first+storey*(floors-2)+.12;holes.append((L/2-1.7,L/2+1.7,z,z+2.3));lined.add(holes[-1]);fit('loggia',L/2,z)
        for q in range(bays):
            u=pitch*(q+.5);g=zat(spot(u,.1));wide=pitch>=2.72;kind='blank'
            # ground floor
            if hidden:kind=R.choice(['door','grille','blank','blank'])
            elif style=='side':kind=R.choices(['door','plain','grille','portone','garage','blank'],[30,15,30,10 if pitch>2.6 else 0,8 if wide else 0,12])[0]
            elif L<3.4:kind=R.choice(['door','blank','grille'])
            elif where=='wide' and wide:kind=R.choices(['shop','door','portone','grille'],[66,12,10,12])[0]
            else:kind=R.choices(['shop','door','plain','portone','garage','grille','blank'],[14 if wide else 0,20,12,7 if pitch>2.6 else 0,12 if wide else 0,20,15])[0]
            if kind=='shop':
                holes.append((u-1.3,u+1.3,g,g+2.7));k_=shopnames.pop();shopnames.insert(0,k_);title=SHOPS[k_];fit(SHOP_KIND.get(title,R.choice(['shop_fashion','shop_books','shop_wine','shop_grocer','shop_bakery'])),u,g,wood)
                shade=R.random()<.62;shade and fit(R.choice(['awning','awning','canopy']),u,g,cloth);z=g+(3.42 if shade else 3.08)
                shell.box((*spot(u,.03),z),t,(2.72,.07,.54),'plain',np.array((.04,.035,.03)),.6);shell.picture((*spot(u,.07),z),t,n,(2.6,.46),'signs',board(k_),.45)
                if title in('TABACCHI','CARTOLERIA'):fit('sign_poste',u+1.42,g+3.5)
                if title=='FARMACIA':fit('neon_cross',u+1.35,g+3.6)
                if title in('BAR CENTRALE','GELATERIA LUNA','TRATTORIA NONNA PIA','PIZZERIA VESPRO','ENOTECA') and where=='wide':
                    fit('sign_menu',u-1.4,g+3.5);place('menu_board',spot(u-1.55,.5),yaw+R.uniform(-.3,.3));[place('cafe_table',spot(u+s,.78),yaw+R.uniform(-.2,.2)) for s in(-.55,1.5)]
                elif title in('ALIMENTARI','PESCHERIA','MACELLERIA') or R.random()<.18:place('crates',spot(u-.75,.42),yaw)
                elif title=='FIORAIO':place('pot_flowers',spot(u-1,.4),yaw);place('pot_flowers',spot(u+1.4,.42),yaw+.4)
                elif R.random()<.4:place('pot_olive',spot(u-1.52,.42),R.uniform(0,6))
            elif kind in('door','plain'):
                holes.append((u-.55,u+.55,g,g+2.4));fit('door_house' if kind=='door' else 'door_plain',u,g,R.choice(PAINT_WOOD))
                r=.6 if hidden else R.random();r<.3 and place('pot_flowers',spot(u+1.05,.33),yaw);.3<r<.42 and place('bicycle',spot(u+1.3,.33),yaw+.05,colour=R.choice(VEHICLE_TINT));.42<r<.5 and place('pot_lemon',spot(u-.98,.42),0);r>.8 and fit('letterboxes',u-.95,g+1.45);r>.88 and place('chair',spot(u+1.1,.42),yaw+R.uniform(-.3,.3));.7<r<.8 and fit('wall_lamp',u,g+3.1)
            elif kind=='portone':holes.append((u-1.05,u+1.05,g,g+3.1));lined.add(holes[-1]);fit('portone',u,g,R.choice(['4a3020','3a2a1c','2f4a3a','5b3a26']))
            elif kind=='garage':holes.append((u-1.25,u+1.25,g,g+2.6));fit('garage',u,g,R.choice(['5d7560','8d8f8a','7a4a32','5a6f7c','b5ae9c']))
            else:
                if kind=='grille':holes.append((u-.35,u+.35,g+1.35,g+2.15));fit('window_grille',u,g+1.35)
                if not hidden:
                    r=R.random()
                    if kind=='blank' and r<.35:shell.picture((*spot(u,.012),g+1.65),t,n,(1,1),'posters',poster(R.choice([7,8,9,15])),.8)
                    elif r<.46:fit(*R.choices([('meters',u+.75,g+1.35),('shrine',u+.75,g+1.7)],[5,1])[0])
                    item=R.choices([None,'scooter','bicycle','pot_flowers','barrel','bin','gas_bottles','ladder','sacks','cable_reel','bench','pot_olive'],[26,16,12,12,5,7,5,4,3,2,5,5])[0]
                    if item:place(item,spot(u+R.uniform(-.4,.4),.36 if item!='scooter' else .48),yaw+(PI if item=='ladder' else 0)+R.uniform(-.06,.06),colour=R.choice(VEHICLE_TINT))
            # upper floors, all in line with the bay
            style_=R.random()
            for f in range(1,floors):
                z=base+first+storey*(f-1)
                if hidden:   # the back: no two bays alike
                    if gallery and f==floors-1 and abs(u-L/2)<2.5:continue
                    kind=R.choices(['window','small','balcony_iron','juliet',None],[60,15 if f<floors-1 else 30,13 if pitch>2.4 else 0,5,7])[0]
                    if kind=='small':holes.append((u-.35,u+.35,z+1.2,z+2.));fit('window_small',u,z+1.2)
                    elif kind=='window':
                        holes.append((u-.5,u+.5,z+.92,z+2.52));window=='window_arch' and lined.add(holes[-1]);fit(window,u,z+.92);R.random()<.82 and fit(R.choices(['shutters_open','shutters_closed','shutters_ajar'],[55,28,17])[0],u,z+.92,wood);more=R.choices([('flowerbox',u,z+.92),('washing_rack_'+'abc'[int(abs(u*3+z))%3],u,z+.78),('aircon',u+pitch*.42,z+.7),None],[20,17,5,58])[0];more and fit(*more)
                    elif kind:holes.append((u-.5,u+.5,z+.05,z+2.35));fit(kind,u,z+.05);R.random()<.7 and fit('shutters_tall',u,z+.05,wood)
                    continue
                if L<3 and R.random()<.4:continue
                if has_balcony and L>4 and (q+f)%2==0 and style_<.6 and pitch>2.5:
                    kind=R.choices(['balcony_iron','juliet','balcony_stone','balcony_long'],[50,25,15,10 if pitch>3.4 else 0])[0];holes.append((u-.5,u+.5,z+.05,z+2.35));fit(kind,u,z+.05);R.random()<.7 and fit('shutters_tall',u,z+.05,wood)
                else:
                    holes.append((u-.5,u+.5,z+.92,z+2.52));window=='window_arch' and lined.add(holes[-1]);fit(window,u,z+.92);fit(R.choices(['shutters_open','shutters_closed','shutters_ajar'],[62,22,16])[0],u,z+.92,wood);R.random()<.2 and fit('flowerbox',u,z+.92)
                    if R.random()<.045:fit('aircon',u+pitch*.45,z+.7)
        masonry(shell,P,Q,[low,base+eave,base+first-.12,min(zat(P),zat(Q))+.12],holes,lambda z:(*(ground_skin if z<base+first-.12 else (skin,tone)),base),1.25 if not hidden else 2.,run+shift);reveals(shell,P,Q,[h for h in holes if h not in lined])   # arches bring their own lining
        if hidden:   # waste pipes run down between the bays
            for q in range(1,bays):
                if R.random()<.45:v=np.array(lin(R.choice(['7d4b34','8f8a80','6a5a4c','a08d74'])));shell.pipe([(*spot(pitch*q,.07),top-R.uniform(.5,3.6)),(*spot(pitch*q,.07),low)],.05,v)
        else:   # plinth between the doors
            doors=sorted((h[0]-.16,h[1]+.16) for h in holes if h[2]<zat(spot((h[0]+h[1])/2))+.3);u=0.
            for d0,d1 in [*doors,(L,L)]:
                if d0-u>.35:shell.sweep([(spot(x),n,zat(spot(x))) for x in(u,d0)],[(.0,-.4),(.05,-.4),(.05,.52),(.035,.56),(0,.56)],'ashlar' if skin!='ashlar' else 'travertine',trim*.62)
                u=max(u,d1)
        run+=L
        if L>6 and not hidden and R.random()<.5:place('wall_lamp',spot(L/2+R.choice([-1,1])*pitch/2 if bays%2 else L/2),yaw,base+first-.75)
        if L>5 and R.random()<.10:place(R.choice(['ivy','bougainvillea','bougainvillea']),spot(R.uniform(1.6,L-1.6),.02),yaw,zat(spot(L/2)))
        if L>4 and R.random()<.12:place('dish',spot(R.uniform(.8,L-.8)),yaw,top-1.1)
    for e in edges:face(*e)
    # bands, cornice, eaves
    if skin!='ashlar' and R.random()<.75:shell.sweep(path(base+first-.12),[(0,-.1),(.05,-.09),(.07,0),(.05,.07),(0,.08)],'plain',trim*.85)
    if R.random()<.4:
        for f in range(2,floors):shell.sweep(path(base+first+storey*(f-1)-.1),[(0,-.05),(.04,-.05),(.04,.05),(0,.05)],'plain',trim*.85)
    for line in[shown]+[rear]*outer:shell.sweep(path(top,line),[(0,-.42),(.05,-.40),(.07,-.28),(.16,-.18),(.2,-.06),(0,-.02)],'plain',trim*.9)
    slope=R.uniform(.30,.36);over=.5;tile=TILE[LAYER['roof']];hue=np.array((1,R.uniform(.93,1.04),R.uniform(.88,1.02)))*R.uniform(.82,1.05)
    E=[p+n*over for p,n in zip(front,outward)];B=[p+n*over for p,n in zip(back,off)] if outer else [p+(p-q)/max(np.hypot(*(p-q)),1e-6)*.3 for p,q in zip(back,ridge)];ze=top+.05;zr=ze+slope*(over+depth*.5);zb=ze+slope*over*outer;u=0
    def tiles(e0,e1,r1,r0,u):
        """Roof from the eaves e0-e1 up to the ridge r0-r1; the rows of tiles run straight down it."""
        l=float(np.hypot(*(e1-e0)))
        if l<.05:return
        d=(e1-e0)/l;m=np.array((-d[1],d[0]));steps=max(1,round(l/2.2));up=math.hypot(1,slope);p=lambda f,g:(e0+(e1-e0)*f)*(1-g)+(r0+(r1-r0)*f)*g
        for i in range(steps):
            for g0,g1 in((0,.33),(.33,.67),(.67,1)):c=[(p(f,g),g) for f,g in((i/steps,g0),((i+1)/steps,g0),((i+1)/steps,g1),(i/steps,g1))];shell.quad([(*v,ze+(zr-ze)*g) for v,g in c],[((u+(v-e0)@d)/tile,-((v-e0)@m)*up/tile) for v,g in c],'roof',hue,.9)
    def eaves(p0,p1,e0,e1):
        """Boards, rafters and the round tile ends along one edge of the roof."""
        l=float(np.hypot(*(e1-e0)))
        if l<.05:return
        shell.quad([(*p0,top-.02),(*p1,top-.02),(*e1,ze-.09),(*e0,ze-.09)],[(over,0),(over,l),(0,l),(0,0)],'planks',np.array((.30,.20,.13)),.8)
        shell.quad([(*e0,ze-.09),(*e1,ze-.09),(*e1,ze),(*e0,ze)],[(0,0)]*4,'plain',np.array((.36,.16,.09)),.9)
        t=(e1-e0)/l;o=np.array((t[1],-t[0]));m=int(l/.22)
        for i in range(m):   # the round ends of the eave tiles
            c=e0+t*((i+.5)*l/m);col=np.array(lin(R.choice(['b5633f','a85a3a','c47a52','96563c'])))*.9;arc=[(.068*math.cos(q),.075*math.sin(q)) for q in np.linspace(0,PI,5)]
            for (x0,h0),(x1,h1) in zip(arc,arc[1:]):shell.quad([(*(c+o*.09+t*x0),ze+h0),(*(c+o*.09+t*x1),ze+h1),(*(c-o*.3+t*x1),ze+h1+.13),(*(c-o*.3+t*x0),ze+h0+.13)][::-1],[(0,0)]*4,'plain',col,.9)
            shell.quad([(*(c+o*.085+t*x),ze+h) for x,h in(arc[0],arc[1],arc[2],arc[3])],[(0,0)]*4,'plain',col*.35,.9,n=np.array((*o,0.)));shell.quad([(*(c+o*.085+t*x),ze+h) for x,h in(arc[0],arc[3],arc[4],arc[4])],[(0,0)]*4,'plain',col*.35,.9,n=np.array((*o,0.)))
        for i in range(int(l/.62)):c=p0+(p1-p0)*((i+.5)/max(1,int(l/.62)));shell.box((*(c+o*.24),top-.05),o,(.46,.085,.11),'plain',np.array((.13,.08,.05)))
    for k in range(len(front)-1):
        l=float(np.hypot(*(E[k+1]-E[k])));tiles(E[k],E[k+1],ridge[k+1],ridge[k],u);tiles(B[k+1],B[k],ridge[k],ridge[k+1],u);eaves(front[k],front[k+1],E[k],E[k+1])
        for h,g in((low,ze-4),(ze-4,ze-2),(ze-2,ze)) if not outer else():shell.quad([(*back[k+1],h),(*back[k],h),(*back[k],g),(*back[k+1],g)],[(0,(low-h)/4),(l/4,(low-h)/4),(l/4,(low-g)/4),(0,(low-g)/4)],'plaster',tone*.9)
        u+=l
    clay=np.array(lin('a4583a'))*.9
    if outer:
        for (p,n),(q,m) in zip(rear,rear[1:]):eaves(p,q,p+n*over,q+m*over)
        for k,end in((0,ends[0]),(-1,ends[1])):
            if end:q=(back[k],front[k],B[k],E[k]) if k==0 else (front[k],back[k],E[k],B[k]);tiles(q[2],q[3],ridge[k],ridge[k],0);eaves(*q)
            [shell.pipe([(*v,ze+.03),(*ridge[k],zr+.03)],.10,clay,.9) for v in(E[k],B[k])]   # hips, or the tiles that close a gable
        shell.pipe([(*r,zr+.04) for k,r in enumerate(ridge) if k==0 or np.hypot(*(r-ridge[k-1]))>.05],.12,clay,.9);shell.pipe([(*(p+n*(over+.07)),ze-.03) for p,n in rear],.055,np.array(lin('8f8a80')))
    for k,s in((0,1),(-1,-1)):   # party walls up to the roof
        if ends[k]:continue
        edge_=[(front[k],ze+slope*over),(ridge[k],zr-.02),(back[k],zb)];foot=[];v=0   # its top edge, in columns
        for (p,h),(q,g) in zip(edge_,edge_[1:]):l=float(np.hypot(*(q-p)));m=max(1,round(l/1.7));foot+=[(p+(q-p)*i/m,h+(g-h)*i/m,v+l*i/m) for i in range(m+(q is edge_[2][0]))];v+=l
        for (p,h,a),(q,g,b) in zip(foot,foot[1:]):
            for d0,d1 in((0,1.5),(1.5,3.),(3.,4.8),(4.8,7.),(7.,None)):   # small only at the top, where it can show above the neighbour
                c=[(*p,h-d1 if d1 else low),(*q,g-d1 if d1 else low),(*q,g-d0),(*p,h-d0)];shell.quad([c[1],c[0],c[3],c[2]][::s],[(b/4,-c[1][2]/4),(a/4,-c[0][2]/4),(a/4,-c[3][2]/4),(b/4,-c[2][2]/4)][::s],'plaster',tone*.9,.9)
    t=(front[-1]-front[-2])/np.hypot(*(front[-1]-front[-2]));n0=np.array((t[1],-t[0]));x=front[-1]-t*.22;pipe=np.array(lin(R.choice(['7d4b34','8f8a80','6a5a4c'])));shell.pipe([(*((front[-1]+n0*over)*.6+x*.4),ze-.05),(*(x+n0*.09),ze-.55),(*(x+n0*.09),zat(x)+.1)],.045,pipe)
    shell.pipe([(*(p+n*(over+.07)),ze-.03) for p,n in shown],.055,pipe)
    for _ in range(R.choice([1,1,2])):
        k=R.randrange(len(front)-1);f=R.uniform(.15,.85);g=R.uniform(.35,.8);p=(front[k]+(front[k+1]-front[k])*f)*(1-g)+(ridge[k]+(ridge[k+1]-ridge[k])*f)*g;place(R.choice(['chimney','chimney','chimney_pots','flue','antenna']),p,facing(outward[k]),ze+slope*(over+depth*.5*g),size=(1,1,1))
    if R.random()<.18:k=int(np.argmax(np.hypot(*np.diff(front,axis=0).T))) if outer else 0;p=(front[k]+front[k+1])/2*.55+(ridge[k]+ridge[k+1])/2*.45;t=front[k+1]-front[k];place('dormer',p,facing(np.array((t[1],-t[0]))),ze+slope*(over+depth*.5*.45)-.05)
    for (p,n),(q,m) in zip(rear,rear[1:]):   # and chimneys on the side that faces the country
        f,g=R.uniform(.25,.75),R.uniform(.3,.75);w=p+(q-p)*f-unit(n+m)*depth*.5*g;place(R.choice(['chimney','chimney','chimney_pots','flue']),w,facing(n),ze+slope*(over+depth*.5*g))
    return back
def lots(ring,skip=()):
    """Cut a ring into lots: one around every corner, the rest 6.5 to 11 m wide."""
    T=ring.s[-1];marks=[]
    for X in ring.corners:i=int(np.argmin(np.hypot(*(ring.p-X).T)+0));marks.append(ring.s[i])
    marks=sorted(marks);cuts=[]
    for m in marks:w=ring.cut*1.5;cuts.append((m-R.uniform(4.6,6.2)-(w if ring.cut else 0),m+R.uniform(4.6,6.2)+w))
    out=[(*c,True) for c in cuts]
    for (a,b),(c,d) in zip(cuts,cuts[1:]+[(cuts[0][0]+T,0)]):
        L=c-b;n=max(1,round(L/R.uniform(7.2,9.6)));w=np.array([R.uniform(.8,1.25) for _ in range(n)]);e=b+np.r_[0,np.cumsum(w/w.sum())]*L;out+=[(p,q,False) for p,q in zip(e,e[1:])]
    return [o for o in out if not any(s0<(o[0]+o[1])/2%T<s1 for s0,s1 in skip)]

shells=[]
for (i,j),ring in BLOCKS.items():
    if (i,j) in OPEN:continue
    shell=Shell();shells.append(shell);skip=[]
    if (i,j)==(2,3):   # the church stands in the middle of the piazza's north side
        mid=NODE[2,3]*.5+NODE[3,3]*.5+np.array((0,WIDTH_H[3]/2));s0=ring.s[int(np.argmin(np.hypot(*(ring.p-mid).T)))];CHURCH=mid;skip=[(s0-8.6,s0+8.6)]
    for a,b,corner in lots(ring,skip):
        m=ring.point((a+b)/2);wide=any(np.hypot(*(ROW[c,2].at(u)[0]-m))<8 for c in range(NX-1) for u in np.linspace(0,38,9)) or min(np.hypot(*(m-np.array(c))) for c in((0,16),(38,-16.5)))<27
        if (i,j)==(2,3) and any(abs(ring.point(q)[0]-CHURCH[0])<8.4 and ring.point(q)[1]<CHURCH[1]+3 for q in np.linspace(a,b,7)):
            q=[q for q in np.linspace(a,b,60) if not(abs(ring.point(q)[0]-CHURCH[0])<8.7 and ring.point(q)[1]<CHURCH[1]+3)]
            if len(q)<12:continue
            a,b=min(q),max(q)
        house(shell,ring,a,b,'wide' if wide else 'narrow',corner)
place('church',CHURCH+np.array((0,.6)),PI);WALLS.append([CHURCH[0]+8.4,CHURCH[1]+.4,CHURCH[0]-8.4,CHURCH[1]+.4,zat(CHURCH)-1,zat(CHURCH)+14]);FRONTS.append([CHURCH[0]+8.4,CHURCH[1]+.5,CHURCH[0]-8.4,CHURCH[1]+.5,zat(CHURCH)+15])
# Outer ring: three streets run on between its houses to the gates, and in the south it leaves the belvedere open over the valley.
class Road:
    """The way out from a street node through a gate to where the country road takes over."""
    def __init__(s,node,gate,far,inner,outer):
        s.a,s.g,f=NODE[node],np.array(gate,float),np.array(far,float);s.node=node;s.d=unit(s.g-s.a);s.e=unit(f-s.g);s.n=np.array((-s.d[1],s.d[0]));s.m=np.array((-s.e[1],s.e[0]));s.inner,s.outer=inner,outer;s.reach=float(np.hypot(*(s.g-s.a)));s.far=float(np.hypot(*(f-s.g)))
    def at(s,u,off=0.):
        """Point u metres beyond the gate's middle (negative towards town), off metres to the left."""
        return s.g+(s.d if u<0 else s.e)*u+(s.n if u<-2 else s.m)*off
    def side(s,p):return float((np.asarray(p)-s.g)@s.n),float((np.asarray(p)-s.g)@s.d)   # metres to the left, metres beyond the gate
ROADS=[Road((0,2),(-116,-2.9),(-126,-3.7),-3.4,3.4),Road((5,2),(116,-4.4),(126,-5.4),-3.3,2.5),Road((3,4),(14.3,86),(13.5,97),-2.6,2.6)]
OPEN_SIDES=[];BACKS=[];HALF=5.25;BEVEL=1.9;TERRACE=(-58,56);RT=OUTER.s[-1];gaps=[];chunk={}   # half the space between the houses beside a road out
near_s=np.arange(0,RT,.05);ring_p=np.array([OUTER.point(q) for q in near_s])
for r in ROADS:
    off=(ring_p-r.a)@r.n;here=np.abs((ring_p-r.a)@r.d)<14;cut=[float(near_s[here][np.argmin(abs(off[here]-v))]) for v in(-HALF,HALF)];lo,hi=min(cut),max(cut)
    gaps.append((lo,hi,[(OUTER.point(q),r.d,r.n*(1 if (OUTER.point(q)-r.a)@r.n>0 else -1),BEVEL) for q in(lo,hi)],r))
low_s=[float(near_s[np.argmin(abs(ring_p[:,0]-x)+50*(ring_p[:,1]>-55))]) for x in TERRACE[::-1]];gaps.append((*low_s,[(OUTER.point(q),np.array((0.,-1)),np.array((v,0.)),0) for q,v in zip(low_s,(1.,-1.))],None));gaps.sort(key=lambda g:g[0])
def row(a,b,ends):
    """Lots along the outer ring between two openings: one around every corner of the ring, the rest 6.5 to 11 m wide."""
    marks=[OUTER.s[int(np.argmin(np.hypot(*(OUTER.p-X).T)))]+k*RT for X in OUTER.corners for k in(0,1)];cuts=sorted((m-R.uniform(4.6,6.2),m+R.uniform(4.6,6.2)) for m in marks if a<m<b);stops=[a,*[v for c in cuts for v in c],b];out=[(*c,True) for c in cuts]
    for p,q in zip(stops[::2],stops[1::2]):n=max(1,round((q-p)/R.uniform(7.2,9.6)));w=np.array([R.uniform(.8,1.25) for _ in range(n)]);e=p+np.r_[0,np.cumsum(w/w.sum())]*(q-p);out+=[(u,v,False) for u,v in zip(e,e[1:])]
    return [(p,q,c,(ends[0] if p==a else None,ends[1] if abs(q-b)<1e-6 else None)) for p,q,c in out]
for g,h in zip(gaps,gaps[1:]+gaps[:1]):
    a=g[1]+g[2][1][3];b=h[0]-h[2][0][3];b+=RT*(b<a)
    for p,q,corner,ends in row(a,b,(g[2][1],h[2][0])):m=OUTER.point((p+q)/2);key=(round(m[0]/70),round(m[1]/70));chunk.setdefault(key,Shell());K=house(chunk[key],OUTER,p,q,'outer',corner,ends);OPEN_SIDES+=[(K[-k],k==0,end,(g,h)[k][3]) for k,end in enumerate(ends) if end];BACKS+=[(u,v) for u,v in zip(K,K[1:]) if np.hypot(*(v-u))>.1]
shells+=chunk.values()
# The line the streets end at: the ring, turned out along both sides of each road as far as its gate.
line=[(q,p) for q,p in zip(OUTER.s,OUTER.p) if not any(r and lo-BEVEL<q<hi+BEVEL for lo,hi,_,r in gaps)]
for lo,hi,ends,r in gaps:
    if r:line+=[(lo-BEVEL,OUTER.point(lo-BEVEL)),(lo-.01,ends[0][0]+r.d*BEVEL),*((lo+.01*(k+1),r.at(r.inner+.6)+r.n*v) for k,v in enumerate((-HALF,HALF) if ends[0][2]@r.n<0 else (HALF,-HALF))),(hi+.01,ends[1][0]+r.d*BEVEL),(hi+BEVEL,OUTER.point(hi+BEVEL))]
LINE=Ring(np.array([p for _,p in sorted(line,key=lambda q:q[0])]),[],0)

# ---- ground: a 1 m lattice, kerbs and gutters along every front, the belvedere ----
X0,Y0,X1,Y1=-129,-90,129,100;gx,gy=np.meshgrid(np.arange(X0,X1+1.),np.arange(Y0,Y1+1.),indexing='ij');gz=height(gx,gy)
edge=lambda x:float(np.interp(x,OUTER.p[OUTER.p[:,1]<-55][np.argsort(OUTER.p[OUTER.p[:,1]<-55][:,0])][:,0],OUTER.p[OUTER.p[:,1]<-55][np.argsort(OUTER.p[OUTER.p[:,1]<-55][:,0])][:,1]))
RAIL=-82.1;use=inside(LINE.p,gx,gy);use|=(gx>=TERRACE[0])&(gx<=TERRACE[1])&(gy>=RAIL)&(gy<-60)
buried=np.zeros(gx.shape,bool)
for k,r in BLOCKS.items():
    if k not in OPEN:buried|=inside(r.p,gx,gy)
free=use&~buried;any4=lambda m:m[:-1,:-1]|m[1:,:-1]|m[:-1,1:]|m[1:,1:];cell=any4(free);street=Shell();T=TILE[LAYER['cobbles']];near=lambda x,y,c:math.hypot(x-c[0],y-c[1])
# Two more rows run on under the houses, a little lower: corner shops stand back from the line and must not show a hole.
def corners(cell):
    m=np.zeros(gx.shape,bool)
    for di in(0,1):
        for dj in(0,1):m[di:gx.shape[0]-1+di,dj:gx.shape[1]-1+dj]|=cell
    return m
shown=corners(cell);paved=np.zeros(gx.shape,bool)
for r in ROADS:u=(gx-r.g[0])*r.e[0]+(gy-r.g[1])*r.e[1];v=(gx-r.g[0])*r.m[0]+(gy-r.g[1])*r.m[1];paved|=(u>r.inner-2)&(abs(v)<5.2);free|=(u>r.inner)&(u<r.far+2)&(abs(v)<4)
gz[~shown&~paved]-=.06
for _ in range(2):cell=any4(corners(cell))&(gy[:-1,:-1]>=RAIL)
def slope_normal(p):d=np.array((-(height(p[0]+.5,p[1])-height(p[0]-.5,p[1])),-(height(p[0],p[1]+.5)-height(p[0],p[1]-.5)),1.));return d/np.linalg.norm(d)
def lay_ground(P,lay):T=TILE[LAYER[lay]];street.q[lay,.85,''].append((np.array(P),np.array([slope_normal(p) for p in P]),[(p[0]/T,-p[1]/T) for p in P],np.ones((4,3))*(1.05 if lay=='slabs' else 1.45)))
for i,j in np.argwhere(cell):
    P=[(gx[q],gy[q],gz[q]) for q in((i,j),(i+1,j),(i+1,j+1),(i,j+1))];mx,my=P[0][0]+.5,P[0][1]+.5;square=any(k in OPEN and inside(r.p,np.array(mx),np.array(my)) for k,r in BLOCKS.items());lay_ground(P,'slabs' if square or my<-70.5 else 'cobbles')
def clip(poly,frame):
    """The part of a ground cell inside a convex outline, counter-clockwise."""
    for a,b in zip(frame,np.roll(frame,-1,0)):
        s=[(b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]) for p in poly];out=[]
        for p,q,u,v in zip(poly,poly[1:]+poly[:1],s,s[1:]+s[:1]):
            if u>=0:out.append(p)
            if (u>0)!=(v>0) and abs(u-v)>1e-9 and u!=0 and v!=0:out.append(p+(q-p)*u/(u-v))
        poly=out
    return poly
# Through the gates and out to the country road the cobbles are cut to the width between the parapets, then to that of the road.
for r in ROADS:
    for u0,u1,w in((r.inner-1,0,4.65),(0,r.far-.3,4.65),(r.far-.3,r.far+2,4.2)):
        frame=np.array([r.at(u0,-w),r.at(u1,-w),r.at(u1,w),r.at(u0,w)]);lo,hi=np.floor(frame.min(0)).astype(int),np.ceil(frame.max(0)).astype(int)
        for x in range(lo[0],hi[0]):
            for y in range(lo[1],hi[1]):
                if cell[x-X0,y-Y0]:continue
                q=clip([np.array(v,float) for v in((x,y),(x+1,y),(x+1,y+1),(x,y+1))],frame)
                for k in range(1,len(q)-1,2):lay_ground([(*v,zat(v)) for v in(q[0],q[k],q[k+1],q[min(k+2,len(q)-1)])],'cobbles')
def kerbs(ring,skip=None):
    """The pavement along a front, mitred at its corners; where the raised kind meets the flush one it slopes down."""
    T_=ring.s[-1];S=ring.s[:-1];s=np.sort(np.r_[S,[v for v in np.arange(0,T_,1.) if min(abs(S-v).min(),T_-v)>.3]]);n=len(s);P=[ring.point(v) for v in s];N=[];W=[]
    for k in range(n):
        q=P[(k+1)%n];m=(P[k]+q)/2;u=ring.n[ring.seg(s[k]+.01)];corridor=abs(m[1]-np.interp(m[0],[NODE[c,2][0] for c in range(NX)],[NODE[c,2][1] for c in range(NX)]))<7.2 and abs(u[1])>.8 and abs(m[0])<94
        N.append(u);W.append(None if skip and skip(m) else np.array((1.3,.1) if corridor else (.72,.016)))
    def edge(k):
        k%=n;at=[j for j in(k-1,k) if W[j] is not None];m=sum(N[j] for j in at);m=m/max(m@m,.6)*len(at);w,h=sum(W[j] for j in at)/len(at)
        return [(P[k]-m*o,z) for o,z in((-.12,h+.01),(w*.5,h+.005),(w-.012,h),(w,h-.012),(w,-.08))]
    for k in range(n):
        if W[k] is None:continue
        A,B=edge(k),edge(k+1);along=s[k]/3,(s[k]+np.hypot(*(P[(k+1)%n]-P[k])))/3;across=np.r_[0,np.cumsum([np.hypot(np.hypot(*(d-c)),f-e) for (c,e),(d,f) in zip(A,A[1:])])]/3
        for (a0,z0),(a1,z1),(b0,y0),(b1,y1),o0,o1 in zip(A,A[1:],B,B[1:],across,across[1:]):street.quad([(*b0,zat(b0)+y0),(*a0,zat(a0)+z0),(*a1,zat(a1)+z1),(*b1,zat(b1)+y1)],[(along[1],o0),(along[0],o0),(along[0],o1),(along[1],o1)],'slabs',np.array((1.12,1.08,1.0)),.8)
for k,r in BLOCKS.items():
    if k not in OPEN:kerbs(r)
kerbs(LINE,lambda m:m[1]<-60 and TERRACE[0]<m[0]<TERRACE[1] or any(abs(v)<HALF-.1 and u>r.inner-1 for r in ROADS for v,u in[r.side(m)]))

# ---- the town wall: outer face counter-clockwise, as in land/LAYOUT.md, with its towers and gates ----
WALL=np.array([(-112,-84),(-58,-84),(-58,-82),(56,-82),(56,-84.5),(108,-84),(116,-66),(115,-20),(117,20),(114,62),(104,84),(60,86),(14,87),(-30,85),(-80,87),(-108,80),(-117,50),(-114,10),(-116,-40),(-118,-68)],float)
WALK,THICK,FOOT=4.9,1.9,-9.5   # height of the wall walk above the street, thickness, depth of the foot
BATTER=[(1.45,FOOT),(.95,-6.),(.55,-3.4),(.2,-1.2),(0,0)];right_of=lambda t:np.array((t[1],-t[0]))
TOWERS=[('tower_round',(-114.8,-76.8),(-1,-.5),5.3,8.6),('tower_house',(112.9,-75.4),(.914,-.406),4.2,15),('tower_slim',(103.8,83.8),(.56,.83),3.3,19),('tower_brick',(-55,86.2),(0,1),4.1,7.4),('tower_octagon',(-109.8,81.4),(-.7,.7),5.,8.8),('tower_bastion',(-116.5,-40),(-1,.04),4.6,9),('turret',(-58.9,-82.9),(0,-1),2.2,7.5),('turret',(56.9,-83.1),(0,-1),2.2,7.5)]   # model, place, outward, reach, height
GATE_MODEL=dict(zip(ROADS,(('gate_tower',7.,17),('gate_twin',10.6,12),('gate_clock',6.7,10.4))))   # half width, height
def niche(shell,c,uv,box,deep,layer,colour,dark=(.035,.03,.026)):
    """A quad with a real hole in it. c: corners from the lower left; box: the hole as shares of width and height (u0, u1, v0, v1)."""
    c,uv=np.asarray(c,float),np.asarray(uv,float);mix=lambda a,u,v:a[0]*(1-u)*(1-v)+a[1]*u*(1-v)+a[2]*u*v+a[3]*(1-u)*v;u0,u1,v0,v1=box;O=((0,0),(1,0),(1,1),(0,1));I=((u0,v0),(u1,v0),(u1,v1),(u0,v1));n=np.cross(c[1]-c[0],c[3]-c[0]);n/=np.linalg.norm(n);D=[mix(c,*p)-n*deep for p in I]
    for k in range(4):j=(k+1)%4;q=(O[k],O[j],I[j],I[k]);shell.quad([mix(c,*p) for p in q],[mix(uv,*p) for p in q],layer,colour);shell.quad([mix(c,*I[k]),mix(c,*I[j]),D[j],D[k]],[(0,0)]*4,'plain',np.array(dark)*2.2)
    shell.quad(D,[(0,0)]*4,'plain',np.array(dark))
def stations(points,step):
    """Points along a run of wall with the outward vector of each, mitred at the corners."""
    P=[np.array(p,float) for p in points];N=[right_of(unit(q-p)) for p,q in zip(P,P[1:])];out=[]
    for k,(p,q) in enumerate(zip(P,P[1:])):
        n=max(1,round(np.hypot(*(q-p))/step));m=N[k] if k==0 else (N[k-1]+N[k])/(1+N[k-1]@N[k]);out+=[(p+(q-p)*i/n,m if i==0 else N[k]) for i in range(n)]
    return out+[(P[-1],N[-1])]
def standing(p,gap):return all(np.hypot(*(p-q))>reach+gap for _,q,_,reach,_ in TOWERS) and all(abs(r.side(p)[0])>GATE_MODEL[r][1]+gap or np.hypot(*(p-r.g))>40 for r in ROADS)   # clear of towers and gates
def rampart(points,low=False):
    """A run of town wall: sloping foot, putlog holes, slits, battlements and walk. low: only the retaining wall below the belvedere."""
    S_=stations(points,1.65);Z=[zat(p) for p,_ in S_];u=0;shells_=defaultdict(lambda:Shell(True));at=lambda p:shells_[round(p[0]/80),round(p[1]/80)];tile=lambda l:TILE[LAYER[l]];rows=BATTER[:-1]+[(0,-.24)] if low else BATTER+[(0,1.15),(0,2.3),(0,3.4),(0,4.45)]
    old=lambda p,z:math.sin(p[0]*.21+z*.55+2*math.sin(p[1]*.13))+math.sin(p[1]*.19-z*.4+1.6*math.sin(p[0]*.09))+.45*math.sin(p[0]*1.1+p[1]*.9+z*2.3)
    for i,((p,m),(q,o)) in enumerate(zip(S_,S_[1:])):
        l=float(np.hypot(*(q-p)));s=at((p+q)/2);mid=(p+q)/2
        for r,((a,h),(b,k)) in enumerate(zip(rows,rows[1:])):
            lay='brick' if h>=0 and old(mid,h)>.95 or old(mid,h)>1.75 else 'ashlar';T=tile(lay);c=[(*(p+m*a),Z[i]+h),(*(q+o*a),Z[i+1]+h),(*(q+o*b),Z[i+1]+k),(*(p+m*b),Z[i]+k)];uv=[(u/T,-c[0][2]/T),((u+l)/T,-c[1][2]/T),((u+l)/T,-c[2][2]/T),(u/T,-c[3][2]/T)]
            tone=np.array((.95,1.04,.98) if lay=='brick' else (.98,.93,.84))*R.uniform(.93,1.05)
            if not low and h==1.15 and i%7==3 and standing(mid,1.2):
                niche(s,c,uv,(.45,.55,.06,.94),.4,lay,tone);t=(q-p)/l;n=right_of(t)
                for k_ in(-.2,.2):s.box((*(mid+t*k_+n*.0),(Z[i]+Z[i+1])/2+1.73),t,(.2,.12,1.02),'travertine',np.array((.78,.74,.66)))
                for k_ in(1.13,2.33):s.box((*mid,(Z[i]+Z[i+1])/2+k_),t,(.66,.14,.16),'travertine',np.array((.78,.74,.66)))
            elif (i+r)%2==0 and (i*3+r)%4<2 and h not in(1.15,FOOT) and standing(mid,.5):niche(s,c,uv,(.44,.54,.42,.58),.3,lay,tone)
            else:s.quad(c,uv,lay,tone)
        u+=l
    runs=[(j,min(j+24,len(S_)-1)) for j in range(0,len(S_)-1,24)]
    for a,b in runs:   # courses, parapet, walk and inner face, in stretches that hide with the houses near them
        s=at(S_[(a+b)//2][0]);L=[(p,m,z) for (p,m),z in zip(S_[a:b+1],Z[a:b+1])]
        if low:s.sweep(L,[(0,-.34),(.07,-.32),(.16,-.18),(.2,-.02),(.18,.035),(-.62,.035),(-.62,-.2)],'travertine',np.array((.92,.88,.80)),close=False);continue
        s.sweep(L,[(0,-.02),(.10,0),(.16,.09),(.15,.19),(.08,.28),(0,.29)],'travertine',np.array((.86,.82,.74)),close=False);s.sweep(L,[(0,4.30),(.05,4.31),(.17,4.52),(.21,4.62),(.17,4.72)],'travertine',np.array((.86,.82,.74)),close=False)
        s.sweep(L,[(.17,4.72),(.17,5.68)],'brick',np.array((.92,1.0,.95)),close=False);s.sweep(L,[(.21,5.66),(.21,5.75),(-.31,5.75),(-.31,5.66)],'travertine',np.array((.82,.78,.70)),close=False);s.sweep(L,[(-.27,5.7),(-.27,WALK)],'brick',np.array((.85,.95,.9)),close=False)
        s.sweep(L,[(-.27,WALK),(-1.1,WALK),(-THICK,WALK)],'slabs',np.array((1.,.96,.88)),close=False);s.sweep(L,[(-THICK,WALK),(-THICK,3.2),(-THICK,1.6),(-THICK,-.7)],'ashlar',np.array((.92,.88,.80)),close=False)
    for k in(0,-1):   # closed ends
        p,m=S_[k];z=Z[k];s=at(p);P=[(*(p+m*a),z+h) for a,h in rows]+([(*(p-m*.6),z-.24),(*(p-m*.6),z+FOOT)] if low else [(*(p+m*a),z+h) for a,h in((.17,4.7),(.17,5.7),(-.27,5.7),(-.27,WALK),(-THICK,WALK),(-THICK,FOOT))]);P=P if k else P[::-1]
        for a,b in zip(P[1:],P[2:]):s.quad([P[0],a,b,b],[(0,0)]*4,'plain',np.array((.30,.26,.20)))
    if not low:
        s_=np.r_[0,np.cumsum([np.hypot(*(q-p)) for (p,_),(q,_) in zip(S_,S_[1:])])]
        for d in np.arange(1.2,s_[-1]-1,2.06):
            i=min(int(np.searchsorted(s_,d,'right'))-1,len(S_)-2);t=unit(S_[i+1][0]-S_[i][0]);n=right_of(t);p=S_[i][0]+t*(d-s_[i])
            if not standing(p,.75):continue
            worn=R.random();h=1.08 if worn>.09 else R.uniform(.45,.8);z=zat(p)+5.755;c=p-n*.05;b='brick' if old(p,6)>-.4 else 'ashlar';at(p).box((*c,z+h/2),t,(1.08,.44,h),b,np.array((.92,1.,.95) if b=='brick' else (.95,.9,.82))*R.uniform(.88,1.04))
            if worn>.09:at(p).box((*c,z+h+.045),t,(1.18,.54,.09),'travertine',np.array((.80,.76,.68)))
    shells.extend(shells_.values());return S_
def model(name,p,out,z=None):
    """Set a big model into the town with its +Y along out."""
    s=Shell(True);s.models.append((name,p,facing(out),zat(p) if z is None else z));shells.append(s)
def wall_at(r,v):
    """Where the wall's outer face passes v metres to the left of a road's middle: the edge it lies on and the point."""
    for k,(p,q) in enumerate(zip(WALL,np.roll(WALL,-1,0))):
        (a,u),(b,w)=r.side(p),r.side(q);a-=v;b-=v
        if a*b<=0 and a!=b and abs(u+(w-u)*a/(a-b))<9:return k,p+(q-p)*a/(a-b)
def between(r,o,v,w):   # the wall from road r on to road o, starting v and ending w metres beside them; r or o may be a corner of the wall instead
    (i,p),(j,q)=[(x-(not s),WALL[x%len(WALL)]) if isinstance(x,int) else wall_at(x,g*s_) for x,g,s,s_ in((r,v,1,1),(o,w,0,-1))];j+=len(WALL)*(j<i);return [p,*[WALL[k%len(WALL)] for k in range(i+1,j+1)],q]
half=lambda r:GATE_MODEL[r][1]-1.2 if isinstance(r,Road) else 0
STRETCHES=[(ROADS[0],1),(4,ROADS[1]),(ROADS[1],ROADS[2]),(ROADS[2],ROADS[0])];RUNS=[between(r,o,half(r),half(o)) for r,o in STRETCHES]
for P in RUNS:rampart(P)
rampart([(-59.2,-82),(57.2,-82)],True);out_of=lambda r:unit(r.d+r.e)
for r in ROADS:model(GATE_MODEL[r][0],r.g,out_of(r))
for name,p,out,reach,_ in TOWERS:model(name,p,unit(np.array(out,float)))
# Towers of the old families rise from the courtyards of four blocks; one keeps a garden on its roof.
for k,name in(((1,1),'noble_garden'),((4,2),'noble_tall'),((0,2),'noble_short'),((4,0),'noble_short')):
    p=(BLOCKS[k].p.min(0)+BLOCKS[k].p.max(0))/2;model(name,p,NODE[k[0]+1,k[1]]-NODE[k])
    if name=='noble_garden':[(place('orange_tree',p+np.array(v),v[0]*9,zat(p)+28.4,size=(s,s,s)),SOLIDS.pop()) for v,s in(((-1.2,-1.1),1.25),((1.2,-.9),1.1),((.1,1.3),1.4))]
# Buttresses, ivy and tufts of caper along the outer face.
for P in RUNS:
    s_=stations(P,1.);last=0
    for i in range(8,len(s_)-8):
        p,n=s_[i];gap=16+4*math.sin(i)
        if i-last>gap and standing(p,2.6):model('wall_buttress',p,n);last=i
        elif i-last==8 and standing(p,3.5) and R.random()<.55:place('ivy_wall',p,facing(n),size=(R.uniform(.8,1.25),1,R.uniform(.8,1.15)))
        elif R.random()<.16 and standing(p,.5):z=R.uniform(-4,4.2);place('caper',p+n*float(np.interp(z,[h for _,h in BATTER],[o for o,_ in BATTER])),facing(n),zat(p)+z,size=(R.uniform(.7,1.6),)*3)
for x in np.arange(-47,50,12.):
    model('terrace_buttress',(x,-82.),(0,-1));R.random()<.6 and place('ivy_wall',(x+6,-82.),PI,zat((x,-82))-4.6,size=(1.1,1,.92));place('caper',(x+R.uniform(2,10),-82.35),PI,zat((x,-82))-R.uniform(.8,2.4))
# Yards between the houses and the wall. They lie in the street's mesh, so sight lines along the wall find ground under them.
def yard(points):
    S_=stations(points,4.)
    for (p,m),(q,o) in zip(S_,S_[1:]):
        for a,b in((.02,-2.2),(-2.2,-5.),(-5.,-9.)):P=[p+m*a,p+m*b,q+o*b,q+o*a];street.quad([(*v,zat(v)-.09) for v in P][::-1],[(v[0]/4,-v[1]/4) for v in P][::-1],'plaster',np.array((.20,.19,.09))*R.uniform(.8,1.15),1.)
for r,o in STRETCHES:yard(between(r,o,4.66 if isinstance(r,Road) else 0,4.66 if isinstance(o,Road) else 0))
def garden(P,Q,skin,door):
    """High yard wall from P to Q with its face on the right, a coping of tiles and perhaps a door."""
    s=Shell(True);shells.append(s);t=unit(Q-P);n=right_of(t);L=float(np.hypot(*(Q-P)));low=min(zat(P),zat(Q))-.6;top=max(zat(P),zat(Q))+3.1;hole=[]
    if door:u=L*.5;g=zat(P+t*u);hole=[(u-.55,u+.55,g,g+2.4)];place('door_plain',P+t*u,facing(n),g,R.choice(PAINT_WOOD))
    paint=lambda z:(*skin,zat(P));masonry(s,P,Q,[low,top],hole,paint);reveals(s,P,Q,hole);masonry(s,Q-n*.42,P-n*.42,[low,top],[],paint,2.);WALLS.append([*P,*Q,low,top]);T=TILE[LAYER['roof']]
    m=max(1,round(L/1.2));V=[P+t*L*i/m for i in range(m+1)];red=np.array((.30,.13,.08))
    for p,q in zip(V,V[1:]):   # coping in short pieces: its ends sink into the house and the gate and would bake black
        for a,b in((.16,-.21),(-.58,-.21)):c=[(*(p+n*a),top-.04),(*(q+n*a),top-.04),(*(q+n*b),top+.2),(*(p+n*b),top+.2)];c=c if a>0 else [c[1],c[0],c[3],c[2]];s.quad(c,[(0,0),(L/m/T,0),(L/m/T,-.45/T),(0,-.45/T)],'roof',np.array((.92,.88,.84)));s.quad([(*c[0][:2],top-.1),(*c[1][:2],top-.1),c[1],c[0]],[(0,0)]*4,'plain',red)
        s.quad([(*(p+n*.16),top-.1),(*(p-n*.58),top-.1),(*(q-n*.58),top-.1),(*(q+n*.16),top-.1)],[(0,0)]*4,'plain',np.array((.30,.24,.18)))
    s.pipe([(*(v-n*.21),top+.21) for v in V],.09,np.array(lin('a4583a'))*.9)
SKINS=[('ashlar',np.array((.95,.90,.80))),('peeling',np.array(lin('e0b98a'))),('brick',np.array((.85,.95,.9)))]
for K,start,(q,d,m,_),r in OPEN_SIDES:   # K: where the house beside an opening ends
    Q=K+r.d*(r.inner+.3-r.side(K)[1]) if r else np.array((K[0],-81.3));a,b=(K-d*.25,Q) if m@right_of(d)<0 else (Q,K-d*.25);garden(a,b,SKINS[ROADS.index(r)] if r else SKINS[0],np.hypot(*(Q-K))>3)
    if r:p=(K+Q)/2+m*1.9;place('orange_tree',p,R.uniform(0,6),size=(1.25,)*3)
for P in RUNS:   # cypresses and fruit trees where a yard is wide enough
    s_=stations(P,1.);last=0
    for i in range(3,len(s_)-3):
        p=s_[i][0]-s_[i][1]*3.3;room=min(np.hypot(*(p-a-(b-a)*np.clip((p-a)@(b-a)/((b-a)@(b-a)),0,1))) for a,b in BACKS)
        if room>1.5 and i-last>5 and standing(p,1) and R.random()<.5:place(R.choice(['cypress','cypress','orange_tree','pine'] if room>3.6 else ['cypress','orange_tree']),p,R.uniform(0,6),size=(R.uniform(.85,1.15),)*3);last=i
# Out of each gate the road runs on a walled ramp to where the country road takes over.
def parapet(P):
    s=Shell(True);shells.append(s);S_=stations(P,1.4);L=[(p,m,zat(p)) for p,m in S_];s.sweep(L,[(1.8,FOOT),(1.2,-5.8),(.78,-2.4),(.54,-.05),(.5,.42),(.5,.84)],'ashlar',np.array((.95,.9,.81)),close=False);s.sweep(L,[(.46,.80),(.6,.84),(.6,.95),(.25,1.04),(-.05,.95),(-.05,.84),(.04,.80)],'travertine',np.array((.86,.82,.74)),close=False);s.sweep(L,[(0,.84),(0,.4),(0,-.3)],'ashlar',np.array((.95,.9,.81)),close=False);s.sweep(L,[(.02,-.05),(-.22,-.05),(-.22,.018),(.02,.018)][::-1],'slabs',np.array((1.1,1.06,.98)),close=False)
for r in ROADS:
    a,b=r.outer-.6,r.far-.3;parapet([r.at(a,-4.5),r.at(b,-4.5)]);parapet([r.at(b,4.5),r.at(a,4.5)]);s=Shell(True);shells.append(s)
    for v0 in np.arange(-5.6,5.6,1.4):
        for z0,z1 in((-3.4,-.03),(-6.4,-3.4),(FOOT,-6.4)):p,q=r.at(b,v0),r.at(b,v0+1.4);s.quad([(*p,zat(p)+z0),(*q,zat(q)+z0),(*q,zat(q)+z1),(*p,zat(p)+z1)],[(v0/3,-z0/3),(v0/3+.47,-z0/3),(v0/3+.47,-z1/3),(v0/3,-z1/3)],'ashlar',np.array((.95,.9,.81)))
    e=r.far+2;rim_=[r.at(b,-4.2),r.at((b+e)/2,-4.2),r.at(e,-4.2),r.at(e,-1.4),r.at(e,1.4),r.at(e,4.2),r.at((b+e)/2,4.2),r.at(b,4.2)]   # the last cobbles lie on a stone bed, not on air
    for p,q in zip(rim_,rim_[1:]):s.quad([(*p,zat(p)-1.),(*q,zat(q)-1.),(*q,zat(q)-.004),(*p,zat(p)-.004)],[(0,.33),(.5,.33),(.5,0),(0,0)],'ashlar',np.array((.80,.76,.68)))
    for v in(-1,1):model('road_pier',r.at(b-.1,v*4.92),r.e);WALLS+=[[*r.at(a,v*4.5),*r.at(b+.3,v*4.5),FOOT,zat(r.at(b))+1.1],[*r.at(a,v*5.4),*r.at(b+.3,v*5.4),-14,zat(r.at(b))+1],[*r.at(b+.3,v*4.5),*r.at(b+.3,v*5.4),-14,zat(r.at(b))+1.6]]
# What cars run into, and what hides them from each other: the wall between the gates, the towers, the piers of the gates.
loop=lambda c,k,q0,rad,z0,z1:[[*(c+rad*np.array((math.cos(q0+a),math.sin(q0+a)))),*(c+rad*np.array((math.cos(q0+a+2*PI/k),math.sin(q0+a+2*PI/k)))),z0,z1] for a in np.arange(k)*2*PI/k]
for P in RUNS+[[(-59,-82),(57,-82)]]:
    low=len(P)==2 and P[0][1]==-82;S_=stations(P,8.);WALLS+=[[*(p+m*.4),*(q+o*.4),-14,min(zat(p),zat(q))+(5.7 if not low else 0)] for (p,m),(q,o) in zip(S_,S_[1:])]
    if low:continue
    S_=stations(P,4.)
    for (p,m),(q,o) in zip(S_,S_[1:]):c=(p+q)/2;FRONTS.append([*(p-m*.95),*(q-o*.95),min(zat(p),zat(q))+max([WALK]+[h for _,at_,_,reach,h in TOWERS if np.hypot(*(c-at_))<reach])])
for name,p,out,reach,h in TOWERS:q=math.atan2(out[1],out[0]);square=name in('tower_house','tower_slim');WALLS+=loop(np.array(p,float),4 if square else 10,q+PI/4 if square else q,reach*1.3 if square else reach,-14,zat(p)+h)
for r in ROADS:
    name,w,h=GATE_MODEL[r];o=out_of(r);x=right_of(o);z=zat(r.g);w=7.2 if name=='gate_twin' else w+.35;box=lambda u,v:r.g+x*u+o*v
    for s in(-1,1):
        q=[box(s*u,v) for u,v in((3.8,r.inner-.2),(3.8,r.outer+.2),(w,r.outer+.4),(w,r.inner-.4))];WALLS+=[[*a,*b,-14,z+h] for a,b in zip(q,q[1:]+q[:1])];a,b=wall_at(r,-s*3.95)[1],wall_at(r,-s*GATE_MODEL[r][1])[1];FRONTS.append([*(a-o*.95),*(b-o*.95),z+h])
        if name=='gate_twin':WALLS+=loop(box(s*7.35,1.1),12,0,3.75,-14,z+h)

# ---- squares, belvedere and street furniture ----
P0=np.array((0.,16.));place('fountain',P0,.2);[SOLIDS.append((P0[0],P0[1],3.45,zat(P0)+2))]
tower=np.array((-12.5,27.));place('campanile',tower,0);SOLIDS.append((*map(float,tower),'box',2.6,zat(tower)+20));FRONTS+=[[tower[0]+a*2.5,tower[1]+b*2.5,tower[0]+c*2.5,tower[1]+d*2.5,zat(tower)+31] for a,b,c,d in((-1,-1,1,-1),(1,-1,1,1),(1,1,-1,1),(-1,1,-1,-1))]
for q,ring in((k,r) for k,r in BLOCKS.items() if k in OPEN):
    for a in np.arange(1.4,ring.s[-1],2.9):
        p=ring.point(a);side=ring.seg(a);span=ring.s[side:side+2];gap=any(np.hypot(*(p-(NODE[x]+NODE[y])/2))<7.2 for x,y in(((q[0],q[1]),(q[0]+1,q[1])),((q[0],q[1]),(q[0],q[1]+1)),((q[0]+1,q[1]),(q[0]+1,q[1]+1))))
        if not gap:place('bollard_stone',p+ring.normal(a)*.5)
for x,y in((-11,8),(-7,6.6),(-3,6.4)):
    place('parasol',(x,y),0,colour='c9a24e');[place('cafe_table',(x+d*1.05,y+e_*1.0),R.uniform(0,3)) for d,e_ in((-1,-.4),(.9,.8))]
for x,y in((10.5,24),(12.5,9.5)):place('plane_tree',(x,y),R.uniform(0,6));place('tree_grate',(x,y));place('bench',(x-2.1,y),PI/2)
place('statue',(9.6,16.5),PI/2);place('kiosk',(-13,14.6),-PI/2);place('phone_box',(13.6,20.4),PI/2);place('postbox',(-14,20.5),-PI/2)
for x,y in((-9,23.5),(8,27),(5,7)):place('lamp_post',(x,y),R.uniform(0,3))
for k in range(22):q=R.uniform(0,6.28);place('pigeon',P0+np.array((math.cos(q),math.sin(q)))*R.uniform(4.5,8.5),R.uniform(0,6.28))
M0=np.array((38.,-16.5))
for k,(dx,dy,yaw) in enumerate(((-8,-5,0),(-3.5,-5,0),(1,-5,0),(-8,2,PI),(-3.5,2,PI),(1,2,PI),(6.5,-1.5,PI/2))):place(['stall_fruit','stall_cheese','stall_flowers'][k%3],M0+np.array((dx,dy)),yaw,colour=CLOTH[k%6]);SOLIDS.append((float(M0[0]+dx),float(M0[1]+dy),1.15,zat(M0)+2.2))
for dx,dy in((-10,7),(-4,8),(3,8),(9.5,6),(10,-7)):place('orange_tree',M0+np.array((dx,dy)),R.uniform(0,6));place('tree_grate',M0+np.array((dx,dy)))
place('well',M0+np.array((6,3.5)));place('flower_cart',M0+np.array((-1,6)),.5);[place('barrel',M0+np.array((8.5+d,-5.5)),0) for d in(0,.75)];place('crates',M0+np.array((-6,-2)),.4);place('sacks',M0+np.array((3.3,-2.4)),.4);place('nasone',M0+np.array((-11,0)),-PI/2)
z=None
for x in np.arange(TERRACE[0]+2,TERRACE[1]-1,3.3):place('balustrade',(x+1.6,RAIL+.4),0,zat((x,RAIL+.5))-.02)
WALLS.append([TERRACE[0]-2,RAIL+.55,TERRACE[1]+2,RAIL+.55,-8,30])
for k,x in enumerate(np.arange(TERRACE[0]+6,TERRACE[1]-4,11.5)):
    place('pine' if k%3==1 else 'cypress' if k%3==0 else 'orange_tree',(x,-77.6),R.uniform(0,6));place('tree_grate',(x,-77.6));place('bench',(x+4,-78.6),PI);place('lamp_post',(x+6.6,-73.6),0);k%2 and place('pot_lemon',(x+2.4,-79.3))
place('statue',(-2,-76.5),PI);place('kiosk',(24,-76.6),PI);[place('box_hedge',(x,-79.4),0) for x in(-10.5,-8.9,6.2,7.8)]
for x in(-34,-31.2):place('parasol',(x,-76.6),0,colour='a8332c');place('cafe_table',(x+.95,-77.1),.4);place('cafe_table',(x-.9,-76),1.9)

LANES=[];PARKED=[]
def lane(s,a,b,off):
    L=s.length;back=b==s.a;gap=[max([q.w/2 for q in STREETS if q is not s and nd in(q.a,q.b)]+[3])+2.4 for nd in(s.a,s.b)];us=np.linspace(gap[0],L-gap[1],8);P=[s.at(u,off)[0] for u in us];P=P[::-1] if back else P
    LANES.append({'a':a[1]*NX+a[0],'b':b[1]*NX+b[0],'p':[[round(float(v),2) for v in p] for p in P]})
for s in STREETS:
    L=s.length;right=-1 if s.way>=0 else 1   # the side cars keep to, seen along s
    if s.way==0:lane(s,s.a,s.b,-.6);lane(s,s.b,s.a,2.65)
    else:lane(s,*((s.a,s.b) if s.way>0 else (s.b,s.a)),-right*(1.0 if s.parking else 0))
    if s.parking and not(s.row==0):
        u=10.
        while u<L-10:
            p,t=s.at(u,right*(s.w/2-(1.3+.98 if s.row==WIDE else 1.22)))
            if R.random()<.80:PARKED.append([round(float(p[0]),2),round(float(p[1]),2),round(math.atan2(t[1],t[0])+(0 if right*(-1)*(1 if s.way>=0 else -1)>0 or s.way==0 else PI),3)])
            u+=R.uniform(4.9,5.9)
    narrow=s.w<7;mid=L*R.uniform(.35,.65)
    if narrow:
        for f in(.3,.55,.78):
            if R.random()<.62:
                p,t=s.at(L*f);n=np.array((-t[1],t[0]));kind=R.choice(['washing_a','washing_b','washing_c','washing_a','festoon']);place(kind,p,math.atan2(n[1],n[0]),zat(p)+R.uniform(6.6,8.6),size=((s.w+.1)/6,1,1))
        if R.random()<.3:p,t=s.at(mid);n=np.array((-t[1],t[0]));place('buttress',p,math.atan2(n[1],n[0]),zat(p)+R.uniform(5.2,6),size=((s.w+.5)/6.1,1,1))
    elif s.row==WIDE:
        for f in(.2,.4,.6,.8):p,t=s.at(L*f);n=np.array((-t[1],t[0]));s.a!=(2,2) and place(['bunting','festoon'][int(f*10)%4//2],p,math.atan2(n[1],n[0]),zat(p)+6.4,size=((s.w+.1)/6,1,1))
        for f in(.25,.6):p,t=s.at(L*f,s.w/2-.95);s.a!=(2,2) and place('lamp_post',p,math.atan2(t[1],t[0]))
    p,t=s.at(8.4 if s.way>=0 else L-8.4,-right*(s.w/2-.32));face=-t if s.way>=0 else t
    if s.way:place(R.choice(['sign_one_way','sign_limit','sign_no_parking']) if not s.parking else R.choice(['sign_parking','sign_limit']),p,facing(face))
    if s.way:p,t=s.at(L-7.4 if s.way>0 else 7.4,-right*(s.w/2-.3));place('sign_no_entry',p,facing(t if s.way>0 else -t))
    for u in(L*.3,L*.7):p,t=s.at(u,.2);place('manhole',p,R.uniform(0,3),zat(p)+.004)
    p,t=s.at(L*.5,s.w/2-(1.55 if s.row==WIDE else .95));place('drain',p,math.atan2(t[1],t[0]),zat(p)+.004)
g=COL[1,2];p,t=g.at(g.length*.5);place('gate',p,facing(t),zat(p),size=((g.w+.15)/6.35,1,1));GATE=p
for sgn in(-1,1):
    q=p+np.array((-t[1],t[0]))*sgn*2.72*(g.w+.15)/6.35;WALLS+=[[*(q-t*1.3),*(q+t*1.3),zat(p)-1,zat(p)+8]];o=np.array((-t[1],t[0]))*sgn*.8;WALLS+=[[*(q+t*e_),*(q+t*e_+o),zat(p)-1,zat(p)+8] for e_ in(-1.3,1.3)]
for k in((1,1),(4,1),(4,3),(1,3)):r=NODE[k];q=[c for c in((k[0],k[1]),(k[0]-1,k[1]-1)) if c in BLOCKS and c not in OPEN];X=BLOCKS[q[0]].corners[3 if q[0]==k else 1];place('mirror_post',X+(NODE[k]-X)/np.hypot(*(NODE[k]-X))*2.5,facing(NODE[k]-X))
s=COL[4,2];[place('cone',s.at(u,-1.2)[0]) for u in(14,16,18,20)];place('barrier',s.at(12.6,-1.5)[0],facing(-s.at(12.6)[1]))

# Posts stay out of the way of turning cars: drop any that a curve between two lanes would touch.
def curve(a,b):
    p,q=np.array(a[-1]),np.array(b[0]);d,e=p-a[-2],np.array(b[1])-q;k=np.hypot(*(q-p))*.42;t=np.linspace(0,1,25)[:,None];c,f=p+d/np.hypot(*d)*k,q-e/np.hypot(*e)*k
    return p*(1-t)**3+3*c*t*(1-t)**2+3*f*t*t*(1-t)+q*t**3
OUTWARD=[]   # the lanes that the country will join to the nodes at the roads out
for r in ROADS:i=r.node[1]*NX+r.node[0];OUTWARD+=[{'a':i,'b':-1-i,'p':[r.a+r.d*u-r.n*1.9 for u in(6.2,14,r.reach)]},{'a':-1-i,'b':i,'p':[r.a+r.d*u+r.n*1.9 for u in(r.reach,14,6.2)]}]
turns=lambda some:[curve(a['p'],b['p']) for a in LANES+OUTWARD for b in LANES+OUTWARD if b['a']==a['b'] and b['b']!=a['a'] and some(a['b'])];MOUTHS=np.concatenate(turns(lambda n:n in{l['a'] for l in OUTWARD})+[r.a+r.d*np.linspace(5,r.reach+r.far,60)[:,None]+r.n*v for r in ROADS for v in(-3.1,0,3.1)])
CURVES=np.concatenate([*turns(lambda n:True),MOUTHS]);in_way=lambda p,gap=1.45,lines=CURVES:np.hypot(*(lines-np.array(p)).T).min()<gap
for name in [k for k in PLACED if k.startswith('sign_') and k in SOLID]+['mirror_post']:PLACED[name]=[q for q in PLACED[name] if not in_way(q[:2])]
SOLIDS[:]=[q for q in SOLIDS if q[2]!=SOLID['sign_limit'][0] and q[2]!=SOLID['mirror_post'][0] or not in_way(q[:2])]

# ---- light ----
def weld(s):
    p=s['p'].reshape(-1,3);n=s['n'].reshape(-1,3);c=s['c'].reshape(-1,3);_,first,inv=np.unique(np.round(np.c_[p*1e3,n*50,c*200]).astype(np.int64),axis=0,return_index=True,return_inverse=True);return p[first],c[first],inv.ravel()
# Mean colour of each layer's picture, so bounced light has the right tint.
MEAN=dict(plaster=(.80,.78,.74),peeling=(.62,.50,.42),ashlar=(.42,.36,.27),cobbles=(.10,.095,.09),slabs=(.22,.205,.18),roof=(.24,.09,.045),brick=(.27,.10,.055),planks=(.55,.55,.55),travertine=(.7,.62,.47))
def heal(v,I):
    """Corners buried inside a neighbour bake black and would smear across the whole wall: they take over the light around them."""
    t=I.reshape(-1,3);v=v.copy()
    for _ in range(4):
        lum=v[:,:3].mean(-1);top=lum.copy();np.maximum.at(top,t.ravel(),np.repeat(lum[t].max(1),3));fine=lum>=.5*top;a=np.zeros_like(v);n=np.zeros(len(v))
        for k in range(3):
            for o in(1,2):q=t[:,(k+o)%3];np.add.at(a,t[:,k],v[q]*fine[q][:,None]);np.add.at(n,t[:,k],fine[q])
        near=a/np.maximum(n,1)[:,None];v[:,:3]=np.maximum(v[:,:3],.66*near[:,:3]);buried=(lum<.25*top)&(n>0);v[buried]=near[buried]*(.85,.85,.85,1)
    return v
def country():
    """Stand-in for the land outside while the light is baked: it hides the lower half of the sky and throws green light on the walls."""
    q=[]
    for (p,m),(p1,m1) in zip(S_:=stations([*WALL,WALL[0]],9.),S_[1:]):
        for a,b in((-60,-14),(-14,0),(0,10),(10,30),(30,80),(80,200),(200,900)):q.append([(*v,zat(np.clip(v,(-118,-84),(118,87)))-2.6-max(0,d)*.085-10*float(smooth(d/90))) for v,d in((p+m*a,a),(p+m*b,b),(p1+m1*b,b),(p1+m1*a,a))])
    return quads(q,[(0,0,1)]*len(q),[[(0,0)]*4]*len(q),'plain',(.20,.19,.08),1.)
def light(soups):
    CASTERS=('church','campanile','gate','fountain','plane_tree','pine','cypress','buttress','awning','balcony_stone','balcony_iron','balcony_long','orange_tree','kiosk','stall_fruit','stall_cheese','stall_flowers','parasol')   # these only cast shadows
    clear();s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=12 if DRAFT else 160;s.cycles.max_bounces=4;s.cycles.use_denoising=False
    try:
        pr=bpy.context.preferences.addons['cycles'].preferences;pr.compute_device_type='OPTIX';pr.get_devices()
        for d in pr.devices:d.use=d.type!='CPU'
        s.cycles.device='GPU'
    except Exception as e:print('CPU bake',e)
    m=bpy.data.materials.new('baked');m.use_nodes=True;m.use_backface_culling=False;p=m.node_tree.nodes['Principled BSDF'];p.inputs['Roughness'].default_value=1;p.inputs['Specular IOR Level'].default_value=0;a=m.node_tree.nodes.new('ShaderNodeAttribute');a.attribute_name='tone';m.node_tree.links.new(a.outputs['Color'],p.inputs['Base Color']);objs=[]
    def add(sp,name):
        layer=sp['look'][:,0,2].astype(int);tone=np.array([MEAN.get(n,(.85,.85,.85)) for n,_ in LAYERS])[layer][:,None];mixed=np.clip(sp['c']*tone,0,.85);grey=mixed.mean(-1,keepdims=True);q=dict(sp,c=mixed*.6+grey*.4);P,C,I=weld(q);me=bpy.data.meshes.new(name);f=I.reshape(-1,3);me.vertices.add(len(P));me.vertices.foreach_set('co',P.astype(np.float32).ravel());me.loops.add(len(I));me.loops.foreach_set('vertex_index',I.astype(np.int32));me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(0,len(I),3,dtype=np.int32));me.update(calc_edges=True)
        t=me.color_attributes.new('tone','FLOAT_COLOR','POINT');t.data.foreach_set('color',np.c_[C,np.ones(len(C))].astype(np.float32).ravel());k=me.color_attributes.new('light','FLOAT_COLOR','POINT');me.color_attributes.active_color=k;me.materials.append(m);o=link(bpy.data.objects.new(name,me));return o,I
    objs=[add(sp,f'part {i}') for i,sp in enumerate(soups)];ground=country();add(ground,'country')
    for name in CASTERS:
        o,_=add(LIB[name][1],name);me=o.data
        for v in PLACED[name]:q=link(bpy.data.objects.new(name,me));q.matrix_world=Matrix.Translation(v[:3])@Matrix.Rotation(v[3],4,'Z')@Matrix.Diagonal((*v[4:7],1))
        bpy.data.objects.remove(o)
    w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True;bg=w.node_tree.nodes['Background'];sun=bpy.data.lights.new('sun','SUN');sun.angle=.01;so=link(bpy.data.objects.new('sun',sun));so.rotation_euler=SUN.to_track_quat('Z','Y').to_euler();peak=float(SUNLIGHT.max());sun.color=tuple(SUNLIGHT/peak);s.render.bake.target='VERTEX_COLORS';s.render.bake.use_pass_color=False
    def run(sky,sunny,passes,samples):
        bg.inputs[0].default_value=(*(SKY/SKY.max()),1);bg.inputs[1].default_value=float(SKY.max()) if sky else 0;sun.energy=peak if sunny else 0;s.cycles.samples=samples;bpy.ops.object.select_all(action='DESELECT')
        for o,_ in objs:o.select_set(True)
        bpy.context.view_layer.objects.active=objs[0][0];bpy.ops.object.bake(type='DIFFUSE',pass_filter=passes);out=[]
        for o,_ in objs:v=np.empty(len(o.data.vertices)*4,np.float32);o.data.color_attributes['light'].data.foreach_get('color',v);out.append(v.reshape(-1,4)[:,:3].copy())
        return out
    n=s.cycles.samples;key=hashlib.sha1(repr((n,[PLACED[k] for k in CASTERS])).encode())
    for sp in soups+[ground]+[LIB[k][1] for k in CASTERS]:key.update(sp['p'].tobytes());key.update(sp['c'].tobytes())
    CACHE=HERE/'build'/f'light_{key.hexdigest()[:12]}.npz';parts=len(objs)   # the bake takes minutes: keep it until the shapes change
    if CACHE.exists():raw=np.load(CACHE);amb,bounce,direct=[[raw[f'{k}{i}'] for i in range(parts)] for k in 'abd']
    else:
        amb=run(True,False,{'DIRECT','INDIRECT'},n);bounce=run(False,True,{'INDIRECT'},n);direct=run(False,True,{'DIRECT'},16);CACHE.parent.mkdir(exist_ok=True)
        for old in CACHE.parent.glob('light_*.npz'):old.unlink()
        np.savez(CACHE,**{f'{k}{i}':v for k,part in zip('abd',(amb,bounce,direct)) for i,v in enumerate(part)})
    res=[]
    for (o,I),a,b,d in zip(objs,amb,bounce,direct):
        nor=np.empty(len(o.data.vertices)*3,np.float32);o.data.vertices.foreach_get('normal',nor);cos=nor.reshape(-1,3)@np.array(SUN);vis=np.where(cos>.03,d[:,0]*PI/(SUNLIGHT[0]*np.maximum(cos,.03)),0);res.append(heal(np.c_[np.sqrt(np.clip((a+b)/3.,0,1)),np.clip(vis,0,1)],I)[I].reshape(-1,3,4)*255)
    return res

begin();LIB=assets.build()

# A parked car needs its whole bay, and the turns into the three roads out stay clear: drop what stands on the ground there.
def footprint(x,y,a,x0,y0,x1,y1):c,s=math.cos(a),math.sin(a);return np.array([(x+c*u-s*v,y+s*u+c*v) for u,v in((x0,y0),(x1,y0),(x1,y1),(x0,y1))])
def overlap(p,q):
    for r in(p,q):
        for e in(r[1]-r[0],r[2]-r[1]):
            a,b=p@e,q@e
            if a.max()<=b.min() or b.max()<=a.min():return False
    return True
outline_of=lambda f:[f[k]*(1-q)+f[(k+1)%4]*q for k in range(4) for q in(0,.25,.5,.75)]
PARKED[:]=[q for q in PARKED if not any(in_way(v,1.2,MOUTHS) for v in outline_of(footprint(*q,-2.35,-.92,2.35,.92)))];BAYS=[footprint(x,y,a,-2.35,-.92,2.35,.92) for x,y,a in PARKED];cleared=defaultdict(int)
for name in PLACED:
    if name in('drain','manhole') or name.startswith(('door_','shop_')):continue   # flat, or part of a house
    q=LIB[name][0]['p'].reshape(-1,3);low,high=q.min(0),q.max(0);keep=[]
    for v in PLACED[name]:
        ground=v[2]+low[2]*v[6]<zat(v[:2])+1.5;stand=footprint(*v[:2],v[3],low[0]*v[4],low[1]*v[5],high[0]*v[4],high[1]*v[5]);near=[b for b in BAYS if np.hypot(*(b.mean(0)-v[:2]))<6] if ground else []
        if any(overlap(b,stand) for b in near) or ground and name in assets.STREET and any(in_way(q,1.35,MOUTHS) for q in outline_of(stand)):
            cleared[name]+=1
            if SOLID.get(name):SOLIDS[:]=[k for k in SOLIDS if abs(k[0]-v[0])+abs(k[1]-v[1])>.01]
        else:keep.append(v)
    PLACED[name]=keep
print('CLEARED',dict(cleared))
masses=defaultdict(list);soups=[]   # wall, gates and towers join up by neighbourhood
for s in shells:
    q=s.soup()
    if s.stone:c=q['p'].mean((0,1));masses[round(c[0]/75),round(c[1]/75)].append(q)
    else:soups.append(q)
soups+=[join(q) for q in masses.values()]+[street.soup()];tri=[len(s['p']) for s in soups];print('TRIANGLES',sum(tri),'blocks',tri[:-1],'walls',tri[-1-len(masses):-1],'street',tri[-1]);baked=light(soups)
B=Bin();rnd=lambda v,k=2:[round(float(q),k) for q in v]
meta={'title':'Borgo Vespro','layers':[n for n,_ in LAYERS],'sun':rnd(SUN,4),'sunlight':rnd(SUNLIGHT/SUNLIGHT.max(),3)+[float(SUNLIGHT.max())],'scale':3.,'bounds':[X0,Y0,X1,Y1],'spawn':{'x':-44,'y':round(edge(-44)+WIDTH_H[0]/2-.4,2),'a':0},
 'fronts':[rnd(f) for f in FRONTS],'walls':[rnd(w) for w in WALLS],'solids':[[q if isinstance(q,str) else round(float(q),2) for q in s] for s in SOLIDS],'lanes':LANES,'nodes':[rnd(NODE[i,j]) for j in range(NY) for i in range(NX)],'parked':PARKED,'piazza':[0,16],'probe':rnd((*ROW[2,2].at(14)[0],zat(ROW[2,2].at(14)[0])+1.5)),'tower':rnd((*tower,zat(tower)+22))}
meta['blocks']=[B.mesh(s,b) for s,b in zip(soups[:-1],baked)];meta['street']=B.mesh(soups[-1],baked[-1])
# Light on the ground, spread under the houses, as a 1 m grid for cars and props.
g=np.zeros((*gx.shape,4));w=np.zeros(gx.shape);sp=soups[-1];lay=np.isin(sp['look'][:,0,2],[LAYER['cobbles'],LAYER['slabs']]);p=sp['p'][lay].reshape(-1,3);v=baked[-1][lay].reshape(-1,4);i=np.round(p[:,0]-X0).astype(int);j=np.round(p[:,1]-Y0).astype(int);ok=(abs(p[:,0]-X0-i)<.01)&(abs(p[:,1]-Y0-j)<.01)
ok&=free[np.clip(i,0,gx.shape[0]-1),np.clip(j,0,gx.shape[1]-1)];np.add.at(g,(i[ok],j[ok]),v[ok]);np.add.at(w,(i[ok],j[ok]),1);g[w>0]/=w[w>0][:,None];have=w>0
for q in SOLIDS:   # the ground under a fountain or tower is dark: ignore it
    r=q[3]+1 if q[2]=='box' else q[2]+.8
    if r>1.3:have&=np.hypot(gx-q[0],gy-q[1])>r*(1.3 if q[2]=='box' else 1)
# So is a crack along a wall: only cells about as light as the best one nearby count, the rest take over what the open street gets.
lum=np.where(have,g[...,:3].mean(-1),0);best=lum.copy()
for ax in(0,1):best=np.max([np.roll(best,sh,ax) for sh in range(-2,3)],0)
have&=(lum>.62*best)&(lum>24)
while not have.all():
    a=np.zeros_like(g);c=np.zeros(have.shape)
    for ax,sh in((0,1),(0,-1),(1,1),(1,-1)):a+=np.roll(np.where(have[...,None],g,0),sh,ax);c+=np.roll(have,sh,ax)
    new=~have&(c>0);g[new]=a[new]/c[new][:,None];have|=new
meta['light']={'x':X0,'y':Y0,'w':gx.shape[0],'h':gx.shape[1],'at':B.raw(np.clip(g.transpose(1,0,2),0,255).astype('u1'))};meta['assets']={}
for name,(near_,far_) in LIB.items():
    rows=PLACED.get(name)
    if not rows:continue
    q=near_['p'].reshape(-1,3);meta['assets'][name]={'near':B.mesh(near_),'far':B.mesh(far_) if far_ is not near_ else None,'size':rnd((*q.min(0),*q.max(0))),'count':len(rows),'at':B.raw(np.array(rows,'<f4'))}
size=B.save(HERE/'build'/'town.bin');(HERE/'build'/'town.json').write_text(json.dumps(meta,separators=(',',':')))
for f in('town.bin','town.json'):os.replace(HERE/'build'/f,OUT/f)   # both at once: a page loading now never mixes two towns
print('UNUSED',[n for n in LIB if n not in PLACED and not any(m[0]==n for s in shells for m in s.models)],'PLACED',sum(map(len,PLACED.values())),'parked',len(PARKED),'lanes',len(LANES));print('TOWN',size//1024,'KB bin,',len(json.dumps(meta))//1024,'KB json')
