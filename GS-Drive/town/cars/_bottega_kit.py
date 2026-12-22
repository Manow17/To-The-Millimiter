"""Body building for bottega, falcata and navetta, on top of carkit.

A body half (y >= 0) is one dense smooth grid, a Shell. Openings and panels are trimmed out of it exactly along
signed-distance outlines drawn in a side, front or top view, so glass, doors and lamps always follow the body.
Every trim returns its edge as a Path, along which seals, chrome, arch lips and shut lines are swept.
"""
import sys, math
from pathlib import Path as File
import numpy as np
sys.path.insert(0,str(File(__file__).resolve().parent.parent))
from carkit import *
from carkit import project as _project
import bpy, bmesh

SIDE,FRONT,TOP=(0,2),(1,2),(0,1)
def curve(*pts):
    """Monotone smooth curve through (x, y) points, vectorised, constant beyond its ends."""
    X,Y=np.array(sorted(pts),float).T;h=np.diff(X);g=np.diff(Y)/h;p=g[:-1]*g[1:]
    M=np.r_[g[0],np.where(p>0,2*p/np.where(p>0,g[:-1]+g[1:],1),0),g[-1]]
    def f(x):
        x=np.clip(np.asarray(x,float),X[0],X[-1]);i=np.clip(np.searchsorted(X,x,'right')-1,0,len(h)-1);w=h[i];t=(x-X[i])/w
        return Y[i]+(Y[i+1]-Y[i])*(3-2*t)*t*t+w*t*(1-t)*((1-t)*M[i]-t*M[i+1])
    return f
def lines(a,b,step,extra=(),spread=(0,)):
    """Grid lines from a to b about step apart, plus lines at each extra value + spread."""
    v=list(np.linspace(a,b,max(2,int(round(abs(b-a)/step))+1)))
    add=[e+d for e in extra for d in spread if min(a,b)<e+d<max(a,b)]
    v=[x for x in v if x in(a,b) or all(abs(x-y)>step*.3 for y in add)]+add
    return np.array(sorted(set(v),reverse=a>b))
def pw(x,p):return np.sign(x)*np.abs(x)**p
def project(tree,point,direction):
    """carkit's ray, nudged off the centreline seam."""
    p=Vector(point);d=Vector(direction)
    if abs(p.y)<1e-6 and abs(d.y)<1e-6:p.y=2e-4
    return _project(tree,p,d)
def bump(x,w):
    """1 at x=0 falling smoothly to 0 at |x|=w."""
    t=np.clip(1-np.abs(x)/w,0,1);return t*t*(3-2*t)
def step(x,a,b):t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)

# ---- outlines ------------------------------------------------------------------------------------------------
def rounded(pts,r,n=8):
    """Closed polygon with rounded corners; r one radius or one per corner."""
    pts=[np.array(p,float) for p in pts];m=len(pts);r=[r]*m if np.isscalar(r) else r;out=[]
    for i,p in enumerate(pts):
        a,b=pts[i-1]-p,pts[(i+1)%m]-p;la,lb=np.linalg.norm(a),np.linalg.norm(b);a/=la;b/=lb
        th=math.acos(np.clip(a@b,-1,1));d=min(r[i]/math.tan(th/2),la*.49,lb*.49);q=d*math.tan(th/2)
        if q<1e-5 or th>3.12:out.append(p);continue
        c=p+(a+b)/np.linalg.norm(a+b)*(q/math.sin(th/2));u=p+a*d-c;v=p+b*d-c;w=math.acos(np.clip(u@v/q/q,-1,1))
        for k in range(n+1):t=k/n;out.append(c+(u*math.sin((1-t)*w)+v*math.sin(t*w))/math.sin(w) if w>1e-4 else p)
    return np.array(out)
def spline(pts,closed=True,n=10):
    """Catmull-Rom curve through points."""
    p=np.array(pts,float);m=len(p);out=[]
    for i in range(m if closed else m-1):
        a,b,c,d=(p[(i+k)%m] if closed else p[min(max(i+k,0),m-1)] for k in(-1,0,1,2))
        for t in np.arange(n)/n:out.append(b+.5*t*(c-a+t*(2*a-5*b+4*c-d+t*(3*(b-c)+d-a))))
    return np.array(out if closed else out+[p[-1]])
def ellipse(cx,cy,a,b,n=64,p=2):
    t=np.linspace(0,2*np.pi,n,endpoint=False);return np.c_[cx+a*pw(np.cos(t),2/p),cy+b*pw(np.sin(t),2/p)]
