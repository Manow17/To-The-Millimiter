"""Implicit-surface coachbuilding for pulcino, calabrone, scatola and rondine.

A body is a function f(points) < 0 inside, blended from drawn profiles, so every panel is crowned and its shading comes
from the exact gradient. shell() meshes it; Body then splits that mesh along drawn outlines (windows, arches, shut
lines) and lifts or sinks narrow bands, which gives real seals, lips and grooves in one gap-free skin.
Local frames are 4x4 arrays: columns right, up, out, origin (right as seen by someone looking at the part)."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from carkit import *

# ---- curves and fields --------------------------------------------------------------------------------------
def curve(points,s=.03,step=.002,pad=1.):
    """Smooth function through (x,y) points: monotone cubic, softened by a gaussian of width s, straight beyond the ends."""
    X,Y=np.array(points,float).T;h=np.diff(X);g=np.diff(Y)/h;m=np.r_[g[0],np.where(g[1:]*g[:-1]>0,2*g[1:]*g[:-1]/np.where(g[1:]+g[:-1]==0,1,g[1:]+g[:-1]),0),g[-1]]
    x=np.arange(X[0]-pad,X[-1]+pad,step);i=np.clip(np.searchsorted(X,x)-1,0,len(h)-1);t=(x-X[i])/h[i]
    y=Y[i]+(Y[i+1]-Y[i])*(3-2*t)*t*t+h[i]*t*(1-t)*((1-t)*m[i]-t*m[i+1])
    y=np.where(x<X[0],Y[0]+(x-X[0])*m[0],np.where(x>X[-1],Y[-1]+(x-X[-1])*m[-1],y))
    if s:
        k=np.arange(-int(4*s/step),int(4*s/step)+1)*step;w=np.exp(-.5*(k/s)**2);w/=w.sum();n=len(k)//2
        y=np.convolve(np.r_[y[0]+(np.arange(-n,0))*(y[1]-y[0]),y,y[-1]+np.arange(1,n+1)*(y[-1]-y[-2])],w,'valid')
    return lambda q:np.interp(q,x,y)
def smax(a,b,k):return .5*(a+b+np.sqrt((a-b)**2+k*k))
def smin(a,b,k):return -smax(-a,-b,k)
def spline(points,n=10,closed=True):
    """Centripetal Catmull-Rom through 2D points."""
    P=np.array(points,float);Q=np.vstack([P[-1],P,P[:2]]) if closed else np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]);R=[]
    for a,b,c,d in zip(Q,Q[1:],Q[2:],Q[3:]):
        t=np.cumsum([0]+[max(np.linalg.norm(v)**.5,1e-6) for v in(b-a,c-b,d-c)])
        for u in np.linspace(t[1],t[2],n,endpoint=False):
            A1=(t[1]-u)/(t[1]-t[0])*a+(u-t[0])/(t[1]-t[0])*b;A2=(t[2]-u)/(t[2]-t[1])*b+(u-t[1])/(t[2]-t[1])*c;A3=(t[3]-u)/(t[3]-t[2])*c+(u-t[2])/(t[3]-t[2])*d
            B1=(t[2]-u)/(t[2]-t[0])*A1+(u-t[0])/(t[2]-t[0])*A2;B2=(t[3]-u)/(t[3]-t[1])*A2+(u-t[1])/(t[3]-t[1])*A3
            R.append((t[2]-u)/(t[2]-t[1])*B1+(u-t[1])/(t[2]-t[1])*B2)
    return np.array(R if closed else R+[P[-1]])
def rounded(points,n=7,closed=True):
    """Polygon with arc corners from (a,b,radius) points."""
    P=[np.array(p[:2],float) for p in points];rad=[p[2] if len(p)>2 else 0 for p in points];R=[];m=len(P)
    for i,(p,r) in enumerate(zip(P,rad)):
        if not r or(not closed and i in(0,m-1)):R.append(p);continue
        u,v=P[i-1]-p,P[(i+1)%m]-p;lu,lv=np.linalg.norm(u),np.linalg.norm(v);u/=lu;v/=lv
        h=math.acos(np.clip(u@v,-1,1))/2;c=min(r/math.tan(h),lu*.49,lv*.49);r=c*math.tan(h)
        o=p+(u+v)/np.linalg.norm(u+v)*r/math.sin(h);a=p+u*c-o;b=p+v*c-o;w=math.acos(np.clip(a@b/r/r,-1,1))
        R+=[o+(math.sin((1-t)*w)*a+math.sin(t*w)*b)/max(math.sin(w),1e-9) for t in np.linspace(0,1,n)] if w>1e-4 else [p]
    return np.array(R)
def sym(half):
    """Close an outline drawn for y>=0 (from the centreline round to the centreline) with its mirror image."""
    H=np.array(half,float);M=H[::-1]*[-1,1];return np.vstack([H]+[M[(abs(M[:,0])>1e-6)]])
def ellipse(a,b=None,n=48,at=(0,0),p=1.):
    t=np.linspace(0,2*np.pi,n,endpoint=False);s=lambda v:np.sign(v)*abs(v)**p
    return np.c_[at[0]+a*s(np.cos(t)),at[1]+(b or a)*s(np.sin(t))]
def rrect(w,h,r,at=(0,0),n=6):return rounded([(at[0]+a*w/2,at[1]+b*h/2,r) for a,b in((1,1),(-1,1),(-1,-1),(1,-1))],n)
def sdf(poly,q):
    """Signed distance of 2D points to a closed outline, negative inside."""
    A=np.asarray(poly,float);B=np.roll(A,-1,0);E=B-A;L=np.maximum((E**2).sum(1),1e-18);out=[]
    for c in np.array_split(np.asarray(q,float),max(1,len(q)*len(A)//2000000)):
        w=c[:,None]-A;t=np.clip((w*E).sum(2)/L,0,1);d=((w-t[...,None]*E)**2).sum(2).min(1)
        up=(A[:,1]<=c[:,None,1])!=(B[:,1]<=c[:,None,1]);x=A[:,0]+(c[:,None,1]-A[:,1])/np.where(E[:,1]==0,1,E[:,1])*E[:,0]
        out.append(np.sqrt(d)*np.where((up&(x>c[:,None,0])).sum(1)%2,-1,1))
    return np.concatenate(out)
def profile(outline,s=.012,cell=.006):
    """Smooth signed distance function of a silhouette (C2: sampled grid under a cubic B-spline)."""
    P=np.asarray(outline,float);lo=P.min(0)-.4;n=np.ceil((P.max(0)+.4-lo)/cell).astype(int)+4;ax=[lo[i]+cell*np.arange(n[i]) for i in(0,1)]
    G=sdf(P,np.stack(np.meshgrid(*ax,indexing='ij'),-1).reshape(-1,2)).reshape(n)
    k=np.arange(-int(4*s/cell),int(4*s/cell)+1);w=np.exp(-.5*(k*cell/s)**2);w/=w.sum();m=len(k)//2
    for a in(0,1):G=np.apply_along_axis(lambda v:np.convolve(np.pad(v,m,'reflect',reflect_type='odd'),w,'valid'),a,G)
    def f(x,z):
        u=np.clip((x-lo[0])/cell,1,n[0]-3.001);v=np.clip((z-lo[1])/cell,1,n[1]-3.001);i=u.astype(int);j=v.astype(int);r=0
        W=[((1-t)**3/6,(3*t**3-6*t*t+4)/6,(-3*t**3+3*t*t+3*t+1)/6,t**3/6) for t in(u-i,v-j)]
        for a in range(4):
            for b in range(4):r=r+W[0][a]*W[1][b]*G[i+a-1,j+b-1]
        return r
    return f
def grad(f,P,e=.0015):
    G=np.stack([f(P+d)-f(P-d) for d in np.eye(3)*e],1);return G/np.maximum(np.linalg.norm(G,axis=1,keepdims=True),1e-9)
def cast(f,P,d,far=2.,n=160):
    """First surface point from each P along d: positions, outward normals, hit mask."""
    P=np.atleast_2d(np.asarray(P,float));d=np.broadcast_to(np.asarray(d,float),P.shape);d=d/np.linalg.norm(d,axis=1,keepdims=True)
    n=max(24,min(n,int(24000/len(P))));T=np.linspace(0,far,n);v=f((P[:,None]+d[:,None]*T[None,:,None]).reshape(-1,3)).reshape(len(P),n)<0;ok=v.any(1);i=np.maximum(v.argmax(1),1);a,b=T[i-1].copy(),T[i].copy()
    for _ in range(17):m=(a+b)/2;neg=f(P+d*m[:,None])<0;b=np.where(neg,m,b);a=np.where(neg,a,m)
    S=P+d*b[:,None];return S,grad(f,S),ok
# view fields: outline fields for Body.ring()/line()/cut()
def side(poly,over=None):
    """Side view. over=y: keep measuring over the roof edge from there on, so outlines may run onto the roof."""
    return lambda p:sdf(poly,np.c_[p[:,0],p[:,2]+(0 if over is None else .85*np.maximum(over-p[:,1],0))])
def plan(poly,zmin=0):return lambda p:np.where(p[:,2]>zmin,sdf(poly,p[:,:2]),.5)
def ahead(poly,x0):return lambda p:np.where(p[:,0]>x0,sdf(poly,p[:,1:]),.5)
def behind(poly,x0):return lambda p:np.where(p[:,0]<x0,sdf(poly,p[:,1:]),.5)
def local(M,p):return (np.asarray(p)-M[:3,3])@M[:3,:3]
def facing(M,poly,depth=.15):
    def g(p):q=local(M,p);return np.where(q[:,2]>-depth,sdf(poly,q[:,:2]),.5)
    return g

# ---- sheets -------------------------------------------------------------------------------------------------
class Sheet:
    """Triangles with surface position V, normal N, lift H along N and the last field value d."""
    def __init__(s,V,N,F,H=None,d=None):s.V,s.N,s.F=V,N,F;s.H=np.zeros(len(V)) if H is None else H;s.d=np.zeros(len(V)) if d is None else d
    def pos(s):return s.V+s.N*s.H[:,None]
    def tidy(s):u,i=np.unique(s.F,return_inverse=True);return Sheet(s.V[u],s.N[u],i.reshape(-1,3),s.H[u],s.d[u])
    def cutat(s,level):
        """Split where d crosses level: (below, above)."""
        d=s.d-level;d=np.where(abs(d)<1e-7,1e-7,d);neg=d<0;c=neg[s.F].sum(1);M=s.F[(c==1)|(c==2)]
        if not len(M):return Sheet(s.V,s.N,s.F[c==3],s.H,s.d).tidy(),Sheet(s.V,s.N,s.F[c==0],s.H,s.d).tidy()
        lone=neg[M]==(neg[M].sum(1)==1)[:,None];k=lone.argmax(1);M=M[np.arange(len(M))[:,None],(k[:,None]+np.arange(3))%3];a,b,q=M.T
        E=np.sort(np.r_[np.c_[a,b],np.c_[a,q]],1);u,inv=np.unique(E,axis=0,return_inverse=True);inv=inv.reshape(-1)+len(s.V);t=(d[u[:,0]]/(d[u[:,0]]-d[u[:,1]]))[:,None]
        L=lambda v:v[u[:,0]]*(1-t if v.ndim>1 else 1-t[:,0])+v[u[:,1]]*(t if v.ndim>1 else t[:,0])
        n=L(s.N);n/=np.linalg.norm(n,axis=1,keepdims=True);V=np.r_[s.V,L(s.V)];N=np.r_[s.N,n];H=np.r_[s.H,L(s.H)];D=np.r_[s.d,np.full(len(u),level)]
        p,r=inv[:len(a)],inv[len(a):];one=np.c_[a,p,r];two=np.r_[np.c_[p,b,q],np.c_[p,q,r]];g=neg[a];g2=np.r_[g,g]
        return tuple(Sheet(V,N,np.r_[s.F[c==cc],one[m],two[mm]],H,D).tidy() for cc,m,mm in((3,g,~g2),(0,~g,g2)))
    def geometric(s,keep=None):
        """Bake the lift and shade from the geometry; vertices in keep hold the surface's own normal (soft blend)."""
        P=s.pos();_,w=np.unique(np.round(P*2e5).astype(np.int64),axis=0,return_inverse=True);w=w.reshape(-1)
        n=np.cross(P[s.F[:,1]]-P[s.F[:,0]],P[s.F[:,2]]-P[s.F[:,0]]);A=np.zeros((w.max()+1,3))
        for i in range(3):np.add.at(A,w[s.F[:,i]],n)
        N=A[w];N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
        if keep is not None:N[keep]=s.N[keep]
        return Sheet(P,N,s.F,None,s.d)
