"""Body builder shared by berlina, marea and vigile, on top of carkit.

A car is one welded shell evaluated from longitudinal curves (shell()). Openings are cut out of it with signed
distance fields (Skin.split), so glass, lamps and coloured bands are pieces of the body surface itself and every
seal, chrome strip and recess is swept along the exact cut edge.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import carkit
from carkit import *
from mathutils.kdtree import KDTree

# ---- curves -------------------------------------------------------------------------------------------------
def curve(*pts):
    """Monotone cubic through (x, value) points, constant outside. Accepts arrays."""
    X,Y=(np.array(v,float) for v in zip(*sorted(pts)));G=np.diff(Y)/np.diff(X);a,b=G[:-1],G[1:]
    with np.errstate(divide='ignore',invalid='ignore'):inner=np.where(a*b>0,2*a*b/(a+b),0)
    M=np.concatenate([[G[0]],inner,[G[-1]]])
    def f(x):
        x=np.asarray(x,float);i=np.clip(np.searchsorted(X,x,'right')-1,0,len(X)-2);w=X[i+1]-X[i];t=np.clip((x-X[i])/w,0,1)
        return Y[i]+(Y[i+1]-Y[i])*(3-2*t)*t*t+w*t*(1-t)*((1-t)*M[i]-t*M[i+1])
    return f
def resample(P,n,closed=False):
    """n points evenly spaced along a polyline."""
    P=np.asarray(P,float);P=np.vstack([P,P[:1]]) if closed else P
    s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]);q=np.linspace(0,s[-1],n+1)[:-1] if closed else np.linspace(0,s[-1],n)
    return np.stack([np.interp(q,s,P[:,k]) for k in range(P.shape[1])],1)
def spline(pts,n=80,closed=False):
    """Catmull-Rom through points (2D or 3D), evenly resampled to n points."""
    p=[np.array(v,float) for v in pts];q=[p[-1],*p,p[0],p[1]] if closed else [2*p[0]-p[1],*p,2*p[-1]-p[-2]];out=[]
    for a,b,c,d in zip(q,q[1:],q[2:],q[3:]):
        for t in np.linspace(0,1,24,endpoint=False):out.append(b+.5*t*(c-a+t*(2*a-5*b+4*c-d+t*(3*(b-c)+d-a))))
    return resample(out if closed else out+[p[-1]],n,closed)
def rounded(poly,r,n=7):
    """Closed 2D polygon with filleted corners. r: one radius or one per corner."""
    p=[np.array(v,float) for v in poly];m=len(p);out=[]
    for i in range(m):
        k=r[i] if hasattr(r,'__len__') else r;a,b,c=p[i-1],p[i],p[(i+1)%m]
        if k<=0:out.append(b);continue
        u,v=a-b,c-b;lu,lv=np.linalg.norm(u),np.linalg.norm(v);ang=math.acos(np.clip(u@v/lu/lv,-1,1))
        d=min(k/math.tan(ang/2),lu*.48,lv*.48) if ang<3.1 else min(k,lu*.2,lv*.2);s,e=b+u/lu*d,b+v/lv*d
        out+=[(1-t)**2*s+2*t*(1-t)*b+t*t*e for t in np.linspace(0,1,n)]
    return np.array(out)
def mirrored(half):
    """Closed polygon in (y, z) from its y>=0 half listed from the bottom centre round to the top centre."""
    h=[tuple(v) for v in half];return h+[(-y,z) for y,z in h[::-1] if y>1e-6]
def pane(base,top,r=.04):
    """Screen outline in (y, z) with gently bowed edges. base/top: (half width, height at the side, height on the centreline)."""
    e=lambda w,a,b,y:(y*w,b+(a-b)*abs(y)**2.2);y=np.linspace(-1,1,25);p=[e(*base,v) for v in y]+[e(*top,v) for v in y[::-1]]
    return rounded(p,[r]+[0]*23+[r,r]+[0]*23+[r]) if r<.02 else rounded([p[0],*p[4:21],p[24],p[25],*p[29:46],p[49]],[r]+[0]*17+[r,r]+[0]*17+[r])
HAIR=[(-.0026,-.002),(-.0026,.0017),(.0026,.0017),(.0026,-.002)]   # section of a shut line for sweep()
def seam(*a,**k):k.setdefault('step',.009);k.setdefault('lift',.0015);return carkit.seam(*a,**k)
def axes(name):
    return {'side':lambda V:V[:,[0,2]],'front':lambda V:V[:,1:],'half':lambda V:np.stack([abs(V[:,1]),V[:,2]],1),'top':lambda V:V[:,:2]}[name]
def inside(poly,view='side'):
    """Signed distance field (negative inside) of a 2D polygon seen in a view, or in any mapping V -> (n,2)."""
    p=np.asarray(poly,float);q=np.roll(p,-1,0);look=axes(view) if isinstance(view,str) else view
    def f(V):
        c=look(V);best=np.full(len(c),9.);odd=np.zeros(len(c),bool)
        for a,b in zip(p,q):
            e=b-a;w=c-a;t=np.clip(w@e/max(e@e,1e-12),0,1);best=np.minimum(best,np.hypot(*(w-t[:,None]*e).T))
            hit=(a[1]>c[:,1])!=(b[1]>c[:,1])
            if e[1]:odd^=hit&(c[:,0]<a[0]+(c[:,1]-a[1])*e[0]/e[1])
        return np.where(odd,-best,best)
    return f
def around(nose):
    """View for lamps that wrap a corner: (distance from the centreline round the corner, z)."""
    return lambda V:np.stack([abs(V[:,1])+abs(nose-V[:,0]),V[:,2]],1)
def arches(wheels,r,zc):
    """Field of round wheel openings with straight legs."""
    return lambda V:np.min([np.hypot(V[:,0]-x,np.maximum(V[:,2]-zc,0))-r for x in wheels],axis=0)

# ---- surface meshes -----------------------------------------------------------------------------------------
class Skin:
    """Vertices, polygons, a tag per polygon and smooth vertex normals."""
    def __init__(s,V,F,T,N=None):s.V=np.asarray(V,float);s.F=F;s.T=T;s.N=N
    @staticmethod
    def grid(P,tag,centre=(.8,.6)):
        """Quads over an (i, j, 3) array, facing away from the car's core."""
        P=np.asarray(P,float);a,b,_=P.shape;V=P.reshape(-1,3);F=[(i*b+j,i*b+j+1,(i+1)*b+j+1,(i+1)*b+j) for i in range(a-1) for j in range(b-1)]
        q=V[np.array(F)];n=np.cross(q[:,2]-q[:,0],q[:,3]-q[:,1]);c=q.mean(1);core=c*[centre[0],0,0]+[0,0,centre[1]]
        if (n*(c-core)).sum()<0:F=[f[::-1] for f in F]
        return Skin(V,F,[tag]*len(F))
    @staticmethod
    def join(*skins):
        """Weld skins along coincident edges."""
        V=np.vstack([k.V for k in skins]);o=0;F,T=[],[]
        for k in skins:F+=[tuple(i+o for i in f) for f in k.F];T+=k.T;o+=len(k.V)
        kd=KDTree(len(V));[kd.insert(v,i) for i,v in enumerate(V)];kd.balance();inv=[min(i for _,i,_ in kd.find_range(v,2e-4)) for v in V];G,U=[],[]
        for f,t in zip(F,T):
            g=[int(inv[i]) for i in f];g=[v for i,v in enumerate(g) if v!=g[i-1]]
            if len(g)>2 and len(set(g))==len(g):G.append(tuple(g));U.append(t)
        return Skin(V,G,U)
    def mirror(s):
        s.V[abs(s.V[:,1])<2e-4,1]=0
        return Skin.join(s,Skin(s.V*[1,-1,1],[f[::-1] for f in s.F],list(s.T)))
    def edges(s):
        E={(min(a,b),max(a,b)) for f in s.F for a,b in zip(f,f[1:]+f[:1])};return np.array(sorted(E))
    def blend(s,a,b,rings=3,n=6,where=None):
        """Round the joint between tags a and b by relaxing the vertices near it."""
        at=[set(),set()]
        for f,t in zip(s.F,s.T):
            if t==a:at[0].update(f)
            if t==b:at[1].update(f)
        E=s.edges();near=np.full(len(s.V),99.);j=np.array(sorted(at[0]&at[1]),int)
        if where is not None:j=j[where(s.V[j])]
        near[j]=0
        for _ in range(rings):
            np.minimum.at(near,E[:,0],near[E[:,1]]+1);np.minimum.at(near,E[:,1],near[E[:,0]]+1)
        w=np.clip(1-near/(rings+1),0,1)[:,None]*.6;deg=np.zeros(len(s.V));np.add.at(deg,E.ravel(),1)
        edge={};[edge.__setitem__(k,edge.get(k,0)+1) for f in s.F for k in ((min(p,q),max(p,q)) for p,q in zip(f,f[1:]+f[:1]))]
        w[sorted({v for k,c in edge.items() if c==1 for v in k})]=0
        for _ in range(n):
            A=np.zeros_like(s.V);np.add.at(A,E[:,0],s.V[E[:,1]]);np.add.at(A,E[:,1],s.V[E[:,0]]);s.V=s.V+w*(A/np.maximum(deg,1)[:,None]-s.V)
        return s
    def normals(s):
        N=np.zeros_like(s.V)
        for k in {len(f) for f in s.F}:
            q=np.array([f for f in s.F if len(f)==k]);p=s.V[q];c=p.mean(1,keepdims=True);n=np.cross(p-c,np.roll(p,-1,1)-c).sum(1)
            for j in range(k):np.add.at(N,q[:,j],n)
        s.N=N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12);return s
    def refine(s,near,tags=None):
        """Split polygons with any vertex flagged in near into quads."""
        V,N,mid=list(s.V),list(s.N),{};F,T=[],[]
        def add(ids):V.append(np.mean([V[i] for i in ids],0));n=np.sum([N[i] for i in ids],0);N.append(n/max(np.linalg.norm(n),1e-9));return len(V)-1
        sel=[(tags is None or t in tags) and any(near[i] for i in f) for f,t in zip(s.F,s.T)]
        for f,k in zip(s.F,sel):
            if k:
                for a,b in zip(f,f[1:]+f[:1]):
                    e=(min(a,b),max(a,b))
                    if e not in mid:mid[e]=add(e)
        for f,t,k in zip(s.F,s.T,sel):
            m=[mid.get((min(a,b),max(a,b))) for a,b in zip(f,f[1:]+f[:1])]
            if k:c=add(f);F+=[(f[i],m[i],c,m[i-1]) for i in range(len(f))];T+=[t]*len(f)
            elif any(v is not None for v in m):F.append(tuple(v for i in range(len(f)) for v in (f[i],m[i]) if v is not None));T.append(t)
            else:F.append(f);T.append(t)
        return Skin(V,F,T,np.array(N))
    def split(s,field,tags=None,fine=1,cell=.022):
        """Cut along field=0. Returns (piece inside, rest, cut edges as [(points, normals, closed)])."""
        for i in range(fine):s=s.refine(abs(field(s.V))<cell/2**i,tags)
        d=field(s.V);d=np.where(abs(d)<2e-4,2e-4,d);use=[tags is None or t in tags for t in s.T];cutE={}
        for f,u in zip(s.F,use):
            if u:
                for a,b in zip(f,f[1:]+f[:1]):
                    if d[a]*d[b]<0:cutE.setdefault((min(a,b),max(a,b)),len(s.V)+len(cutE))
        V,N=s.V,s.N
        if cutE:
            E=np.array(list(cutE));A,B=V[E[:,0]],V[E[:,1]];t0,t1=np.zeros(len(E)),np.ones(len(E));f0=d[E[:,0]]
            for _ in range(9):
                t=(t0+t1)/2;m=field(A+(B-A)*t[:,None]);same=m*f0>0;t0=np.where(same,t,t0);t1=np.where(same,t1,t)
            t=((t0+t1)/2)[:,None];n=N[E[:,0]]*(1-t)+N[E[:,1]]*t;V=np.vstack([V,A+(B-A)*t]);N=np.vstack([N,n/np.linalg.norm(n,axis=1,keepdims=True)])
        I,O,TI,TO,seg=[],[],[],[],[]
        for f,t,u in zip(s.F,s.T,use):
            if not u or all(d[i]>0 for i in f):O.append(f);TO.append(t);continue
            if all(d[i]<0 for i in f):I.append(f);TI.append(t);continue
            p,q,x=[],[],[]
            for a,b in zip(f,f[1:]+f[:1]):
                (p if d[a]<0 else q).append(a)
                if d[a]*d[b]<0:c=cutE[(min(a,b),max(a,b))];p.append(c);q.append(c);x.append(c)
            if len(p)>2:I.append(tuple(p));TI.append(t)
            if len(q)>2:O.append(tuple(q));TO.append(t)
            seg+=[(x[i],x[i+1]) for i in range(0,len(x)-1,2)]
        return Skin(V,I,TI,N),Skin(V,O,TO,N),chains(seg,V,N)
    def pick(s,test):
        """Polygons whose (centre, tag) pass."""
        k=[i for i,f in enumerate(s.F) if test(s.V[list(f)].mean(0),s.T[i])];return Skin(s.V,[s.F[i] for i in k],[s.T[i] for i in k],s.N)
    def offset(s,d):return Skin(s.V+s.N*d,s.F,s.T,s.N)
    def flip(s):return Skin(s.V,[f[::-1] for f in s.F],s.T,-s.N)
    def tree(s):return BVHTree.FromPolygons([Vector(v) for v in s.V],[list(f) for f in s.F])
    def object(s,name,mat,wheel=False):
        """mat: palette name, or a function (centre, tag) -> name."""
        if not s.F:return None
        used=sorted({i for f in s.F for i in f});new={v:i for i,v in enumerate(used)};me=bpy.data.meshes.new(name)
        me.from_pydata(s.V[used].tolist(),[],[[new[i] for i in f] for f in s.F]);me.polygons.foreach_set('use_smooth',[True]*len(s.F))
        names=[mat]*len(s.F) if isinstance(mat,str) else [mat(s.V[list(f)].mean(0),t) for f,t in zip(s.F,s.T)];uniq=sorted(set(names))
        for m in uniq:me.materials.append(bpy.data.materials[m])
        me.polygons.foreach_set('material_index',[uniq.index(m) for m in names]);me.update()
        me.normals_split_custom_set_from_vertices(s.N[used].tolist());o=link(bpy.data.objects.new(name,me));o['wheel']=wheel;return o