def region(poly,view,where=None):
    """Signed distance to a closed outline in a view (negative inside). where(P) limits it to part of the body."""
    A=np.array(poly,float);B=np.roll(A,-1,0);E=B-A;L=np.maximum((E*E).sum(1),1e-18);lo,hi=A.min(0),A.max(0)
    def f(P):
        q=P[:,view];d=np.maximum(np.maximum(lo-q,q-hi).max(1),0)+.05;near=np.where(np.maximum(lo-q,q-hi).max(1)<.06)[0]
        for k in range(0,len(near),4000):
            j=near[k:k+4000];x=q[j][:,None]-A;t=np.clip((x*E).sum(2)/L,0,1);r=x-t[...,None]*E;dist=np.sqrt((r*r).sum(2).min(1))
            y=q[j][:,None,1];cr=((A[:,1]<=y)!=(B[:,1]<=y));xi=A[:,0]+(y-A[:,1])*E[:,0]/np.where(E[:,1]==0,1,E[:,1])
            d[j]=np.where((cr&(q[j][:,None,0]<xi)).sum(1)%2==1,-dist,dist)
        return d if where is None else np.where(where(P),d,.5)
    return f
def circle(cx,cz,r,view=SIDE,where=None):
    def f(P):
        d=np.hypot(P[:,view[0]]-cx,P[:,view[1]]-cz)-r;return d if where is None else np.where(where(P),d,.5)
    return f
def any_of(*f):return lambda P:np.min([g(P) for g in f],0)

# ---- shells --------------------------------------------------------------------------------------------------
def _tangent(P):
    a=np.diff(P,axis=0);l=np.maximum(np.linalg.norm(a,axis=2,keepdims=True),1e-9);T=np.empty_like(P);T[0]=a[0]/l[0];T[-1]=a[-1]/l[-1]
    T[1:-1]=a[1:]/l[1:]*l[:-1]+a[:-1]/l[:-1]*l[1:];return T/np.maximum(np.linalg.norm(T,axis=2,keepdims=True),1e-12)
def grid_normals(P):
    n=np.cross(_tangent(P),np.swapaxes(_tangent(np.swapaxes(P,0,1)),0,1));L=np.linalg.norm(n,axis=2);n/=np.maximum(L,1e-12)[...,None]
    bad=L<.05
    for _ in range(12):
        if not bad.any():break
        g=np.where(bad[...,None],0,n);s=np.zeros_like(n);s[1:]+=g[:-1];s[:-1]+=g[1:];s[:,1:]+=g[:,:-1];s[:,:-1]+=g[:,1:]
        l=np.linalg.norm(s,axis=2);fix=bad&(l>1e-6);n[fix]=s[fix]/l[fix][:,None];bad&=~fix
    return n