def join(*S):
    S=[s for s in S if s is not None and len(s.F)];o=np.cumsum([0]+[len(s.V) for s in S])
    return Sheet(*(np.concatenate([getattr(s,k) for s in S]) for k in'VN'),np.concatenate([s.F+a for s,a in zip(S,o)]),*(np.concatenate([getattr(s,k) for s in S]) for k in'Hd')) if S else None
def emit(name,s,mat,mirrored=False,wheel=False):
    """Sheet to object with its own normals; mirrored adds the other half (y<0)."""
    if s is None or not len(s.F):return None
    s=s.tidy();P,N,F=s.pos(),s.N,s.F
    if mirrored:n=len(P);P=np.r_[P,P*[1,-1,1]];N=np.r_[N,N*[1,-1,1]];F=np.r_[F,F[:,::-1]+n]
    me=bpy.data.meshes.new(name);me.from_pydata(P.tolist(),[],F.tolist());me.materials.append(bpy.data.materials[mat]);me.polygons.foreach_set('use_smooth',[True]*len(F))
    me.normals_split_custom_set_from_vertices(N.tolist());o=link(bpy.data.objects.new(name,me));o['wheel']=wheel;return o
def tris(A):A=np.asarray(A);q=np.stack([A[:-1,:-1],A[1:,:-1],A[1:,1:],A[:-1,1:]],-1).reshape(-1,4);return np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]
def orient(V,N,F):
    n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]);bad=(n*N[F].sum(1)).sum(1)<0;F=F.copy();F[bad]=F[bad][:,::-1];return F