def chains(seg,V,N,step=.013):
    """Join cut segments into loops, evenly resampled."""
    nb={};out=[]
    for a,b in seg:nb.setdefault(a,[]).append(b);nb.setdefault(b,[]).append(a)
    left=set(nb)
    while left:
        ends=[v for v in left if len(nb[v])==1];v=min(ends) if ends else min(left);run=[v];left.discard(v)
        while True:
            nx=[w for w in nb[run[-1]] if w in left]
            if not nx:break
            run.append(nx[0]);left.discard(nx[0])
        closed=len(run)>2 and run[0] in nb[run[-1]] and not ends
        if len(run)<3:continue
        P=np.hstack([V[run],N[run]]);L=np.linalg.norm(np.diff(P[:,:3],axis=0),axis=1).sum()
        if L<.02:continue
        d=np.r_[True,np.linalg.norm(np.diff(P[:,:3],axis=0),axis=1)>1e-5];P=P[d]
        s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.vstack([P,P[:1]]) if closed else P,axis=0)[:,:3],axis=1))];P=np.vstack([P,P[:1]]) if closed else P
        k=max(8,int(L/step));q=np.linspace(0,s[-1],k+1)[:-1] if closed else np.linspace(0,s[-1],k)
        P=np.stack([np.interp(q,s,P[:,j]) for j in range(6)],1);out.append((P[:,:3],P[:,3:]/np.linalg.norm(P[:,3:],axis=1,keepdims=True),closed))
    return out