class Shell:
    def __init__(s,V,N,F):s.V,s.N,s.F=V,N,F
    def copy(s):return Shell(s.V.copy(),s.N.copy(),list(s.F))
    @staticmethod
    def grid(P,out=None,centre=True):
        """From points (rows, cols, 3). out: a direction the normals should mostly face (default: away from the middle)."""
        P=np.array(P,float);N=grid_normals(P);m,n=P.shape[:2];V=P.reshape(-1,3);N=N.reshape(-1,3)
        d=((V-V.mean(0)*[1,0,1])*N).sum() if out is None else (N@np.array(out,float)).sum()
        i,j=np.meshgrid(np.arange(m-1),np.arange(n-1),indexing='ij');a=(i*n+j).ravel();F=np.c_[a,a+n,a+n+1,a+1]
        if d<0:N=-N;F=F[:,::-1]
        if centre:c=np.abs(V[:,1])<1e-6;V[c,1]=0;N[c,1]=0;N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9)
        q=V[F];ok=np.linalg.norm(np.cross(q[:,2]-q[:,0],q[:,3]-q[:,1]),axis=1)>1e-9
        return Shell(V,N,[tuple(f) for f in F[ok].tolist()])
    def clip(s,fn):
        """Split along fn=0. Returns (inside, outside, paths)."""
        V,N=s.V,s.N;f=fn(V);f=np.where(np.abs(f)<1e-7,1e-7,f);neg=f<0
        cnt=np.array([len(p) for p in s.F]);flat=np.concatenate([np.array(p) for p in s.F]);k=np.add.reduceat(neg[flat].astype(int),np.r_[0,np.cumsum(cnt)[:-1]])
        ins=[s.F[i] for i in np.where(k==cnt)[0]];outs=[s.F[i] for i in np.where(k==0)[0]];mix=np.where((k>0)&(k<cnt))[0]
        if not len(mix):return Shell(V,N,ins),Shell(V,N,outs),[]
        edge={}
        for i in mix:
            p=s.F[i]
            for a,b in zip(p,p[1:]+p[:1]):
                if neg[a]!=neg[b]:edge.setdefault((min(a,b),max(a,b)),len(edge))
        E=np.array(list(edge));A,B=V[E[:,0]],V[E[:,1]];fa,fb=f[E[:,0]].copy(),f[E[:,1]].copy();ta,tb=np.zeros(len(E)),np.ones(len(E))
        for _ in range(7):
            t=np.clip(ta+(tb-ta)*fa/(fa-fb),ta+(tb-ta)*.03,tb-(tb-ta)*.03);g=fn(A+(B-A)*t[:,None]);same=(g<0)==(fa<0)
            ta,fa=np.where(same,t,ta),np.where(same,g,fa);tb,fb=np.where(same,tb,t),np.where(same,fb,g)
        t=ta+(tb-ta)*np.clip(fa/np.where(fa==fb,1,fa-fb),0,1);base=len(V)
        V=np.vstack([V,A+(B-A)*t[:,None]]);M=N[E[:,0]]*(1-t)[:,None]+N[E[:,1]]*t[:,None];N=np.vstack([N,M/np.maximum(np.linalg.norm(M,axis=1,keepdims=True),1e-9)])
        seg=[]
        for i in mix:
            p=s.F[i];a_,b_=[],[];cut=[]
            for a,b in zip(p,p[1:]+p[:1]):
                (a_ if neg[a] else b_).append(a)
                if neg[a]!=neg[b]:c=base+edge[(min(a,b),max(a,b))];a_.append(c);b_.append(c);cut.append(c)
            if len(a_)>2:ins.append(tuple(a_))
            if len(b_)>2:outs.append(tuple(b_))
            for u,v in zip(cut[::2],cut[1::2]):seg.append((u,v))
        return Shell(V,N,ins),Shell(V,N,outs),_chain(V,N,seg,fn)
    def lift(s,d):return Shell(s.V+s.N*d,s.N,s.F)
    def move(s,v):return Shell(s.V+np.array(v,float),s.N,s.F)
    def tree(s):
        """Ray target of the whole car: this half and its mirror image."""
        n=len(s.V);return BVHTree.FromPolygons(np.vstack([s.V,s.V*[1,-1,1]]).tolist(),s.F+[tuple(k+n for k in f[::-1]) for f in s.F])
def _grad(fn,P,N,h=.0015):
    a=np.where(np.abs(N[:,[2]])<.9,[[0,0,1.]],[[1.,0,0]]);u=np.cross(N,a);u/=np.linalg.norm(u,axis=1,keepdims=True);v=np.cross(N,u)
    return u*((fn(P+u*h)-fn(P-u*h))/(2*h))[:,None]+v*((fn(P+v*h)-fn(P-v*h))/(2*h))[:,None]
def pull(s,fn,w):
    """Draw a trimmed shell back from the line fn=0 by w, measured on the surface."""
    f=fn(s.V);used=np.zeros(len(s.V),bool);used[np.concatenate([np.array(p) for p in s.F])]=True;i=np.where((np.abs(f)<w*3)&used)[0]
    if not len(i):return s
    side=1 if np.median(f[used])>0 else -1;c=f[used];side=1 if c[np.argmax(np.abs(c))]>0 else -1
    g=_grad(fn,s.V[i],s.N[i]);L=np.maximum(np.linalg.norm(g,axis=1),.05);d=side*f[i]/L;m=np.maximum(w-d,0);keep=np.abs(s.V[i,1])<1e-6
    mv=side*g/L[:,None]*m[:,None];mv[keep,1]=0;V=s.V.copy();V[i]+=mv;return Shell(V,s.N,s.F)