def spaced(a,b,step):return np.linspace(a,b,max(2,int(round((b-a)/step))+1))
def shell(f,lo,hi,zc,a,step=.022,half=True,xs=None):
    """Mesh f<0 by shooting a box lattice at a spine (y=0, z=zc, a=(rear,front) short of the box ends). half: only y>=0."""
    xs=spaced(lo[0],hi[0],step) if xs is None else np.asarray(xs);ys=spaced(0 if half else lo[1],hi[1],step);zs=spaced(lo[2],hi[2],step);n=(len(xs),len(ys),len(zs))
    B=np.zeros(n,bool);B[0]=B[-1]=B[:,-1]=B[:,:,0]=B[:,:,-1]=True
    if not half:B[:,0]=True
    I=np.nonzero(B);idx=np.full(n,-1);idx[I]=np.arange(len(I[0]));P=np.c_[xs[I[0]],ys[I[1]],zs[I[2]]]
    Q=np.c_[np.clip(P[:,0],lo[0]+a[0],hi[0]-a[1]),np.zeros(len(P)),np.zeros(len(P))];Q[:,2]=zc(Q[:,0]) if callable(zc) else zc
    if (f(Q)>=0).any():print('WARNING: spine leaves the body')
    t0,t1=np.zeros(len(P)),np.ones(len(P))
    for _ in range(22):m=(t0+t1)/2;neg=f(Q+(P-Q)*m[:,None])<0;t0=np.where(neg,m,t0);t1=np.where(neg,t1,m)
    V=Q+(P-Q)*t1[:,None];N=grad(f,V);F=np.concatenate([tris(A) for A in([idx[0],idx[-1],idx[:,-1],idx[:,:,0],idx[:,:,-1]]+([] if half else [idx[:,0]]))])
    return Sheet(V,N,orient(V,N,F))