# ---- the body -----------------------------------------------------------------------------------------------
class Car:
    """Curves of one car. Set the fields used by shell(); see berlina.py."""
    bend=staticmethod(lambda u,e:1-u**2)   # plan shape of the screen bases: 0 at the sides, 1 on the centreline
    corner={}                              # x that around() measures from at each end, when it is not the bumper
    dense=1.                               # above 1 packs the grid towards the sides
    def daylight(c,x0,x1,top,low,n=26):
        """Side window outline between x0 and x1: low above the belt, top below the roof rail (measured square to it)."""
        r=c.rail;s=np.hypot(1,np.gradient(r[:,2])/np.gradient(r[:,0]));x=np.linspace(x0,x1,n);b=c.lines[-1][0](x)+low;t=np.interp(x,r[:,0],r[:,2]-top*np.minimum(s,2.2))
        k=t>b;return [(a,z) for a,z in zip(x[k],b[k])],[(a,z) for a,z in zip(x[k],t[k])][::-1]
    def trace(c,name,e,pts,d,section,mat,n=60):
        """Strip along (q, z) points on the nose or tail, both sides."""
        H=[c.at(e,q,z,d) for q,z in spline(pts,n)];P,N=np.array([h[0] for h in H]),np.array([h[1] for h in H])
        for s in(1,-1):sweep(name,P*[1,s,1],N*[1,s,1],section,mat(s) if callable(mat) else mat)
    def at(c,e,q,z,d=0):
        """Hull point at distance q round the corner from the centreline (see around()) and height z, pushed out by d: (point, normal)."""
        n=c.corner.get(e,(c.nose if e>0 else c.tail)(c.waist)*e);t=np.linspace(0,math.pi/2,500);P=c.cap(e,t,np.full(500,z));x=np.linspace(c.F if e>0 else c.R,0,200)[1:];P=np.vstack([P,np.stack([x,c.width(x,np.full(199,z)),np.full(199,z)],1)])
        a=abs(P[:,1])+abs(n-P[:,0]);f=lambda v:np.array([np.interp(v,a,P[:,k]) for k in range(3)]);p=f(q);u=f(q+.004)-f(q-.004);up=np.zeros(3)
        for s in(1,-1):
            Q=c.cap(e,t,np.full(500,z+s*.006));up+=s*(Q[np.argmin(np.hypot(*(Q[:,:2]-p[:2]).T))] if p[0]*e>abs(c.F if e>0 else c.R) else np.array([p[0],float(c.width(p[0],z+s*.006)),z+s*.006]))
        N=np.cross(u,up);N/=np.linalg.norm(N);N=N if N@[e,1,0]>0 else -N;return p+N*d,N
    def levels(c,x):
        """Heights of the grid lines at stations x: linear between the feature lines."""
        L=[np.broadcast_to(f(x),np.shape(x)) for f,_ in c.lines];out=[L[0]]
        for (_,n),a,b in zip(c.lines[1:],L,L[1:]):out+=[a+(b-a)*k/n for k in range(1,n+1)]
        return np.stack(out,-1)
    def cap(c,e,t,z):
        """Point of the nose (e=1) or tail (e=-1): t runs from the centreline (0) to the flank (pi/2)."""
        b,ext,(p,q)=(c.F,c.nose,c.pn) if e>0 else (-c.R,c.tail,c.pt);x=e*(b+(ext(z)-b)*np.cos(t)**p);return np.stack([x,c.width(x,z)*np.sin(t)**q,z],-1)
    def turns(c,e,n):
        """Cap parameters evenly spaced along the outline."""
        t=np.linspace(1e-9,math.pi/2-1e-9,4000);z=np.full(len(t),c.waist);P=c.cap(e,t,z);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
        t=np.interp(np.linspace(0,s[-1],n),s,t);t[0],t[-1]=0,math.pi/2;return t
    def plan(c,e,z,x0,d=0,n=120,half=False):
        """Horizontal outline at height z from the flank at x0 round the end to the other side: (points, normals)."""
        t=np.linspace(0,math.pi/2-1e-9,1500);P=c.cap(e,t,np.full(len(t),z));b=c.F if e>0 else c.R
        xs=np.linspace(b,x0,60)[1:];P=np.vstack([P,np.stack([xs,c.width(xs,np.full(60-1,z)),np.full(59,z)],1)]) if e*(b-x0)>0 else P[P[:,0]*e>=x0*e]
        if not half:P=np.vstack([P[:0:-1]*[1,-1,1],P])
        P=resample(P,n);T=np.gradient(P,axis=0);N=np.stack([T[:,1],-T[:,0],0*z*T[:,0]],1);N/=np.linalg.norm(N,axis=1,keepdims=True)
        if N[len(N)//2,0]*e<0:N=-N
        return P+N*d,N
def shell(c,step=.021,nu=30,wall=22,caps=44):
    """The welded shell of car c, both sides, with normals. Tags: side, nose, tail, hood, boot, top, wall."""
    n=max(8,int((c.A-c.B)/step*1.12));xb=np.linspace(c.B,c.A,n+1);belt=c.lines[-1][0]
    X=np.r_[np.linspace(c.R,c.B,max(2,int((c.B-c.R)/step)+1))[:-1],xb,np.linspace(c.A,c.F,max(2,int((c.F-c.A)/step)+1))[1:]]
    Z=c.levels(X);parts=[Skin.grid(np.stack([np.broadcast_to(X[:,None],Z.shape),c.width(X[:,None],Z),Z],-1),'side')];u=1-(1-np.linspace(0,1,nu))**c.dense
    def deck(x,u,crown,bow,e):
        z=belt(x);return np.stack([x+bow(x)*c.bend(u,e),u*c.width(x,z),z+crown(x)*(1-abs(u)**c.round)],-1)
    for e,b,a,crown,bow,cap,tag in((1,c.F,c.A,c.hood,c.scuttle,'nose','hood'),(-1,c.R,c.B,c.boot,c.shelf,'tail','boot')):
        t=c.turns(e,caps);ext=(c.nose if e>0 else c.tail)(c.waist);p=(c.pn if e>0 else c.pt)[0];xn=e*(abs(b)+(ext-abs(b))*np.cos(t)**p);Z=c.levels(xn)
        P=c.cap(e,np.broadcast_to(t[:,None],Z.shape),Z);parts.append(Skin.grid(P,cap));x=X[(X-a)*e>=-1e-9]
        parts.append(Skin.grid(deck(x[:,None],u[None],crown,bow,e),tag));rim=P[:,-1];v=np.clip(rim[:,1]/c.width(b,belt(b)),0,1);v[-1]=1
        k=np.linspace(0,1,max(6,int((ext-abs(b))/step)))[None,:,None];I=np.stack([np.full(len(v),b)+bow(b)*c.bend(v,e),v*c.width(b,belt(b)),np.full(len(v),belt(b))],-1)[:,None];O=rim[:,None]
        G=I+(O-I)*k;G[...,2]+=(crown(b)*(1-v**c.round))[:,None]*(1-k[...,0]**c.fall[0 if e>0 else 1]);parts.append(Skin.grid(G,tag))
    R=spline([(c.B,belt(c.B)),*c.roof,(c.A,belt(c.A))],n+1);xs,zs=R.T;c.rail=np.stack([xs,c.up(xs,zs),zs],1);f=np.linspace(0,1,n+1);k=np.linspace(0,1,wall)**1.25
    x=xb[:,None]+(xs-xb)[:,None]*k;z=belt(xb)[:,None]+(zs-belt(xb))[:,None]*k;parts.append(Skin.grid(np.stack([x,c.up(x,z),z],-1),'wall',(1,.9)))
    crown=curve((0,c.boot(c.B)),*c.crown,(1,c.hood(c.A)))(f)[:,None];bow=curve((0,c.shelf(c.B)),*c.bow,(1,c.scuttle(c.A)))(f)[:,None];m=curve((0,2.),(.12,c.glassy),(.88,c.glassy),(1,2.))(f)[:,None];w=np.clip((f-.32)/.2,0,1)[:,None];w=w*w*(3-2*w);sh=w*(c.bend(u,1) if c.dense>1 else 1-u**m)+(1-w)*(c.bend(u,-1) if c.dense>1 else 1-u**m)
    parts.append(Skin.grid(np.stack([xs[:,None]+bow*sh,u*c.up(xs,zs)[:,None],zs[:,None]+crown*(1-u**c.round)],-1),'top',(.6,.7)))
    s=Skin.join(*parts).mirror()
    for a,b,rings,it,*where in c.soften:s.blend(a,b,rings,it,*where)
    return s.normals()
def lining(s,test,mat,depth=.022,ratio=.3):
    """Inside face of the roof and pillars."""
    o=s.pick(test).offset(-depth).flip().object('headlining',mat);modifier(o,'DECIMATE',ratio=ratio);return apply(o)
def underside(c,wheels,reach,inner):
    """Dark floor from the sills to the centre, stepped in between the wheel wells."""
    x=np.linspace(c.R,c.F,170);z=c.lines[0][0](x);P=[np.stack([x,c.width(x,z)-.002,z],1)]
    for e in(1,-1):
        t=np.linspace(math.pi/2-1e-9,0,40);ext=(c.nose if e>0 else c.tail)(.3);xn=e*(abs(c.F if e>0 else c.R)+(ext-abs(c.F if e>0 else c.R))*np.cos(t)**(c.pn if e>0 else c.pt)[0])
        q=c.cap(e,t,c.lines[0][0](xn));P=P+[q[1:]] if e>0 else [q[:0:-1]]+P
    P=np.vstack(P);near=np.min([abs(P[:,0]-w) for w in wheels],0)<reach;P[near,1]=np.minimum(P[near,1],inner);y=np.linspace(-1,1,5)
    G=np.stack([np.broadcast_to(P[:,:1],(len(P),5)),P[:,1:2]*y,np.broadcast_to(P[:,2:3]+.004,(len(P),5))],-1);s=Skin.grid(G,'under',(1,9)).normals()
    return s.object('underside','under') if s.N[:,2].mean()<0 else s.flip().object('underside','under')

# ---- parts that follow cut edges ----------------------------------------------------------------------------
def frames(P,N,closed):
    T=(np.roll(P,-1,0)-np.roll(P,1,0)) if closed else np.gradient(P,axis=0);T/=np.maximum(np.linalg.norm(T,axis=1,keepdims=True),1e-9)
    N=N-(N*T).sum(1,keepdims=True)*T;N/=np.linalg.norm(N,axis=1,keepdims=True);return T,N,np.cross(T,N)
def sweep(name,P,N,section,mat,closed=False,sharp=40,ring=True):
    """Extrude a (across, out) section along a path lying on a surface with normals N."""
    P,N=np.asarray(P,float),np.asarray(N,float);_,N,S=frames(P,N,closed);m,k=len(P),len(section);V=[P[i]+S[i]*a+N[i]*b for i in range(m) for a,b in section]
    F=[(i*k+j,i*k+(j+1)%k,(i+1)%m*k+(j+1)%k,(i+1)%m*k+j) for i in range(m if closed else m-1) for j in range(k if ring else k-1)]
    if ring and not closed:F+=[tuple(range(k)),tuple((m-1)*k+j for j in range(k))[::-1]]
    o=mesh(name,V,F,mat);b=bmesh.new();b.from_mesh(o.data);bmesh.ops.recalc_face_normals(b,faces=b.faces);b.to_mesh(o.data);b.free();return sharpen(o,sharp)
def bead(w,h,base=0,n=5):
    """Half-round section of width w and height h."""
    return [(-w/2,base)]+[(w/2*-math.cos(a),base+h*math.sin(a)) for a in np.linspace(.25,math.pi-.25,n)]+[(w/2,base)]
def flat(w,h,r=.002,base=0):
    """Rounded strip section."""
    return [(-w/2,base),(-w/2,base+h-r),(-w/2+r,base+h),(w/2-r,base+h),(w/2,base+h-r),(w/2,base)]
def edge(name,loops,section,mat,**k):
    for P,N,closed in loops:sweep(name,P,N,section,mat,closed,**k)
def tint(name,piece,loops,mat):
    """Coloured area of the body. Lifted a hair so the LOD reduction sees its outline as an open edge and keeps it straight; a slim strip covers the joint."""
    piece.offset(.0004).object(name,mat);edge(name+' edge',loops,[(-.004,-.0015),(-.0035,.0009),(.0035,.0009),(.004,-.0015)],mat)
def recess(name,loops,depth,mat,direction=None,taper=0):
    """Walls from a cut edge into the car, along the surface normal or a fixed direction."""
    for P,N,closed in loops:
        d=-N if direction is None else np.broadcast_to(np.asarray(direction,float),N.shape);c=P.mean(0);Q=P+d*depth+(c-P)*taper;m=len(P)
        V=np.vstack([P,Q]);F=[(i,(i+1)%m,m+(i+1)%m,m+i) for i in range(m if closed else m-1)];n=np.cross(P[1]-P[0],Q[0]-P[0])
        if n@(c-P[0])<0:F=[f[::-1] for f in F]
        mesh(name,V,F,mat)
def wells(loops,inner,mat='under',lip='paint'):
    """Rolled lip, liner and inner wall for every wheel opening."""
    for P,N,_ in loops:
        s=1 if P[:,1].mean()>0 else -1;Q=P.copy();Q[:,1]-=s*.022;sweep('arch lip',P,N,[(.0035*math.cos(a),.0035*math.sin(a)-.002) for a in np.linspace(0,2*math.pi,9)[:-1]],lip)
        c=P.mean(0);V=np.vstack([P,Q]);m=len(P);F=[(i,i+1,m+i+1,m+i) for i in range(m-1)]
        if np.cross(P[1]-P[0],Q[0]-P[0])@(c-P[0])<0:F=[f[::-1] for f in F]
        mesh('arch return',V,F,lip);W=Q.copy();W[:,1]=s*inner;up=Q+[0,0,.004];V=np.vstack([up,W]);mesh('wheel well',V,F,mat)
        wall=W.tolist();o=mesh('well wall',wall,[tuple(range(m))],mat,False)
        if o.data.polygons[0].normal.y*s<0:o.data.flip_normals()
def drape(o,tree,direction,lift=.001):
    """Press flat lettering onto the body."""
    d=Vector(direction)
    q=[v.co.dot(d) for v in o.data.vertices];lo=max(q)
    for v,a in zip(o.data.vertices,q):
        h=project(tree,v.co-d*2,d)
        if h:v.co=h[0]-d*(lift+(lo-a))
    return o
def pillow(name,size,at,mat,p=.45,tilt=0,yaw=0,n=20,wheel=False,roll=0):
    """Superellipsoid cushion: half sizes, tilt about Y, yaw about Z."""
    sp=lambda v:math.copysign(abs(v)**p,v);R=Matrix.Rotation(yaw,3,'Z')@Matrix.Rotation(tilt,3,'Y')@Matrix.Rotation(roll,3,'X');V,F=[],[];m=n//2
    for i in range(m+1):
        a=-math.pi/2+math.pi*i/m
        for j in range(n):b=2*math.pi*j/n;V.append(R@Vector((size[0]*sp(math.cos(a))*sp(math.cos(b)),size[1]*sp(math.cos(a))*sp(math.sin(b)),size[2]*sp(math.sin(a))))+Vector(at))
    F=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(m) for j in range(n)];o=mesh(name,V,F,mat,True,wheel);b=bmesh.new();b.from_mesh(o.data)
    bmesh.ops.remove_doubles(b,verts=b.verts,dist=1e-5);bmesh.ops.recalc_face_normals(b,faces=b.faces);b.to_mesh(o.data);b.free();return o