class Path:
    """Points on a surface with its normals n and in-surface directions s pointing away from the trimmed-out region."""
    def __init__(p,P,N,S,closed):p.P,p.N,p.S,p.closed=P,N,S,closed
    @staticmethod
    def on(P,N,closed,fn=None,out=None,every=.012,smooth=2):
        P,N=np.array(P,float),np.array(N,float)
        if closed:P=np.vstack([P,P[:1]]);N=np.vstack([N,N[:1]])
        d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];ok=np.r_[True,np.diff(d)>1e-6];d,P,N=d[ok],P[ok],N[ok]
        n=max(3,int(d[-1]/every));q=np.linspace(0,d[-1],n+1);P=np.c_[[np.interp(q,d,P[:,i]) for i in range(3)]].T;N=np.c_[[np.interp(q,d,N[:,i]) for i in range(3)]].T
        if closed:P,N=P[:-1],N[:-1]
        for _ in range(smooth):
            for X in(P,N):
                Y=(np.roll(X,1,0)+2*X+np.roll(X,-1,0))/4
                if closed:X[:]=Y
                else:X[1:-1]=Y[1:-1]
        N/=np.linalg.norm(N,axis=1,keepdims=True);T=(np.roll(P,-1,0)-np.roll(P,1,0))
        if not closed:
            T[0]=P[1]-P[0];T[-1]=P[-1]-P[-2]
            for k in(0,-1):
                if abs(P[k,1])<1e-3:T[k]*=[0,1,0];P[k,1]=0;N[k,1]=0
        S=np.cross(T,N);S/=np.maximum(np.linalg.norm(S,axis=1,keepdims=True),1e-9)
        flip=(np.median(fn(P+S*.004)-fn(P-S*.004))<0) if fn is not None else (out is not None and (S@np.array(out,float)).sum()<0)
        return Path(P,N,-S if flip else S,closed)
    def thin(p,turn=.11,far=.12):
        """Fewer points where the path runs straight."""
        n=len(p.P);keep=[0];last=0;U=np.diff(np.vstack([p.P,p.P[:1]]),axis=0);U/=np.maximum(np.linalg.norm(U,axis=1,keepdims=True),1e-9)
        for i in range(1,n-(not p.closed)):
            if np.linalg.norm(U[i]-U[last])>turn or np.linalg.norm(p.N[i]-p.N[last])>turn or np.linalg.norm(p.P[i]-p.P[last])>far or(i+1<n and np.linalg.norm(U[min(i+1,n-1)]-U[i])>turn*.5):keep.append(i);last=i
        if not p.closed:keep.append(n-1)
        return Path(p.P[keep],p.N[keep],p.S[keep],p.closed) if len(keep)>3 else p
    def part(p,keep):
        """The longest run of points satisfying keep(P)."""
        k=keep(p.P);n=len(k)
        if k.all():return p
        if p.closed:r=int(np.argmin(k));i=np.r_[r:n,0:r]
        else:i=np.arange(n)
        best=[];run=[]
        for j in i:
            if k[j]:run.append(j)
            else:best=max(best,run,key=len);run=[]
        best=max(best,run,key=len);return Path(p.P[best],p.N[best],p.S[best],False)
def _chain(V,N,seg,fn):
    link_={}
    for a,b in seg:link_.setdefault(a,[]).append(b);link_.setdefault(b,[]).append(a)
    seen=set();out=[]
    for start in [k for k,v in link_.items() if len(v)==1]+list(link_):
        if start in seen:continue
        run=[start];seen.add(start)
        while True:
            nxt=[k for k in link_[run[-1]] if k not in seen]
            if not nxt:break
            run.append(nxt[0]);seen.add(nxt[0])
        closed=len(run)>2 and run[0] in link_[run[-1]]
        if len(run)>3:out.append(Path.on(V[run],N[run],closed,fn))
    return sorted(out,key=lambda p:-len(p.P))

# ---- output --------------------------------------------------------------------------------------------------
def put(V,N,F,mat,name,side='both',wheel=False):
    """Write a mesh for the left half (L), its mirror image (R), both, or as it is (one)."""
    V=np.asarray(V,float);F=[tuple(f) for f in F]
    if not F:return None
    use=np.unique(np.concatenate([np.array(f) for f in F]));idx=np.full(len(V),-1);idx[use]=np.arange(len(use));V=V[use];N=None if N is None else np.asarray(N,float)[use]
    F=[tuple(int(idx[k]) for k in f) for f in F];m=np.array([1,-1,1.]);R=[f[::-1] for f in F];n=len(V)
    if side=='R':V,F,N=V*m,R,None if N is None else N*m
    if side=='both':F=F+[tuple(k+n for k in f) for f in R];V=np.vstack([V,V*m]);N=None if N is None else np.vstack([N,N*m])
    me=bpy.data.meshes.new(name);me.from_pydata(V.tolist(),[],F);me.materials.append(bpy.data.materials[mat]);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.validate()
    if N is not None:me.normals_split_custom_set_from_vertices(N.tolist())
    o=link(bpy.data.objects.new(name,me));o['wheel']=wheel;return o