def skirt(name,s,level,steps,mats,mirrored=True,wheel=False):
    """Walls from a sheet's cut edge (where d==level). steps: functions moving the edge points; one material per step."""
    P=s.pos();on=abs(s.d-level)<1e-9;E=np.concatenate([s.F[:,[0,1]],s.F[:,[1,2]],s.F[:,[2,0]]]);E=E[on[E].all(1)]
    k=np.sort(E,1);_,i,c=np.unique(k,axis=0,return_index=True,return_counts=True);E=E[i[c==1]]
    rows=[P]+[g(P) for g in steps];n=len(P)
    for a,b,m in zip(rows,rows[1:],mats):
        V=np.r_[a,b];F=np.r_[np.c_[E[:,1],E[:,0],E[:,0]+n],np.c_[E[:,1],E[:,0]+n,E[:,1]+n]];q=Sheet(V,np.zeros_like(V),F).tidy();emit(name,q.geometric(),m,mirrored,wheel)

class Body:
    """Half a car's skin (y>=0). skin maps material -> Sheet; finished bands go to extra."""
    def __init__(s,f,sheet,mat='paint'):s.f=f;s.skin={mat:sheet};s.extra=[]
    def split(s,field,mat,on='paint'):
        """Give the inside of field another material (None removes it)."""
        q=s.skin[on];q.d=field(q.V);a,b=q.cutat(0);s.skin[on]=b
        if mat:s.skin[mat]=join(s.skin.get(mat),a)
        return a
    def ring(s,field,stops,mats,inside=None,on='paint',rest=True):
        """Bands around an outline. stops: (field value, lift) ascending; mats: material per band; inside: material,
        'same' (keep) or None (remove). Returns the innermost band for skirt()."""
        q=s.skin.get(on)
        if q is None:return
        q.d=field(q.V);fs,hs=np.array(stops,float).T;a,q=q.cutat(fs[0]);a.H=a.H+hs[0];first=None;i=0
        while i<len(mats):
            j=i;g=[]
            while j<len(mats) and mats[j]==mats[i]:b,q=q.cutat(fs[j+1]);g.append(b);j+=1
            b=join(*g)
            if b is not None:
                b.H=b.H+np.interp(b.d,fs,hs);b=b.geometric(abs(b.d-fs[-1])<1e-6 if mats[i]==on and abs(hs[-1])<1e-6 else None)
                s.extra.append((b,mats[i]));first=first or b
            i=j
        if inside=='same':q=join(q,a)
        elif inside:s.skin[inside]=join(s.skin.get(inside),a)
        s.skin[on]=q;return first
    def line(s,field,w=.0021,deep=.005,on=('paint',),mat='gap'):
        """Shut line along an outline."""
        for m in on:s.ring(field,((-w,0),(0,-deep),(w,0)),(mat,mat),'same',m)
    def window(s,poly_field,rubber=.012,chrome=.007,deep=.006,glass='glass',on='paint'):
        """Inset pane, rubber channel and (chrome>0) bright surround just outside the outline."""
        st=[(-rubber,-deep),(-rubber*.65,.0008),(-rubber*.2,.0022)];m=['trim']*2
        if chrome:st+=[(0,.0012),(chrome*.2,.0040),(chrome*.75,.0040),(chrome,0)];m+=['trim']+['chrome']*3
        else:st+=[(.0015,0)];m+=['trim']
        s.ring(poly_field,st,m,glass,on)
    def arch(s,x,z,R,yin,floor,lip=.004,wide=.02,mats=('paint','under'),roll=.016,squash=1.):
        """Wheel opening: circle in side view with a rolled lip, return flange and closed dark well."""
        g=lambda p:np.where(p[:,1]>yin,np.hypot(p[:,0]-x,(p[:,2]-z)*squash)-R,.5)
        for m in list(s.skin):
            if m=='under':s.split(g,None,m)
        for i,(q,m) in enumerate(s.extra):
            q.d=g(q.V)
            if (q.d<0).any():s.extra[i]=(q.cutat(0)[1],m)
        for m in list(s.skin):
            if m not in('paint','trim','paint2'):continue
            b=s.ring(g,((0,lip*.6),(wide*.12,lip),(wide*.35,lip*.8),(wide*.7,lip*.2),(wide,0)),(m,)*4,None,m)
            if b is None or not len(b.F):continue
            out=lambda p,k:np.c_[x+(p[:,0]-x)*(1+k/R),p[:,1],z+(p[:,2]-z)*(1+k/R)]
            def well(p):q=out(p,.012);q[:,1]=yin;return q
            skirt('arch',b,0,[lambda p:p+[0,-roll,0],lambda p:out(p,.012)+[0,-roll,0],well,lambda p:np.c_[np.full(len(p),x),np.full(len(p),yin),np.full(len(p),floor)]],[m,mats[1],mats[1],mats[1]])
    def done(s):
        for m,q in s.skin.items():
            o=emit('skin '+m,q,m,True)
            if m=='under' and o:modifier(o,'DECIMATE',ratio=.35);apply(o)
        for q,m in s.extra:emit('band '+m,q,m,True)