def disc(r0,r1,depth,holes=None,back=.03,mat='alloy',wall=None,rings=14,n=120,rim=.0016,fine=1):
    """Wheel face: a dished disc y=depth(r, angle) with holes cut by a field over (x, z), walls pushed back."""
    r=np.linspace(r0,r1,rings)[:,None];a=np.linspace(0,2*math.pi,n+1)[None];x,z=r*np.cos(a),r*np.sin(a);P=np.stack([x,np.broadcast_to(depth(r,a),x.shape),z],-1);s=Skin.grid(P,'face')
    s=Skin.join(s).normals()
    if s.N[:,1].mean()<0:s=s.flip()
    if holes is None:return s.object('wheel face',mat,True)
    _,s,loops=s.split(holes,None,fine,.012);s.object('wheel face',mat,True)
    for P,N,closed in loops:
        P,N=(resample(np.hstack([P,N]),max(16,len(P)),closed)[:,k] for k in(slice(0,3),slice(3,6)));before=set(bpy.data.objects);recess('spoke side',[(P,N,closed)],back,wall or mat,(0,-1,0));sweep('spoke edge',P,N,[(rim*math.cos(q),rim*math.sin(q)-rim*.4) for q in np.linspace(0,2*math.pi,7)[:-1]],mat,closed)
        for o in set(bpy.data.objects)-before:o['wheel']=True
