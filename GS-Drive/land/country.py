"""The countryside's buildings and roadside furniture, one small function per model like town/assets.py.

  blender -b --factory-startup --python land/country.py                      everything -> dist/assets/country.json + country.bin
  blender -b --factory-startup --python land/country.py -- casale_a,stop     only these, rendered near and far to land/build/
  (a third word picks views: 0 front quarter, 1 rear quarter, 2 close, 3 side, 4 far version, 5 baked shade)

Origin on the ground, front towards +Y, foundations 2.5 m deep. A model is built from Blender objects named by surface and
from loose soups (SOUPS): tiles, pictures, leaves. solid() and post() note what a car hits, wire() where cables hang.
assets.FINE is False while the distant version is built; near() asks for it.
"""
import json,random,sys,zlib
from pathlib import Path
LAND=Path(__file__).resolve().parent;sys.path.insert(0,str(LAND.parent/'town'))
import assets,kit
from assets import *
OUT,BUILD=LAND.parent/'dist'/'assets',LAND/'build'

# ---- surfaces of the country, next to the town's own ----
MORE={
 'rubble':('e0cba6',.92,0,'ashlar',''),'rubble grey':('cdc5b6',.92,0,'ashlar',''),'ashlar':('d8c9ab',.9,0,'ashlar',''),'peel':('ecd3a4',.9,0,'peeling',''),'cream wall':('efd6a4',.9,0,'plaster',''),'white wall':('ece4d2',.9,0,'plaster',''),
 'pier':('c4a679',.92,0,'travertine',''),'pier grey':('a8987c',.92,0,'travertine',''),'fieldstone':('cdbfa3',.95,0,'plaster',''),'fieldstone grey':('aaa294',.95,0,'plaster',''),'ochre wall':('dfae62',.9,0,'plaster',''),'rose wall':('d3956a',.9,0,'plaster',''),'old plaster':('d8b98c',.9,0,'plaster',''),'mattoni':('e4d4c6',.92,0,'brick',''),'reveal':('9b8f7a',.95,0,'plaster',''),'grey stone':('b3ab9b',.88,0,'travertine',''),'warm stone':('d2c1a0',.88,0,'travertine',''),'clay':('b0603d',.9,0,'plain',''),'mortar':('5e3d2d',.95,0,'plain',''),
 'grey wood':('9a8f80',.85,0,'planks',''),'log':('8a6a49',.9,0,'plain',''),'log end':('c49a68',.85,0,'plain',''),'hay':('cbae72',1,0,'fabric',''),'hay dark':('8f733f',1,0,'fabric',''),
 'concrete':('bdb7aa',.9,0,'plaster',''),'galvanised':('9da2a2',.5,.7,'plain',''),'rust':('74412a',.9,.15,'plain',''),'plate back':('9c9f9d',.55,.5,'plain',''),'grape':('c57fe0',.42,0,'cobbles',''),'drywall':('dfe3ea',.95,0,'ashlar',''),'enamel red':('a8261f',.28,0,'plain',''),'enamel cream':('eadfc0',.3,0,'plain',''),
 'glazed':('9db3ae',.08,0,'plain','window'),'tar':('26241f',.85,0,'plain',''),'gravel':('fff2de',1,0,'cobbles','')}
SURFACES.update(MORE);TOWN.update({k:(linear(c_),r,m,LAYER[y],KINDS.index(kind)) for k,(c_,r,m,y,kind) in MORE.items()})
DENSE={'rubble':1.5,'rubble grey':1.5,'hay':.5,'hay dark':.5,'drywall':2.4,'gravel':3,'grape':5}   # smaller stones in farm walls, cobbles as small as gravel and grapes
ROW=list(TOWN);TABLE=np.array([(*c_,r,m,y,k) for c_,r,m,y,k in TOWN.values()],float);RATE=np.array([DENSE.get(k,1)/TILE[TOWN[k][3]] for k in ROW]);PLANKS,WALLS_=LAYER['planks'],[LAYER[k] for k in('ashlar','plaster','peeling','brick','travertine')]
SOUPS,SOLID,POSTS,WIRES=[],[],[],[];Q=random.Random(1)
near=lambda:assets.FINE
sign=lambda k:((k%4)/4+.004,k//4/4+.004,(k%4+1)/4-.004,(k//4+1)/4-.004)
def solid(x0,x1,y0,y1,top,bottom=-2.5):
    P=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)];near() and SOLID.extend([*p,*q,bottom,top] for p,q in zip(P,P[1:]+P[:1]))
def post(x,y,r,top):near() and POSTS.append([x,y,r,top])
def wire(*p):near() and WIRES.append(list(p))

# ---- small pieces ----
def b(size,at,mat,r=0,tone=1):o=box('b',size,at,mat,r if near() else 0,1,False);o['tone']=tone;return o
def card(w,h,at,mat,tone=1):x,y,z=at;o=mesh('card',[(x-w/2,y,z-h/2),(x+w/2,y,z-h/2),(x+w/2,y,z+h/2),(x-w/2,y,z+h/2)],[(1,0,3,2)],mat,False);o['tone']=tone;return o   # one face towards +Y
def pose(o,at,rx=0,ry=0,rz=0):o.matrix_world=Matrix.Translation(at)@Matrix.Rotation(rz,4,'Z')@Matrix.Rotation(ry,4,'Y')@Matrix.Rotation(rx,4,'X');return o
def beam(p,q,w,h,mat,r=0,tone=1):
    """Squared timber or stone from p to q, w wide and h high."""
    p,q=Vector(p),Vector(q);x=(q-p).normalized();y=Vector((0,0,1)).cross(x);y=y.normalized() if y.length>1e-4 else Vector((0,1,0));o=b(((q-p).length,w,h),(0,0,0),mat,r,tone);o.matrix_world=Matrix.Translation((p+q)/2)@Matrix((x,y,x.cross(y))).transposed().to_4x4();return o
def prism(outline,lo,hi,axis,mat,tone=1):
    """Extrude an outline along x (outline in y,z), y (x,z) or z (x,y)."""
    at={'x':lambda u,v,w:(w,u,v),'y':lambda u,v,w:(u,w,v),'z':lambda u,v,w:(u,v,w)}[axis];n=len(outline);o=mesh('p',[at(*p,lo) for p in outline]+[at(*p,hi) for p in outline],[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)],mat,False)
    m=bmesh.new();m.from_mesh(o.data);bmesh.ops.recalc_face_normals(m,faces=m.faces);m.to_mesh(o.data);m.free();o['tone']=tone;return o
def put(fn,at=(0,0,0),yaw=0,size=1):
    """Run a piece in its own frame, then move all it made, soups included."""
    old,k=set(bpy.data.objects),len(SOUPS);keep(fn());m=Matrix.Translation(at)@Matrix.Rotation(yaw,4,'Z')@Matrix.Scale(size,4);R=np.array(m)
    for o in bpy.data.objects:
        if o not in old:o.matrix_world=m@o.matrix_world
    for s in SOUPS[k:]:s['p']=s['p']@R[:3,:3].T+R[:3,3];s['n']=s['n']@R[:3,:3].T/size
def keep(v):
    """Soups returned by the town's own pieces join ours; distant leaves are thinned."""
    if isinstance(v,dict):SOUPS.append(v if near() else assets.sparse(v))
    elif isinstance(v,(list,tuple)):[keep(q) for q in v]
def stones(r,z,y0,y1,mat='warm stone',thick=.3,a0=0,a1=PI,n=11,x=0,proud=.0):
    """Ring of wedge stones around an arch of radius r springing at height z."""
    n=n if near() else 4 if r<.6 else 6 if r<3 else 10
    for i in range(n):
        p,q=a0+(a1-a0)*i/n,a0+(a1-a0)*(i+1)/n;g=.012/r if near() else 0;k=thick*(1.12 if near() and i%2 else 1);prism([(x+R*math.cos(a),z+R*math.sin(a)) for R,a in((r,p+g),(r+k,p+g),(r+k,q-g),(r,q-g))],y0,y1+(proud if i%2 else 0),'y',mat,Q.uniform(.82,1.08))
def quoins(x,y,z0,z1,sx,sy,mat='warm stone',h=.42):
    """Dressed stones up a corner, long and short in turn."""
    if not near():return
    n=round((z1-z0)/h);h=(z1-z0)/n
    for i in range(n):a,d=(.62,.34) if i%2 else (.34,.62);a*=Q.uniform(.9,1.15);d*=Q.uniform(.9,1.1);b((a,d,h-.02),(x+sx*(.035-a/2),y+sy*(.035-d/2),z0+(i+.5)*h),mat,0,Q.uniform(.80,1.08))

# ---- walls with openings ----
YAW={'f':0,'k':PI,'r':-PI/2,'l':PI/2}   # front +Y, back, right +X, left
def cutout(o,shapes,mat='reveal'):
    """Take shapes (outline x,z / depth range / place / yaw) out of a block in one go."""
    if not shapes:return o
    V,F=[],[]
    for outline,y0,y1,at,yaw in shapes:
        c_=prism(outline,y0,y1,'y',mat);m=Matrix.Translation(at)@Matrix.Rotation(yaw,4,'Z');k=len(V);V+=[m@v.co for v in c_.data.vertices];F+=[tuple(i+k for i in p.vertices) for p in c_.data.polygons];bpy.data.objects.remove(c_)
    c_=mesh('cut',V,F,mat,False);m=modifier(o,'BOOLEAN',object=c_,operation='DIFFERENCE',solver='EXACT');m.material_mode='TRANSFER';apply(o);bpy.data.objects.remove(c_);o.data.polygons.foreach_set('use_smooth',[False]*len(o.data.polygons));return o
def dado(o,z,mat):
    """Below height z the wall is of another masonry."""
    o.data.materials.append(bpy.data.materials[mat]);k=len(o.data.materials)-1;m=bmesh.new();m.from_mesh(o.data);bmesh.ops.bisect_plane(m,geom=m.verts[:]+m.edges[:]+m.faces[:],plane_co=(0,0,z),plane_no=(0,0,1))
    for f in m.faces:
        if f.material_index==0 and f.calc_center_median().z<z:f.material_index=k
    m.to_mesh(o.data);m.free();return o
rect=lambda w,h:[(-w/2,0),(w/2,0),(w/2,h),(-w/2,h)]
vault=lambda w,h:[(-w/2,0),(w/2,0),*arc(0,h-w/2,w/2,0,PI,(8 if w<1.2 else 14) if near() else 8)]
def body(x0,x1,y0,y1,eave,rise,mat,holes=(),shed=False,base=-2.5,lining='reveal'):
    """Block of masonry with its ridge along x (or a lean-to falling towards +Y). holes: (face, along, sill, width, height, piece, arched, depth)."""
    t=eave-.05;Z=[(y0,base),(y1,base),(y1,t),(y0,t+rise)] if shed else [(y0,base),(y1,base),(y1,t),*([((y0+y1)/2,t+rise)] if rise else []),(y0,t)];o=prism(Z,x0,x1,'x',mat);S=[];P=[]
    for face,u,z,w,h,piece,arched,deep in holes:
        at={'f':(u,y1,z),'k':(u,y0,z),'r':(x1,u,z),'l':(x0,u,z)}[face]
        if near() or not piece:S.append((vault(w,h) if arched else rect(w,h),-deep,.3,at,YAW[face]))
        if piece:P.append((piece,at,YAW[face]))
    cutout(o,S,lining);[put(*q) for q in P];return o

# ---- windows and doors, on the wall plane, +Y out ----
def leaf(x,w,h,y,yaw,mat,louvre):
    """Shutter leaf hinged at x; w is signed: which way it reaches."""
    def f():
        W=abs(w)
        if not near():card(W,h,(w/2,0,h/2),mat,.8 if louvre else 1);return
        if not louvre:b((W,.04,h),(w/2,0,h/2),mat);[b((W-.08,.03,.09),(w/2,.03,q*h),mat,tone=.85) for q in(.16,.82)];return
        n=int((h-.12)/.12);d=(h-.12)/n;z=.06+np.arange(n)*d;u=(w/2-W/2+.055,w/2+W/2-.055);c_=np.array(TOWN[mat][0]);b((W,.036,h),(w/2,0,h/2),mat)   # slats shade from lit lip to dark gap
        strip(np.stack([np.stack([np.full(n,x_),np.full(n,y_),z+q*d],1) for x_,y_,q in((u[1],.036,.06),(u[0],.036,.06),(u[0],.02,.96),(u[1],.02,.96))],1),(0,.95,.3),np.stack([np.stack([np.full(n,.1),z+q],1) for q in(0,.1,.1,0)],1),'planks',np.array((1,1,.28,.28))[:,None]*c_,.65,KINDS[TOWN[mat][4]])
    put(f,(x,y,0),yaw)
def win(w,h,shut='open',mat='tint wood',louvre=True,trim='warm stone',grille=False,head=False,jambs=True):
    """Window with frame, stone trim and a pair of shutters: open, closed, ajar or none."""
    def f():
        o=.03 if near() else .10
        if shut in('open','ajar'):[leaf(s*(w/2+.03),s*w*.5,h,.055 if near() else .1,s*(.06 if shut=='open' or s<0 else 1.1)*(1 if near() else .4),mat,louvre) for s in(-1,1)]
        if shut=='closed':[leaf(s*w/2,-s*(w/2-.004),h,-.05 if near() else .1,0,mat,louvre) for s in(-1,1)]
        if not near():
            if trim:card(w+.3,h+.38,(0,.045,h/2+.06),trim,.95);b((w+.36,.18,.08),(0,.05,-.04),trim)
            if shut!='closed':card(w,h,(0,.07,h/2),'white',.9);[card(w/2-.1,h/2-.07,(s*w/4,.09,h*q),'window') for s in(-1,1) for q in(.26,.74)]
            return
        if shut!='closed':
            y=-.15;b((w,.02,h),(0,y-.02,h/2),'window');k=.055;[b((k,.05,h),(s*(w/2-k/2),y,h/2),'white') for s in(-1,1)];[b((w,.05,k),(0,y,q),'white') for q in(k/2,h-k/2)];b((.07,.055,h),(0,y+.004,h/2),'white');[b((w,.03,.03),(0,y,h*q),'white') for q in((.5,) if h<1.1 else (.36,.69))]
        if trim:
            jambs and [b((.14,.10,h),(s*(w/2+.07),-.01,h/2),trim,0,Q.uniform(.88,1.05)) for s in(-1,1)];b((w+.42,.10,.2),(0,-.005,h+.10),trim,0,Q.uniform(.9,1.05));b((w+.36,.24,.08),(0,.03,-.04),trim)
            if head:b((w+.56,.22,.07),(0,.05,h+.24),trim);b((w+.44,.14,.05),(0,.03,h+.185),trim)
        if grille:[b((.018,.018,h),(-w/2+w*(i+1)/(n+1),.0,h/2),'iron') for n in[max(2,round(w/.16))] for i in range(n)];[b((w,.02,.02),(0,.0,h*q),'iron') for q in(.25,.72)]
    return f
def plank_door(w,h,mat='tint wood',trim='warm stone',glass=False):
    def f():
        o=0 if near() else .13;b((w,.05,h),(0,-.15+o*1.4,h/2),mat)
        if trim:b((w+.44,.2 if near() else .16,.24),(0,-.02,h+.12),trim);b((w+.5,.42,.16),(0,.12,-.06),trim,.02)
        if not near():return
        if trim:[b((.18,.12,hh),(s*(w/2+.09),-.01,z+hh/2),trim,0,Q.uniform(.85,1.06)) for s in(-1,1) for z,hh in((0,h*.34),(h*.34,h*.3),(h*.64,h*.36))]
        b((.02,.06,h),(0,-.145,h/2),'shade');[b((w-.06,.04,.12),(0,-.125,q*h),mat,0,.86) for q in(.12,.5,.88)];[b((w*.4,.012,.035),(s*w*.28,-.099,q*h),'iron') for s in(-1,1) for q in(.12,.88)];b((.03,.05,.16),(.09,-.10,h*.48),'iron')
        if glass:b((w*.6,.02,h*.3),(0,-.12,h*.74),'window')
    return f
def barn_door(w,h,mat='tint wood',trim='warm stone',ajar=0):
    """Arched double door in a ring of stones."""
    def f():
        r=w/2;y=-.20 if near() else .06;o=prism(vault(w,h),y-.05,y,'y',mat)
        stones(r,h-r,-.05 if near() else 0,.045 if near() else .12,trim,.32,n=max(9,round(r*8)),proud=.02)
        z=0;k=0
        while z<h-r-.05:d=min(h-r-z,.42 if near() else 9);[b((.32+.1*(k%2),.1 if near() else .22,d-.02),(s*(r+.16+.05*(k%2)),-.005,z+d/2),trim,0,Q.uniform(.82,1.06)) for s in(-1,1)];z+=d;k+=1
        if near():
            b((.03,.02,h-.02),(0,y+.004,h/2-.02),'shade')
            for s in(-1,1):[b((r*.92,.045,.14),(s*r*.5,y+.015,q),mat,0,.84) for q in(.22,h*.42,h-r)];beam((s*r*.12,y+.012,.28),(s*r*.9,y+.012,h*.42),.04,.12,mat,0,.84);[b((r*.7,.012,.05),(s*r*.62,y+.045,q),'iron') for q in(.22,h-r)]
            b((.05,.07,.2),(.12,y+.05,1.1),'iron')
        b((w+.5,.36,.14),(0,.05,-.05),trim,.02)
    return f

# ---- roofs ----
sag=lambda p:.022*np.sin(p[...,0]*.55+1.3)+.012*np.sin(p[...,0]*1.7+p[...,1]*.9)   # nothing on a farm is quite straight
def blotch(p):return (np.sin(p[...,0]*1.1+1.7*np.sin(p[...,2]*.9+p[...,1]*.7))+np.sin(p[...,1]*1.3+1.9*np.sin(p[...,0]*.6+p[...,2]*1.1))+.7*np.sin(p[...,0]*3.1+p[...,1]*2.7+2*np.sin(p[...,2]*2.3+p[...,0])))/2.7
def strip(P,N,U,layer,colour,rough=.9,kind=''):
    """Quads as arrays: P m x 4 x 3."""
    P=np.asarray(P,float).reshape(-1,4,3);m=len(P);N=np.asarray(N,float);SOUPS.append(quads(P,np.broadcast_to(N if N.ndim>1 else N[None],(m,3)) if N.ndim<3 else N,np.broadcast_to(np.asarray(U,float),(m,4,2)),layer,np.broadcast_to(np.asarray(colour,float),(m,4,3)),rough,kind))
def pitch(A,B,s,kinks,tops,over=.5,hue=(1,1,1),rafter=True,soffit='dark wood'):
    """One roof slope: barrel tiles from the eave A-B (house on its left) up to tops metres inside, with end caps, edge, soffit and rafters."""
    A,B=np.array(A,float),np.array(B,float);L=np.hypot(*(B-A)[:2]);a=(B-A)/L;i=np.array((-a[1],a[0],0.));up=i+[0,0,s];k=math.hypot(1,s);n=np.cross(a,up)/k;hue=np.array(hue);row=Q.random()
    def at(u,g,h=0):u=np.asarray(u,float);p=A+a*u[...,None]+up*(np.interp(u,kinks,tops)*g)[...,None]+np.array((0,0,1.))*(np.zeros_like(u)+h)[...,None];p[...,2]+=sag(p);return p
    col=lambda p:hue*(1+.16*blotch(p*.8)[...,None])*(1-np.array((.10,.02,.16))*np.clip(blotch(p*.5+7),0,1)[...,None])
    uv=lambda u,g,w:np.stack([u/w/10,-np.interp(u,kinks,tops)*g*k/2.2+row],-1);loop=lambda M,i,j:np.stack([M[i][j],M[i][j+1],M[i+1][j+1],M[i+1][j]],-2)
    if near():
        m=round(L/.22);w=L/m;x=np.array((.042,.074,.146,.178,.262))/.22*w;lift=np.array((0,.05,.05,0,0));U=np.clip((np.arange(-1,m)[:,None]*w+x),0,L);G=np.linspace(0,1,1+max(1,round(max(tops)/6)))
        H=np.where((U<=0)|(U>=L),0,lift);p=np.stack([at(U,g,H) for g in G]);t=np.stack([uv(U,g,w) for g in G]);pick=lambda M:np.stack([M[:-1,:,:-1],M[:-1,:,1:],M[1:,:,1:],M[1:,:,:-1]],-2).reshape(-1,4,M.shape[-1])
        strip(pick(p),n,pick(t),'roof',col(pick(p)));c0=p[0];strip(np.stack([c0[:,0],c0[:,3],c0[:,2],c0[:,1]],1),-i,(0,0),'plain',(.055,.030,.020))
    else:
        for u0,u1 in zip(kinks,kinks[1:]):u=np.array((u0,u1,u1,u0));g=np.array((0,0,1,1.));p=np.stack([at(u[j:j+1],g[j])[0] for j in range(4)]);strip(p,n,np.stack([uv(u[j:j+1],g[j],.22)[0] for j in range(4)]),'roof',col(p)*.94)
    m=max(1,round(L/(2.2 if near() else 6)));e_=np.linspace(0,L,m+1);lo,hi=at(e_,0,-.09),at(e_,0);strip(np.stack([lo[:-1],lo[1:],hi[1:],hi[:-1]],1),-i,(0,0),'plain',(.26,.115,.06))
    c_=TOWN[soffit][0]
    for u0,u1 in zip(kinks,kinks[1:]):
        m=max(1,round((u1-u0)/(1.6 if near() else 8)));e_=np.linspace(u0,u1,m+1);G=np.linspace(0,1,3 if near() else 2);R_=[at(e_,g,-.09) for g in G]
        for g,q,r in zip(range(9),R_,R_[1:]):t=lambda u,g:np.stack([u,-np.interp(u,kinks,tops)*g],-1);strip(np.stack([q[1:],q[:-1],r[:-1],r[1:]],1),-n,np.stack([t(e_[1:],G[g]),t(e_[:-1],G[g]),t(e_[:-1],G[g+1]),t(e_[1:],G[g+1])],1),'planks',c_,.8)
    for u,f in((0,-1),(L,1)):
        if np.interp(u,kinks,tops)>.1:p=[at(np.array([u]),g,h)[0] for g,h in((0,-.09),(1,-.09),(1,.035),(0,.035))];strip(p if f>0 else p[::-1],a*f,(0,0),'plain',(.28,.125,.065))
    if near() and rafter and over>.2:
        for u in np.arange(.35,L-.2,.74):
            r=float(np.interp(u,kinks,tops))
            if r>over*.7:q=lambda d:Vector((*(A+a*u+up*d)[:2],float((A+a*u+up*d)[2]-.145)));beam(q(.07),q(min(r,over+.12)),.085,.11,'timber',0,Q.uniform(.75,1.1))