def liner(f,cage,cuts,mat='cabin',inset=.016,step=.085,x=(-9,9)):
    """Dark inner skin, facing the cabin, open where the windows are."""
    g=lambda p:f(p)+inset;s=shell(g,*cage,step=step)
    for c in list(cuts)+[lambda p:np.maximum(x[0]-p[:,0],p[:,0]-x[1])*1.]:
        s.d=c(s.V) if c is not None else s.d
        a,b=s.cutat(0);s=b if c in cuts else a
    s.N=-s.N;s.F=s.F[:,::-1];return emit('liner',s,mat,True)

# ---- parts --------------------------------------------------------------------------------------------------
def pose(p,out,up=(0,0,1)):
    c=np.array(out,float);c/=np.linalg.norm(c);a=np.cross(up,c);a/=np.linalg.norm(a);M=np.eye(4);M[:3,0]=a;M[:3,1]=np.cross(c,a);M[:3,2]=c;M[:3,3]=p;return M
def at(M,q):return np.asarray(q,float)@M[:3,:3].T+M[:3,3]
def mir(o,mat=None):
    """Copy of an object on the other side of the car."""
    if o is None:return None
    apply(o);me=o.data;V=[(v.co.x,-v.co.y,v.co.z) for v in me.vertices];n=np.empty(len(me.loops)*3,np.float32);me.corner_normals.foreach_get('vector',n);n=n.reshape(-1,3)*[1,-1,1]
    q=bpy.data.meshes.new(o.name+' R');q.from_pydata(V,[],[tuple(p.vertices)[::-1] for p in me.polygons]);q.polygons.foreach_set('use_smooth',[True]*len(q.polygons))
    order=np.concatenate([np.array(p.loop_indices)[::-1] for p in me.polygons]);q.normals_split_custom_set(n[order].tolist())
    q.materials.append(bpy.data.materials[mat] if mat else me.materials[0]);r=link(bpy.data.objects.new(q.name,q));r['wheel']=False;return r
def pair(*objs):
    for o in objs:mir(o)
def patch(name,fn,us,vs,mat,out=None,clip=None,wheel=False,thick=0):
    """Surface fn(u,v)->(n,3) over a grid; out: reference direction or point-wise function; clip: field of (u,v) kept <0."""
    U,W=np.meshgrid(us,vs,indexing='ij');u,v=U.ravel(),W.ravel();e=1e-4;V=fn(u,v);N=np.cross(fn(u+e,v)-fn(u-e,v),fn(u,v+e)-fn(u,v-e));N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
    if out is not None:N=np.where(((N*(out(V) if callable(out) else np.asarray(out,float))).sum(1)<0)[:,None],-N,N)
    s=Sheet(V,N,orient(V,N,tris(np.arange(len(u)).reshape(U.shape))))
    if clip is not None:s.d=clip(np.c_[u,v]);s,_=s.cutat(0)
    o=emit(name,s,mat,False,wheel)
    if thick:skirt(name+' edge',s,0,[lambda p:p-np.asarray(thick)],[mat],False,wheel)
    return o
def pad(name,M,outline,h,mat,edge=.5,flute=None,f=None,step=None,sink=0,wheel=False):
    """Domed plate over an outline in frame M: lenses, handles, badges. edge: share of the half width that is rounded.
    flute=(period,amplitude,axis): moulded ribs. f: lay it on that body's surface. sink: depth of the side wall."""
    P=np.asarray(outline,float);lo,hi=P.min(0)-.001,P.max(0)+.001;r=min(hi-lo)/2*edge;step=step or min(hi-lo)/10;su=min(step,flute[0]/6) if flute and flute[2]==0 else step;sv=min(step,flute[0]/6) if flute and flute[2]==1 else step
    a,b=(g.ravel() for g in np.meshgrid(spaced(lo[0],hi[0],su),spaced(lo[1],hi[1],sv),indexing='ij'));n=(len(spaced(lo[0],hi[0],su)),-1)
    def hgt(q):
        e=np.clip(-sdf(P,q)/r,0,1);z=h*np.sqrt(np.maximum(1-(1-e)**2,1e-6))
        return z+flute[1]*np.cos(q[:,flute[2]]*2*np.pi/flute[0])*np.minimum(e*3,1) if flute else z
    q=np.c_[a,b];e=min(su,sv)*.3;z=hgt(q);ga,gb=(hgt(q+[e,0])-hgt(q-[e,0]))/2/e,(hgt(q+[0,e])-hgt(q-[0,e]))/2/e
    if f is None:V=at(M,np.c_[q,z]);N=np.c_[-ga,-gb,np.ones(len(q))]@M[:3,:3].T
    else:
        S,Ns,_=cast(f,at(M,np.c_[q,np.full(len(q),.12)]),-M[:3,2],.4);V=S+Ns*z[:,None];N=Ns-ga[:,None]*M[:3,0]-gb[:,None]*M[:3,1]
    N/=np.linalg.norm(N,axis=1,keepdims=True);s=Sheet(V,N,orient(V,N,tris(np.arange(len(q)).reshape(n))));s.d=sdf(P,q);s,_=s.cutat(0);o=emit(name,s,mat,False,wheel)
    if sink:skirt(name+' wall',s,0,[lambda p:p-M[:3,2]*sink],[mat],False,wheel);w=bpy.context.scene.collection.objects[-1];o=fuse([o,w])
    return o