def emit(s,mat,name='panel',side='both',lift=0,wheel=False):return put(s.V+s.N*lift,s.N,s.F,mat,name,side,wheel)
def sweep(p,prof,mat,name='trim',side='both',down=None,cap=False,wheel=False,angle=42):
    """Sweep a profile [(away from the opening, above the surface), ...] along a Path. down replaces the normal."""
    p=p.thin();N=p.N if down is None else np.tile(-np.array(down,float),(len(p.P),1));m,k=len(p.P),len(prof)
    V=np.stack([p.P+p.S*a+N*h for a,h in prof],1).reshape(-1,3);F=[]
    for i in range(m if p.closed else m-1):
        j=(i+1)%m
        for q in range(k-1):F.append((i*k+q,i*k+q+1,j*k+q+1,j*k+q))
    if cap and not p.closed:F+=[tuple(range(k)),tuple((m-1)*k+q for q in range(k))[::-1]]
    a=np.array(prof,float);t=np.diff(a,axis=0);c=len(t)//2;want=p.N[m//2]*t[c,0]*0
    # outside of the profile: the side its normals bulge to; a flat strip faces up
    area=sum(a[i,0]*a[(i+1)%k,1]-a[(i+1)%k,0]*a[i,1] for i in range(k))
    f=F[(m//2)*(k-1)+c if len(F)>(m//2)*(k-1)+c else 0];fn=np.cross(V[f[1]]-V[f[0]],V[f[3]]-V[f[0]])
    o_=np.array([t[c,1],-t[c,0]])*(1 if area>1e-9 else -1);i=m//2
    if abs(area)<1e-9 and o_[1]<0:o_=-o_
    if fn@(p.S[i]*o_[0]+N[i]*o_[1])<0:F=[g[::-1] for g in F]
    o=put(V,None,F,mat,name,side,wheel);return sharpen(o,angle) if o else o
SEAL=[(-.013,-.007),(-.012,.0005),(-.007,.0035),(.001,.0035),(.006,.002),(.0075,-.002)]
def shut(s,fn,w=.0022,side='both',strip=True,mat='gap'):
    """Cut a panel out of a shell with a real gap about 2w wide. Returns (panel, rest, paths)."""
    a,b,paths=s.clip(fn)
    for p in paths:
        if strip:
            sweep(p,[(-.010,-.0045),(.010,-.0045)],mat,'shut line',side)
    return pull(a,fn,w),pull(b,fn,w),paths
def split(s,fn,gap=.0004):
    """Two colours meeting on a line: parted by a hair so that the lower levels of detail keep the line sharp."""
    a,b,paths=s.clip(fn);return pull(a,fn,gap),pull(b,fn,gap),paths
def opening(s,fn,glass=.006,seal=SEAL,mat='rubber',side='both',glassmat='glass'):
    """A window: returns (rest of the body, paths); makes the pane and its seal."""
    a,b,paths=s.clip(fn);emit(a,glassmat,'glass',side,-glass)
    for p in paths:
        if seal:sweep(p,seal,mat,'seal',side)
    return b,paths
def arch(s,cx,cz,r,ymin=.4,lip=None,depth=.30,side='both',zmin=0):
    """A round wheel opening with a rolled lip, an inner well and its back wall."""
    _,b,paths=s.clip(circle(cx,cz,r,SIDE,lambda P:P[:,1]>ymin));p=paths[0].part(lambda P:P[:,2]>zmin)
    sweep(p,lip or [(.028,-.001),(.020,.004),(.010,.0085),(.001,.009),(-.004,.006),(-.005,-.004),(-.004,-.030)],'paint','arch lip',side)
    Q=np.stack([p.P-p.N*.02-p.S*.003,p.P+[0,-.10,0]+p.S*.012,p.P+[0,-depth,0]+p.S*.012],1);k=3;m=len(Q);y=Q[:,2,1].min();Q[:,2,1]=y
    V=np.vstack([Q.reshape(-1,3),[[cx,y,cz]]]);F=[(i*k+q,i*k+k+q,i*k+k+q+1,i*k+q+1) for i in range(m-1) for q in range(k-1)]+[(i*k+2,i*k+k+2,m*k) for i in range(m-1)]+[((m-1)*k+2,2,m*k)]
    put(V,None,F,'under','wheel well',side);return b,p
def wrap(o,tree,direction,lift=.0012,back=1.0):
    """Lay flat lettering onto the body along direction, keeping its own thickness."""
    d=np.array(direction,float);me=o.data
    from mathutils import Vector as Vec
    q=[v.co.copy() for v in me.vertices];top=max(-(c@Vec(d)) for c in q)
    for v,c in zip(me.vertices,q):
        h=project(tree,c-Vec(d)*back,d)
        if h:v.co=h[0]-Vec(d)*(lift+(-(c@Vec(d)))-top)
    me.update();return o
def lettering(body,at,size,mat,facing,tree,lift=.0014,font='C:/Windows/Fonts/georgiab.ttf',spacing=1.06,res=2):
    """Signwriting lying on the body, read from the side it faces (X, -X, Y or -Y)."""
    c=bpy.data.curves.new(body,'FONT');c.body=body;c.size=size;c.align_x='CENTER';c.align_y='CENTER';c.extrude=.0006;c.resolution_u=res;c.space_character=spacing
    try:c.font=bpy.data.fonts.load(font,check_existing=True)
    except RuntimeError:pass
    o=link(bpy.data.objects.new(body,c));z,d={'X':(90,(-1,0,0)),'-X':(-90,(1,0,0)),'Y':(180,(0,-1,0)),'-Y':(0,(0,1,0))}[facing]
    o.matrix_world=Matrix.Translation(at)@Matrix.Rotation(math.radians(z),4,'Z')@Matrix.Rotation(math.pi/2,4,'X');bpy.context.view_layer.update()
    me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));me.transform(o.matrix_world);bpy.data.objects.remove(o)
    me.materials.clear();me.materials.append(bpy.data.materials[mat]);q=link(bpy.data.objects.new(body,me));q['wheel']=False;return wrap(q,tree,d,lift)