def bolts(n,r,y,size=.008,mat='steel',phase=0):
    for i in range(n):a=phase+2*math.pi*i/n;cylinder('nut',size,.012,(r*math.cos(a),y,r*math.sin(a)),mat,'Y',6,wheel=True)

def lens(name,at,r,bulge,mat='head',axis=1,flute=.0,pitch=.013,rings=9,n=56,squash=1.):
    """Domed lamp glass facing +X (axis=1) or -X (-1) with pressed vertical flutes."""
    p=np.linspace(0,1,rings)[1:];a=np.linspace(0,2*math.pi,n+1)[:-1];y=(p[:,None]*np.cos(a)*r).ravel();z=(p[:,None]*np.sin(a)*r*squash).ravel();q=np.repeat(p,n)
    x=bulge*(1-q**2)+flute*abs(np.sin(math.pi*y/pitch))*(1-q**6);V=np.vstack([[at[0]+axis*bulge,at[1],at[2]],np.stack([at[0]+axis*x,at[1]+y,at[2]+z],1)])
    F=[(0,1+i,1+(i+1)%n) for i in range(n)]+[(1+j*n+i,1+(j+1)*n+i,1+(j+1)*n+(i+1)%n,1+j*n+(i+1)%n) for j in range(rings-2) for i in range(n)]
    return mesh(name,V,F if axis>0 else [f[::-1] for f in F],mat)