def fuse(objs):
    """Join objects of one material, keeping their normals."""
    objs=[o for o in objs if o];V=[];F=[];N=[];k=0
    for o in objs:
        me=o.data;V+=[tuple(o.matrix_world@v.co) for v in me.vertices];F+=[tuple(i+k for i in p.vertices) for p in me.polygons];n=np.empty(len(me.loops)*3,np.float32);me.corner_normals.foreach_get('vector',n);N.append(n.reshape(-1,3));k=len(V)
    me=bpy.data.meshes.new(objs[0].name);me.from_pydata(V,[],F);me.materials.append(objs[0].data.materials[0]);me.polygons.foreach_set('use_smooth',[True]*len(F));me.normals_split_custom_set(np.concatenate(N).tolist())
    q=link(bpy.data.objects.new(me.name,me));q['wheel']=bool(objs[0].get('wheel'))
    for o in objs:bpy.data.objects.remove(o)
    return q
def spin(name,prof,M,mat,n=36,wheel=False,squash=(1,1),angle=30):
    """Revolve [(radius, out), ...] around frame M's outward axis."""
    P=np.array(prof,float);t=np.linspace(0,2*np.pi,n,endpoint=False);V=np.concatenate([at(M,np.c_[r*np.cos(t)*squash[0],r*np.sin(t)*squash[1],np.full(n,h)]) for r,h in P])
    F=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(P)-1) for i in range(n)]
    o=mesh(name,V,F,mat,True,wheel);b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=b.verts,dist=2e-5);b.to_mesh(o.data);b.free()
    me=o.data;me.update();c=np.array([p.center for p in me.polygons]);nn=np.array([p.normal for p in me.polygons])
    if len(P)>2 and np.sum(P[:-1,0]*P[1:,1]-P[1:,0]*P[:-1,1])<0 or len(P)==2 and (nn@M[:3,2]).sum()<0:me.flip_normals()
    return sharpen(o,angle)
def dome(w,h,n=7,k=1.):
    """Half-round strip section (across, out)."""
    t=np.linspace(0,np.pi,n);return np.c_[-w/2*np.cos(t),h*np.sin(t)**k]
def round_(w,h=None,n=12):t=np.linspace(0,2*np.pi,n,endpoint=False);return np.c_[-w/2*np.cos(t),(h or w)/2*np.sin(t)]
def sweep(name,P,Nr,sec,mat,closed=False,ends=2,wheel=False,scale=None,angle=40):
    """Section (across, out) swept along points P with outward normals Nr. ends: rings that round off each tip."""
    P=np.asarray(P,float);Nr=np.broadcast_to(np.asarray(Nr,float),P.shape);n=len(P);T=np.roll(P,-1,0)-np.roll(P,1,0)
    if not closed:T[0]=P[1]-P[0];T[-1]=P[-1]-P[-2]
    T/=np.linalg.norm(T,axis=1,keepdims=True);S=np.cross(Nr,T);S/=np.linalg.norm(S,axis=1,keepdims=True);O=np.cross(T,S);k=np.ones(n) if scale is None else np.asarray(scale,float);sec=np.asarray(sec,float);m=len(sec)
    if ends and not closed:
        r=abs(sec).max();L=[];K=[]
        for i,sg in((0,-1),(-1,1)):
            for j in range(1,ends+1):a=j/ends*np.pi/2*.93;L.append((P[i]+T[i]*sg*r*k[i]*np.sin(a),S[i],O[i]));K.append(k[i]*np.cos(a))
        q=[(p,s,o) for p,s,o in zip(P,S,O)];q=L[:ends][::-1]+q+L[ends:];k=np.r_[K[:ends][::-1],k,K[ends:]];P,S,O=(np.array(v) for v in zip(*q));n=len(P)
    V=(P[:,None]+S[:,None]*sec[None,:,:1]*k[:,None,None]+O[:,None]*sec[None,:,1:]*k[:,None,None]).reshape(-1,3)
    F=[(i*m+j,i*m+(j+1)%m,(i+1)%n*m+(j+1)%m,(i+1)%n*m+j) for i in range(n if closed else n-1) for j in range(m)]
    if not closed:F+=[tuple(range(m))[::-1],tuple((n-1)*m+j for j in range(m))]
    o=mesh(name,V,F,mat,True,wheel);b=bmesh.new();b.from_mesh(o.data);bmesh.ops.recalc_face_normals(b,faces=b.faces);b.to_mesh(o.data);b.free();return sharpen(o,angle)
def dense(pts,step):
    P=np.asarray(pts,float);R=[P[:1]]
    for a,b in zip(P,P[1:]):n=max(1,int(np.linalg.norm(b-a)/step));R.append(a+(b-a)*np.linspace(0,1,n+1)[1:,None])
    return np.vstack(R)
def rail(name,f,pts,d,sec,mat,lift=0,step=.025,both=True,far=2.,smooth=False,**kw):
    """Strip laid on a body: pts are cast along d onto f."""
    S,N,ok=cast(f,dense(spline(pts,8,False) if smooth else pts,step),d,far);o=sweep(name,(S+N*lift)[ok],N[ok],sec,mat,**kw)
    if both:mir(o)
    return o
def rim(name,M,outline,sec,mat,f=None,lift=0,wheel=False):
    """Closed strip along an outline in frame M, optionally laid on body f."""
    P=np.asarray(outline,float)
    if f is None:return sweep(name,at(M,np.c_[P,np.full(len(P),lift)]),M[:3,2],sec,mat,True,wheel=wheel)
    S,N,_=cast(f,at(M,np.c_[P,np.full(len(P),.12)]),-M[:3,2],.4);return sweep(name,S+N*lift,N,sec,mat,True)