def aim(objs,hit,side=1,bias=0):
    """Turn parts built round +X at the origin to sit on a surface hit; bias pulls them towards straight ahead."""
    p,n=hit;f=Vector((1 if n.x>=0 else -1,0,0));n=(n*(1-bias)+f*bias).normalized();n=Vector((n.x,n.y*side,n.z));M=Matrix.Translation((p.x,p.y*side,p.z))@Vector((1,0,0)).rotation_difference(n).to_matrix().to_4x4()
    for o in objs:o.matrix_world=M
def strip_path(tree,pts,direction,every=.012,closed=False,out=(0,0,1)):
    """A Path on a surface from points projected along direction."""
    P=np.array(pts,float);D=np.linalg.norm(np.diff(P,axis=0),axis=1);d=np.r_[0,np.cumsum(D)];q=np.linspace(0,d[-1],max(3,int(d[-1]/every)))
    H=[project(tree,tuple(np.interp(t,d,P[:,i]) for i in range(3)),direction) for t in q];H=[h for h in H if h]
    return Path.on([h[0] for h in H],[h[1] for h in H],closed,out=out,every=every)
def flip_out(o):
    b=bmesh.new();b.from_mesh(o.data);bmesh.ops.recalc_face_normals(b,faces=b.faces);b.to_mesh(o.data);b.free();return o

# ---- vans and buses: rings around the car at each height -------------------------------------------------------
def cap_t(n,a=.5,b=.94,e=4.):
    """Angles giving even spacing round a superelliptic corner."""
    t=np.linspace(0,np.pi/2,4000);x,y=a*pw(np.cos(t),2/e),b*pw(np.sin(t),2/e);d=np.r_[0,np.cumsum(np.hypot(np.diff(x),np.diff(y)))];return np.interp(np.linspace(0,d[-1],n+1),d,t)