def headlamp(at,r,mat='chrome',core=.56):
    """Round lamp facing +X: bezel, fluted reflector bowl and a domed, ribbed inner glass."""
    x,y,z=at;lathe('lamp bezel',[(r+.004,-.035),(r+.012,-.02),(r+.013,.004),(r+.010,.010),(r+.004,.011),(r+.0005,.006),(r-.002,-.006)],at,mat,'X',44)
    n=96;p=np.linspace(1,core*.8,7);V=[(x-.006-.034*(1-k*k)**.8+.0022*abs(math.sin(math.pi*k*r*math.cos(2*math.pi*i/n)/.012)),y+k*r*math.cos(2*math.pi*i/n),z+k*r*math.sin(2*math.pi*i/n)) for k in p for i in range(n)]
    mesh('lamp bowl',V,[(j*n+i,(j+1)*n+i,(j+1)*n+(i+1)%n,j*n+(i+1)%n) for j in range(6) for i in range(n)],'reflector')
    lens('lamp glass',(x-.024,y,z),r*core,.020,'head',1,.0022,.011,7,44)
def slant(name,tree,a,b,direction,**k):
    """Shut line over an edge: a and b are points near the surface, cast along a slanted direction."""
    d=Vector(direction).normalized();k.setdefault('step',.005);k.setdefault('lift',.0011);return seam(name,tree,[Vector(a)-d*.5,Vector(b)-d*.5],d,**k)