def girdle(f,z,phi,c=0.,n=60,off=0.,r=3.):
    """Points around a body at height z (number or function of the angle) seen from (c,0): positions and level normals."""
    t=np.linspace(*phi,n);d=np.c_[np.cos(t),np.sin(t),np.zeros(n)];zz=z(t) if callable(z) else np.full(n,z);P=np.c_[c+r*np.cos(t),r*np.sin(t),zz]
    S,N,_=cast(f,P,-d,r,400);N[:,2]=0;N/=np.linalg.norm(N,axis=1,keepdims=True);return S+N*off,N
def blob(name,M,size,mat,p=1.,n=(20,12),wheel=False):
    """Superellipsoid with half axes size in frame M; p<1 squares it off."""
    s=lambda v,q=p:np.sign(v)*abs(v)**q;u=np.linspace(0,2*np.pi,n[0],endpoint=False);v=np.linspace(-np.pi/2,np.pi/2,n[1]);V=np.concatenate([at(M,np.c_[size[0]*s(np.cos(b))*s(np.cos(u)),size[1]*s(np.cos(b))*s(np.sin(u)),np.full(n[0],size[2]*s(np.sin(b)))]) for b in v])
    F=[(j*n[0]+i,j*n[0]+(i+1)%n[0],(j+1)*n[0]+(i+1)%n[0],(j+1)*n[0]+i) for j in range(n[1]-1) for i in range(n[0])];o=mesh(name,V,F,mat,True,wheel)
    b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=b.verts,dist=1e-5);b.to_mesh(o.data);b.free();return o
SOLIDS={}
def piping(o,M,outline,mat='cream',r=.004):
    """Welt laid on the outer face of a solid() made in frame M."""
    S,N,_=cast(SOLIDS[o.name],np.c_[outline,np.full(len(outline),.3)],(0,0,-1),.6);return sweep('piping',at(M,S+N*r*.3),N@M[:3,:3].T,round_(r*2,n=6),mat,True)
def solid(name,M,size,k,mat,pleat=None,step=None,shape=None,wheel=False):
    """Soft block (cushions, housings) of full size (right, up, out) in frame M, edges blended by k. pleat=(period,depth,axis)
    presses channels into it; shape(q) adds to its field."""
    w=np.array(size)/2
    def f(q):
        g=smax(smax(abs(q[:,0])-w[0],abs(q[:,1])-w[1],k),abs(q[:,2])-w[2],k)
        if pleat:g=g+pleat[1]*(1-abs(np.sin(np.pi*q[:,pleat[2]]/pleat[0]))**.5)*np.clip(1-abs(q[:,1-pleat[2]])/w[1-pleat[2]]*1.0,0,.4)/.4
        return g+shape(q) if shape else g
    e=max(k,.01);s=shell(f,-w-e,w+e,0,(w[0]*.9+e,w[0]*.9+e),step or min(size)/6,False);s.V=at(M,s.V);s.N=s.N@M[:3,:3].T;o=emit(name,s,mat,False,wheel);SOLIDS[o.name]=f;return o
def lettering(name,body,M,size,mat,depth=.0015,shear=0.,font=None):
    c=bpy.data.curves.new(name,'FONT');c.body=body;c.size=size;c.align_x='CENTER';c.align_y='CENTER';c.extrude=depth;c.resolution_u=3;c.shear=shear;o=link(bpy.data.objects.new(name,c));o.matrix_world=Matrix(M.tolist())
    bpy.context.view_layer.update();me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));me.transform(o.matrix_world);bpy.data.objects.remove(o)
    me.materials.clear();me.materials.append(bpy.data.materials[mat]);q=link(bpy.data.objects.new(name,me));q['wheel']=False;return q

# ---- shared furniture ---------------------------------------------------------------------------------------
AXLE=pose((0,0,0),(0,1,0))   # wheel frame: outward +Y
def seat(x,y,z,w=.46,mat='seat',lean=14,h=.50,pleat=(.055,.007,0),depth=.46,welt=None):
    """Front seat facing +X with its cushion's underside at z."""
    M=pose((x+.02,y,z+.075),(.10,0,1),(-1,0,0));o=solid('cushion',M,(w,depth,.15),.055,mat,pleat,.042)
    if welt:piping(o,M,rrect(w-.062,depth-.062,.075,n=8),welt)
    a=math.radians(lean);M=pose((x-depth/2-.03-math.sin(a)*h*.42,y,z+.10+h*.5),(math.cos(a),0,math.sin(a)*1.),(0,0,1));o=solid('squab',M,(w*.96,h,.12),.05,mat,pleat,.042)
    if welt:piping(o,M,rrect(w*.96-.062,h-.062,.08,n=8),welt)
    tube('seat frame',[(x+.18,y-.15,z-.06),(x+.18,y-.15,z+.02),(x-.2,y-.15,z+.02),(x-.2,y-.15,z-.06)],.009,'iron',6);tube('seat frame',[(x+.18,y+.15,z-.06),(x+.18,y+.15,z+.02),(x-.2,y+.15,z+.02),(x-.2,y+.15,z-.06)],.009,'iron',6)