def ridge(P,Q_,hue=(1,1,1),r=.12):
    """Half-round tiles in a row, each one lapping over the next."""
    P,E=np.array(P,float),np.array(Q_,float);L=np.linalg.norm(E-P);a=(E-P)/L;s=np.cross((0,0,1),a);s/=np.linalg.norm(s);v=np.cross(a,s);n=max(1,round(L/.54)) if near() else 1;W=np.linspace(-.25,PI+.25,5 if near() else 3)
    for i in range(n):
        f,g=P+a*L*i/n,P+a*L*(i+1)/n+a*(.03 if near() else 0);c_=np.array(lin(Q.choice(['b5633f','a85a3a','c47a52','96563c','8c5a42'])))*hue*.9;N=np.outer(np.cos(W),s)+np.outer(np.sin(W),v);z=lambda p:np.array((0,0,float(sag(p))-.02));A=f+z(f)+N*r*1.08;B_=g+z(g)+N*r*.93
        strip(np.stack([A[1:],A[:-1],B_[:-1],B_[1:]],1),np.stack([N[1:],N[:-1],N[:-1],N[1:]],1),(0,0),'plain',c_)
        if near() and i==0:m=(A[0]+A[-1])/2;strip([[m,A[j],A[j+1],A[j+1]] for j in range(len(W)-1)],-a,(0,0),'plain',c_*.35)
lin=lambda h:tuple(np.array(linear(h)))
def gutter(A,B,drop=None):
    """Copper half-round under the eave and a pipe down the wall at x, y, wall offset."""
    if not near():return
    t([A,B],.055,'copper',5);[t([p,(p[0],w[0],p[2]-.12),(p[0],w[0],p[2]-.5),(p[0],w[0],.1)],.04,'copper',5) for p,*w in(drop or [])]
def gable(x0,x1,y0,y1,eave,s,over=.5,verge=.3,hue=(1,1,1),pipes=True):
    D=(y1-y0)/2+over;z=eave-s*over;L=x1-x0+2*verge;ym=(y0+y1)/2
    pitch((x1+verge,y1+over,z),(x0-verge,y1+over,z),s,[0,L],[D,D],over,hue);pitch((x0-verge,y0-over,z),(x1+verge,y0-over,z),s,[0,L],[D,D],over,hue);ridge((x0-verge,ym,z+s*D+.03),(x1+verge,ym,z+s*D+.03),hue)
    if pipes:[gutter((x0-verge,y+f*(over+.05),z-.05),(x1+verge,y+f*(over+.05),z-.05),[((x1-.25,y+f*(over+.05),z-.06),y+f*.08)]) for y,f in((y1,1),(y0,-1))]
def hip(x0,x1,y0,y1,eave,s,over=.5,hue=(1,1,1),pipes=True,rafter=True):
    X0,X1,Y0,Y1=x0-over,x1+over,y0-over,y1+over;z=eave-s*over;D=min(X1-X0,Y1-Y0)/2;C=[(X1,Y1),(X0,Y1),(X0,Y0),(X1,Y0)]
    for (px,py),(qx,qy) in zip(C,C[1:]+C[:1]):L=abs(px-qx)+abs(py-qy);flat=L-2*D;pitch((px,py,z),(qx,qy,z),s,[0,D,L-D,L] if flat>.01 else [0,D,L],[0,D,D,0] if flat>.01 else [0,D,0],over,hue,rafter)
    h=z+s*D+.03;P,E=((X0+D,Y0+D,h),(X1-D,Y1-D,h));[ridge((x,y,z+.03),min((P,E),key=lambda q:abs(q[0]-x)+abs(q[1]-y)),hue) for x,y in C]
    if abs(E[0]-P[0])+abs(E[1]-P[1])>.05:ridge(P,E,hue)
    if pipes:[gutter((X0,y+f*.05,z-.05),(X1,y+f*.05,z-.05),[((x1-.25,y+f*.05,z-.06),y-f*(over-.08))]) for y,f in((Y1,1),(Y0,-1))]
def shed(x0,x1,y0,y1,eave,s,over=.4,verge=.2,hue=(1,1,1)):D=y1-y0+over;pitch((x1+verge,y1+over,eave-s*over),(x0-verge,y1+over,eave-s*over),s,[0,x1-x0+2*verge],[D,D],over,hue)
def comignolo(x,y,z,h=1.2,w=.6,d=.5,mat='old plaster'):
    """Tuscan chimney: stack, stone collar, little brick piers and a two-tile hat, sooty at the top."""
    def f():
        b((w,d,h+.8),(0,0,(h-.8)/2),mat);b((w+.14,d+.14,.08),(0,0,h+.02),'warm stone')
        if near():[b((.10,.10,.24),(p*(w/2-.05),q*(d/2-.05),h+.18),'mattoni',0,.8) for p in(-1,1) for q in(-1,1)];b((.08,d-.1,.24),(0,0,h+.18),'mattoni',0,.7)
        else:b((w*.8,d*.8,.24),(0,0,h+.18),'shade')
        for s in(-1,1):prism([(s*(w/2+.12),h+.29),(0,h+.29+w*.32),(0,h+.35+w*.32),(s*(w/2+.12),h+.35)],-d/2-.1,d/2+.1,'y','clay',Q.uniform(.7,1))
    put(f,(x,y,z))

# ---- from scene to soup ----
def grid(o,step):
    """Cut large masonry along a grid, so grime and shade have corners to sit on."""
    P=np.array([v.co for v in o.data.vertices]);lo,hi=P.min(0),P.max(0)
    if (hi-lo).max()<2.4 or sorted(hi-lo)[1]<1.05 or o.get('whole') or TOWN[o.data.materials[0].name][3] not in WALLS_:return
    m=bmesh.new();m.from_mesh(o.data)
    for ax in range(3):
        for at in np.arange(math.ceil((lo[ax]+.1)/step),(hi[ax]-.1)/step)*step:n=[0,0,0];n[ax]=1;co=[0,0,0];co[ax]=at;bmesh.ops.bisect_plane(m,geom=m.verts[:]+m.edges[:]+m.faces[:],dist=.02,plane_co=co,plane_no=n)
    m.to_mesh(o.data);m.free()
def gather(step):
    """All objects as one soup. Masonry is mapped in model space so joints run on; wood follows each piece's own grain."""
    out=[]
    for o in bpy.context.scene.objects:
        me=apply(o).data;len(me.polygons) and grid(o,step)
        if not len(me.polygons):continue
        me.calc_loop_triangles();n=len(me.loop_triangles);get=lambda src,f,k,d:(a:=np.empty(len(src)*k,d),src.foreach_get(f,a),a.reshape(-1,k))[2]
        co=get(me.vertices,'co',3,np.float32).astype(float);ln=get(me.corner_normals,'vector',3,np.float32).astype(float);tv=get(me.loop_triangles,'vertices',3,np.int32);tl=get(me.loop_triangles,'loops',3,np.int32);row=np.array([ROW.index(m.name) for m in me.materials])[get(me.loop_triangles,'material_index',1,np.int32)[:,0]]
        W=np.array(o.matrix_world);L=co[tv];P=L@W[:3,:3].T+W[:3,3];N=ln[tl]@np.linalg.inv(W[:3,:3]);N/=np.maximum(np.linalg.norm(N,axis=2,keepdims=True),1e-9);K=TABLE[row];grain=K[:,5]==PLANKS;tone=float(o.get('tone',1))
        a=abs(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0])).argmax(1);i=np.where(a==0,1,0);j=np.where(a==2,1,2);T,C=np.arange(n)[:,None],np.arange(3)[None];uv=np.stack([P[T,C,i[:,None]],-P[T,C,j[:,None]]],-1)
        if grain.any():
            g=int(np.argmax(np.ptp(co,axis=0)));a=abs(np.cross(L[:,1]-L[:,0],L[:,2]-L[:,0])).argmax(1);v=np.where(a==g,(g+1)%3,g);u=3-a-v;wood=np.stack([L[T,C,u[:,None]],-L[T,C,v[:,None]]],-1)+(round(Q.random()*8)/8,Q.random());uv[grain]=wood[grain]
        each=lambda x:np.repeat(x[:,None],3,1);out.append(dict(p=P,n=N,uv=uv*RATE[row][:,None,None],c=each(K[:,:3]*tone),look=each(K[:,3:6]),k=each(K[:,6])))
    return out
def weather(s,foot=True):
    """Damp and splashed at the foot, blotched everywhere: masonry only."""
    wall=np.isin(s['look'][:,0,2],WALLS_);p=s['p'][wall];z=p[...,2];foot=np.clip(1-np.maximum(z,0)/1.15,0,1)**1.6*foot;s['c'][wall]*=((1+.13*blotch(p*.7))*(1-.30*foot))[...,None]*(1-np.array((.0,.04,.10))*(foot*.8+.3*np.clip(blotch(p*.4+3),0,1))[...,None]);return s