class Rings:
    """Body from rings: at height z the front centre is F(z), the rear R(z), half width W(z); superelliptic ends with
    lengths af/ar and exponents nf/ng. Above zc the ring closes over the roof up to height H."""
    def __init__(s,F,R,W,af,ar,nf,nr,zc,H,lf,lr,edge=3.2,crown=.03,bow=.012,cols=(34,130,34),slope=(None,None)):
        s.__dict__.update(locals());s.tf,s.tr=cap_t(cols[0]),cap_t(cols[2])[::-1];s.u=np.linspace(0,1,cols[1]+1)[1:-1]
    def rows(s,z,F,R,W,af,ar,nf,nr):
        z,F,R,W,af,ar,nf,nr=(np.broadcast_to(np.asarray(v,float),np.shape(z))[:,None] for v in(z,F,R,W,af,ar,nf,nr))
        x=np.hstack([F-af+af*pw(np.cos(s.tf),2/nf),F-af+(R+ar-F+af)*s.u,R+ar-ar*pw(np.cos(s.tr),2/nr)])
        y=np.hstack([W*pw(np.sin(s.tf),2/nf),W+0*s.u,W*pw(np.sin(s.tr),2/nr)]);y*=1-s.bow*(x/2.2)**2;y[:,[0,-1]]=0
        return np.stack([x,y,z+0*x],2)
    def ring(s,z,d=0):
        """Rows at heights z pushed out by d."""
        z=np.atleast_1d(np.asarray(z,float));return s.rows(z,s.F(z)+d,s.R(z)-d,s.W(z)+d,s.af(z)+d*.3,s.ar(z)+d*.3,s.nf(z),s.nr(z))
    def body(s,z,roof=34):
        low=s.ring(z);zc,H=s.zc,s.H;W=float(s.W(zc));e=s.edge;ph=np.linspace(0,np.pi/2,3000);yy,zz=W*pw(np.cos(ph),2/e),(H-zc)*pw(np.sin(ph),2/e)
        d=np.r_[0,np.cumsum(np.hypot(np.diff(yy),np.diff(zz)))];ph=np.interp(np.linspace(0,d[-1],roof+1),d,ph)[1:];ph[-1]=np.pi/2
        u=pw(np.sin(ph),2/e);w=W*pw(np.clip(np.cos(ph),0,1),2/e);w[-1]=0;h=1e-3;k=2.6;r=1-np.clip(1-u**k,0,1)**(1/k);dz=(H-zc)*u
        F=s.F(zc)+(s.F(zc)-s.F(zc-h))/h*dz-s.lf*r;R=s.R(zc)+(s.R(zc)-s.R(zc-h))/h*dz+s.lr*r;v=lambda q:q(np.full(len(u),zc))
        T=s.rows(zc+dz,F,R,w,v(s.af),v(s.ar),v(s.nf)*(1-u*.25),v(s.nr)*(1-u*.25));T[...,2]+=s.crown*u[:,None]**2*(1-(T[...,0]/2.3)**2)
        return np.vstack([low,T])
    def band(s,prof,a=0.,b=1.,mat='trim',name='band',side='both',ends=True):
        """A moulding along the ring: prof [(out, z), ...] closed on the inside by the body. a, b: column range 0..1."""
        n=len(s.tf)+len(s.u)+len(s.tr);i,j=int(a*(n-1)),int(math.ceil(b*(n-1)));P=np.stack([s.ring([z],d)[0] for d,z in prof])[:,i:j+1]
        k,m=P.shape[:2];F=[(q*m+c,q*m+c+1,(q+1)*m+c+1,(q+1)*m+c) for q in range(k-1) for c in range(m-1)];V=P.reshape(-1,3)
        if ends:
            for c in((0,) if a>0 else ())+((m-1,) if b<1 else ()):F.append(tuple(q*m+c for q in range(k)))
        o=put(V,None,F,mat,name,'one');flip_out(o)
        c=V.mean(0);f=max(o.data.polygons,key=lambda p:abs(p.normal.y)*p.area if .05<(a+b)/2<.95 else p.area);out=np.array(f.normal)@(np.array(f.center)-np.array([0,0,f.center.z]))
        if out<0:o.data.flip_normals()
        if side!='one':
            V=np.array([v.co for v in o.data.vertices]);F=[tuple(p.vertices) for p in o.data.polygons];bpy.data.objects.remove(o);o=put(V,None,F,mat,name,side)
        return sharpen(o,38)

# ---- low cars: cross sections along x ---------------------------------------------------------------------------
def sections(C,per):
    """Cubic B-spline sections. C (stations, points, 3) runs from sill to centreline; per: samples in each span."""
    M=C[:,-2]*[1,-1,1];Q=np.concatenate([C[:,:1],C[:,:1],C,M[:,None]],1);out=[]
    for i in range(Q.shape[1]-3):
        for t in np.arange(per[i])/per[i]:
            w=np.array([(1-t)**3,3*t**3-6*t*t+4,-3*t**3+3*t*t+3*t+1,t**3])/6;out.append(np.einsum('k,nkj->nj',w,Q[:,i:i+4]))
    w=np.array([1,4,1])/6;out.append(np.einsum('k,nkj->nj',w,Q[:,-3:]));P=np.stack(out,1);P[:,-1,1]=0;return P
def nose_steps(n,length,size,e):
    """Stations round a superelliptic end: (distance along x, scale of the section), evenly spaced on the surface."""
    t=np.linspace(0,np.pi/2,5000);x,y=length*pw(np.sin(t),2/e),pw(np.clip(np.cos(t),0,1),2/e);d=np.r_[0,np.cumsum(np.hypot(np.diff(x),size*np.diff(y)))]
    t=np.interp(np.linspace(0,d[-1],n+1)[1:],d,t);return length*pw(np.sin(t),2/e),t