def cast(name,tree,pts,direction,section=HAIR,mat='gap',both=True):
    """Section swept where points near the surface land on it when cast along direction."""
    d=Vector(direction).normalized();strip(name,tree,[Vector(p)-d*.4 for p in pts],section,mat,d,0,both)
def strip(name,tree,pts,section,mat,direction=(0,-1,0),lift=0,both=True):
    """Moulding laid on the body along projected points."""
    h=[v for v in(project(tree,p,direction) for p in pts) if v];P,N=np.array([v[0] for v in h]),np.array([v[1] for v in h])
    for s in((1,-1) if both else (1,)):sweep(name,(P+N*lift)*[1,s,1],N*[1,s,1],section,mat)
def census(top=14):
    """Triangles per object name, for keeping the dense model in budget."""
    t={}
    for o in bpy.context.scene.objects:
        if o.type=='MESH':o.data.calc_loop_triangles();t[o.name.split('.')[0]]=t.get(o.name.split('.')[0],0)+len(o.data.loop_triangles)
    print('CENSUS',sum(t.values()),sorted(t.items(),key=lambda v:-v[1])[:top])
# ---- cabin --------------------------------------------------------------------------------------------------
def cabin(c,front,rear,dash,seat='cloth',floor=.30,wheel_z=.88,rim=.19,back=.92,tone='cabin',rest=True,rearz=.0):
    """Dark tub below the belt, seats, dashboard and a left-hand steering wheel. front/rear: x of the seat bases, dash: x of its face."""
    belt=c.lines[-1][0];x=np.linspace(c.B+.03,c.A+.05,40);w=np.minimum(c.width(x,belt(x))-.045,c.width(x,np.full(40,.5))-.05);b=belt(x)-.012
    prof=[np.stack([x,w*k,h],1) for k,h in((1.02,b),(1,b-.05),(.97,b*0+.5),(.94,b*0+floor),(0,b*0+floor))];P=np.stack(prof,1);P=np.concatenate([P,P[:,-2::-1]*[1,-1,1]],1);s=Skin.grid(P,'tub',(1,.9)).normals()
    (s if s.N[len(s.N)//2,2]>0 else s.flip()).object('tub',tone)
    for y in(.36,-.36):
        pillow('cushion',(.25,.235,.085),(front,y,floor+.17),seat,.42,-.12);pillow('backrest',(.075,.225,.30),(front-.27,y,floor+.44),seat,.5,-.24)
        if rest:pillow('headrest',(.045,.125,.075),(front-.365,y,floor+.83),seat,.6,-.2)
        for q in(.17,-.17):pillow('bolster',(.06,.045,.25),(front-.235,y+q,floor+.42),tone,.6,-.24)
    pillow('bench',(.25,.60,.09),(rear,0,floor+.18+rearz),seat,.35,-.12);pillow('bench back',(.075,.60,.29),(rear-.27,0,floor+.45+rearz),seat,.4,-.3)
    if rest:
        for y in(.32,-.32):pillow('rear headrest',(.04,.12,.06),(rear-.37,y,floor+.79+rearz),seat,.6,-.2)
    half=float(c.width(dash,belt(dash)))-.07;top=float(belt(dash))+.012
    prof=[(dash-.02,.45),(dash-.075,.60),(dash-.085,top-.06),(dash-.06,top-.015),(dash,top),(dash+.12,top-.002),(c.A+.12,top-.03),(c.A+.12,.45)]
    V=[(px,y,pz) for y in(-half,half) for px,pz in prof];k=len(prof);F=[(i,(i+1)%k,k+(i+1)%k,k+i) for i in range(k)]+[tuple(range(k))[::-1],tuple(range(k,2*k))];o=mesh('dashboard',V,F,tone);bevel(o,.018,3,25);sharpen(o,50)
    pillow('binnacle',(.09,.17,.045),(dash-.03,.36,top+.012),tone,.6);cylinder('column',.022,.24,(dash-.13,.36,wheel_z-.055),'trim','X')
    q=Matrix.Translation((dash-.24,.36,wheel_z))@Matrix.Rotation(math.radians(-24),4,'Y');ring=[q@Vector((0,rim*math.cos(a),rim*math.sin(a))) for a in np.linspace(0,2*math.pi,41)[:-1]];tube('steering wheel',ring,.0125,'trim',8,True)
    for a in(0,math.pi,-math.pi/2):tube('spoke',[q@Vector((0,0,0)),q@Vector((0,rim*math.cos(a),rim*math.sin(a)))],.011,'trim',6)
    pillow('horn',(.022,.055,.05),(dash-.24,.36,wheel_z),'trim',.7);tube('gear lever',[(front+.33,0,floor+.05),(front+.27,0,floor+.36)],.009,'trim');pillow('knob',(.022,.022,.026),(front+.27,0,floor+.37),'trim',.9);pillow('tunnel',(.75,.11,.09),(front-.1,0,floor+.02),tone,.4)
def wiper(tree,pivot,tip,park,blade=.42,mat='trim'):
    """Arm from pivot to the middle of a blade lying on the windscreen. Points are (y, z) seen from the front."""
    def on(y,z,l):h=project(tree,(4,y,z),(-1,0,0));return h[0]+h[1]*l
    a=on(*pivot,.018);m=on(*tip,.016);cylinder('wiper pivot',.012,.02,a,mat,'Z',12);tube('wiper arm',[a,a.lerp(m,.3)+Vector((.006,0,.006)),m],.0045,mat,8)
    d=Vector((0,math.cos(park),math.sin(park)))*blade/2;tube('wiper blade',[on(tip[0]+d.y*k,tip[1]+d.z*k,.009) for k in np.linspace(-1,1,14)],.0055,'rubber',8)