HEMI=np.array([(math.sqrt(q)*math.cos(2.39996*i),math.sqrt(q)*math.sin(2.39996*i),math.sqrt(1-q)) for i in range(56) for q in[(i+.5)/56]])
SPOTS=np.array([(1,1,1),(8,1,1),(1,8,1),(1,1,8),(4,4,1),(4,1,4),(1,4,4),(3,2,1),(1,3,2),(2,1,3),*[(i+.3,j+.3,8.3-i-j) for i in range(9) for j in range(9-i)]],float);SPOTS/=SPOTS.sum(1,keepdims=True)
def shade(s,reach,ground=0.,joins=None):
    """Bake ambient occlusion into every corner by casting rays, and drop triangles that no ray from outside can see."""
    P,N=s['p'],s['n'];n=len(P);far=joins or (0,0);tris=np.concatenate([P+np.array((far[0],0,far[1]))*d for d in((-1,0,1) if joins else (0,))]);solid_=s['k'][:,0]!=KINDS.index('leaf')
    tree=BVHTree.FromPolygons(tris.reshape(-1,3).tolist(),np.arange(len(tris)*3).reshape(-1,3).tolist());key=np.round(np.concatenate([P,N*.05],2).reshape(-1,6)*2e3).astype(np.int64);_,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);inv=inv.ravel();m=len(first)
    tiled=s['look'].reshape(-1,3)[first,2:]==LAYER['roof'];mid=np.repeat(P.mean(1),3,0);area=np.repeat(np.linalg.norm(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]),axis=1),3)+1e-9;w=np.bincount(inv,area,m);C=np.stack([np.bincount(inv,area*mid[:,k],m)/w for k in range(3)],1);q0,nn=P.reshape(-1,3)[first],N.reshape(-1,3)[first];d=C-q0;d-=nn*np.minimum((d*nn).sum(1,keepdims=True),0);l_=np.linalg.norm(d,axis=1,keepdims=True)+1e-9;q=q0+d/l_*np.minimum(l_*.4,np.where(tiled,.3,.035))   # just inside the corner, never under a bulging face
    def look(q,nn,dirs,lift=.006):
        h=np.where(abs(nn[:,2:])<.9,[[0,0,1.]],[[1.,0,0]]);a=np.cross(h,nn);a/=np.linalg.norm(a,axis=1,keepdims=True);b_=np.cross(nn,a);D=dirs[None,:,0,None]*a[:,None]+dirs[None,:,1,None]*b_[:,None]+dirs[None,:,2,None]*nn[:,None];O=q+nn*lift;ray=tree.ray_cast;dist=np.full(D.shape[:2],np.inf)
        for i,(o,row) in enumerate(zip(O.tolist(),D.tolist())):
            r=dist[i]
            for j,v in enumerate(row):
                x=ray(o,v)[3]
                if x is not None:r[j]=x
        return dist,D
    def open_(q,i,lift):
        """How open the sky is over points q of corners i, whether a ray gets away, and whether they sit inside something."""
        if ground is not None:q=np.c_[q[:,:2],np.maximum(q[:,2],ground+.04)]
        dist,D=look(q,nn[i],HEMI,lift);free=np.isinf(dist).any(1);buried=((dist<reach*.5).mean(1)>.985)|((dist<.13).mean(1)>.55)
        if ground is not None:down=D[...,2]<-1e-3;dist=np.minimum(dist,np.where(down,(q[:,2]-ground)[:,None]/np.where(down,-D[...,2],1),np.inf))
        return .05+.95*(np.clip(dist/reach,0,1)**.8).mean(1),free,buried
    ao,free,buried=open_(q,np.arange(m),np.where(tiled,.17,.006))
    for f in(.35,.7):   # posts and beams with both ends let into something are judged further along
        i=np.where(buried)[0]
        if len(i):v,_,b_=open_(q0[i]+d[i]*f,i,.006);ao[i]=v*.92;buried[i]=b_
    seen=free[inv].reshape(-1,3).any(1);lost=np.where(~seen&solid_)[0]
    big=.5*np.linalg.norm(np.cross(P[lost,1]-P[lost,0],P[lost,2]-P[lost,0]),axis=1)>.03;big=np.isin(np.arange(n),lost[big])
    for i,at in enumerate(SPOTS):   # look again from points all over the face, on both sides, before it is dropped
        lost=lost[~seen[lost]&((i<10)|big[lost])]
        if len(lost):up=np.cross(P[lost,1]-P[lost,0],P[lost,2]-P[lost,0]);up/=np.maximum(np.linalg.norm(up,axis=1,keepdims=True),1e-12);[seen.__setitem__(lost[np.isinf(look(np.einsum('i,nij->nj',at,P[lost]),f*up,HEMI[::2])[0]).any(1)],True) for f in(1,-1)]
    I=inv.reshape(-1,3);ao[buried]=0
    for _ in range(4):   # corners hidden behind a frame or shutter take over the shade around them
        fine=ao>.55*(top:=np.maximum.reduceat(ao[I].max(1)[np.argsort(I.ravel(),kind='stable')//3],np.r_[0,np.cumsum(np.bincount(I.ravel(),minlength=m))[:-1]]));a,c_=np.zeros(m),np.zeros(m)
        for k in range(3):
            for o in(1,2):g=I[:,(k+o)%3];np.add.at(a,I[:,k],ao[g]*fine[g]);np.add.at(c_,I[:,k],fine[g])
        ao=np.maximum(ao,.62*a/np.maximum(c_,1))
    v=ao[I];dim=np.where(seen&(v.max(1)<.3))[0]   # a face in view with all corners let into its neighbours is judged at its middle
    if len(dim):v[dim]=np.maximum(v[dim],.9*open_(P[dim].mean(1),I[dim,0],.006)[0][:,None])
    if far[0]:edge=(abs(N[...,0])>.7).all(1)&(abs(P[...,0]).min(1)>far[0]/2-.3);v=np.where(edge[:,None],np.maximum(v,.7),v);seen=seen|edge   # the last length of a run shows its end
    s['more']=np.stack([np.clip(v*255,1,255),np.zeros_like(v)],-1);hold=(seen|~solid_)&~((P[...,2].max(1)<-2.45)&(ground is not None));return {f:a[hold] for f,a in s.items()}

# ---- farmhouse pieces ----
def flight(x0,x1,x2,z,y0,y1,mat,cellar=None):
    """Outside stair against a wall (at y0), climbing from x0 to x1 and level on to x2, with a solid parapet. cellar: x, width, height of an arch under the landing."""
    n=round(z/.178);r,g=z/n,(x1-x0)/n;s=1 if x1>x0 else -1;O=[(x0,-2.5),(x0,0)];h=.92;m=y1-.24;k=y1-.12
    for i in range(n):O+=[(x0+g*i,r*(i+1)),(x0+g*(i+1),r*(i+1))]
    O=O+[(x2,z),(x2,-2.5)] if near() else [(x0,-2.5),(x0,.1),(x1,z),(x2,z),(x2,-2.5)];rise=[(x0,-2.5),(x0,h*.95),(x0+s*.32,h*.95+.32*z/abs(x1-x0)),(x1,z+h),(x2,z+h),(x2,-2.5)];parts=[prism(O,y0-.02,m,'y',mat),prism(rise,m,y1,'y',mat)]
    if cellar:cx,w,ch=cellar;[cutout(o,[(vault(w,ch),-min(1.3,y1-y0-.1),.2,(cx,y1,0),0)],'shade') for o in parts];put(lambda:stones(w/2,ch-w/2,-.03,.03 if near() else .06,n=9,thick=.26),(cx,y1,0))
    if near():[b((abs(g)+.05,m-y0,.05),(x0+g*(i+.5)-s*.02,(y0+m)/2,r*(i+1)),'warm stone',0,Q.uniform(.84,1.08)) for i in range(n)]
    b((abs(x2-x1),m-y0,.06),((x1+x2)/2,(y0+m)/2,z+.02),'warm stone');beam((x0+s*.1,k,h*.95+.13),(x1,k,z+h+.03),.32,.07,'warm stone');beam((x1-s*.03,k,z+h+.03),(x2+s*.03,k,z+h+.03),.32,.07,'warm stone')
    b((.24,m-y0,h),(x2-s*.12,(y0+m)/2,z+h/2),mat);b((.32,m-y0,.07),(x2-s*.12,(y0+m)/2,z+h+.03),'warm stone')
def pot(x,y,z=0,r=.2,plant=3,big=1):
    if not near():return
    l([(0,0),(r*.68,0),(r*.98,r*1.35),(r*1.1,r*1.38),(r*1.1,r*1.6),(r*.9,r*1.6),(r*.86,r*1.45),(0,r*1.45)],(x,y,z),'clay',n=8);keep(foliage(clump(assets.rng,round(11*big),r*.62*np.array((1,1,.8))*big,(x,y,z+r*(1.7+.6*big))),r*1.7,plant,assets.rng,colour=(1,1,1) if plant==1 else (1,.75,.6)))
def ties(y,z,xs,f=1):
    """Iron bars that end the tie rods holding old walls together."""
    for x in xs:near() and [beam((x-.09,y+f*.035,z-.36),(x+.09,y+f*.035,z+.36),.05,.06,'iron'),b((.13,.05,.13),(x,y+f*.02,z),'iron')]
def woodpile(w,h,d=.5,at=(0,0,0),yaw=0):
    """Split logs stacked between two stakes."""
    def f():
        if not near():b((w,d,h),(0,0,h/2),'log end',tone=.7);return
        b((w-.06,d*.6,h-.08),(0,-.02,h/2-.03),'shade');r=.085;rows=int(h/(r*1.75))
        for j in range(rows):
            n=int(w/(2*r));[c(r*Q.uniform(.8,1.08),d*Q.uniform(.9,1.06),(-w/2+r+(i+.5*(j%2))*2*r,Q.uniform(-.02,.02),r+j*r*1.75),Q.choice(['log end','log','log end']),'Y',5) for i in range(n-(j%2))]
        [b((.08,.08,h+.2),(s*(w/2+.03),0,h/2+.05),'grey wood') for s in(-1,1)]
    put(f,at,yaw)
def creeper(x,y,z,w,h,n=60,plant=1,yaw=0,colour=(.8,.9,.7),size=.42):
    """A climbing plant flat on a wall."""
    def f():
        g=assets.rng;v=g.random(n)**.8;P=np.c_[g.normal(0,w*.28,n)*(1.15-v*.6),g.uniform(.05,.20,n),v*h];near() and t([(0,.05,0),(w*.06,.07,h*.35),(-w*.08,.06,h*.75)],.035,'bark',5);keep(foliage(P,size,plant,g,centre=(0,-1.5,h*.4),tilt=1.2,colour=colour))
    put(f,(x,y,z),yaw)
def oven():
    """Bread oven: a brick dome on a stone base against the wall."""
    b((2.1,1.5,3.6),(0,.7,-.7),'rubble');l([(1.02,1.08),(1.02,1.4),(.9,1.85),(.6,2.16),(.25,2.28),(0,2.3)],(0,.62,0),'old plaster',n=16);b((.62,.1,.5),(0,1.47,1.38),'shade');stones(.31,1.38,1.42,1.56,'mattoni',.14,n=7);b((1.0,.4,.09),(0,1.55,1.1),'warm stone')

def casale_a():
    """Stone farmhouse, two floors, stair up to a covered landing, barn doors below, lower wing on the right."""
    W=win(.9,1.25);S=win(.62,.72,None,grille=True);D=barn_door(2.3,2.75);hue=(1.02,.98,.95)
    H=[('f',-6.4,0,2.3,2.75,D,1,.4),('f',-3,3,1,2.15,plank_door(1,2.15),0,.25),('f',-6,3.75,.9,1.25,W,0,.22),('f',0,3.75,.9,1.25,W,0,.22),('f',3,3.75,.9,1.25,win(.9,1.25,'ajar'),0,.22),('f',3.3,1.25,.62,.72,S,0,.22),
       *[('k',x,3.75,.9,1.25,win(.9,1.25,q),0,.22) for x,q in((-7,'open'),(-4,'closed'),(-1,'open'),(2,'open'))],('k',-5.5,0,1.1,2.2,plank_door(1.1,2.2),0,.25),('k',-2,1.3,.62,.72,S,0,.22),('k',1,1.3,.62,.72,S,0,.22),
       ('l',-1.7,3.75,.9,1.25,W,0,.22),('l',1.7,3.75,.9,1.25,win(.9,1.25,'closed'),0,.22),('l',0,1.2,.62,.72,S,0,.22),('l',0,6.05,.5,.6,win(.5,.6,None),0,.22),('r',2.9,3.9,.75,1,win(.75,1),0,.22)]
    body(-8.7,4.3,-4.2,4.2,5.9,.33*4.2,'rubble',H);gable(-8.7,4.3,-4.2,4.2,5.9,.33,hue=hue);[quoins(x,y,0,5.5,sx,sy) for x,sx in((-8.7,-1),(4.3,1)) for y,sy in((-4.2,-1),(4.2,1))]
    body(4.2,8.9,-3.6,3.0,3.05,.36*3.3,'rubble grey',[('f',6.6,0,1.9,2.35,barn_door(1.9,2.35),1,.35),('r',-.3,1.15,.8,1.0,win(.8,1.0),0,.22),('k',6.5,1.3,.8,.9,win(.8,.9,'closed'),0,.22)]);gable(4.65,8.9,-3.6,3.0,3.05,.36,hue=(.95,.93,.92));[quoins(8.9,y,0,2.7,1,sy) for y,sy in((-3.6,-1),(3.0,1))]
    # the stair climbs to the left, under a small roof on brick posts
    flight(2.35,-1.75,-4.1,3.0,4.2,5.75,'rubble',(-2.95,1.5,2.15));[b((.3,.3,1.05),(x,5.62,4.45),'mattoni') for x in(-3.94,-1.95)];beam((-4.3,5.62,5.03),(-1.6,5.62,5.03),.16,.18,'timber');shed(-4.2,-1.7,4.2,5.75,5.24,.24,.3,.15,hue)
    prism([(3.0,-2.5),(5.35,-2.5),(5.35,0),(4.15,3.1),(3.0,3.1)],-9.05,-8.35,'x','rubble')   # buttress
    comignolo(-5.6,-1.3,6.85,1.25,.75,.55);comignolo(1.9,1.2,6.9,1.2,.6,.5);comignolo(7.2,-1.6,3.75,.95,.5,.45,'rubble');ties(4.2,3.1,(-8.0,1.6));ties(-4.2,3.1,(-6.4,3.4),-1)
    b((1.7,.42,.12),(3.1,4.5,.46),'warm stone',.02);[b((.28,.36,.42),(3.1+s*.62,4.48,.2),'rubble') for s in(-1,1)]
    [pot(x,5.63,z,.15) for x,z in((-2.4,3.98),(-2.95,3.98),(-3.5,3.98))];pot(-1.55,6.05,0,.24,1);pot(5.35,3.35,0,.26,3);pot(-4.95,4.55,0,.27,1);woodpile(2.6,1.35,at=(6.6,-3.95,0),yaw=PI);creeper(4.0,4.2,0,1.3,4.6,70)
    solid(-8.7,4.3,-4.2,4.2,7.2);solid(4.3,8.9,-3.6,3.0,4.2);solid(-4.1,2.35,4.2,5.75,3.9)

def dovecote():
    """Whitewashed panel with two rows of nesting holes and perches."""
    if near():b((3.0,.06,1.25),(0,.0,.62),'white wall');[b((.2,.05,.24),(-1.1+.55*i,.02,.36+.55*j),'shade') for i in range(5) for j in(0,1)];[b((2.9,.17,.05),(0,.08,.20+.55*j),'warm stone') for j in(0,1)];b((3.2,.2,.07),(0,.06,1.27),'warm stone')
    else:card(3.0,1.25,(0,.06,.62),'white wall');[card(2.5,.2,(0,.08,.36+.55*j),'shade',4) for j in(0,1)]
def portico(x0,x1,y0,y1,eave,s,arches,side,mat,hue):
    """Arcade against a front wall: brick arches (x, width, height), tiled lean-to, paved floor."""
    o=prism(rect(x1-x0,eave+2.42),y1-.42,y1,'y',mat);o.data.transform(Matrix.Translation(((x0+x1)/2,0,-2.5)));cutout(o,[(vault(w,h),-.6,.3,(x,y1,.1),0) for x,w,h in arches],'mattoni');[put(lambda:stones(w/2,h-w/2,-.03,.035 if near() else .06,'mattoni',.28,n=max(9,round(w*7))),(x,y1,.1)) for x,w,h in arches]
    for x in side:
        d=y1-y0-.42;o=prism([(y0-.02,-2.5),(y1-.42,-2.5),(y1-.42,eave-.1),(y0-.02,eave-.1+s*(y1-y0-.05))],x-.2,x+.2,'x',mat);w=min(1.7,d-.5);cutout(o,[(vault(w,2.35),-.6,.6,(x,(y0+y1-.42)/2,.1),PI/2)],'mattoni')
    b((x1-x0-.05,y1-y0,2.6),((x0+x1)/2,(y0+y1)/2-.02,-1.2),'mattoni');shed(x0,x1,y0,y1,eave,s,.35,.25,hue)
def casale_b():
    """Long plastered farmhouse with a stone dovecote tower in the middle, an arcade on the right, a stair behind."""
    W=win(.95,1.3);C=win(.95,1.3,'closed');G=win(.62,.72,None,grille=True);hue=(.97,.95,.93);T=(-2.5,2.5,-1.4,4.4)
    o=body(-9.4,9.4,-4.0,3.6,6.0,0,'ochre wall',[*[('f',x,4.0,.95,1.3,w,0,.22) for x,w in((-8,W),(-5,W),(5,W),(8,C))],('f',-8,1.05,.95,1.3,W,0,.22),('f',-5,1.05,.95,1.3,win(.95,1.3,'ajar','tint wood'),0,.22),('f',5,.12,1.1,2.2,plank_door(1.1,2.2,'tint wood',glass=True),0,.25),('f',8,1.05,.95,1.3,win(.95,1.3,None,grille=True),0,.22),
       *[('k',x,4.0,.95,1.3,w,0,.22) for x,w in((-2,W),(2,C),(5,W),(8,W))],('k',-6,3.12,1,2.1,plank_door(1,2.1,'tint wood'),0,.25),('k',6.5,0,2.1,2.6,barn_door(2.1,2.6,'tint wood'),1,.35),('k',2,1.2,.62,.72,G,0,.22),('k',-1,1.2,.62,.72,G,0,.22),
       *[(f,y,4.0,.95,1.3,w,0,.22) for f,y,w in(('l',-2,W),('l',2,C),('r',-2,W),('r',2,W))],('l',0,1.1,.95,1.2,W,0,.22),('r',-1.5,1.1,.95,1.2,W,0,.22)]);dado(o,.85,'rubble');hip(-9.4,9.4,-4.0,3.6,6.0,.32,.5,hue);[quoins(x,y,.86,5.8,sx,sy) for x,sx in((-9.4,-1),(9.4,1)) for y,sy in((-4.0,-1),(3.6,1))]
    body(*T,10.3,0,'rubble',[('f',0,.35,1.5,2.55,barn_door(1.5,2.55,'tint wood'),1,.3),('f',0,4.0,.95,1.3,W,0,.22),('f',0,6.85,.8,1.0,win(.8,1.0,None),0,.25),*[(f,y,7.4,.5,.8,win(.5,.8,None),0,.25) for f,y in(('l',2.4),('r',2.4))]]);hip(*T,10.3,.36,.45,hue,False)
    b((5.24,6.04,.16),(0,1.5,8.45),'warm stone');b((5.3,6.1,.14),(0,1.5,10.1),'warm stone');[quoins(x,4.4,.2,8.3,sx,1) for x,sx in((-2.5,-1),(2.5,1))];[put(dovecote,at,yaw) for at,yaw in(((0,4.4,8.62),0),((2.5,1.5,8.62),-PI/2),((-2.5,1.5,8.62),PI/2),((0,-1.4,8.62),PI))]
    near() and [put(assets.pigeon,(x,4.53,z),r_) for x,z,r_ in((-.8,8.845,1),(.45,9.395,2.4))];[b((2.3+.7*i,.75+.35*i,.18),(0,4.7+.17*i,.27-.18*i),'warm stone',.02) for i in(0,1)];b((2.9,1.1,2.5),(0,4.85,-1.26),'rubble')
    portico(3.0,9.4,3.6,6.5,2.95,.25,((4.65,2.2,2.5),(7.6,2.2,2.5)),(3.2,9.2),'ochre wall',hue);put(lambda:flight(1.6,5.2,6.9,3.1,0,1.4,'rubble',(6.05,1.2,2.1)),(0,-4.0,0),PI)
    comignolo(-6.4,.8,6.9,1.3,.7,.55);comignolo(6.6,-1.4,6.9,1.2,.6,.5);comignolo(-3.6,-2.6,6.35,1.15,.5,.45);ties(3.6,3.45,(-6.5,-3.1));[pot(x,3.95,0,.25,k) for x,k in((-6.5,3),(-3.6,1))];[pot(x,6.72,0,.22,k) for x,k in((6.12,3),(3.3,1))];pot(1.6,5.0,0,.27,3);creeper(-9.0,3.6,0,1.5,5,70,3,size=.36)
    b((1.6,.4,.1),(-8,4.0,.45),'grey wood');[b((.1,.36,.42),(-8+s*.6,4.0,.2),'grey wood') for s in(-1,1)]
    solid(-9.4,9.4,-4.0,3.6,6);solid(*T,10);solid(3,9.4,6.1,6.5,3);solid(-6.9,-1.6,-5.4,-4,3.9);solid(8.98,9.4,3.6,6.1,3);solid(3,3.42,3.6,6.1,3)
def casale_c():
    """Square farmhouse in peeling plaster: stair up into a corner loggia, bread oven, woodshed on the left."""
    W=win(.9,1.3,louvre=False);C=win(.9,1.3,'closed',louvre=False);G=win(.62,.72,None,grille=True);hue=(.93,.92,.90)
    o=body(-5.5,5.5,-4.1,4.1,6.1,0,'peel',[('f',-4,3.95,.9,1.3,W,0,.22),('f',-1,3.95,.9,1.3,win(.9,1.3,'ajar',louvre=False),0,.22),('f',-4.2,0,1.7,2.3,barn_door(1.7,2.3,trim='mattoni'),1,.35),('f',4.5,1.2,.62,.72,G,0,.22),*[('k',x,3.95,.9,1.3,w,0,.22) for x,w in((-4,W),(-1,C),(2,W),(4,W))],('k',-3,0,1.1,2.2,plank_door(1.1,2.2),0,.25),
       ('k',0,1.2,.62,.72,G,0,.22),('k',3,1.05,.9,1.2,W,0,.22),('l',1.9,3.95,.9,1.3,W,0,.22),('l',-2,3.95,.9,1.3,C,0,.22),('r',-2.8,3.95,.9,1.3,W,0,.22),('r',2.6,1.2,.62,.72,G,0,.22)])
    cutout(o,[(rect(4.0,2.55),0,2.6,(3.1,1.1,3.05),0)],'cream wall');cutout(o,[(vault(1.55,2.4),-.6,.3,(2.15,4.1,3.05),0),(vault(1.55,1.55),-.6,.3,(4.2,4.1,3.9),0),(vault(1.6,1.55),-.6,.3,(5.5,2.4,3.9),-PI/2)],'mattoni')
    [put(lambda:stones(w/2,h,-.03,.03 if near() else .06,'mattoni',.24,n=11),at,yaw) for w,h,at,yaw in((1.55,1.625,(2.15,4.1,3.05),0),(1.55,.775,(4.2,4.1,3.9),0),(1.6,.75,(5.5,2.4,3.9),-PI/2))];[b((1.75 if k else .3,.3 if k else 1.8,.08),at,'warm stone') for k,at in((1,(4.2,4.0,3.9)),(0,(5.4,2.4,3.9)))]
    put(plank_door(.95,2.05),(3.6,1.12,3.05));near() and [beam((x,1.1,5.52),(x,3.8,5.52),.12,.14,'timber') for x in(1.5,2.3,3.1,3.9,4.7)];hip(-5.5,5.5,-4.1,4.1,6.1,.34,.55,hue);[quoins(x,y,0,5.9,sx,sy,'mattoni',.3) for x,sx in((-5.5,-1),(5.5,1)) for y,sy in((-4.1,-1),(4.1,1))]
    flight(-2.9,1.25,3.15,3.05,4.1,5.5,'rubble',(2.2,1.3,2.05));put(oven,(5.5,-1.0,0),-PI/2)
    def store():
        [b((.17,.17,2.3+.0*x),(x,2.35,1.1),'grey wood') for x in(-3.3,-.9,1.3)];beam((-3.6,2.35,2.32),(1.6,2.35,2.32),.15,.17,'grey wood');shed(-3.5,1.5,.0,2.6,2.45,.26,.3,.2,hue);[woodpile(2.1,h,.6,(x,.45,0)) for x,h in((-2.2,1.7),(.35,1.3))];b((5.1,2.7,2.5),(-1,1.3,-1.23),'rubble')
    put(store,(-5.5,0,0),PI/2);put(lambda:cask(.3,.86),(-7.4,1.0,.02));comignolo(-2.4,-1.2,7.2,1.25,.75,.55);comignolo(2.6,-2.0,6.9,1.1,.55,.45);ties(4.1,3.25,(-2.6,));creeper(4.95,4.12,0,1.1,3.4,55,3,size=.36);pot(-5.05,4.5,0,.25,1);pot(-3.2,4.5,0,.22,3);[pot(x,5.38,3.98,.14) for x in(1.6,2.7)]
    solid(-5.5,5.5,-4.1,4.1,7);solid(-2.9,3.15,4.1,5.5,3.9);solid(5.5,7,-2.1,.1,2.3);solid(-8.1,-5.5,-3.5,1.5,2.6)
def cask(r,h,mat='wood'):
    """Barrel standing on the ground."""
    l([(0,h-.03),(r*.8,h-.03),(r*.84,h),(r*.97,h*.72),(r,h*.5),(r*.97,h*.28),(r*.84,0)][::-1],(0,0,0),mat,n=12);near() and [l([(q*r-.004,z-.025),(q*r+.012,z-.025),(q*r+.012,z+.025),(q*r-.004,z+.025)],(0,0,0),'rust',n=12) for q,z in((.885,.07),(.965,h*.3),(.965,h*.7),(.885,h-.07))]

def lattice(w,h):
    """Openwork of bricks that lets the hay breathe."""
    def f():
        if not near():card(w,h,(0,.03,h/2),'mattoni',.55);return
        r_=round(h/.165);d=h/r_;n=round(w/.42);g=w/n
        for j in range(r_):
            for i in range(n+j%2):x=-w/2+(i+.5-.5*(j%2))*g;u,v=max(x-.15,-w/2),min(x+.15,w/2);b((v-u,.13,d),((u+v)/2,-.12,(j+.5)*d),'mattoni',0,Q.uniform(.8,1.12))
    return f
def bale(at,yaw=0,tone=1):
    """Straw bale with two strings and stalks sticking out."""
    tone*=Q.uniform(.80,1.08)
    if not near():return pose(b((.95,.46,.38),(0,0,.19),'hay',0,tone),at,rz=yaw)
    def f():
        rock((.95,.46,.38),(0,0,.19),'hay',tone,.018,.02);[b((.014,.475,.392),(x,0,.19),'hay dark') for x in(-.22,.22)];T,N=[],[]
        for _ in range(9):
            i=Q.choice((1,1,1,2,2,0));n=[0,0,0];n[i]=1 if i==2 else Q.choice((-1,1));n=Vector(n);p=Vector([Q.uniform(-.5,.5)*w for w in(.95,.46,.38)]);p[i]=n[i]*(.475,.23,.19)[i]-.01*n[i];d=Vector([Q.uniform(-1,1) for _ in range(3)])+n*.55;d*=Q.uniform(.07,.17)/d.length;w=d.cross(n).normalized()*.007;p.z+=.19;T.append([p-w,p+w,p+d,p+d]);N.append(n)
        strip(T,np.array(N),(.3,.3),'fabric',np.array([np.array(TOWN['hay'][0])*Q.uniform(.7,1.35)*tone for _ in T]).clip(0,1)[:,None],1)
    put(f,at,yaw)
def fienile():
    """Brick hay barn: open bay stacked with bales, lattice walls, timber trusses under the tiles."""
    X,Y,E,S=7.2,4.3,5.7,.36;hue=(1.0,.96,.92);L,M,N_=lattice(2.2,2.0),lattice(2.2,1.7),lattice(1.8,1.6);H=[('f',-4.2,0,3.9,4.35,None,1,.6),('f',4.2,0,2.7,3.15,barn_door(2.7,3.15,trim='mattoni'),1,.6),('f',.4,2.9,2.2,2.0,L,0,.6),('f',4.2,3.65,2.2,1.7,M,0,.6),('f',.4,.95,.8,.9,win(.8,.9,None,trim='mattoni',grille=True),0,.6),
       *[('k',x,2.9,2.2,2.0,L,0,.6) for x in(-4.8,0,4.8)],('k',-4.4,0,1.2,2.2,plank_door(1.2,2.2),0,.6),*[(f,y,3.0,1.8,1.6,N_,0,.6) for f in 'lr' for y in(-1.7,1.7)]]
    o=body(-X,X,-Y,Y,E,S*Y,'mattoni',H,lining='mattoni');Z=Y-.42;cutout(o,[([(-Z,.06),(Z,.06),(Z,E-.3),(Z,E+.6),(0,E+S*Y+.6),(-Z,E+.6)],-X+.42,X-.42,(0,0,0),PI/2)],'mattoni');dado(o,.95,'rubble');gable(-X,X,-Y,Y,E,S,.6,.35,hue)
    b((2*X-.9,2*Y-.9,.1),(0,0,.02),'soil')
    for x in(-6.75,-2.05,2.55,6.75) if near() else():[b((.62,.14,E-.35),(x,f*(Y+.05),(E-.35)/2),'mattoni',0,Q.uniform(.9,1.05)) for f in(1,-1)]
    if near():[b((2*X+.1*k,.09*k,.075),(0,f*(Y+.045*k),E-.42+.08*k),'mattoni',0,.85+.08*k) for f in(1,-1) for k in(1,2,3)]
    for x in(-3.6,0,3.6):
        beam((x,-Y+.2,E-.25),(x,Y-.2,E-.25),.2,.24,'timber');beam((x,0,E-.2),(x,0,E+S*Y-.2),.2,.18,'timber')
        if near():[beam((x,f*.1,E+.1),(x,f*Y*.52,E+S*Y*.48-.25),.12,.14,'timber') for f in(1,-1)];[beam((x,f*(Y-.3),E-.12),(x,0,E+S*Y-.22),.16,.2,'timber') for f in(1,-1)]
    [beam((-X+.1,y,E+S*(Y-abs(y))-.2),(X-.1,y,E+S*(Y-abs(y))-.2),.14,.16,'timber') for y in(-2.2,2.2) if near()]
    if near():
        for j,(n,m) in enumerate(((3,3),(3,3),(3,2),(2,2),(2,1))):[bale((-5.65+.98*i+.3*(j%2)+Q.uniform(-.03,.03),-1.0+.5*k,.07+.385*j),Q.uniform(-.05,.05)) for i in range(n) for k in range(m)]
        bale((-3.0,1.4,.07),.7);bale((-5.2,2.6,.07),1.2);put(assets.ladder,(-2.55,-1.4,.05),PI/2);put(lambda:cask(.3,.86),(-2.7,3.0,.06))
    else:b((2.95,1.4,1.95),(-4.65,-.5,1.0),'hay')
    put(rotoballa,(-8.6,1.2,0),.5);creeper(7.25,1.0,0,1.6,4.6,60,1,-PI/2);[quoins(x,y,0,.95,sx,sy,h=.45) for x,sx in((-X,-1),(X,1)) for y,sy in((-Y,-1),(Y,1))]
    solid(-X,X,-Y,-Y+.4,7);solid(-X,-X+.4,-Y,Y,7);solid(X-.4,X,-Y,Y,7);solid(-2.25,X,Y-.4,Y,7);solid(-X,-6.15,Y-.4,Y,7);post(-8.6,1.2,.8,1.4)
def rotoballa():
    """Round bale: rolled layers on the ends, netting lines around."""
    r,w=.75,1.25;n=20;l([(0,-w/2+.03),(r*.9,-w/2),(r,-w/2+.08),(r*1.01,0),(r,w/2-.08),(r*.9,w/2),(0,w/2-.03)],(0,0,r-.04),'hay','Y',n)
    if near():
        for s in(-1,1):
            for q in np.arange(.08,.66,.115):l([(q,s*(w/2-.03*(1-q/r)-.01)),(q+.02,s*(w/2-.03*(1-q/r)+.008)),(q+.04,s*(w/2-.03*(1-q/r)-.01))][::s],(0,0,r-.04),'hay dark','Y',16)
        [l([(r*1.0,y-.008),(r*1.013,y),(r*1.0,y+.008)],(0,0,r-.04),'hay dark','Y',20) for y in(-.45,-.27,-.09,.09,.27,.45)];g=assets.rng;[beam((x,y,.02),(x+.3*math.cos(a),y+.3*math.sin(a),.03),.02,.012,'hay') for x,y,a in zip(g.uniform(-.9,.9,14),g.uniform(-.9,.9,14),g.uniform(0,6,14))]
def villa():
    """Cream country villa: seven bays, arcaded entrance on a raised terrace, belvedere over the roof."""
    X,Y,G,E=11,5.2,1.3,8.9;hue=(.98,.96,.95);K=dict(mat='tint wood',trim='stone');U=lambda q='open':win(1.0,1.65,q,head=True,**K);D=lambda q='open':win(1.05,1.9,q,head=True,**K);B=lambda q,h=1.6:win(1.0,h,q,jambs=False,**K);q=['open','closed','open','open','closed','closed','open']
    o=body(-X,X,-Y,Y,E,0,'cream wall',[*[('f',x,5.95,1.0,1.65,U(q[i]),0,.25) for i,x in enumerate((-9,-6,-3,0,3,6,9))],*[('f',x,2.2,1.05,1.9,D(k),0,.25) for x,k in((-9,'open'),(-6,'open'),(6,'open'),(9,'closed'))],*[('k',x,5.95,1.0,1.6,B(q[-i]),0,.25) for i,x in enumerate((-9,-6,-3,0,3,6,9))],*[('k',x,2.2,1.0,1.8,B(k,1.8),0,.25) for x,k in((-9,'closed'),(-6,'open'),(-3,'open'),(3,'closed'),(6,'open'),(9,'open'))],
       ('k',0,G,1.4,2.6,plank_door(1.4,2.6,trim='stone'),0,.3),*[(f,y,z,1.0,h,B(k,h),0,.25) for f in 'lr' for y,k in((-3,'open'),(0,'closed'),(3,'open')) for z,h in((5.95,1.6),(2.2,1.8))]])
    cutout(o,[(rect(9.2,3.75),0,2.3,(0,Y-2.75,G),0)],'cream wall');cutout(o,[(vault(2.0,3.25),-.7,.3,(x,Y,G),0) for x in(-3,0,3)],'stucco');[put(lambda:stones(1.0,2.25,-.03,.05 if near() else .08,'stone',.24,n=13),(x,Y,G)) for x in(-3,0,3)]
    for x in(-4.5,-1.5,1.5,4.5):b((.62,.16,.2),(x,Y+.0,G+2.2),'stone');b((.66,.2,.3),(x,Y+.0,G+.15),'stone')
    [put(win(1.2,2.6,None,trim='stone'),(x,Y-2.56,G+.02)) for x in(-3,0,3)];dado(o,G-.05,'ashlar');b((2*X+.16,2*Y+.16,.16),(0,0,G-.02),'stone') if not near() else [b(z,at,'stone') for z,at in(((2*X+.16,.12,.18),(0,-Y-.02,G-.02)),((.12,2*Y,.18),(X+.02,0,G-.02)),((.12,2*Y,.18),(-X-.02,0,G-.02)),((6.2,.12,.18),(-7.9,Y+.02,G-.02)),((6.2,.12,.18),(7.9,Y+.02,G-.02)))]
    ring=lambda x,y,z,h,o_,m:b((2*x+2*o_,2*y+2*o_,h),(0,0,z),m).__setitem__('whole',True);ring(X,Y,5.35,.16,.07,'stone');ring(X,Y,E-.42,.14,.09,'stone');ring(X,Y,E-.26,.2,.2,'stucco');ring(X,Y,E-.12,.12,.32,'stone');hip(-X,X,-Y,Y,E+.12,.32,.62,hue,rafter=False);[quoins(x,y,G,E-.5,sx,sy,'stone',.6) for x,sx in((-X,-1),(X,1)) for y,sy in((-Y,-1),(Y,1))]
    # belvedere
    w=2.6;e_=12.6;body(-w,w,-w,w,e_,0,'cream wall',[(f,u,10.55,.95,1.55,lambda:None,1,.3) for f in 'fkrl' for u in(-1.45,0,1.45)],base=9)
    for f,(x,y) in(('f',(0,w)),('k',(0,-w)),('r',(w,0)),('l',(-w,0))):
        def side():
            for u in(-1.45,0,1.45):
                if near():b((.95,.02,1.55),(u,-.24,.78),'window');[b((.05,.05,1.5),(u+v,-.2,.75),'white') for v in(-.45,0,.45)];b((.95,.05,.05),(u,-.2,.95),'white');f in 'fr' and put(lambda:stones(.475,1.075,-.02,.04,'stone',.14,n=5),(u,0,0))
                else:card(.95,1.4,(u,.06,.7),'window')
            b((2*w+.1,.12,.12),(0,.02,-.1),'stone')
        put(side,(x,y,10.55),YAW[f])
    ring(w,w,e_-.3,.14,.08,'stone');ring(w,w,e_-.14,.14,.22,'stone');hip(-w,w,-w,w,e_+.08,.36,.5,hue,False,False);near() and (t([(0,0,13.6),(0,0,14.7)],.022,'iron',5),e((.18,.18,.18),(0,0,13.95),'iron',8),prism([(-.55,14.45),(-.3,14.42),(.1,14.44),(.42,14.3),(.38,14.5),(.5,14.72),(.1,14.56),(-.3,14.52)],-.008,.008,'y','iron'))
    # terrace, balustrade, steps
    P=3.4;b((14,P,G+2.42),(0,Y+P/2,(G-2.58)/2),'ashlar');b((14.2,P+.12,.12),(0,Y+P/2,G-.04),'stone')
    def rail(x0,x1):
        L=x1-x0;m=(x0+x1)/2;b((L,.2,.1),(m,0,.06),'stone');b((L,.24,.1),(m,0,.88),'stone');n=round(L/.42)
        if near():[l([(.05,.1),(.075,.32),(.03,.6),(.055,.84)],(x0+(i+.5)*L/n,0,0),'stone',n=5) for i in range(n)]
        else:b((L,.05,.7),(m,0,.47),'stone',tone=.75)
    y=Y+P-.2;[put(lambda:rail(*q_),(0,y,G)) for q_ in((-6.7,-2.45),(2.45,6.7))];[put(lambda:rail(-P/2+.3,P/2-.2),(s*6.8,Y+P/2-.1,G),PI/2) for s in(-1,1)]
    for x in(-6.8,-2.25,2.25,6.8):b((.42,.42,1.05),(x,y,G+.52),'stone');b((.52,.52,.1),(x,y,G+1.08),'stone');near() and l([(.12,0),(.07,.08),(.2,.3),(.25,.34),(.2,.36),(0,.34)],(x,y,G+1.13),'stone',n=10);near() and keep(foliage(clump(assets.rng,12,.17,(x,y,G+1.65)),.36,1,assets.rng,colour=(.75,.9,.7)))
    for i in range(7):b((4.1,.36,2.6),(0,Y+P+.17+.34*i,G-.186*(i+1)-1.3),'stone',0,Q.uniform(.92,1.04))
    for s in(-1,1):b((.4,2.6,3.2),(s*2.25,Y+P+1.25,-.97),'ashlar');b((.5,2.7,.12),(s*2.25,Y+P+1.25,.68),'stone')
    comignolo(-7.4,1.6,10.0,1.4,.9,.6,'cream wall');comignolo(7.4,-1.6,10.0,1.4,.9,.6,'cream wall');comignolo(5.0,2.2,9.85,1.2,.7,.5,'cream wall');[pot(x,Y+P-.75,G+.02,.3,k,1.4) for x,k in((-5.6,1),(-3.6,3),(3.6,3),(5.6,1))]
    solid(-X,X,-Y,Y,11);solid(-7,7,Y,Y+P,G+1);solid(-2.45,2.45,Y+P,Y+P+2.5,.7)
def archetti(p,q,n,out,mat='warm stone'):
    """Lombard band: a string of little blind arches hung under a cornice from p to q, on a wall facing +Y."""
    x0,z0=p;x1,z1=q;d=(x1-x0)/n
    if not near():prism([p,q,(x1,z1-.3),(x0,z0-.3)],-.02,out,'y',mat);return
    top=lambda x:z0+(z1-z0)*(x-x0)/(x1-x0);O=[(x0,z0),(x1,z1)]
    for i in reversed(range(n)):
        cx=x0+(i+.5)*d;r=d*.36;O+=[(cx+d/2,top(cx+d/2)-.42),(cx+r,top(cx+r)-.42),*[(cx+r*math.cos(a),top(cx)-.36+r*math.sin(a)*1.1) for a in np.linspace(.2,PI-.2,4)],(cx-r,top(cx-r)-.42)]
    prism(O+[(x0,z0-.42)],-.02,out,'y',mat)
def pieve():
    """Small Romanesque country church: carved doorway, twin window, bell gable, round apse."""
    X,Y,E,S=6.2,3.7,6.0,.5;hue=(.95,.93,.92)
    def slot(w,h):
        def f():
            if near():b((w+.02,.02,h),(0,-.26,h/2-.02),'window');stones(w/2,h-w/2,-.03,.025,'warm stone',.16,n=5);b((w+.36,.2,.09),(0,.02,-.05),'warm stone')
            else:card(w+.05,h,(0,.05,h/2),'shade')
        return f
    def portal():
        for i,(r_,y) in enumerate(((.86,-.22),(1.04,-.08),(1.24,.05))):
            stones(r_,2.55,y-.2,y if near() else y+.05,'warm stone' if i%2==0 else 'grey stone',.2 if i<2 else .3,n=11+2*i)
            if near():[(c(.085,2.2,(s*(r_+.1),y-.04,1.2),'grey stone' if i%2 else 'warm stone',n=8),b((.24,.24,.22),(s*(r_+.1),y-.05,2.43),'warm stone',.02),b((.24,.24,.16),(s*(r_+.1),y-.05,.1),'warm stone',.02)) for s in(-1,1)]
            else:[b((.2,.2,2.55),(s*(r_+.1),y,1.27),'warm stone') for s in(-1,1)]
        prism([(.88*math.cos(a),2.55+.88*math.sin(a)) for a in np.linspace(0,PI,12)],-.34,-.28,'y','stucco');b((1.8,.2,.26),(0,-.24,2.5),'warm stone');b((1.76,.06,2.4),(0,-.34,1.2),'dark wood')
        if near():
            b((.03,.03,2.4),(0,-.3,1.2),'shade');[b((.74,.03,.1),(s*.44,-.3,q),'dark wood',0,.8) for s in(-1,1) for q in(.25,.95,1.65,2.2)];[b((.05,.03,.05),(s*(.16+.18*i),-.275,q),'iron') for s in(-1,1) for i in range(4) for q in(.25,.95,1.65,2.2)];t([(0,-.27,2.72),(0,-.27,3.2)],.025,'warm stone',5);t([(-.15,-.27,3.02),(.15,-.27,3.02)],.025,'warm stone',5)
    def nave():
        o=body(-X,X,-Y,Y,E,S*Y,'ashlar',[('r',0,.36,2.5,3.8,None,1,.36),*[('r',s*.32,5.05,.46,1.25,None,1,.3) for s in(-1,1)],*[(f,x,3.0,.34,1.5,slot(.34,1.5),1,.3) for f in 'fk' for x in(-4,0,4)]],lining='ashlar');gable(-X,X-.55,-Y,Y,E,S,.4,.12,hue,False)
        for f in 'fk':put(lambda:[archetti((-X+.7,E-.25),(X-.7,E-.25),26 if near() else 13,.09),b((2*X-.2,.24,.14),(0,.08,E-.2),'warm stone'),*[b((.55,.16,E-.25),(x,.03,(E-.25)/2),'warm stone' if x else 'ashlar',0,.94) for x in(-X+.4,-2,2,X-.4)]] and None,(0,Y if f=='f' else -Y,0),YAW[f])
    put(nave,yaw=PI/2);put(portal,(0,X,.36))
    # front gable: stone coping, arches climbing under it, twin window with a colonnette
    for s in(-1,1):
        P=[(s*(Y+.18),E-.12),(0,E+S*(Y+.18)-.12),(0,E+S*(Y+.18)+.18),(s*(Y+.18),E+.18)];prism(P,X-.6,X+.12,'y','warm stone');prism([(s*(Y-.58),0),(s*(Y+.02),0),(s*(Y+.02),E-.04),(s*(Y-.58),E+.26)],X-.04,X+.14,'y','warm stone',.95)
        k=9 if near() else 5;a,z_=(Y-.55,E+.26),(0,E-.12+S*(Y+.18));put(lambda:archetti(*(((-a[0],a[1]),(-z_[0],z_[1])) if s<0 else (z_,a)),k,.09),(0,X,0))
    if near():
        c(.055,.95,(0,X-.12,5.5),'grey stone',n=8);b((.16,.3,.14),(0,X-.13,6.0),'warm stone');[(b((.44,.02,1.2),(s*.32,X-.27,5.65),'window'),put(lambda:stones(.23,1.02,-.03,.035,'warm stone',.18,n=7),(s*.32,X,5.05))) for s in(-1,1)];b((1.5,.24,.1),(0,X+.02,5.0),'warm stone')
    else:[card(.42,1.15,(s*.32,X+.05,5.6),'window') for s in(-1,1)]
    # bell gable
    o=prism([(-1.45,7.0),(1.45,7.0),(1.45,9.9),(0,10.65),(-1.45,9.9)],X-.62,X-.02,'y','ashlar');cutout(o,[(vault(.85,1.6),-.9,.4,(s*.62,X-.02,8.15),0) for s in(-1,1)],'warm stone');b((3.15,.8,.14),(0,X-.32,8.0),'warm stone')
    for s in(-1,1):
        if near():put(lambda:stones(.425,1.175,-.02,.04,'warm stone',.18,n=9),(s*.62,X-.02,8.15))
        l([(0,.50),(.07,.49),(.11,.42),(.14,.18),(.21,.03),(.2,0),(.17,.03),(0,.06)],(s*.62,X-.32,8.62),'copper',n=12);beam((s*.62-.43,X-.32,9.2),(s*.62+.43,X-.32,9.2),.1,.12,'timber');near() and (c(.035,.12,(s*.62,X-.32,8.6),'iron',n=6),b((.05,.05,.1),(s*.62,X-.32,9.13),'iron'))
    put(lambda:gable(-.3,.3,-1.45,1.45,9.95,.5,.3,.14,hue,False),(0,X-.32,0),PI/2);near() and (t([(0,X-.3,10.7),(0,X-.3,11.7)],.025,'iron',5),t([(-.25,X-.3,11.4),(.25,X-.3,11.4)],.025,'iron',5))
    # apse
    n=8;R_=2.55;V=lambda r_,i:(r_*math.cos(PI+PI*i/n),-X+.05+r_*math.sin(PI+PI*i/n));o=prism([V(R_,i) for i in range(n+1)],-2.5,4.35,'z','ashlar')
    for r_,z,h in((R_+.12,4.2,.16),(R_+.24,4.36,.14),(R_+.1,.3,.2)):prism([V(r_,i) for i in range(n+1)],z,z+h,'z','warm stone')
    D=(R_+.4)*math.cos(PI/2/n)
    for i in range(n):p,q=V(R_+.4,i),V(R_+.4,i+1);w=math.dist(p,q);pitch((*p,4.5),(*q,4.5),.52,[0,w/2,w],[0,D,0],.2,hue,False)
    for i in(1,4,6) if near() else(4,):
        a=PI+PI*(i+(.5 if i!=4 else 0))/n;r_=R_*math.cos(PI/2/n) if i!=4 else R_
        put(lambda:[b((.26,.06,1.3),(0,.0,.65),'shade'),*([stones(.13,1.17,-.02,.05,'warm stone',.15,n=5),b((.13,.1,1.17),(-.2,.0,.58),'warm stone'),b((.13,.1,1.17),(.2,.0,.58),'warm stone'),b((.6,.16,.09),(0,.02,-.04),'warm stone')] if near() else [])] and None,(r_*math.cos(a),-X+.05+r_*math.sin(a),1.9),a-PI/2)
    [b((3.4+.7*i,.9+.35*i,.18),(0,X+.3+.17*i,.27-.18*i),'warm stone',.02) for i in(0,1)];b((4.1,1.3,2.5),(0,X+.5,-1.26),'ashlar');[b((1.5,.42,.12),(s*2.75,X+.35,.45),'warm stone') and [b((.2,.36,.42),(s*2.75+k*.5,X+.35,.2),'ashlar') for k in(-1,1)] for s in(-1,1)]
    solid(-Y,Y,-X,X,8);solid(-2.4,2.4,-X-2.4,-X,4.4)
def rudere():
    """Ruin of a watch tower: one corner still wears its battlements, the opposite one has come down in a heap."""
    W,T=3.6,1.05;G_=random.Random(11);H={0:13.2,1:9.6,2:3.4,3:10.8}   # heights at the corners: front left, front right, back right, back left
    def wall(i,at,yaw,w,dip):
        """One side as an outer and a lower inner skin, both broken along their courses."""
        for y0,y1,low in((-.5,0,0),(-T,-.5,.75)):
            w_=w-(.5 if y1<0 else 0);x=-w_;O=[(-w_,-2.5),(w_,-2.5)];top=[];wild=0
            while x<w_-.01:
                d=G_.uniform(.34,.75);d=w_-x if w_-x-d<.25 else d;f=(x+d/2+w)/2/w;tall=(i==0 and f<.30) or (i==3 and f>.70);wild=min(.9,max(-.9,wild+G_.uniform(-.75,.75)));z=H[i]*(1-f)+H[(i+1)%4]*f-dip*math.sin(PI*f)**1.5-low*G_.uniform(.6,1.3)+wild
                z=13.0-low*.5 if tall else max(.4,round(z/.4286)*.4286);top+=[(x,z),(x+d,z)]
                if near() and not tall and G_.random()<.6:v,h=d*G_.uniform(.35,.8),G_.uniform(.16,.34);b((v,.42,h),(x+v/2+.02,(y0+y1)/2,z+h/2-.02),'ashlar',.03,G_.uniform(.8,1.05))
                x+=d
            o=prism(O+top[::-1],y0,y1,'y','ashlar' if y1==0 else 'rubble grey');S_=[(rect(.16,1.35),-1.2,.3,(u,0,z),0) for u,z in SLIT[i]] if y1==0 and near() else [];cutout(o,S_,'shade');yield o
    SLIT={0:((-1.6,8.6),(.9,5.6)),1:((-1.8,5.2),),2:(),3:((.6,7.4),(-1.2,3.8))}
    for i,(at,yaw,w,dip) in enumerate((((0,W,0),0,W,1.8),((W,0,0),-PI/2,W-.5,2.6),((0,-W,0),PI,W,.4),((-W,0,0),PI/2,W-.5,1.2))):
        def side():
            for o in wall(i,at,yaw,w,dip):
                if i==0:cutout(o,[(vault(1.15,2.1),-1.3,.3,(-.2,0,2.6),0)],'grey stone')
            if near():[b((.2,.1,1.5),(u+s*.19,.0,z+.67),'warm stone') for u,z in SLIT[i] for s in(-1,1)]
            if i==0:put(lambda:stones(.575,1.525,-.05,.05,'warm stone',.3,n=9),(-.2,0,2.6))
            if near():[b((.16,.03,.16),(u,.0,z),'shade') for u,z in PUT[i]]
        PUT={0:[(u,z) for z in(4.0,7.2) for u in(-2.6,-.6)]+[(-2.7,10.0)],1:[(u,z) for z in(4.0,6.4) for u in(-2.6,)],2:[],3:[(u,z) for z in(4.0,7.2) for u in(-1.8,1.9)]};put(side,at,yaw)
    # sloping foot
    V=[(s*(W+k),t_*(W+k),z) for k,z in((1.15,-2.5),(.02,2.4)) for s,t_ in((1,1),(-1,1),(-1,-1),(1,-1))];o=mesh('p',V,[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],'rubble grey',False);m=bmesh.new();m.from_mesh(o.data);bmesh.ops.recalc_face_normals(m,faces=m.faces);m.to_mesh(o.data);m.free()
    b((2*W-1,2*W-1,3.0),(0,0,-1.1),'rubble grey',0,.8)
    # corbels and swallow-tailed battlements on the standing corner
    for yaw,at in((0,(0,W,0)),(PI/2,(-W,0,0))):
        def crown():
            u0,u1=(-W-.35,-1.5) if yaw==0 else (1.9,W+.35);n=round((u1-u0)/.55);[b((.2,.5,.34),(u0+.3+i*(u1-u0-.4)/max(1,n-1),.12,12.25),'warm stone',.03,Q.uniform(.85,1.05)) for i in range(n)];b((u1-u0,.95,.5),((u0+u1)/2,-.12,12.68),'ashlar');k=0
            for x in np.arange(u0+.02,u1-.7,1.25) if yaw==0 else [u1-.97]:w=.9;h=1.15+.0*k;prism([(x,12.9),(x+w,12.9),(x+w,12.95+h),(x+w/2,12.95+h-.38),(x,12.95+h)] if k<2 else [(x,12.9),(x+w,12.9),(x+w,13.3),(x+w*.5,13.6),(x,13.5)],-.15,.34,'y','ashlar',.95);k+=1
        put(crown,at,yaw)
    # rubble: a heap in the breach, blocks rolled away
    N_,M_=(16,7) if near() else (8,3);hill=lambda x,y:max(-.3,1.9-.40*math.hypot(x-2.7,y+2.9)+.22*math.sin(2.1*x+1.3*y)+.13*math.sin(3.7*y-2.2*x)+.09*math.sin(6.1*x+5*y));V=[(2.7,-2.9,hill(2.7,-2.9))]+[(2.7+q*math.cos(a),-2.9+q*math.sin(a),hill(2.7+q*math.cos(a),-2.9+q*math.sin(a))) for j in range(M_) for i in range(N_) for a,q in[(2*PI*i/N_,5.6*(j+1)/M_)]]
    mesh('heap',V,[(0,1+i,1+(i+1)%N_) for i in range(N_)]+[(1+j*N_+i,1+(j+1)*N_+i,1+(j+1)*N_+(i+1)%N_,1+j*N_+(i+1)%N_) for j in range(M_-1) for i in range(N_)],'gravel',False)
    for k in range(125 if near() else 26):
        a=G_.uniform(0,2*PI);d=.3+5.2*G_.random()**.8;big=G_.uniform(.26,.62)*(1 if near() else 1.7);x,y=2.7+d*math.cos(a),-2.9+d*math.sin(a);inside=max(abs(x),abs(y))<W-.2;z=hill(x,y)
        if z>-.25 and not (W-1.1<max(abs(x),abs(y))<W+.1 and z<1):pose(b((big*1.4,big*.95,big*.72),(0,0,0),G_.choice(['warm stone','grey stone','grey stone','ashlar']),.05 if k%2 else 0,G_.uniform(.6,.95)),(x,y,z+big*.12),G_.uniform(-.5,.5),G_.uniform(-.5,.5),G_.uniform(0,6))
    creeper(-2.2,W,0,2.4,6.4,120,1,0,(.6,.72,.5));creeper(-W,-1.6,0,2.0,5,80,1,PI/2,(.6,.72,.5))
    solid(-W-.6,W+.6,-W-.6,W+.6,9);post(4.6,-3.6,1.6,1.2)

# ---- working buildings ----
def lettering(body_,at,size,mat,facing='Y',depth=.03):
    """Standing letters; the distant version keeps their faces only."""
    text('t',body_,at,size,mat,facing,depth if near() else 0)
def rounded(x,y,r,n=5):
    """Rectangle of half sizes x, y with round corners."""
    n=n if near() else 1;return [(cx+r*math.cos(a+k*PI/2/n),cy+r*math.sin(a+k*PI/2/n)) for cx,cy,a in((x-r,y-r,0),(r-x,y-r,PI/2),(r-x,r-y,PI),(x-r,r-y,3*PI/2)) for k in range(n+1)]
def tyre_(r,w,rim,mat='cream',lugs=0,n=20):
    """Wheel standing on the ground at the origin, axle along Y, hub side towards +Y and -Y alike; lugs: tractor cleats."""
    l([(rim-.02,-w/2+.03),(r*.93,-w/2),(r,-w/2+.04),(r,w/2-.04),(r*.93,w/2),(rim-.02,w/2-.03)] if near() else [(rim,-w/2),(r,-w/2+.03),(r,w/2-.03),(rim,w/2)],(0,0,r),'rubber','Y',n);dish=[(0,.24),(.3,.25),(.34,.08),(.88,.10),(1,.42)] if near() else [(0,.15),(1,.42)];[l([(rim*q,s*w*y) for q,y in dish][::s],(0,0,r),mat,'Y',n) for s in(-1,1)]
    if near():
        for i in range(lugs):
            for s in(-1,1):a=2*PI*(i+.25*s)/lugs;pose(b((.045,w*.56,.07),(0,0,0),'rubber'),(r*math.sin(a),s*w*.24,r+r*math.cos(a)),0,a,s*.62)
def pump(k):
    """Petrol pump of the sixties: two-tone body, dial, globe, hose."""
    b((.66,.5,.1),(0,0,.05),'iron');b((.58,.42,.8),(0,0,.5),'enamel red',.035);b((.58,.42,.6),(0,0,1.2),'enamel cream',.05);b((.6,.44,.035),(0,0,.9),'chrome')
    for f,s in(('Y',1),('-Y',-1)):keep(panel((0,s*.214,1.26),(.34,.34),f,'posters',poster(11)));keep(panel((0,s*.214,.55),(.34,.34),f,'roadsigns',sign(13)))
    c(.05,.12,(0,0,1.55),'chrome',n=8);l([(0,-.09),(.14,-.085),(.2,-.03),(.2,.03),(.14,.085),(0,.09)],(0,0,1.79),'lamp','Y',14)
    if near():
        b((.05,.12,.24),(k*.315,.05,1.1),'iron');beam((k*.36,.05,1.0),(k*.36,.14,1.24),.035,.05,'steel');t([(k*.36,.05,1.0),(k*.42,.04,.62),(k*.40,.02,.22),(k*.33,-.02,.2),(k*.31,-.05,.7)],.016,'black',5);b((.36,.012,.05),(0,.216,1.02),'black')
def drum(x,y,mat,h=.88,r=.29):c(r,h,(x,y,h/2),mat,n=16);near() and [l([(r,z-.015),(r+.014,z),(r,z+.015)],(x,y,0),mat,n=16) for z in(h*.33,h*.66,h-.02)]
def distributore():
    """Roadside petrol station of the sixties: slim canopy with standing letters, two pumps, glazed kiosk, price board."""
    [b((2.96,3.26,.5),(-6+3*i,-7.1+3.3*j,-.21),'concrete',0,Q.uniform(.80,1.02)) for i in range(5) for j in range(4)];b((15,13.2,2.5),(0,-2.15,-1.27),'tar');E='enamel cream';R_='enamel red'
    prism(rounded(2.75,.6,.6),-.1,.19,'z','concrete');prism(rounded(2.77,.62,.62),.05,.14,'z','yellow')
    [put(lambda:pump(k),(k*.85,0,.19)) for k in(-1,1)]
    for x in(-2.15,2.15):b((.5,.4,.12),(x,0,.24),'iron');[beam((x,0,.2),(x+s*.62,0,4.25),.13,.15,E) for s in(-1,1)]
    prism(rounded(4.6,3.3,.5),4.2,4.56,'z',E);prism(rounded(4.615,3.315,.515),4.27,4.44,'z',R_);prism(rounded(4.45,3.15,.4),4.55,4.58,'z','tar');[(b((.22,1.9,.05),(x,y,4.18),'lamp'),b((.34,2.0,.04),(x,y,4.195),'aluminium')) for x in(-2.6,0,2.6) for y in(-1.6,1.6) if near() or x==0]
    lettering('VESPROIL',(0,3.02,5.02),1.0,R_);near() and [b((7.0,.05,.05),(0,2.97,z),'steel') for z in(4.62,4.74)];near() and [b((.04,.04,.3),(x,2.95,4.66),'steel') for x in(-3.2,-1.6,0,1.6,3.2)]
    # kiosk
    o=b((6.6,3.6,5.45),(0,-6.6,.225),'white wall');y=-4.8;G=[((.95,1.55,.75,4.3),0),((-2.3,.05,2.3,1.1),1)]
    cutout(o,[(rect(4.2,1.8),-.14,.3,(1.0,y,.85),0),(rect(1.0,2.35),-.14,.3,(-2.1,y,.05),0),(rect(2.4,1.8),-.14,.3,(3.3,-6.2,.85),-PI/2)],'white')
    def glazing(w,h,n):b((w,.02,h),(0,-.11,h/2),'window');[b((.06,.08,h),(-w/2+w*i/n,-.08,h/2),'aluminium') for i in range(n+1)];[b((w,.08,.06),(0,-.08,q),'aluminium') for q in(.03,h-.03,h*.72)]
    put(lambda:glazing(4.2,1.8,4),(1.0,y,.85));put(lambda:glazing(1.0,2.35,1),(-2.1,y,.05));put(lambda:glazing(2.4,1.8,2),(3.3,-6.2,.85),-PI/2);near() and b((.04,.06,.5),(-1.75,y-.03,1.15),'chrome')
    b((4.3,.08,.72),(1.0,y+.02,.42),R_);b((.08,2.5,.72),(3.32,-6.2,.42),R_);prism([(p,q-6.35) for p,q in rounded(3.95,2.35,.5)],2.92,3.16,'z',E);prism([(p,q-6.35) for p,q in rounded(3.965,2.365,.515)],2.99,3.09,'z',R_);keep(panel((-1.32,y+.012,1.75),(.42,.42),'Y','posters',poster(9)));keep(panel((-2.95,y+.012,1.7),(.5,.5),'Y','roadsigns',sign(13)))
    if near():
        lettering('BAR',(1.6,y+.03,2.78),.22,R_,depth=.01);b((1.5,.32,.04),(2.2,y+.25,.62),'steel');b((1.5,.32,.04),(2.2,y+.25,.22),'steel');[b((.03,.3,.8),(2.2+s*.74,y+.25,.42),'steel') for s in(-1,1)];[c(.06,.2,(1.56+.16*i,y+.26+.06*(j-.5),.74-.4*j),Q.choice([R_,'yellow','blue','green']),n=8) for i in range(9) for j in(0,1)]
        [l([(.17,-.09),(.3,-.09),(.33,-.05),(.33,.05),(.3,.09),(.17,.09)],(-3.75+Q.uniform(-.02,.02),-5.4,.12+.185*i),'rubber',n=16) for i in range(4)];drum(-3.85,-6.4,'blue');drum(-3.8,-7.05,'rust');put(assets.gas_bottles,(3.75,-5.1,.03));[pot(x,-4.3,.03,.24,3) for x in(-1.45,-2.8)]
        c(.05,1.25,(4.1,.9,.62),R_,n=8);b((.26,.18,.36),(4.1,.9,1.3),R_,.02);t([(4.1,1.0,1.2),(4.15,1.12,.8),(4.35,1.1,.2),(4.5,.95,.06),(4.3,.7,.05),(4.05,.75,.05)],.014,'black',5);keep(panel((4.1,1.0,1.32),(.16,.16),'Y','posters',poster(11)))
        put(assets.bench,(-5.6,-6.6,.03),-PI/2);put(assets.bin_iron,(-5.6,-5.2,.03),-PI/2)
    # price board
    x,y=6.7,3.4;c(.07,4.6,(x,y,2.2),'white',n=10);b((1.06,.18,1.56),(x,y,2.9),R_);b((1.2,.18,1.2),(x,y,4.45),E,.03)
    for f,s in(('Y',1),('-Y',-1)):keep(panel((x,y+s*.093,2.9),(.98,1.48),f,'roadsigns',sign(15)));keep(panel((x,y+s*.093,4.45),(1.12,1.12),f,'roadsigns',sign(13)))
    solid(-3.3,3.3,-8.4,-4.8,3.1);solid(-2.75,2.75,-.6,.6,1.9);post(6.7,3.4,.09,5);post(4.1,.9,.12,1.4)
def torchio():
    """Hand press: stone bed, slatted basket, iron screw."""
    c(.75,.3,(0,0,.15),'grey stone',n=14);c(.46,.7,(0,0,.72),'wood',n=14);near() and [l([(.46,z-.03),(.475,z-.03),(.475,z+.03),(.46,z+.03)],(0,0,0),'rust',n=14) for z in(.5,.94)];c(.04,1.7,(0,0,1.0),'iron',n=8);c(.4,.08,(0,0,1.1),'dark wood',n=12);b((.3,.16,.16),(0,0,1.62),'rust');beam((-.7,.05,1.62),(.7,-.05,1.62),.05,.05,'wood')
def lying(r,L,at,yaw=0):
    """Barrel on its side, head towards +Y."""
    def f():
        l([(0,-L/2+.03),(r*.78,-L/2+.03),(r*.82,-L/2),(r*.96,-L*.22),(r,0),(r*.96,L*.22),(r*.82,L/2),(r*.78,L/2-.03),(0,L/2-.03)],(0,0,r),'wood','Y',14)
        near() and [l([(q*r,y-.025),(q*r+.012,y-.025),(q*r+.012,y+.025),(q*r,y+.025)],(0,0,r),'rust','Y',14) for q,y in((.86,-L*.42),(.97,-L*.2),(.97,L*.2),(.86,L*.42))]
    put(f,at,yaw)
def cantina():
    """Wine cellar of an estate: brick-trimmed doors, a gabled front with iron letters, casks inside and out."""
    hue=(.99,.96,.94);D=barn_door(2.6,3.2,'tint wood','mattoni');O=win(1.0,.8,None,trim='mattoni',grille=True);W=win(.95,1.2,'closed','tint wood',trim='mattoni')
    o=body(-9.2,5.0,-4.6,4.4,5.5,.33*4.5,'rose wall',[('f',-7.1,0,2.6,3.2,D,1,.4),('f',3,0,2.6,3.2,D,1,.4),('f',-7.1,4.1,1.0,.8,O,0,.25),('f',3,4.1,1.0,.8,O,0,.25),*[('k',x,3.4,*((.95,1.2,W) if x%2 else (1.0,.8,O)),0,.25) for x in(-7,-4,-1,2)],('k',-5.5,0,1.2,2.2,plank_door(1.2,2.2,'tint wood','mattoni'),0,.25),('l',0,3.6,.95,1.2,W,0,.25),('l',-2,0,2.2,2.8,barn_door(2.2,2.8,'tint wood','mattoni'),1,.35)])
    front=prism([(-5.1,-2.5),(.9,-2.5),(.9,6.2),(-.4,6.4),(-1.2,7.35),(-3.0,7.35),(-3.8,6.4),(-5.1,6.2)],4.3,5.35,'y','rose wall')
    for k in(o,front):cutout(k,[(rect(5.2,4.6),0,3.9,(-2.1,.2,.06),0)],'old plaster') if k is o else cutout(k,[(vault(2.9,3.6),-1.4,.4,(-2.1,5.35,.06),0)],'mattoni')
    cutout(o,[(vault(2.9,3.6),-.6,1,(-2.1,4.4,.06),0)],'mattoni');[dado(k,.8,'rubble') for k in(o,front)];b((5.1,4.9,.08),(-2.1,2.7,.03),'grey stone')
    put(lambda:stones(1.45,2.15,-.03,.06 if near() else .08,'mattoni',.36,n=17,proud=.02),(-2.1,5.35,.06));gable(-9.2,5.0,-4.6,4.4,5.5,.33,hue=hue);P=[(.9,6.2),(-.4,6.4),(-1.2,7.35),(-3.0,7.35),(-3.8,6.4),(-5.1,6.2)]
    for p,q in zip(P,P[1:]):d=Vector((q[0]-p[0],0,q[1]-p[1])).normalized()*.05;beam((p[0]-d.x,4.83,p[1]+.05-d.z),(q[0]+d.x,4.83,q[1]+.05+d.z),1.2,.11,'warm stone')
    b((6.1,.12,.16),(-2.1,5.38,4.75),'warm stone');lettering('CANTINE',(-2.1,5.37,6.0),.72,'iron');lettering('VESPRO',(-2.1,5.37,5.25),.62,'iron');[quoins(x,y,.8,5.2 if y<5 else 6.0,sx,sy,'mattoni',.3) for x,y,sx,sy in((-9.2,4.4,-1,1),(-9.2,-4.6,-1,-1),(5.0,-4.6,1,-1),(-5.1,5.35,-1,1),(.9,5.35,1,1))]
    for x in(-3.6,-.6):
        l([(0,.25),(.86,.25),(.95,1.2),(.86,2.2),(0,2.15)],(x,1.35,0),'wood',n=16);near() and ([l([(q,z-.04),(q+.012,z-.04),(q+.012,z+.04),(q,z+.04)],(x,1.35,0),'rust',n=16) for q,z in((.885,.5),(.945,1.0),(.945,1.4),(.89,1.95))],b((.4,.06,.5),(x,2.25,.75),'dark wood'),c(.03,.2,(x,2.4,.5),'brass','Y',6));b((1.7,1.7,.25),(x,1.35,.13),'timber')
    body(4.9,9.4,-3.8,3.2,3.4,.35*3.5,'rubble',[('f',7,0,1.2,2.2,plank_door(1.2,2.2,'tint wood','mattoni'),0,.25),('r',0,1.3,.95,1.1,win(.95,1.1,mat='tint wood',trim='mattoni'),0,.22),('k',7,1.3,.95,1.1,W,0,.22)]);gable(5.35,9.4,-3.8,3.2,3.4,.35,hue=(.93,.92,.92))
    # the yard: casks on a rack, a press, crates of grapes
    [beam((3.95,y,.09),(6.6,y,.09),.12,.16,'timber') for y in(4.95,5.55)];[lying(.33,.95,(4.35+.72*i,5.25,.17)) for i in range(3)];[lying(.33,.95,(4.71+.72*i,5.25,.74)) for i in range(2)];near() and [put(lambda:cask(.3,.86),(x,y,0)) for x,y in((-8.75,5.0),(-5.55,5.75))]
    put(torchio,(1.75,5.6,0),.4)
    if near():
        for i,(x,y,z,a) in enumerate(((7.9,3.75,0,.1),(8.0,3.72,.3,-.1),(8.75,3.8,0,-.15))):
            def crate_():b((.6,.4,.28),(0,0,.14),'pale wood');b((.54,.34,.02),(0,0,.285),'grape');[e((.17,.14,.12),(-.2+.13*j,-.1+.1*q,.30),'grape',5) for j in range(4) for q in range(3)]
            put(crate_,(x,y,z),a)
    [pot(x,5.75,0,.3,k,1.3) for x,k in((-4.3,3),(.35,3))];creeper(-9.0,4.4,0,1.6,5.0,70,1);comignolo(-7.6,-1.4,6.6,1.2,.6,.5);ties(4.4,3.7,(-8.9,4.75));near() and put(assets.wall_lamp,(-2.1,5.35,4.5))
    solid(-9.2,5.0,-4.6,.3,6);solid(-9.2,-4.7,.3,4.4,6);solid(.5,5.0,.3,4.4,6);solid(-5.1,-3.55,4.4,5.35,6);solid(-.65,.9,4.4,5.35,6);solid(4.9,9.4,-3.8,3.2,4);solid(3.95,6.6,4.8,5.7,1.4);post(1.75,5.6,.75,1.5)
def tool(at,lean,head):
    """Long-handled tool leaning on a wall behind it."""
    def f():t([(0,.36,.03),(0,0,1.45)],.016,'pale wood',5);{'shovel':lambda:pose(b((.22,.02,.3),(0,0,0),'steel'),(0,.40,.12),-.25),'rake':lambda:(b((.42,.03,.03),(0,.36,.05),'rust'),[b((.012,.07,.012),(-.18+.06*i,.41,.05),'rust') for i in range(7)]),'hoe':lambda:pose(b((.18,.16,.015),(0,0,0),'rust'),(0,.44,.05),.3)}[head]()
    near() and put(f,at,lean)
def barrow():
    """Wheelbarrow, handles towards +Y."""
    l([(.05,-.03),(.15,-.04),(.19,-.02),(.19,.02),(.15,.04),(.05,.03)],(0,0,0),'rubber','X',12).matrix_world=Matrix.Translation((0,-.62,.19));[t([(s*.06,-.62,.19),(s*.22,-.1,.42),(s*.26,.72,.56)],.017,'steel',5) for s in(-1,1)];[t([(s*.22,.2,.46),(s*.24,.3,.02)],.015,'steel',5) for s in(-1,1)]
    V=[(-.2,-.38,.44),(.2,-.38,.44),(.22,.22,.44),(-.22,.22,.44),(-.32,-.56,.72),(.32,-.56,.72),(.34,.36,.72),(-.34,.36,.72)];thicken(mesh('tray',V,[(3,2,1,0),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],'green',False),.012,0)
def capanno():
    """Tool shed of weathered boards on a stone footing, with a water butt and tools."""
    X,Y=1.75,1.3;Z=lambda y:2.12+.24*(Y-y);b((2*X+.16,2*Y+.16,2.62),(0,0,-1.19),'rubble grey');prism([(-Y+.03,.1),(Y-.03,.1),(Y-.03,Z(Y)-.02),(-Y+.03,Z(-Y)-.02)],-X+.03,X-.03,'x','shade')
    def boards(L,top,skip=()):
        n=round(L/.19) if near() else 3;w=L/n
        for i in range(n):
            u=-L/2+(i+.5)*w
            g=.006 if near() else 0
            if not any(p<u<q for p,q in skip):prism([(u-w/2+g,.12),(u+w/2-g,.12),(u+w/2-g,top(u+w/2)),(u-w/2+g,top(u-w/2))],-.018,.018,'y','grey wood',Q.uniform(.72,1.1) if near() else .92)
    put(lambda:boards(2*X,lambda u:Z(Y)-.03,((-1.25,-.32),) if near() else ()),(0,Y,0));put(lambda:boards(2*X,lambda u:Z(-Y)-.03),(0,-Y,0),PI);put(lambda:boards(2*Y,lambda u:Z(-u)-.03),(X,0,0),-PI/2);put(lambda:boards(2*Y,lambda u:Z(u)-.03),(-X,0,0),PI/2);shed(-X,X,-Y,Y,Z(Y)+.1,.24,.35,.25,(.90,.92,.90))
    if near():
        put(lambda:([b((.226,.04,1.90),(-.34+.228*i,0,.95),'tint wood',0,Q.uniform(.85,1.05)) for i in range(4)],[b((.86,.03,.1),(0,.035,z),'tint wood',0,.85) for z in(.3,1.55)],beam((-.36,.035,.36),(.36,.035,1.5),.03,.1,'tint wood',0,.85),[b((.34,.012,.035),(-.26,.055,z),'iron') for z in(.3,1.55)],b((.04,.05,.12),(.36,.045,.98),'iron')),(-.785,Y+.0,.1));[b((.09,.06,2.0),(-.785+s*.52,Y+.01,1.1),'grey wood',0,.8) for s in(-1,1)];b((1.13,.06,.1),(-.785,Y+.01,2.06),'grey wood',0,.8)
        [b((.08,.05,.54),(.95+s*.36,Y+.03,1.42),'white') for s in(-1,1)];[b((.8,.06,.08),(.95,Y+.032,z),'white') for z in(1.11,1.73)];b((.66,.02,.55),(.95,Y+.025,1.42),'window');b((.03,.05,.55),(.95,Y+.035,1.42),'white')
    else:card(.95,1.95,(-.785,Y+.05,1.05),'tint wood');card(.75,.62,(.95,Y+.05,1.42),'window')
    drum(X+.42,.75,'blue',.95,.3);near() and (t([(-X-.24,Y+.40,2.10),(X+.28,Y+.40,2.07)],.05,'zinc',6),t([(X+.24,Y+.40,2.06),(X+.27,Y+.36,1.92),(X+.42,.86,1.62),(X+.42,.78,.97)],.032,'zinc',6));[tool((x,Y+.03,0),a,h) for x,a,h in((.1,.1,'shovel'),(.3,-.08,'rake'),(1.6,.12,'hoe'))];near() and (put(barrow,(-2.35,.2,0),.25),woodpile(1.6,.95,.4,(.4,-Y-.27,0),PI),l([(0,0),(.11,0),(.11,.24),(.05,.29),(.05,.31)],(1.25,Y+.38,0),'zinc',n=9),t([(1.13,Y+.38,.05),(.95,Y+.38,.28)],.014,'zinc',5));creeper(1.6,Y+.03,0,.9,1.9,20,1,size=.34);solid(-X,X,-Y,Y,2.4);post(X+.42,.75,.3,1)
def pensilina():
    """Country bus stop: a rendered shelter with a tiled gable roof, majolica frieze, bench, timetable and stop sign."""
    X,Z=1.95,2.2;b((2*X+.5,2.3,2.62),(0,.15,-1.19),'concrete');b((2*X,.22,Z-.1),(0,-.74,.1+(Z-.1)/2),'cream wall')
    for s in(-1,1):o=prism([(-.63,.1),(.75,.1),(.75,Z),(-.05,Z+.36),(-.85,Z),(-.63,Z)],*sorted((s*X,s*(X-.22))),'x','cream wall');cutout(o,[(rect(.72,.95),-.5,.5,(s*(X-.11),.10,1.02),PI/2)],'reveal')
    beam((-X-.15,.66,Z-.02),(X+.15,.66,Z-.02),.16,.18,'timber');beam((-X-.15,-.05,Z+.24),(X+.15,-.05,Z+.24),.12,.14,'timber');gable(-X,X,-.85,.75,Z+.1,.42,.3,.25,(.97,.95,.93),False)
    [keep(panel((-1.53+.34*i,-.625,1.86),(.34,.34),'Y','posters',poster(12))) for i in range(10)];b((3.5,.05,.05),(0,-.615,1.67),'clay');near() and b((3.5,.05,.04),(0,-.615,2.05),'clay')
    [b((2.6,.09,.04),(-.3,-.52+.11*i,.56),'wood',0,Q.uniform(.85,1.05)) for i in range(4)];[b((.14,.44,.44),(-.3+s*1.0,-.40,.32),'concrete') for s in(-1,1)];near() and b((.68,.03,.68),(1.3,-.625,1.2),'aluminium');keep(panel((1.3,-.606,1.2),(.6,.6),'Y','posters',poster(15)))
    x=2.75;c(.032,3.4,(x,.7,1.3),'galvanised',n=8);b((.62,.03,.62),(x,.75,2.62),'blue');lettering('BUS',(x,.768,2.68),.25,'white',depth=.002)
    if near():text('t','FERMATA',(x,.768,2.44),.105,'white','Y',.002);b((.42,.03,.52),(x,.75,1.7),'aluminium');keep(panel((x,.767,1.7),(.36,.46),'Y','posters',poster(15)));put(assets.bin_iron,(-2.45,.35,0));pot(1.45,.35,.12,.2,3);creeper(-1.75,.75,0,.7,2.1,24,3,size=.34)
    solid(-X,X,-.85,-.63,2.5);solid(-X,-X+.22,-.75,.75,2.5);solid(X-.22,X,-.75,.75,2.5);post(x,.7,.04,2.9)
def pergola():
    """Lunch in the shade: long table under vines on chestnut posts."""
    g=assets.rng;b((5.2,4.2,2.55),(0,0,-1.245),'mattoni')
    for x in(-2.2,0,2.2):
        for y in(-1.65,1.65):t([(x,y,0),(x+Q.uniform(-.04,.04),y,1.3),(x,y,2.5)],.075,'bark',7)
    for y in(-1.65,1.65):t([(-2.75,y,2.55),(0,y,2.58),(2.75,y,2.54)],.07,'bark',7)
    [t([(x,-2.15,2.68),(x+Q.uniform(-.05,.05),2.15,2.69)],.04,'pale bark',5) for x in(np.linspace(-2.5,2.5,8) if near() else(-2.4,0,2.4))];n=250;P=np.c_[g.uniform(-2.8,2.8,n),g.uniform(-2.25,2.25,n),g.uniform(2.66,2.84,n)];keep(foliage(P,.62,1,g,centre=(0,0,-3),tilt=1.9,colour=(.72,.86,.58)))
    a=g.uniform(0,2*PI,70);x,y=np.clip(3.6*np.cos(a),-2.75,2.75),np.clip(3.0*np.sin(a),-2.2,2.2);keep(foliage(np.c_[x,y,2.62-.42*g.random(70)**2],.40,1,g,centre=(0,0,1.2),tilt=1.6,colour=(.75,.9,.6)))
    near() and [t([(x,y,0),(x+.09,y-.05*y,1.1),(x-.06,y*.98,2.2),(x+.3,y*.9,2.7)],.04,'bark',6) for x,y in((-2.32,1.7),(2.32,-1.7))]
    b((2.7,.95,.05),(0,0,.76),'wood');[(b((.09,.8,.08),(s*1.05,0,.70),'timber'),beam((s*1.05,-.36,.02),(s*1.05,.2,.70),.08,.08,'timber'),beam((s*1.05,.36,.02),(s*1.05,-.2,.70),.08,.08,'timber')) for s in(-1,1)]
    for y in(-.85,.85):b((2.5,.3,.05),(0,y,.45),'wood');[b((.07,.26,.43),(s*.95,y,.215),'timber') for s in(-1,1)]
    if near():
        sheet([[(-.55,-.52,.60),(.55,-.52,.60)],[(-.55,-.485,.795),(.55,-.485,.795)],[(-.55,.485,.795),(.55,.485,.795)],[(-.55,.52,.60),(.55,.52,.60)]],'cloth red',.004)
        for i in range(15):x,y=Q.uniform(-2.2,2.2),Q.uniform(-1.7,1.7);l([(0,0),(.035,.05),(.06,.14),(.05,.2),(0,.22)],(x,y,2.36+Q.uniform(-.05,.05)),Q.choice(['grape','grape','apple']),n=6)
        [l([(0,0),(.04,0),(.04,.19),(.015,.25),(.015,.31),(0,.31)],(x,y,.80),m,n=8) for x,y,m in((-.1,.08,'green'),(.75,-.1,'green'))];[c(.032,.1,(x,y,.84),'glazed',n=8) for x,y in((-.35,.3),(.3,.3),(-.3,-.3),(.35,-.28),(-.95,.2))];[c(.12,.012,(x,y,.80),'white',n=12) for x,y in((-.55,.31),(.1,.32),(-.1,-.32),(.58,-.3))];e((.3,.17,.11),(-.85,-.1,.84),'bread',10);l([(0,0),(.07,0),(.15,.08),(.14,.08),(0,.03)],(.4,.05,.79),'clay',n=10);[e((.075,.075,.075),(.4+.06*math.cos(a),.05+.06*math.sin(a),.88),m,6) for a,m in((0,'lemon'),(2,'fruit orange'),(4,'apple'))]
        t([(-2.2,0,2.5),(-1.1,0,2.32),(0,0,2.27),(1.1,0,2.32),(2.2,0,2.5)],.006,'black',4);[(e((.075,.075,.095),(x,0,z-.09),'lamp',7),c(.016,.05,(x,0,z-.03),'black',n=5)) for x,z in((-1.65,2.42),(-1.1,2.32),(-.55,2.29),(0,2.27),(.55,2.29),(1.1,2.32),(1.65,2.42))]
    [post(x,y,.09,2.6) for x in(-2.2,0,2.2) for y in(-1.65,1.65)];solid(-1.35,1.35,-.48,.48,.8)

# ---- along the road ----
def rock(size,at,mat,tone=1,rough=.012,turn=.03):
    """Roughly squared stone: a box with every corner pushed about."""
    o=b(size,(0,0,0),mat,0,tone)
    if near():
        for v in o.data.vertices:v.co+=Vector([Q.uniform(-rough,rough) for _ in range(3)])
        pose(o,at,*[Q.uniform(-turn,turn) for _ in range(3)])
    else:pose(o,at)
    return o
def boulder(w,at,mat='grey stone',tone=1):
    """Loose fieldstone, flat-faceted, half sunk in the ground."""
    m=bmesh.new();bmesh.ops.create_icosphere(m,subdivisions=1,radius=w/2)
    for v in m.verts:v.co=Vector((v.co.x*1.2,v.co.y,v.co.z*.8))*Q.uniform(.82,1.12)
    m.transform(Matrix.Translation(at)@Matrix.Rotation(Q.uniform(0,6),4,'Z'));o=from_bmesh('b',m,mat,False);o['tone']=tone;return o
def line(x,top):near() and SOLID.append([-x,0,x,0,-.5,top])
W_BEAM=[(.060,.440),(.062,.462),(.136,.500),(.140,.522),(.136,.545),(.062,.583),(.062,.607),(.136,.645),(.140,.668),(.136,.690),(.062,.728),(.060,.750)]
def guardrail():
    """Steel W-beam on both sides of its posts, so either side may face the road; 2 m between posts."""
    P=np.array(W_BEAM if near() else [W_BEAM[i] for i in(0,3,5,8,11)]);d=np.gradient(P,axis=0);N=np.c_[d[:,1],-d[:,0]];N/=np.linalg.norm(N,axis=1,keepdims=True);steel=np.array(TOWN['galvanised'][0])
    def sheet_(X,s,off):
        for x0,x1 in zip(X,X[1:]):
            q=np.array([[(x,s*(P[i+k,0]+off),P[i+k,1]) for x,k in((x0,0),(x1,0),(x1,1),(x0,1))] for i in range(len(P)-1)]);n=np.array([[(0,s*u,v) for u,v in((N[i],N[i],N[i+1],N[i+1]) if near() else [np.array((P[i+1,1]-P[i,1],P[i,0]-P[i+1,0]))/math.dist(P[i],P[i+1])]*4)] for i in range(len(P)-1)]);strip(q,n,(0,0),'plain',steel*(.93+.09*np.sin(q[...,:1]*PI/2+q[...,2:]*9))*(1-np.array((.0,.05,.09))*np.clip(np.sin(q[...,:1]*PI+q[...,2:]*21),0,1)),.5);SOUPS[-1]['look'][...,1]=.55
    for s in(-1,1):
        sheet_(np.linspace(-2,2,5) if near() else(-2,2),s,0)
        if near():sheet_((-2,-1.7),s,.004);[b((.028,.014,.028),(x,s*.068,z),'iron') for x in(-1.94,-1.76) for z in(.452,.595,.738)]
    for x in(-1,1):
        b((.055,.10,1.72),(x,0,-.15),'galvanised',0,.82)
        if near():b((.12,.12,.27),(x,0,.595),'galvanised',0,.74);[b((.03,.012,.03),(x,s*.069,.595),'iron') for s in(-1,1)];b((.05,.13,.03),(x,0,.755),'galvanised',0,.8)
    if near():b((.012,.06,.09),(1,0,.80),'galvanised');[b((.006,.05,.06),(1+s*.009,0,.805),'yellow') for s in(-1,1)]
    line(2,.8)
FIELD=['fieldstone','fieldstone','fieldstone grey','warm stone','grey stone']
def muretto():
    """Dry stone wall: battered courses around an earthy core, cap stones across, courses keyed into the next length."""
    side_=lambda z:.25-.07*max(z,0)/.8
    if not near():
        prism([(-.27,-.6),(.27,-.6),(.19,.78),(-.19,.78)],-2,2,'x','drywall',1.0);[b((.62,.38,.14+Q.uniform(-.04,.05)),(-1.67+.667*i,0,.82),'fieldstone',0,Q.uniform(.75,.95)) for i in range(6)];return
    prism([(-.245,-.6),(.245,-.6),(.158,.80),(-.158,.80)],-1.98,1.98,'x','drywall',.62);z=-.45   # close behind the faces: joints, not holes; the road's shoulder lies a course lower than the road
    for j,h in enumerate((.21,.21,.19,.18,.17,.16,.13)):
        for s in(-1,1):
            x=-2+.12*(-1)**j;end=x+4
            while x<end-.01:
                L=Q.uniform(.22,.54)*(1.1-.06*j)
                if end-x-L<.18:L=end-x
                rock((L-.005,.2,h-.003),(x+L/2,s*(side_(z+h/2)-.10+Q.uniform(-.012,.018)),z+h/2),Q.choice(FIELD),Q.uniform(.62,.98),.010,.018);x+=L
        z+=h
    x=-1.95
    while x<2.04:
        L=min(Q.uniform(.24,.5),2.05-x);L=2.05-x if 2.05-x-L<.16 else L;h=Q.uniform(.09,.17);rock((L-.008,Q.uniform(.36,.44),h),(x+L/2,Q.uniform(-.02,.02),z+h/2-.005),Q.choice(FIELD),Q.uniform(.6,1.02),.022,.05);x+=L
    [boulder(Q.uniform(.16,.28),(Q.uniform(-1.8,1.8),s*Q.uniform(.38,.5),-.17),'fieldstone',Q.uniform(.6,.9)) for s in(-1,1,1)];line(2,.92)
def parapetto():
    """Bridge parapet of squared blocks under a weathered coping, flush at both ends."""
    cope=[(-.28,.86),(.28,.86),(.28,.95),(.20,1.0),(-.20,1.0),(-.28,.95)]
    if not near():b((4,.40,1.2),(0,0,.27),'warm stone',0,.86);prism(cope,-2,2,'x','warm stone',.9);return
    b((3.98,.33,1.2),(0,0,.26),'mortar')
    for j,(z,h) in enumerate(((-.32,.32),(.0,.30),(.30,.30),(.60,.26))):
        E=[-2,-1.2,-.4,.4,1.2,2] if j%2 else [-2,-1.6,-.8,0,.8,1.6,2]
        for s in(-1,1):[b((q-p-.012,.2,h-.012),((p+q)/2,s*(.10+Q.uniform(-.004,.006)),z+h/2),'warm stone' if Q.random()<.7 else 'grey stone',0,Q.uniform(.68,1.0)) for p,q in zip(E,E[1:])]
    b((4,.50,.10),(0,0,.04),'warm stone',0,.86);[prism(cope,-2+i+.005,-1+i-.005,'x','warm stone',Q.uniform(.82,1.02)) for i in range(4)];line(2,1.0)
def arcata():
    """One span of a stone viaduct: round arch 6.8 m in radius between half piers, brick vault, corbelled cornice, bare deck at z=0."""
    R_,n=6.8,30 if near() else 10;A=arc(0,-8,R_,0,PI,n);o=prism([(-8,-8),(-8,-.3),(8,-.3),(8,-8),*A],-4.5,4.5,'y','ashlar');m=bmesh.new();m.from_mesh(o.data);bmesh.ops.delete(m,geom=[f for f in m.faces if abs(f.normal.y)<.5 and all(abs(math.hypot(v.co.x,v.co.z+8)-R_)<.01 for v in f.verts)],context='FACES');m.to_mesh(o.data);m.free()
    Y=np.linspace(-4.5,4.5,7 if near() else 2);C=np.array(A);D=(C-(0,-8))/R_;v=np.arange(n+1)*PI*R_/n
    strip([[(*(C[i+a][:1]),Y[j+c_],C[i+a][1]) for a,c_ in((0,0),(1,0),(1,1),(0,1))] for i in range(n) for j in range(len(Y)-1)],np.array([[(-D[i+a][0],0,-D[i+a][1]) for a in(0,1,1,0)] for i in range(n) for j in range(len(Y)-1)]),np.array([[(Y[j+c_]/2,v[i+a]/2) for a,c_ in((0,0),(1,0),(1,1),(0,1))] for i in range(n) for j in range(len(Y)-1)]),'brick',np.array(TOWN['mattoni'][0])*.95,.9)
    for f in(1,-1):
        put(lambda:stones(R_,-8,-.2,.06,'warm stone',.62,n=35,proud=.02),(0,f*4.5,0),0 if f>0 else PI);prism([(-.24,-1.32),(.24,-1.32),(.36,-.38),(-.36,-.38)],*sorted((f*4.4,f*4.66)),'y','warm stone')
        for s in(-1,1):b((.9,.16,7.1),(s*7.55,f*4.52,-4.1),'ashlar',0,.94)
        if near():[b((.26,.34,.24),(-7.6+.8*i,f*4.52,-.50),'warm stone',0,Q.uniform(.8,1.0)) for i in range(20)]
    for s in(-1,1):b((1.338,9.3,.34),(s*7.329,0,-7.83),'warm stone');near() and b((1.26,9.16,.12),(s*7.37,0,-7.60),'warm stone',0,.92)
    b((16,9.4,.22),(0,0,-.11),'warm stone');b((16,9.2,.16),(0,0,-.30),'warm stone',0,.92);[solid(*sorted((s*6.8,s*8)),-4.5,4.5,-.5,-8) for s in(-1,1)]
def pila():
    """One metre of viaduct pier: two courses of big blocks. Copies stack into a pier of any height."""
    if not near():b((2.4,9.0,1),(0,0,-.5),'ashlar');return
    b((2.32,8.92,1),(0,0,-.5),'mortar')
    for j,(X,Y) in enumerate((((-1.2,0,1.2),np.linspace(-4.2,4.2,8)),((-1.2,-.62,.62,1.2),np.r_[-4.2,np.linspace(-3.6,3.6,7),4.2]))):
        z=-.25-.5*j;o=lambda:Q.uniform(-.006,.010);k=lambda:'pier' if Q.random()<.75 else 'pier grey'
        for s in(-1,1):[b((q-p-.014,.34,.486),((p+q)/2,s*(4.33+o()),z),k(),0,Q.uniform(.68,.98)) for p,q in zip(X,X[1:])];[b((.3,q-p-.014,.486),(s*(1.05+o()),(p+q)/2,z),k(),0,Q.uniform(.68,.98)) for p,q in zip(Y,Y[1:])]
    solid(-1.2,1.2,-4.5,4.5,0,-1)

# ---- signs ----
def swell(P,r,n=4):
    """Convex outline (counter-clockwise) grown by r with round corners."""
    n=n if near() else 1;P=[Vector(p) for p in P];out=[]
    for a,p,q in zip(P[-1:]+P[:-1],P,P[1:]+P[:1]):u=math.atan2(-(p-a).x,(p-a).y);v=math.atan2(-(q-p).x,(q-p).y);v+=2*PI*(v<u-1e-6);out+=[(p.x+r*math.cos(u+(v-u)*i/n),p.y+r*math.sin(u+(v-u)*i/n)) for i in range(n+1)]
    return out
def cell(k,w,h):u0,v0,u1,v1=sign(k);return lambda x,z:(u0+(u1-u0)*(.5-x/w),v0+(v1-v0)*(.5-z/h))   # from in front, +X is on the left
def plate(outline,parts,thick=.024):
    """Sign plate facing +Y: pictures (outline, picture coordinates), grey back and rim, nothing hidden behind the picture."""
    fan=lambda P:[[P[0],P[i],P[i+1],P[i+1]] for i in range(1,len(P)-1)];at=lambda F,y:[[(x,y,z) for x,z in f] for f in F];grey=TOWN['plate back'][0]
    for P,uv in parts:F=fan(P);strip(at(F,0),(0,1,0),np.array([[uv(*p) for p in f] for f in F]),'roadsigns',(1,1,1),.5)
    strip(at(fan(outline),-thick),(0,-1,0),(0,0),'plain',grey,.55)
    if near():
        for p,q in zip(outline,outline[1:]+outline[:1]):d=(q[1]-p[1],0,p[0]-q[0]);k=math.hypot(*d);k>1e-6 and strip([[(p[0],0,p[1]),(q[0],0,q[1]),(q[0],-thick,q[1]),(p[0],-thick,p[1])]],np.array(d)/k,(0,0),'plain',np.array(grey)*.8,.5)
def pole(x,top,plates=(),y=-.056,mat='galvanised',r=.03):
    """Tube in the ground with a cap, and clamps where the plates hang."""
    c(r,top+1.1,(x,y,(top-1.1)/2),mat,n=8);near() and [b((.12,.03,.035),(x,y+.022,z),'iron') for z in plates];post(x,y,.045,top)
round_=lambda r:[(r*math.cos(2*PI*i/n),r*math.sin(2*PI*i/n)) for n in[24 if near() else 10] for i in range(n)]
def roadsign(k,w,h,z,outline=None,poles=(0,),mat='galvanised'):
    """Picture k of the atlas on posts, z at its middle; a negative width mirrors it."""
    def f():
        a=abs(w)/2-.04;P=outline(w) if outline else swell([(-a,.04-h/2),(a,.04-h/2),(a,h/2-.04),(-a,h/2-.04)],.04,3);put(lambda:plate(P,[(P,cell(k,w,h))]),(0,0,z));[pole(x,z+h/2-.05 if len(poles)>1 else z+h*.32,(z-h*.25,z+h*.25),mat=mat) for x in poles]
    return f
eight=lambda w:[(.5156*w*math.cos((i+.5)*PI/4),.5156*w*math.sin((i+.5)*PI/4)) for i in range(8)]
three=lambda up:lambda w:swell([(-.4414*w,-.3535*w),(.4414*w,-.3535*w),(0,.41*w)] if up else [(0,-.41*w),(.4414*w,.3535*w),(-.4414*w,.3535*w)],.0586*w,5)
def freccia(k):
    """Direction board on two posts, pointing towards +X and legible from both sides: seen from the front only its ends are mirrored."""
    def f():
        w,h,t_=1.5,.36,.54;u0,v0,u1,v1=sign(k);U=lambda u,z:(u0+(u1-u0)*u,v0+(v1-v0)*(.5-z/h));P=[(-.75,-h/2),(t_,-h/2),(.75,0),(t_,h/2),(-.75,h/2)]
        put(lambda:plate(P,[([(t_,-h/2),(.75,0),(t_,h/2)],lambda x,z:U(.5+x/w,z)),([(-.705,-h/2),(t_,-h/2),(t_,h/2),(-.705,h/2)],lambda x,z:U(.03+(t_-x)/w,z)),([(-.75,-h/2),(-.705,-h/2),(-.705,h/2),(-.75,h/2)],lambda x,z:U(.5+x/w,z))]),(0,.056,2.15));B_=[(-x,z) for x,z in P][::-1];put(lambda:plate(B_,[(B_,cell(k,w,h))]),(0,-.056,2.15),PI)
        for x in(-.45,.3):pole(x,2.36,(2.05,2.25),0);near() and [b((.12,.03,.035),(x,-.022,z),'iron') for z in(2.05,2.25)]
    return f
def cartello_borgo():
    """Town sign on two posts with a little bed of stones and flowers at its foot."""
    roadsign(0,1.5,.93,1.85,poles=(-.5,.5))()
    if near():
        for i in range(15):a=i/15*2*PI;boulder(Q.uniform(.22,.32),(.86*math.cos(a),.32*math.sin(a),.04),Q.choice(FIELD),Q.uniform(.65,1))
        c(.78,.12,(0,0,.03),'soil',n=12).matrix_world=Matrix.Diagonal((1,.36,1,1));g=assets.rng;keep(foliage(np.c_[g.uniform(-.66,.66,16),g.uniform(-.16,.16,16),g.uniform(.16,.34,16)],.36,3,g,centre=(0,0,-.4)));keep(foliage(np.c_[g.uniform(-.66,.66,8),g.uniform(-.16,.16,8),g.uniform(.12,.22,8)],.32,1,g,centre=(0,0,-.4),colour=(.8,.95,.7)))
def delineatore():
    """White edge post with a black band and reflectors: amber ahead, two white ones behind."""
    P=[(-.055,-.045),(.055,-.045),(.035,.045),(-.035,.045)] if near() else [(-.055,-.045),(.055,-.045),(0,.045)];prism(P,-.5,.93,'z','white');prism([(p*1.06,q*1.06) for p,q in P],.72,.93,'z','black');o=prism(P,.93,1.05,'z','white')
    for v in o.data.vertices:v.co.z-=.05*(v.co.y>.0)*(v.co.z>1)
    if near():b((.045,.008,.10),(0,.049,.825),'fruit orange');[b((.03,.008,.05),(s*.022,-.050,.825),'white') for s in(-1,1)]
    else:card(.05,.1,(0,.055,.825),'fruit orange')
    post(0,0,.06,1.05)
def pietra_km():
    """Milestone with a round head, painted and numbered on both sides."""
    head=lambda w,z:[(-w,-.7),(w,-.7),(w,z),*arc(0,z,w,0,PI,10 if near() else 4)[1:-1],(-w,z)];prism(head(.20,.56),-.11,.11,'y','warm stone',.95);b((.52,.34,.7),(0,0,-.27),'grey stone')
    y=.114 if near() else .118;w=.172;P=[(-w,.16),(w,.16),(w,.56),*arc(0,.56,w,0,PI,10 if near() else 4)[1:-1],(-w,.56)];u=cell(14,2*w,.40+w);F=[[P[0],P[i],P[i+1],P[i+1]] for i in range(1,len(P)-1)]
    for s in(1,-1):strip([[(x*s,s*y,z) for x,z in f] for f in F],(0,s,0),np.array([[u(x,z-.16-(.40+w)/2) for x,z in f] for f in F]),'roadsigns',(1,1,1),.8)
    near() and [boulder(.17,(x,y_,.02),'fieldstone',Q.uniform(.6,.9)) for x,y_ in((.34,.12),(-.32,.16),(-.2,-.26))];post(0,0,.2,.75)

# ---- in the fields ----
def palo():
    """Wooden power pole, 8 m: iron-braced cross arm, porcelain insulators on pins, number plate. Wires run along Y."""
    n=10 if near() else 5;l([(.15,-1.5),(.14,0),(.125,3),(.10,8.0),(.03,8.08),(0,8.08)],(0,0,0),'grey wood',n=n);b((1.9,.10,.13),(0,.12,7.45),'grey wood',0,.8);H=((-.82,.12,7.52),(.82,.12,7.52),(0,0,8.05))
    for p in H:
        l([(0,.09),(.045,.09),(.05,.13),(.03,.15),(.045,.17),(.045,.20),(.025,.22),(.03,.25),(0,.26)] if near() else [(.045,.09),(.045,.24),(0,.26)],p,'white',n=8 if near() else 4);c(.012,.14,(p[0],p[1],p[2]+.05),'iron',n=5);wire(p[0],p[1],p[2]+.215)
    if near():
        [beam((s*.58,.10,7.42),(0,.10,6.85),.012,.04,'rust') for s in(-1,1)];c(.016,.34,(0,.06,7.45),'iron','Y',6);b((.2,.012,.28),(0,.140,2.35),'yellow');beam((.03,.149,2.44),(-.02,.149,2.34),.006,.03,'black');beam((.025,.149,2.36),(-.03,.149,2.26),.006,.03,'black');b((.12,.01,.08),(0,.143,1.9),'aluminium');[l([(.133,z),(.140,z+.01),(.140,z+.04),(.133,z+.05)],(0,0,0),'rust',n=10) for z in(1.6,2.7)];t([(.13,-.05,7.3),(.135,-.05,3.0),(.15,-.05,-.3)],.012,'copper',4)
        [boulder(.22,(.24*math.cos(a),.24*math.sin(a),.02),'fieldstone',Q.uniform(.55,.85)) for a in(.4,2.2,3.9,5.2)]
    post(0,0,.15,8)
def pagliaio():
    """Stack of straw bales, stepped to a ridge, a few pulled out in front."""
    U,V,H=.98,.5,.385
    for j,(n,m) in enumerate(((5,5),(5,5),(4,5),(4,3),(3,2),(2,1))):
        if not near():b((n*U,m*V,H),(0,0,(j+.5)*H),'hay',0,.90-.05*(j%2));continue
        for i in range(n):
            for k in range(m):
                if j in(0,1) and 0<i<n-1 and 0<k<m-1:continue
                bale((-(n-1)*U/2+i*U+Q.uniform(-.03,.03),-(m-1)*V/2+k*V+Q.uniform(-.03,.03),j*H),Q.uniform(-.04,.04))
    bale((-1.2,1.75,0),.35);bale((.9,1.95,0),-.8);tool((-2.1,1.35,0),.1,'rake');g=assets.rng
    if near():l([(3.0,-.02),(2.6,.03),(2.0,.05),(0,.05)],(0,0,0),'hay dark',n=16).matrix_world=Matrix.Diagonal((1,.68,1,1));[beam((x,y,.03),(x+.3*math.cos(a),y+.3*math.sin(a),.04),.02,.012,'hay') for x,y,a in zip(g.uniform(-2.9,2.9,30),g.uniform(-2,2.3,30),g.uniform(0,6,30))]
    solid(-2.5,2.5,-1.25,1.25,2.3)
def staccionata():
    """Chestnut paddock fence: split rails nailed to posts, open ends in mid-air so lengths join unseen."""
    for x in(-.75,.75):t([(x,0,-.6),(x+Q.uniform(-.01,.01),0,.5),(x,0,1.22)],.062,'grey wood',7);near() and l([(.064,1.215),(.045,1.25),(0,1.26)],(x,0,0),'grey wood',n=7)
    for z,w in((.42,.055),(.76,.05),(1.08,.055)):
        X=np.linspace(-1.5,1.5,7 if near() else 2);t([(x,.085+(.012*math.sin(5*x+9*z) if abs(x)<1.4 else 0),z+(.012*math.sin(4*x+7*z) if abs(x)<1.4 else 0)) for x in X],w*.85,'grey wood',6);near() and [b((.018,.016,.018),(x,.085+w*.85,z),'rust') for x in(-.75,.75)]
    line(1.5,1.15)
def cancello():
    """Estate gate: two rubble pillars with stone balls, iron leaves with spear heads."""
    for s in(-1,1):
        x=s*2.15;b((.62,.62,4.6),(x,0,-.2),'rubble');b((.78,.78,.14),(x,0,2.16),'warm stone',.02);b((.66,.66,.08),(x,0,2.27),'warm stone');l([(0,0),(.16,0),(.10,.06),(.09,.09),(.17,.16),(.20,.27),(.17,.38),(.09,.45),(0,.47)],(x,0,2.31),'warm stone',n=12);b((.70,.70,.3),(x,0,.13),'warm stone',0,.9);b((.9,.42,3.6),(s*2.86,0,-.75),'rubble');b((1.0,.52,.1),(s*2.86,0,1.10),'warm stone')
        def leaf_():
            W=1.80;near() and [b((.022,.022,h-.1),(x_,0,.1+(h-.1)/2),'iron') for i in range(13) for x_ in[.06+(W-.12)*i/12] for h in[1.45+.42*math.sin((x_/W)*PI/2)]]
            if near():[l([(0,.09),(.022,.0),(0,-.03)],(x_,0,1.45+.42*math.sin((x_/W)*PI/2)+.02),'iron',n=4) for i in range(13) for x_ in[.06+(W-.12)*i/12]];t([(W*k/8,0,1.32+.42*math.sin(k/8*PI/2)) for k in range(9)],.018,'iron',5);[t([(.35+.55*k+r*math.cos(a),0,.62+r*math.sin(a)) for a in np.linspace(0,4.2*PI,18) for r in[.03+.13*a/(4.2*PI)]],.009,'iron',3) for k in range(3)]
            else:[card(.05,1.3,(.1+.32*i,0,.8),'iron') for i in range(6)]
            [b((W,.03,.045),(W/2,0,z),'iron') for z in(.12,.40,.86)];[b((.045,.04,h),(x_,0,h/2+.06),'iron') for x_,h in((.02,1.45),(W-.02,1.85))]
        put(leaf_,(s*1.84,.02*s,0),0 if s<0 else PI)
    if near():b((.05,.08,.18),(0,0,.95),'rust');t([(.10*math.cos(a),.05,.95+.10*math.sin(a)-.08) for a in np.linspace(0,2*PI,9)[:-1]],.012,'rust',4,True)
    [solid(*sorted((s*1.84,s*3.3)),-.31,.31,2.3) for s in(-1,1)];line(1.84,1.8)
def forward(fn):
    """Vehicles are drawn along +X; the model's front looks towards +Y."""
    f=lambda:put(fn,(0,0,0),PI/2);f.__doc__=fn.__doc__;return f
def trattore():
    """Farm tractor of the fifties, make FALCO."""
    R_,r=.70,.36
    for s in(-1,1):
        put(lambda:tyre_(R_,.32,.40,'cream',16),(-.82,s*.70,0));put(lambda:tyre_(r,.15,.20,n=16),(1.12,s*.60,0));A=np.linspace(-.25,2.75,11 if near() else 5);sheet([[(-.82+.79*math.cos(a),s*.90,R_+.79*math.sin(a)-.03),(-.82+.79*math.cos(a),s*.88,R_+.79*math.sin(a)),(-.82+.79*math.cos(a),s*.50,R_+.79*math.sin(a)),(-.82+.42*math.cos(a),s*.485,R_+.42*math.sin(a))] for a in A],'tint',.012 if near() else 0);b((.62,.26,.025),(-.22,s*.33,.50),'iron')
    b((1.75,.28,.30),(.25,0,.64),'iron');b((.72,.44,.52),(-.78,0,.76),'iron',.03);c(.10,1.15,(-.82,0,R_),'iron','Y',10);b((.10,1.10,.09),(1.12,0,.42),'iron');b((.22,.2,.24),(1.12,0,.55),'iron')
    X=((-.24,.255,1.36,.98),(.5,.255,1.35,.98),(1.05,.25,1.32,.98),(1.10,.25,1.31,.62),(1.32,.24,1.26,.62),(1.40,.215,1.19,.64));sheet([[(x,-w,z0),(x,-w,zt-.13),(x,-w*.86,zt-.05),(x,-w*.5,zt-.008),(x,0,zt),(x,w*.5,zt-.008),(x,w*.86,zt-.05),(x,w,zt-.13),(x,w,z0)] for x,w,zt,z0 in X[::-1]],'tint')
    mesh('nose',[(1.392,y,z) for y,z in[(-.215,.64),*[(w*.215,1.19-d) for w,d in((-1,.13),(-.86,.05),(-.5,.008),(0,0),(.5,.008),(.86,.05),(1,.13))],(.215,.64)]],[tuple(range(9))],'tint',False);b((.03,.34,.42),(1.39,0,.90),'shade');b((.05,.5,.34),(-.23,0,1.16),'tint');b((.7,.36,.36),(.42,0,.86),'iron')
    if near():
        [b((.02,.016,.42),(1.412,-.15+.05*i,.90),'aluminium') for i in range(7)];b((.03,.36,.03),(1.412,0,1.125),'chrome')
        for s in(-1,1):
            l([(0,-.10),(.05,-.09),(.085,-.03),(.09,.02),(.075,.03)],(1.30,s*.36,1.12),'tint','X',10);l([(.075,.03),(.04,.042),(0,.045)],(1.30,s*.36,1.12),'chrome','X',10);beam((1.27,s*.2,1.10),(1.27,s*.34,1.10),.03,.03,'iron');text('t','FALCO',(.55,s*.258,1.12),.15,'cream','Y' if s>0 else '-Y',.002);b((.9,.006,.022),(.55,s*.257,1.02),'chrome');t([(-.35,s*.12,.62),(-.42,s*.16,1.0)],.012,'iron',4)
            for i in range(3):c(.045,.10,(.2+.22*i,s*.20,.86),'rust' if s>0 else 'aluminium','Y',7)
            b((.03,.07,.09),(-1.55,s*.72,1.02),'enamel red')
        t([(.2,.24,.86),(.64,.24,.86),(.74,.24,.95),(.74,.20,1.2)],.028,'rust',6);t([(.74,.13,1.25),(.74,.13,1.95),(.70,.13,2.02)],.030,'rust',8);l([(0,-.05),(.055,-.04),(.055,.12),(0,.14)],(.30,-.13,1.38),'iron',n=8);c(.03,.04,(-.05,0,1.375),'chrome',n=8);c(.13,.07,(.35,-.25,.70),'rust','Y',12);b((.24,.14,.16),(.02,-.24,.74),'iron',.01)
        t([(-.2,0,1.2),(-.56,0,1.44)],.018,'iron',6);w=Vector((-.36,0,.24)).normalized();u=Vector((0,1,0));v=w.cross(u);C=Vector((-.57,0,1.45));t([C+.20*(math.cos(a)*u+math.sin(a)*v) for a in np.linspace(0,2*PI,17)[:-1]],.014,'black',5,True);[t([C,C+.2*(math.cos(a)*u+math.sin(a)*v)],.008,'iron',4) for a in(.5,2.6,4.7)]
        [t([(-.42,s*.10,.95),(-.50,s*.14,1.25)],.009,'iron',4) or e((.035,.035,.035),(-.50,s*.14,1.26),'black',5) for s in(-1,1)];t([(1.12,-.5,.36),(1.0,-.3,.44),(.2,-.26,.80)],.013,'iron',4);b((.36,.10,.05),(-1.35,0,.42),'rust');c(.02,.16,(-1.48,0,.45),'iron',n=6);text('t','SI 0417',(-1.50,.0,.98),.09,'black','-X',.001);b((.012,.34,.14),(-1.488,0,.98),'white');b((.05,.9,.05),(-1.46,0,.86),'iron')
    beam((-.78,0,.98),(-1.05,0,1.10),.06,.03,'iron');l([(0,.0),(.15,.01),(.21,.06),(.23,.13),(.215,.13),(.19,.075),(.14,.03),(0,.02)],(-1.02,0,1.10),'iron',n=12);solid(-.92,.92,-1.6,1.45,1.5)
def rimorchio():
    """Harvest trailer heaped with black grapes."""
    [put(lambda:tyre_(.42,.18,.24,'rust'),(-.15,s*.74,0)) for s in(-1,1)];b((.09,1.4,.09),(-.15,0,.42),'iron');[b((2.9,.08,.13),(0,s*.45,.80),'timber') for s in(-1,1)];b((.12,.98,.3),(-.15,0,.6),'iron');b((3.0,1.62,.06),(0,0,.895),'wood')
    for s in(-1,1):
        for i in range(3 if near() else 1):h=.13 if near() else .42;z=.995+.145*i if near() else 1.14;b((3.0,.03,h),(0,s*.80,z),'wood',0,Q.uniform(.8,1.1));b((.03,1.57,h),(s*1.485,0,z),'wood',0,Q.uniform(.8,1.1))
        near() and [b((.06,.04,.52),(x,s*.83,1.14),'timber') for x in(-1.44,-.5,.5,1.44)];beam((1.4,s*.42,.78),(2.35,s*.03,.50),.07,.09,'iron')
    b((.3,.1,.04),(2.42,0,.50),'rust');t([(2.05,.0,.55),(2.05,.0,.02)],.025,'rust',6);c(.07,.03,(2.05,0,.015),'rust',n=8);n,m=(17,9) if near() else (5,4);f=lambda x,y:1.30+.24*(1-(x/1.5)**2)*(1-(y/.8)**2)+(.03*math.sin(17*x+3*y)*math.sin(15*y-4*x) if near() else 0);sheet([[(x,y,f(x,y)) for y in np.linspace(-.78,.78,m)] for x in np.linspace(1.46,-1.46,n)],'grape')['tone']=.62
    if near():
        for i in range(52):x,y=Q.uniform(-1.32,1.32),Q.uniform(-.64,.64);o=e((Q.uniform(.16,.24),.13,.11),(0,0,0),'grape',5);o['tone']=Q.uniform(.55,1.0);pose(o,(x,y,f(x,y)+.015),0,0,Q.uniform(0,6))
        g=assets.rng;P=np.c_[g.uniform(-1.3,1.3,11),g.uniform(-.6,.6,11),np.zeros(11)];P[:,2]=[f(x,y)+.06 for x,y,_ in P];keep(foliage(P,.26,1,g,centre=(0,0,-1),tilt=2,colour=(.8,.9,.6)))
    solid(-.84,.84,-1.5,1.5,1.4);post(0,2.1,.12,.6)
def arnie():
    """Five beehives on a bench of old beams, each painted differently so the bees find home."""
    [b((4.3,.09,.09),(0,y,.30),'grey wood') for y in(-.16,.16)];[b((.14,.44,.26),(x,0,.125),'grey stone') for x in(-1.9,-.65,.65,1.9)]
    for i,m in enumerate(('tint wood','white','yellow','blue','clay')):
        def hive():
            h=.30+.16*(i%3!=1);b((.42,.48,.30),(0,0,.15),m);h>.3 and b((.42,.48,.155),(0,0,.383),'white' if i%2 else m,0,.93);b((.48,.54,.07),(0,0,h+.04),'zinc');b((.40,.10,.02),(0,.28,.01),'grey wood')
            if near():b((.26,.012,.022),(0,.242,.035),'shade');[b((.13,.014,.03),(0,s*.243,.22),'shade') for s in(-1,1)];boulder(.19,(.04,0,h+.12),'fieldstone',.8)
        put(hive,(-1.72+.86*i,Q.uniform(-.02,.02),.345),Q.uniform(-.08,.08))
    solid(-2.15,2.15,-.3,.35,.95)
def barca():
    """Wooden rowing boat, bow towards +X, afloat with its keel at z=0."""
    X=(-1.85,-1.3,-.6,.2,.9,1.5,1.85,2.02);B_=(.46,.58,.66,.66,.56,.35,.16,.015);K=(.12,.05,.0,.0,.03,.13,.28,.46);G=(.58,.54,.51,.51,.55,.62,.69,.76);S=((0,0),(.52,.06),(.84,.24),(.95,.60),(1,1))
    row=lambda i,k,up:[(X[i],s*B_[i]*k*y,K[i]+up+(G[i]-K[i]-up)*z) for s,Z in((-1,S[::-1]),(1,S[1:])) for y,z in Z];I=range(8) if near() else(0,2,4,6,7)
    sheet([row(i,1,0) for i in I],'tint');sheet([row(i,.955,.03) for i in I][:-1]+[[(1.95,p[1]*.5,p[2]) for p in row(7,1,.05)]],'wood')
    r=row(0,1,0);mesh('stern',[(x,y,z) for x,y,z in r]+[(x+.04,y,z) for x,y,z in r],[tuple(range(9)),tuple(range(17,8,-1)),(8,0,9,17)],'tint',False);[t([(X[i],s*B_[i],G[i]) for i in I],.026,'wood',5) for s in(-1,1)]
    inner=lambda x,z:float(np.interp(x,X,B_))*.93*float(np.interp((z-np.interp(x,X,K))/(np.interp(x,X,G)-np.interp(x,X,K)),[q[1] for q in S],[q[0] for q in S]));L=np.linspace(-1.82,1.5,7 if near() else 3);sheet([[(x,-inner(x,.19),.19),(x,inner(x,.19),.19)] for x in L],'grey wood')
    for x in(-1.35,-.2,.95):b((.25,2*inner(x,.44)*(1 if near() else .9),.035),(x,0,.43),'wood')
    if near():
        [t([(X[i]+.2,s*float(np.interp(X[i]+.2,X,B_))*.93*y,float(np.interp(X[i]+.2,X,K))+.05+(float(np.interp(X[i]+.2,X,G)-np.interp(X[i]+.2,X,K))-.05)*z) for s,Z in((-1,S[::-1]),(1,S[1:])) for y,z in Z],.014,'wood',3) for i in range(0,5)]
        for s in(-1,1):t([(-1.55,s*.14,.475),(1.15,s*.24,.475)],.02,'pale wood',6);b((.55,.13,.018),(1.35,s*.25,.478),'pale wood');b((.05,.05,.06),(.2,s*.66,.545),'iron');t([(.2+.032*math.cos(a),s*.66,.60+.032*math.sin(a)) for a in np.linspace(-1.1,4.2,7)],.007,'iron',4)
        [t([(1.28+(.13-.012*k)*math.cos(a),(.13-.012*k)*math.sin(a),.215+.022*k) for a in np.linspace(0,2*PI,11)[:-1]],.013,'pale wood',4,True) for k in range(3)];b((.02,.09,.02),(1.98,0,.70),'iron')
        c(.12,.2,(-1.55,.22,.30),'zinc',n=9,r2=.14)
def pontile():
    """Jetty 12 m along X, the deck 0.6 m over the water; either end can meet the shore."""
    n=62 if near() else 1;w=12/n;[b((w-.018 if near() else w,1.6+(Q.uniform(-.05,.05) if near() else 0),.045),(-6+(i+.5)*w,Q.uniform(-.02,.02) if near() else 0,.578+(Q.uniform(-.004,.004) if near() else 0)),'grey wood',0,Q.uniform(.68,1.1)) for i in range(n)]
    [b((12,.10,.16),(0,s*.55,.475),'grey wood',0,.7) for s in(-1,1)]
    for i,x in enumerate((-5.6,-3.4,-1.2,1.2,3.4,5.6)):
        for s in(-1,1):
            tall=1.25 if (i+(s>0))%3==0 else .5;t([(x,s*.72,-2.5),(x+Q.uniform(-.02,.02),s*.74,tall)],.085,'bark',8);tall>1 and post(x,s*.74,.1,1.25)
            if near():tall>1 and l([(.088,tall-.005),(.06,tall+.02),(0,tall+.025)],(x,s*.74,0),'grey wood',n=8)
        near() and beam((x,-.7,.05),(x,.7,.40),.05,.10,'grey wood',0,.6);b((.10,1.6,.12),(x,0,.36),'grey wood',0,.65)
    if near():
        x,s=1.2,-1;[t([(x+.10*math.cos(a),s*.74+.10*math.sin(a),z) for a in np.linspace(0,2*PI,9)[:-1]],.014,'pale wood',4,True) for z in(.98,1.01,1.04)];t([(x,s*.84,.98),(x+.05,s*.95,.55),(x+.35,s*1.15,.05)],.013,'pale wood',4)
        [t([(.2+q*.2,.86,-.7),(.2+q*.2,.86,.95),(.2+q*.2,.60,.98)],.02,'galvanised',6) for q in(-1,1)]
        [b((.4,.05,.03),(.2,.86,z),'galvanised') for z in(-.4,-.1,.2)];t([(5.0+.2*math.cos(a),-.45+.2*math.sin(a),.62) for a in np.linspace(0,2*PI,11)[:-1]],.016,'pale wood',4,True)
def pozzo():
    """Farm well: round stone parapet, tiled hood on two posts, winch, chain and bucket."""
    R_=.78;l([(R_+.02,-2.5),(R_+.02,.0),(R_,.06),(R_-.02,.82),(R_-.22,.82),(R_-.22,-1.4)],(0,0,0),'rubble',n=20);l([(R_-.26,.80),(R_+.06,.80),(R_+.08,.86),(R_+.05,.94),(R_-.23,.94),(R_-.26,.90)],(0,0,0),'warm stone',n=20);c(R_-.2,.04,(0,0,-1.2),'shade',n=16)
    l([(1.55,-.6),(1.55,.05),(1.5,.08),(.7,.08)],(0,0,0),'grey stone',n=16)
    for s in(-1,1):b((.15,.15,2.35),(s*.70,0,2.02),'timber');near() and [beam((s*.70,f*.05,2.55),(s*.70,f*.52,2.98),.08,.08,'timber') for f in(-1,1)]
    beam((-.95,0,3.12),(.95,0,3.12),.13,.15,'timber');gable(-.72,.72,-.52,.52,3.02,.62,.28,.28,(.95,.94,.92),False);c(.085,1.2,(0,0,1.75),'wood','X',10);c(.02,1.75,(.08,0,1.75),'iron','X',6)
    if near():[l([(.09,x),(.10,x+.02),(.09,x+.04)],(0,0,1.75),'pale wood','X',10) for x in np.arange(-.14,.12,.045)];t([(.95,0,1.75),(.97,0,1.45),(1.12,0,1.45)],.018,'iron',5);t([(.0,.09,1.75),(.0,.09,1.22)],.012,'pale wood',4);t([(.0+.12*math.cos(a),.09,1.0+.2*math.sin(a)) for a in np.linspace(0,PI,8)],.008,'iron',4);l([(0,0),(.10,0),(.125,.24),(.115,.24),(.09,.02),(0,.02)],(0,.09,.78),'zinc',n=10);pot(1.15,.75,.08,.2,3);pot(-1.05,.95,.08,.24,1);l([(0,0),(.12,0),(.15,.26),(.135,.26),(.11,.03),(0,.03)],(-1.15,-.5,.08),'zinc',n=10)
    post(0,0,.86,3.4)
def edicola():
    """Wayside shrine: whitewashed pillar with an arched niche, a blue Madonna, lamps and flowers."""
    b((1.5,1.3,2.7),(0,0,-1.17),'warm stone');b((1.16,.96,.22),(0,0,.28),'warm stone');o=prism([(-.52,.3),(.52,.3),(.52,2.30),(0,2.62),(-.52,2.30)],-.42,.42,'y','white wall');cutout(o,[(vault(.62,1.0),-.42,.2,(0,.42,1.16),0)],'blue');near() and put(lambda:stones(.31,.69,-.02,.035,'mattoni',.11,n=9),(0,.42,1.16));b((.92,.2,.07),(0,.46,1.12),'warm stone',.01);b((1.12,.92,.07),(0,0,2.27),'warm stone')
    put(lambda:gable(-.42,.42,-.52,.52,2.38,.62,.16,.12,(1,.97,.95),False),(0,0,0),PI/2);near() and (b((.035,.035,.42),(0,.0,3.05),'iron'),b((.26,.035,.035),(0,0,3.12),'iron'))
    n=10 if near() else 6;l([(.13,0),(.12,.1),(.085,.34),(.10,.44),(.055,.52),(0,.54)],(0,.17,1.17),'blue',n=n);e((.10,.10,.13),(0,.195,1.72),'cream',8)
    if near():
        l([(.075,.34),(.09,.44),(.08,.50),(.085,.58),(.05,.645),(0,.66)],(0,.165,1.17),'white',n=9);[beam((s*.09,.20,1.55),(s*.015,.28,1.48),.035,.045,'white') for s in(-1,1)];t([(.105*math.cos(a),.12,1.74+.105*math.sin(a)) for a in np.linspace(0,2*PI,13)[:-1]],.007,'brass',4,True)
        for x in(-.36,.36):c(.035,.10,(x,.48,1.21),'enamel red',n=8);e((.03,.03,.05),(x,.48,1.28),'lamp',5)
        pot(-.45,.8,.18,.13,3,1.2);pot(.45,.8,.18,.13,3,1.2);pot(.0,.52,1.15,.055,3);card(.42,.2,(0,.424,.78),'warm stone');text('t','AVE MARIA',(0,.428,.78),.075,'iron','Y',.002)
    solid(-.6,.6,-.5,.5,2.6)

JOIN=lambda x,reach=2:{'joins':(x,0),'reach':reach}
MODELS={'casale_a':(casale_a,{}),'casale_b':(casale_b,{'step':1.1}),'casale_c':(casale_c,{}),'fienile':(fienile,{}),'villa':(villa,{'step':1.8}),'pieve':(pieve,{}),'rudere':(rudere,{}),'distributore':(distributore,{}),'cantina':(cantina,{}),'capanno':(capanno,{'reach':2}),'pensilina':(pensilina,{'reach':2}),'pergola':(pergola,{'reach':2}),
 'guardrail':(guardrail,JOIN(4,1)),'muretto':(muretto,{**JOIN(4,1),'ground':-.2}),'parapetto':(parapetto,JOIN(4)),'arcata':(arcata,{**JOIN(16,10),'ground':None,'step':1.5}),'pila':(pila,{'joins':(0,1),'reach':3,'ground':None}),'delineatore':(delineatore,{'reach':1}),'pietra_km':(pietra_km,{'reach':1}),'gallone':(roadsign(10,.75,.75,1.45,poles=(-.22,.22)),{'reach':1}),'gallone_sx':(roadsign(10,-.75,.75,1.45,poles=(-.22,.22)),{'reach':1}),
 'cartello_borgo':(cartello_borgo,{'reach':1}),**{'freccia_'+k:(freccia(i+1),{'reach':1}) for i,k in enumerate('abcd')},**{'limite_'+k:(roadsign(i+5,.64,.64,2.35,lambda w:round_(w/2)),{'reach':1}) for i,k in enumerate(('50','70','90'))},'stop':(roadsign(8,.92,.92,2.3,eight),{'reach':1}),'precedenza':(roadsign(9,.95,.95,2.3,three(False)),{'reach':1}),'tornante':(roadsign(11,.95,.95,2.25,three(True)),{'reach':1}),'strada_vino':(roadsign(12,.8,1.04,1.9,poles=(-.28,.28),mat='grey wood'),{'reach':1}),
 'palo':(palo,{'reach':1}),'rotoballa':(lambda:(rotoballa(),post(0,0,.7,1.4)),{'reach':1.5}),'pagliaio':(pagliaio,{'reach':2}),'staccionata':(staccionata,JOIN(3,1)),'cancello':(cancello,{'reach':1.5}),'trattore':(forward(trattore),{'reach':1.5}),'rimorchio':(forward(rimorchio),{'reach':1.5}),'arnie':(arnie,{'reach':1}),'barca':(barca,{'reach':1}),'pontile':(pontile,{'reach':2}),'pozzo':(pozzo,{'reach':1.5}),'edicola':(edicola,{'reach':1.5})}

# ---- build, pack, look ----
def make(name,fine=True):
    fn,how=MODELS[name];o={'reach':4.,'step':.9,'ground':0.,'joins':None,**how};assets.FINE=fine;seed=zlib.crc32(name.encode());Q.seed(seed);assets.rng=np.random.default_rng(seed);assets.R=random.Random(seed);clear();SOUPS.clear()
    if fine:[v.clear() for v in(SOLID,POSTS,WIRES)]
    keep(fn());s=join([{f:q[f] for f in kit.FIELDS} for q in gather(o['step'] if fine else o['step']*3)+SOUPS]);p=s['p'];g=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);ok=np.linalg.norm(g,axis=1)>1e-7
    turn=((g*s['n'].sum(1)).sum(1)<0)&(s['k'][:,0]!=KINDS.index('leaf'));s={f:np.where(turn.reshape(-1,*[1]*(a.ndim-1)),a[:,::-1],a)[ok] for f,a in s.items()}   # the game lights both sides: winding must agree with the normals
    return shade(weather(s,o['ground'] is not None),o['reach'],o['ground'],o['joins'])
def look(name,pair,views):
    """Contact sheet with the town's pictures, lit by the evening sun of LAYOUT.md."""
    tint=(.24,.30,.20);clear();[bpy.data.materials.remove(m) for m in list(bpy.data.materials)];s=bpy.context.scene;objs=[]
    for i,q in enumerate(pair):
        lay=q['look'][:,0,2].astype(int);kind=q['k'][:,0].astype(int);pairs,which=np.unique(np.c_[lay,kind],axis=0,return_inverse=True);n=len(lay);me=bpy.data.meshes.new('m');me.vertices.add(n*3);me.vertices.foreach_set('co',q['p'].astype(np.float32).ravel());me.loops.add(n*3);me.loops.foreach_set('vertex_index',np.arange(n*3,dtype=np.int32));me.polygons.add(n);me.polygons.foreach_set('loop_start',np.arange(0,n*3,3,dtype=np.int32))
        me.update(calc_edges=True);uv=me.uv_layers.new(name='uv');uv.data.foreach_set('uv',(q['uv']*[1,-1]).astype(np.float32).ravel())
        for f,v in(('tone',q['c']),('look',np.concatenate([q['look'][...,:2],q['more'][...,:1]/255],-1))):me.color_attributes.new(f,'FLOAT_COLOR','CORNER').data.foreach_set('color',np.concatenate([v,np.ones((n,3,1))],-1).astype(np.float32).ravel())
        for a_,k in pairs:me.materials.append(material(int(a_),KINDS[k],tint))
        me.polygons.foreach_set('material_index',which.ravel().astype(np.int32));me.polygons.foreach_set('use_smooth',[True]*n);me.normals_split_custom_set(q['n'].reshape(-1,3).tolist());o=link(bpy.data.objects.new('m',me));o.rotation_euler=(0,0,PI);objs.append(o)
    P=pair[0]['p'].reshape(-1,3);lo,hi=P.min(0),P.max(0);lo[2]=max(lo[2],-.3 if MODELS[name][1].get('ground',0) is not None else lo[2]);mid=(lo+hi)/2;size=max(float(np.linalg.norm((hi-lo)[:2])),float(hi[2]-lo[2])*2.1)*1.08
    ground=bpy.data.meshes.new('ground');z=0 if MODELS[name][1].get('ground',0) is not None else float(P[:,2].min())-.01;ground.from_pydata([(x,y,z) for x,y in((-400,-400),(400,-400),(400,400),(-400,400))],[],[(0,1,2,3)]);m=bpy.data.materials.new('grass');m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.15,.14,.06,1);m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=1;ground.materials.append(m);link(bpy.data.objects.new('ground',ground))
    w=bpy.data.worlds.new('w');s.world=w;bg=w.node_tree.nodes['Background'];bg.inputs[0].default_value=(.52,.66,.95,1);bg.inputs[1].default_value=.8;sun=bpy.data.lights.new('sun','SUN');sun.energy=4.2;sun.angle=.02;sun.color=(1,.80,.56);so=link(bpy.data.objects.new('sun',sun));so.rotation_euler=Vector((.62,-.50,.60)).to_track_quat('Z','Y').to_euler()
    s.render.engine='CYCLES';s.cycles.samples=20;s.cycles.use_denoising=True;s.cycles.max_bounces=4;s.view_settings.view_transform='AgX';s.render.resolution_x,s.render.resolution_y=880,560
    try:
        pr=bpy.context.preferences.addons['cycles'].preferences;pr.compute_device_type='OPTIX';pr.get_devices()
        for d in pr.devices:d.use=d.type!='CPU'
        s.cycles.device='GPU'
    except Exception as x:print('CPU render',x)
    cam=bpy.data.cameras.new('c');cam.lens=50;co=link(bpy.data.objects.new('c',cam));s.camera=co;V=[(-58,11,.92),(125,16,1.),(-105,6,.5),(-90,4,.95),(-58,11,.92),(-58,11,.92)];tiles=[]
    for i in views:
        az,el,zoom=V[i];objs[0].hide_render=i==4;objs[1].hide_render=i!=4;a,e_=math.radians(az),math.radians(el);d=Vector((math.cos(a)*math.cos(e_),math.sin(a)*math.cos(e_),math.sin(e_)));c_=Vector((-mid[0],-mid[1],mid[2]));bpy.context.view_layer.material_override=None
        if i==5:
            m=bpy.data.materials.new('ao');T=m.node_tree;T.nodes.clear();A=T.nodes.new('ShaderNodeAttribute');A.attribute_name='look';S=T.nodes.new('ShaderNodeSeparateColor');E=T.nodes.new('ShaderNodeEmission');O=T.nodes.new('ShaderNodeOutputMaterial');T.links.new(A.outputs['Color'],S.inputs[0]);T.links.new(S.outputs[2],E.inputs[0]);T.links.new(E.outputs[0],O.inputs[0]);bpy.context.view_layer.material_override=m
        s.view_settings.view_transform='Raw' if i==5 else 'AgX';co.location=c_+d*size*1.25*zoom;co.location.z=max(co.location.z,z+min(1.6,size*.3));co.rotation_euler=(c_-co.location).to_track_quat('-Z','Y').to_euler();f=BUILD/f'_{name}{i}.png';s.render.filepath=str(f);bpy.ops.render.render(write_still=True);tiles.append(f)
    X,Y=880,560;rows=(len(tiles)+1)//2;sheet=np.zeros((Y*rows,X*2,4),np.float32)
    for i,f in enumerate(tiles):im=bpy.data.images.load(str(f));sheet[(rows-1-i//2)*Y:(rows-i//2)*Y,(i%2)*X:(i%2+1)*X]=np.array(im.pixels[:],np.float32).reshape(Y,X,4);bpy.data.images.remove(im);f.unlink()
    im=bpy.data.images.new('sheet',X*2,Y*rows);im.pixels=sheet.ravel();im.filepath_raw=str(BUILD/f'{name}.png');im.file_format='PNG';im.save()
def material(layer,kind,tint):
    """The game's surface shader in nodes: picture x vertex colour x tint, normal and roughness from the second picture."""
    m=bpy.data.materials.new('s');T=m.node_tree;P=T.nodes['Principled BSDF'];new=lambda k,**kw:(n:=T.nodes.new('ShaderNode'+k),[setattr(n,a,v) for a,v in kw.items()])[0];wire_=T.links.new;name=LAYERS[layer][0];mul=lambda a,q:(n:=new('MixRGB',blend_type='MULTIPLY'),n.inputs[0].__setattr__('default_value',1),wire_(a,n.inputs[1]),wire_(q,n.inputs[2]) if not isinstance(q,tuple) else n.inputs[2].__setattr__('default_value',(*q,1)))[0].outputs[0]
    def picture(f,data):n=new('TexImage');n.image=bpy.data.images.load(str(OUT/f),check_existing=True);n.image.colorspace_settings.name='Non-Color' if data else 'sRGB';return n
    a,r=picture(f'town_{name}.webp',0),picture(f'town_{name}_n.webp',1);col=mul(a.outputs[0],new('Attribute',attribute_name='tone').outputs[0]);col=mul(col,tint) if kind=='paint' else col;wire_(col,P.inputs['Base Color']);s=new('SeparateColor');wire_(new('Attribute',attribute_name='look').outputs[0],s.inputs[0]);wire_(s.outputs[1],P.inputs['Metallic']);q=new('SeparateColor');wire_(r.outputs[0],q.inputs[0])
    calc=lambda op,x,y:(n:=new('Math',operation=op),[wire_(v,n.inputs[i]) if hasattr(v,'node') else n.inputs[i].__setattr__('default_value',v) for i,v in enumerate((x,y))])[0].outputs[0]
    wire_(calc('MULTIPLY',s.outputs[0],calc('MULTIPLY',q.outputs[2],1.15)) if layer else s.outputs[0],P.inputs['Roughness'])
    if layer:
        x,y=(calc('SUBTRACT',calc('MULTIPLY',q.outputs[i],2.),1.) for i in(0,1));z=calc('SQRT',calc('SUBTRACT',calc('SUBTRACT',1.,calc('MULTIPLY',x,x)),calc('MULTIPLY',y,y)),0.);j=new('CombineColor');[wire_(v,j.inputs[i]) for i,v in enumerate((q.outputs[0],q.outputs[1],calc('ADD',calc('MULTIPLY',z,.5),.5)))];n=new('NormalMap',uv_map='uv');wire_(j.outputs[0],n.inputs[1]);wire_(n.outputs[0],P.inputs['Normal'])
    if kind=='leaf':wire_(calc('GREATER_THAN',a.outputs[1],.42),P.inputs['Alpha'])
    if kind=='lamp':P.inputs['Emission Color'].default_value=(1,.72,.36,1);P.inputs['Emission Strength'].default_value=1.5
    return m
if __name__=='__main__':
    words=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [];only=words[0].split(',') if words else list(MODELS);views=[int(v) for v in words[1].split(',')] if len(words)>1 else [0,4,1,2];begin();BUILD.mkdir(exist_ok=True);B,meta=Bin(),{};rnd=lambda v:[round(float(x),3) for x in v]
    for name in only:
        begin();a=make(name);hits=dict(walls=[rnd(w) for w in SOLID],posts=[rnd(w) for w in POSTS],wires=[rnd(w) for w in WIRES]);d=make(name,False);p=a['p'].reshape(-1,3);meta[name]={'near':B.mesh(a),'far':B.mesh(d),'size':rnd((*p.min(0),*p.max(0))),**hits};print('MODEL',name,len(a['p']),len(d['p']),meta[name]['size'],flush=True)
        if words:look(name,(a,d),views)
    if not words:size=B.save(OUT/'country.bin');(OUT/'country.json').write_text(json.dumps({'assets':meta},separators=(',',':')));print('COUNTRY',len(meta),'models',size//1024,'KB bin,',(OUT/'country.json').stat().st_size//1024,'KB json')