def pocket(s,fn,move,wall='trim',floor='trim',side='both',back=1.0):
    """Trim an opening and close it with a shifted floor and side walls. Returns (inside, rest, paths)."""
    a,b,ps=s.clip(fn);move=np.array(move,float)
    if floor:emit(a.move(move),floor,'pocket floor',side)
    for p in ps if wall else ():
        n=len(p.P);V=np.vstack([p.P-p.N*.001,p.P+move]);j=range(n if p.closed else n-1);F=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in j]
        f=F[len(F)//2];g=np.cross(V[f[1]]-V[f[0]],V[f[3]]-V[f[0]])
        if g@p.S[len(F)//2]>0:F=[q[::-1] for q in F]
        put(V,None,F,wall,'pocket wall',side)
    return a,b,ps

# ---- parts ---------------------------------------------------------------------------------------------------
def seat(x,y,z,mat='seat',w=.48,back=.62,lean=.16,head=True,base='cabin'):
    """A front seat facing +x: cushion, back with bolsters, headrest."""
    box('cushion',(.50,w,.13),(x,y,z),mat,.055,4)
    for s in(-1,1):box('bolster',(.46,.085,.15),(x-.01,y+s*(w/2-.03),z+.015),mat,.04,4)
    for wy,dy,t in((w-.02,0,.11),(.09,w/2-.045,.15),(.09,-w/2+.045,.15)):
        o=box('back',(t,wy,back),(0,0,back/2),mat,.045,4);o.matrix_world=Matrix.Translation((x-.24,y+dy,z+.03))@Matrix.Rotation(-lean,4,'Y')
    if head:o=box('headrest',(.09,.24,.17),(0,0,back+.11),mat,.045,4);o.matrix_world=Matrix.Translation((x-.24,y,z+.03))@Matrix.Rotation(-lean,4,'Y')
    box('seat base',(.40,w*.8,.16),(x,y,z-.13),base,.02)
def steering(x,y,z,r=.185,tilt=.45,mat='trim',spokes=3,hub='trim'):
    """Steering wheel leaning back by tilt from vertical, with column."""
    M=Matrix.Translation((x,y,z))@Matrix.Rotation(tilt,4,'Y');at=lambda a,q,d=0:M@Vector((d,q*math.sin(a),q*math.cos(a)))
    tube('wheel rim',[at(2*math.pi*i/40,r) for i in range(40)],.013,mat,8,True)
    for k in range(spokes):a=math.pi+2*math.pi*k/spokes;tube('spoke',[at(a,.03,.02),at(a,r)],.008,hub,8)
    tube('column',[M@Vector((0,0,0)),M@Vector((.35,0,0))],.028,'trim',12)
def wiper(tree,pivot,tip,angle,length,direction,lift=.012):
    """Arm from pivot to tip plus a blade through tip; all points are (y, z) or (x, y) already placed on the screen by project."""
    def at(p,h):
        q=project(tree,p,direction);return q[0]+q[1]*h
    a,b=Vector(pivot),Vector(tip);tube('wiper arm',[at(a,.004),at(a.lerp(b,.15),lift+.008),at(a.lerp(b,.6),lift+.012),at(b,lift+.006)],.0045,'trim',6)
    d=Vector(angle).normalized()*length/2;tube('wiper blade',[at(b-d+d*2*i/10,lift-.004) for i in range(11)],.005,'rubber',6)
    q=at(a,0);lathe('wiper pivot',[(0,.012),(.010,.010),(.012,0)],q,'trim','Z',12)
def polar(rs,ys,n=96):
    """Shell from a revolved profile about Y, facing +Y (for wheel centres)."""
    a=np.linspace(0,2*np.pi,n+1);P=np.stack([np.stack([r*np.sin(a),y+0*a,r*np.cos(a)],1) for r,y in zip(rs,ys)]);s=Shell.grid(P,(0,1,0),False);return s
WHEEL=(0,2)
def light_tyre(radius,width,rim,n=40):
    """carkit's tyre with two grooves and a plain inner wall, so the whole wheel fits the first level of detail uncut."""
    w,h=width/2,radius-rim;p=[(rim-.012,-w*.80),(rim+h*.35,-w),(radius-h*.10,-w*.88),(radius-.002,-w*.72)]
    for g in(-.27,.27):p+=[(radius,(g-.07)*w),(radius-.007,(g-.05)*w),(radius-.007,(g+.05)*w),(radius,(g+.07)*w)]
    return lathe('tyre',p+[(radius-.002,w*.72),(radius-h*.10,w*.88),(rim+h*.68,w*.985),(rim+h*.35,w),(rim+.006,w*.92),(rim-.012,w*.80)],(0,0,0),'tyre','Y',n,True)
def done(id,title,wheels,size,**kw):
    """finish(), plus `-- look az,el,zoom[;...]` for large single views while modelling."""
    if 'count' in sys.argv:
        n={}
        for o in bpy.context.scene.objects:k=o.name.split('.')[0];n[k]=n.get(k,0)+sum(len(p.vertices)-2 for p in o.data.polygons)
        print('COUNT',sum(n.values()),sorted(n.items(),key=lambda q:-q[1])[:22]);return
    if 'look' in sys.argv:
        BUILD.mkdir(parents=True,exist_ok=True);v=[tuple(map(float,q.split(','))) for q in sys.argv[sys.argv.index('look')+1].split(';')]
        return preview(id,wheels,v,(1500,940),list(range(len(v))))
    return finish(id,title,wheels,size,**kw)