def steering(p,tilt=24,r=.19,spokes=(90,210,330),mat='trim',rimr=.010,hub='trim',spoke='steel',ring=None,length=.36):
    """Wheel at p facing the driver (towards -X, tilted up by tilt degrees) with its column."""
    a=math.radians(tilt);M=pose(p,(-math.cos(a),0,math.sin(a)));t=np.linspace(0,2*np.pi,48,endpoint=False)
    sweep('rim',at(M,np.c_[r*np.cos(t),r*np.sin(t),np.zeros(48)]),M[:3,2],round_(rimr*2,n=10),mat,True)
    for s in spokes:
        s=math.radians(s);d=np.array([math.cos(s),math.sin(s),0]);sweep('spoke',at(M,np.array([d*.03-[0,0,.03],d*r*.5-[0,0,.022],d*(r-.002)])),M[:3,2],round_(.02,.006,8),spoke)
    if ring:sweep('horn ring',at(M,np.c_[ring*np.cos(t),ring*np.sin(t),np.full(48,-.014)]),M[:3,2],round_(.007,n=8),'chrome',True)
    spin('boss',[(0,-.006),(.022,-.008),(.032,-.016),(.036,-.03),(.03,-.05)],M,hub,24);tube('column',[at(M,(0,0,-.03)),at(M,(0,0,-length))],.017,'trim',10)
def wiper(f,base,tip,d,blade=.3,ang=None,lift=.012,both=False):
    """Arm from base to tip (cast along d onto the glass) with a blade centred on the tip along direction ang."""
    S,N,_=cast(f,np.array([base,tip],float),d);arm=S+N*np.array([[lift*1.6],[lift*1.5]]);mid=(arm[0]*.55+arm[1]*.45);mS,mN,_=cast(f,mid[None]+N[:1]*.25,-N[0],.6);mid=mS[0]+mN[0]*lift*1.9
    spin('spindle',[(0,.022),(.009,.02),(.012,.012),(.013,0)],pose(S[0],N[0],(0,1,.01)),'trim',16);o=[tube('wiper arm',[arm[0],mid,arm[1]],.0038,'steel',8)]
    u=np.array(ang,float);u/=np.linalg.norm(u);pts=np.asarray(tip,float)+np.outer(np.linspace(-.5,.5,15)*blade,u);Q,Nq,_=cast(f,pts,d);sweep('blade',Q+Nq*.004,Nq,[(-.003,-.002),(.003,-.002),(.0045,.007),(0,.010),(-.0045,.007)],'trim');sweep('bridge',(Q+Nq*.014)[2:-2],Nq[2:-2],round_(.006,.004,6),'steel')
def headlamp(M,r,mat='head',bezel=.018,deep=.02,bulge=.018,flute=(.0105,.0011,0),wall=.03):
    """Round lamp: chrome bezel, shadow gap, bright reflector ring, fluted domed lens."""
    a=spin('bezel',[(r+bezel*.55,-wall),(r+bezel*.95,-.004),(r+bezel,.004),(r+bezel*.8,.012),(r+bezel*.45,.0155),(r+bezel*.12,.012),(r,.004),(r-.002,-.008)],M,'chrome',56)
    b=spin('lamp seal',[(r+.001,-.009),(r-.004,-.004),(r-.007,-.003),(r-.0085,-.008)],M,'gap',40);N=M.copy();N[:3,3]=at(M,(0,0,-.004))
    c=pad('lens',N,ellipse(r-.006,n=48),bulge,'reflector',1.,flute,step=.0135);g=N.copy();g[:3,3]=at(N,(0,0,bulge*.76));e=pad('beam',g,ellipse(r*.64,n=36),bulge*.34,mat,1.,flute,step=.0125);d=rim('lens ring',N,ellipse(r-.012,n=48),dome(.004,.0022,5),'chrome',None,.006);return a,b,c,d,e
def disc(name,rfn,r0,r1,mat,holes=(),nr=16,nt=96,thick=.006):
    """Wheel disc: height rfn(r) out along +Y, with outline holes given in wheel (right,up) coordinates."""
    clip=None
    if len(holes):
        def clip(q):p=np.c_[q[:,0]*np.cos(q[:,1]),q[:,0]*np.sin(q[:,1])];return -np.min([sdf(h,p) for h in holes],0)
    return patch(name,lambda r,t:at(AXLE,np.c_[r*np.cos(t),r*np.sin(t),rfn(r)]),np.linspace(r0,r1,nr),np.linspace(0,2*np.pi,nt+1),mat,(0,1,0),clip,True,(0,thick,0) if clip else 0)
def bolts(n,r,h,size=.009,mat='steel',phase=0):
    for i in range(n):
        a=2*math.pi*(i+phase)/n;M=AXLE.copy();M[:3,3]=at(AXLE,(r*math.cos(a),r*math.sin(a),h));spin('washer',[(0,.0035),(size*1.35,.0035),(size*1.45,0)],M,mat,16,True);spin('nut',[(0,.013),(size*.65,.013),(size*.95,.010),(size,.002)],M,mat,6,True,angle=20)
def census():
    """Print the heaviest objects (triangles)."""
    c={}
    for o in bpy.context.scene.objects:
        if o.type=='MESH':k=o.name.split('.')[0]+(' W' if o.get('wheel') else '');c[k]=c.get(k,0)+sum(len(p.vertices)-2 for p in o.data.polygons)
    print('TRIS',sum(c.values()),sorted(c.items(),key=lambda t:-t[1])[:34])
