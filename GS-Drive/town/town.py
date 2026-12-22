"""Build the town of Borgo Vespro: blender -b --factory-startup --python GS-Drive/town/town.py [-- draft]

Streets are a warped grid of curved lanes on a hill; every block is cut into lots and every lot becomes a house with
its own height, plaster, windows, shops and roof. Cycles then bakes sky light, bounced sunlight and far sun shadows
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
    def __init__(s):s.q=defaultdict(list)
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
            for i in range(n):s.q['plain',rough,''].append((np.array([a+N[i]*r,a+N[i+1]*r,b+N[i+1]*r,b+N[i]*r]),np.array([N[i],N[i+1],N[i+1],N[i]]),[(0,0)]*4,np.broadcast_to(colour,(4,3))))
    def soup(s):return join([quads([q[0] for q in v],[q[1] for q in v],[q[2] for q in v],l,np.array([q[3] for q in v]),r,k) for (l,r,k),v in s.q.items()])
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
def house(shell,ring,a,b,where,corner):
    """One lot from arc length a to b. where: 'wide' (Corso, squares), 'narrow' or 'outer'."""
    items=ring.cutout(a,b);front=[np.array(q[1]) for q in items];depth=9.2 if where!='outer' else 9.5;ridge=[ring.inward(q,depth*.5) for q in items];back=[ring.inward(q,depth) for q in items]
    zs=[zat(p) for p in front];base=max(zs);low=min(zs)-.6;floors=R.choice([3,3,3,4] if where=='wide' else [2,3,3,3,4]) if not corner else R.choice([3,3,4]);first=R.uniform(3.95,4.3);storey=R.uniform(3.2,3.5);eave=first+storey*(floors-1)+.35;top=base+eave
    skin=R.choices(['plaster','peeling','ashlar','brick'],[72,13,11,4])[0];paint=np.array(lin(R.choice(PLASTER)));tone=dict(plaster=paint,peeling=paint*.95,ashlar=np.array((.93,.88,.80))*R.uniform(.8,1),brick=np.array((1,.95,.9)))[skin]
    ground_skin=('ashlar',np.array((.80,.74,.66))) if skin=='plaster' and R.random()<.3 else (skin,tone*.94);trim=np.array(lin(R.choice(['e6dcc6','d8cdb4','cbbfa8','efe8d8'])));wood=R.choice(PAINT_WOOD);window=R.choice(['window_plain','window_plain','window_cornice','window_arch']);cloth=R.choice(CLOTH)
    line=[(np.array(p),(p-r)/max(np.hypot(*(p-r)),1e-6)) for p,r in zip(front,ridge)]
    outward=[]
    for k in range(len(front)):
        N=[np.array((t[1],-t[0])) for t in [(front[m+1]-front[m])/np.hypot(*(front[m+1]-front[m])) for m in(k-1,k) if 0<=m<len(front)-1]];m=sum(N);outward.append(m/(m@m)*len(N) if len(N)>1 else N[0])
    path=lambda z:[(p,n,z) for p,n in zip(front,outward)]
    shift=R.random()*4;run=0;has_balcony=R.random()<.55
    for k,(P,Q) in enumerate(zip(front,front[1:])):
        L=float(np.hypot(*(Q-P)));t=(Q-P)/L;n=np.array((t[1],-t[0]));yaw=facing(n);FRONTS.append([*P,*Q,top]);WALLS.append([*P,*Q,low,top]);holes=[];lined=set();bays=max(1,int(L/2.75)) if L>2.2 else 0;pitch=L/bays if bays else L
        spot=lambda u,out=0.:P+t*u+n*out
        def fit(name,u,z,colour='ffffff',size=(1,1,1),out=0.):place(name,spot(u,out),yaw,z,colour,size)
        for q in range(bays):
            u=pitch*(q+.5);g=zat(spot(u,.1));wide=pitch>=2.72;kind='blank'
            # ground floor
            if L<3.4:kind=R.choice(['door','blank','grille'])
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
                r=R.random();r<.3 and place('pot_flowers',spot(u+1.05,.33),yaw);.3<r<.42 and place('bicycle',spot(u+1.3,.33),yaw+.05,colour=R.choice(VEHICLE_TINT));.42<r<.5 and place('pot_lemon',spot(u-.98,.42),0);r>.8 and fit('letterboxes',u-.95,g+1.45);r>.88 and place('chair',spot(u+1.1,.42),yaw+R.uniform(-.3,.3));.7<r<.8 and fit('wall_lamp',u,g+3.1)
            elif kind=='portone':holes.append((u-1.05,u+1.05,g,g+3.1));lined.add(holes[-1]);fit('portone',u,g,R.choice(['4a3020','3a2a1c','2f4a3a','5b3a26']))
            elif kind=='garage':holes.append((u-1.25,u+1.25,g,g+2.6));fit('garage',u,g,R.choice(['5d7560','8d8f8a','7a4a32','5a6f7c','b5ae9c']))
            else:
                if kind=='grille':holes.append((u-.35,u+.35,g+1.35,g+2.15));fit('window_grille',u,g+1.35)
                r=R.random();item=None
                if kind=='blank' and r<.35:shell.picture((*spot(u,.012),g+1.65),t,n,(1,1),'posters',poster(R.choice([7,8,9,15])),.8)
                elif r<.46:fit(*R.choices([('meters',u+.75,g+1.35),('shrine',u+.75,g+1.7)],[5,1])[0])
                item=R.choices([None,'scooter','bicycle','pot_flowers','barrel','bin','gas_bottles','ladder','sacks','cable_reel','bench','pot_olive'],[26,16,12,12,5,7,5,4,3,2,5,5])[0]
                if item:place(item,spot(u+R.uniform(-.4,.4),.36 if item!='scooter' else .48),yaw+(PI if item=='ladder' else 0)+R.uniform(-.06,.06),colour=R.choice(VEHICLE_TINT))
            # upper floors, all in line with the bay
            style=R.random()
            for f in range(1,floors):
                z=base+first+storey*(f-1)
                if L<3 and R.random()<.4:continue
                if has_balcony and L>4 and (q+f)%2==0 and style<.6 and pitch>2.5:
                    kind=R.choices(['balcony_iron','juliet','balcony_stone','balcony_long'],[50,25,15,10 if pitch>3.4 else 0])[0];holes.append((u-.5,u+.5,z+.05,z+2.35));fit(kind,u,z+.05);R.random()<.7 and fit('shutters_tall',u,z+.05,wood)
                else:
                    holes.append((u-.5,u+.5,z+.92,z+2.52));window=='window_arch' and lined.add(holes[-1]);fit(window,u,z+.92);fit(R.choices(['shutters_open','shutters_closed','shutters_ajar'],[62,22,16])[0],u,z+.92,wood);R.random()<.2 and fit('flowerbox',u,z+.92)
                    if R.random()<.045:fit('aircon',u+pitch*.45,z+.7)
        # the wall itself, cut around its openings
        us=sorted({0.,L,*(v for h in holes for v in h[:2])});zs_=sorted({low,base+eave,base+first-.12,min(zat(P),zat(Q))+.12,*(v for h in holes for v in h[2:])});step=1.25
        fine=lambda v,s:[x for p,q in zip(v,v[1:]) if q-p>1e-4 for x in np.linspace(p,q,max(1,math.ceil((q-p)/s))+1)[:-1]]+[v[-1]]
        us,zs_=fine(us,step),fine(zs_,step)
        for u0,u1 in zip(us,us[1:]):
            for z0,z1 in zip(zs_,zs_[1:]):
                cu,cz=(u0+u1)/2,(z0+z1)/2
                if any(h[0]<cu<h[1] and h[2]<cz<h[3] for h in holes):continue
                lay,col=ground_skin if cz<base+first-.12 else (skin,tone);T=TILE[LAYER[lay]];U=lambda x:(x+run+shift)/T;grime=[1-.22*max(0,1-(z-base)/1.1) if z-base<1.1 else 1 for z in(z0,z0,z1,z1)]
                shell.quad([(*spot(u0),z0),(*spot(u1),z0),(*spot(u1),z1),(*spot(u0),z1)],[(U(u0),-z0/T),(U(u1),-z0/T),(U(u1),-z1/T),(U(u0),-z1/T)],lay,col*np.array(grime)[:,None],.9)
        for u0,u1,z0,z1 in (h for h in holes if h not in lined):   # arches bring their own lining
            c=[(*spot(u0),z0),(*spot(u1),z0),(*spot(u1),z1),(*spot(u0),z1)];d=[(*spot(u0,-.2),z0),(*spot(u1,-.2),z0),(*spot(u1,-.2),z1),(*spot(u0,-.2),z1)]
            for i in range(4):j=(i+1)%4;shell.quad([c[i],d[i],d[j],c[j]],[(0,0),(.05,0),(.05,.3),(0,.3)],'plain',np.array(lin('8f8878')),.9)
        # plinth between the doors
        doors=sorted((h[0]-.16,h[1]+.16) for h in holes if h[2]<zat(spot((h[0]+h[1])/2))+.3);u=0.
        for d0,d1 in [*doors,(L,L)]:
            if d0-u>.35:shell.sweep([(spot(x),n,zat(spot(x))) for x in(u,d0)],[(.0,-.4),(.05,-.4),(.05,.52),(.035,.56),(0,.56)],'ashlar' if skin!='ashlar' else 'travertine',trim*.62)
            u=max(u,d1)
        run+=L
        if L>6 and R.random()<.5:place('wall_lamp',spot(L/2+R.choice([-1,1])*pitch/2 if bays%2 else L/2),yaw,base+first-.75)
        if L>5 and R.random()<.10:place(R.choice(['ivy','bougainvillea','bougainvillea']),spot(R.uniform(1.6,L-1.6),.02),yaw,zat(spot(L/2)))
        if L>4 and R.random()<.12:place('dish',spot(R.uniform(.8,L-.8)),yaw,top-1.1)
    # bands, cornice, eaves
    if skin!='ashlar' and R.random()<.75:shell.sweep(path(base+first-.12),[(0,-.1),(.05,-.09),(.07,0),(.05,.07),(0,.08)],'plain',trim*.85)
    if R.random()<.4:
        for f in range(2,floors):shell.sweep(path(base+first+storey*(f-1)-.1),[(0,-.05),(.04,-.05),(.04,.05),(0,.05)],'plain',trim*.85)
    shell.sweep(path(top),[(0,-.42),(.05,-.40),(.07,-.28),(.16,-.18),(.2,-.06),(0,-.02)],'plain',trim*.9)
    slope=R.uniform(.30,.36);over=.5;rise=slope*depth*.5;tile=TILE[LAYER['roof']];hue=np.array((1,R.uniform(.93,1.04),R.uniform(.88,1.02)))*R.uniform(.82,1.05)
    E=[p+n*over for p,n in zip(front,outward)];B=[p+(p-q)/max(np.hypot(*(p-q)),1e-6)*.3 for p,q in zip(back,ridge)];ze=top+.05;zr=ze+slope*(over+depth*.5);u=0
    for k in range(len(front)-1):
        l=float(np.hypot(*(E[k+1]-E[k])));steps=max(1,round(l/2.2))
        for (A,B_,z0,z1) in((E,ridge,ze,zr),(B,ridge,ze,zr)):
            w=np.hypot(*(A[k]-B_[k]))*math.hypot(1,slope)
            for i in range(steps):
                f0,f1=i/steps,(i+1)/steps;p=lambda q,f:q[k]+(q[k+1]-q[k])*f
                for g0,g1 in((0,.33),(.33,.67),(.67,1)):
                    c=[(p(A,f0),p(B_,f0),g0),(p(A,f1),p(B_,f1),g0),(p(A,f1),p(B_,f1),g1),(p(A,f0),p(B_,f0),g1)];pts=[(*(a+(b-a)*g),z0+(z1-z0)*g) for a,b,g in c];uv=[((u+l*f0)/tile,-g0*w/tile),((u+l*f1)/tile,-g0*w/tile),((u+l*f1)/tile,-g1*w/tile),((u+l*f0)/tile,-g1*w/tile)]
                    if A is B:pts,uv=pts[::-1],uv[::-1]
                    shell.quad(pts,uv,'roof',hue,.9)
        shell.quad([(*front[k],top-.02),(*front[k+1],top-.02),(*E[k+1],ze-.09),(*E[k],ze-.09)][::-1],[(0,0),(0,l),(over,l),(over,0)],'planks',np.array((.30,.20,.13)),.8)
        shell.quad([(*E[k],ze-.09),(*E[k+1],ze-.09),(*E[k+1],ze),(*E[k],ze)],[(0,0)]*4,'plain',np.array((.36,.16,.09)),.9)
        t=(E[k+1]-E[k])/l;o=np.array((t[1],-t[0]));m=int(l/.22)
        for i in range(m):   # the round ends of the eave tiles
            c=E[k]+t*((i+.5)*l/m);col=np.array(lin(R.choice(['b5633f','a85a3a','c47a52','96563c'])))*.9;arc=[(.068*math.cos(q),.075*math.sin(q)) for q in np.linspace(0,PI,5)]
            for (x0,h0),(x1,h1) in zip(arc,arc[1:]):shell.quad([(*(c+o*.09+t*x0),ze+h0),(*(c+o*.09+t*x1),ze+h1),(*(c-o*.3+t*x1),ze+h1+.13),(*(c-o*.3+t*x0),ze+h0+.13)][::-1],[(0,0)]*4,'plain',col,.9)
            shell.quad([(*(c+o*.085+t*x),ze+h) for x,h in(arc[0],arc[1],arc[2],arc[3])],[(0,0)]*4,'plain',col*.35,.9,n=np.array((*o,0.)));shell.quad([(*(c+o*.085+t*x),ze+h) for x,h in(arc[0],arc[3],arc[4],arc[4])],[(0,0)]*4,'plain',col*.35,.9,n=np.array((*o,0.)))
        for i in range(int(l/.62)):c=front[k]+(front[k+1]-front[k])*((i+.5)/max(1,int(l/.62)));shell.box((*(c+o*.24),top-.05),o,(.46,.085,.11),'plain',np.array((.13,.08,.05)))
        shell.quad([(*back[k+1],low),(*back[k],low),(*back[k],ze),(*back[k+1],ze)],[(0,0),(l/4,0),(l/4,-2.5),(0,-2.5)],'plaster',tone*.9);u+=l
    for k,s in((0,1),(-1,-1)):   # party walls up to the roof
        P=[(*front[k],low),(*front[k],ze+slope*over),(*ridge[k],zr-.02),(*back[k],ze),(*back[k],low)];uv=[(0,-low/4),(0,-top/4),(depth/8,-zr/4),(depth/4,-top/4),(depth/4,-low/4)]
        for i in range(1,4):
            tri,m=np.array([P[0],P[i],P[i+1]],float),np.array([uv[0],uv[i],uv[i+1]])
            for q in np.linspace(0,1,6)[1:]:   # strips fanning out from the foot of the wall
                w=q-.2;pts=[tri[0]*(1-f)+tri[j]*f for f,j in((w,1),(q,1),(q,2),(w,2))];m4=[m[0]*(1-f)+m[j]*f for f,j in((w,1),(q,1),(q,2),(w,2))];shell.quad(pts[::s],m4[::s],'plaster',tone*.9,.9)
    n0=outward[-1];x=front[-1]-(front[-1]-front[-2])/np.hypot(*(front[-1]-front[-2]))*.22;pipe=np.array(lin(R.choice(['7d4b34','8f8a80','6a5a4c'])));shell.pipe([(*(E[-1]*.6+x*.4),ze-.05),(*(x+n0*.09),ze-.55),(*(x+n0*.09),zat(x)+.1)],.045,pipe)
    shell.pipe([(*(q+n*.07),ze-.03) for q,n in zip(E,outward)],.055,pipe)
    for _ in range(R.choice([1,1,2])):
        k=R.randrange(len(front)-1);f=R.uniform(.15,.85);g=R.uniform(.35,.8);p=(front[k]+(front[k+1]-front[k])*f)*(1-g)+(ridge[k]+(ridge[k+1]-ridge[k])*f)*g;place(R.choice(['chimney','chimney','chimney_pots','flue','antenna']),p,facing(outward[k]),ze+slope*(over+depth*.5*g),size=(1,1,1))
    if R.random()<.18:k=0;p=(front[k]+front[k+1])/2*.55+(ridge[k]+ridge[k+1])/2*.45;place('dormer',p,facing(np.array(((front[1]-front[0])[1],-(front[1]-front[0])[0]))),ze+slope*(over+depth*.5*.45)-.05)
    return top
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
# outer ring, open on the south where the belvedere looks over the valley
TERRACE=(-56,54);chunk={}
for a,b,corner in lots(OUTER):
    P=[OUTER.point(q) for q in np.linspace(a,b,5)];m=P[2]
    if m[1]<-60 and TERRACE[0]-2<m[0]<TERRACE[1]+2:continue
    key=(round(m[0]/70),round(m[1]/70));chunk.setdefault(key,Shell());house(chunk[key],OUTER,a,b,'outer',corner)
shells+=chunk.values()

# ---- ground: a 1 m lattice, kerbs and gutters along every front, the belvedere ----
X0,Y0,X1,Y1=-112,-90,112,82;gx,gy=np.meshgrid(np.arange(X0,X1+1.),np.arange(Y0,Y1+1.),indexing='ij');gz=height(gx,gy)
edge=lambda x:float(np.interp(x,OUTER.p[OUTER.p[:,1]<-55][np.argsort(OUTER.p[OUTER.p[:,1]<-55][:,0])][:,0],OUTER.p[OUTER.p[:,1]<-55][np.argsort(OUTER.p[OUTER.p[:,1]<-55][:,0])][:,1]))
RAIL=-80.5;use=inside(OUTER.p,gx,gy)
use|=(gx>=TERRACE[0]-1)&(gx<=TERRACE[1]+1)&(gy>=RAIL)&(gy<-60)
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
shown=corners(cell);gz[~shown]-=.06
for _ in range(2):cell=any4(corners(cell))&(gy[:-1,:-1]>=RAIL)
for i,j in np.argwhere(cell):
    c=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)];P=[(gx[q],gy[q],gz[q]) for q in c];mx,my=P[0][0]+.5,P[0][1]+.5;square=any(k in OPEN and inside(r.p,np.array(mx),np.array(my)) for k,r in BLOCKS.items());lay='slabs' if square or my<-70.5 else 'cobbles';T=TILE[LAYER[lay]]
    d=[np.array((-(height(p[0]+.5,p[1])-height(p[0]-.5,p[1])),-(height(p[0],p[1]+.5)-height(p[0],p[1]-.5)),1.)) for p in P];street.q[lay,.85,''].append((np.array(P),np.array([v/np.linalg.norm(v) for v in d]),[(p[0]/T,-p[1]/T) for p in P],np.ones((4,3))*(1.05 if lay=='slabs' else 1.45)))
def kerbs(ring,skip=None):
    """The pavement along a front, mitred at its corners; where the raised kind meets the flush one it slopes down."""
    T_=ring.s[-1];S=ring.s[:-1];s=np.sort(np.r_[S,[v for v in np.arange(0,T_,1.) if min(abs(S-v).min(),T_-v)>.3]]);n=len(s);P=[ring.point(v) for v in s];N=[];W=[]
    for k in range(n):
        q=P[(k+1)%n];m=(P[k]+q)/2;u=ring.n[ring.seg(s[k]+.01)];corridor=abs(m[1]-np.interp(m[0],[NODE[c,2][0] for c in range(NX)],[NODE[c,2][1] for c in range(NX)]))<7.2 and abs(u[1])>.8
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
kerbs(OUTER,lambda m:m[1]<-60 and TERRACE[0]+2<m[0]<TERRACE[1]-2)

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
CURVES=np.concatenate([curve(a['p'],b['p']) for a in LANES for b in LANES if b['a']==a['b'] and b['b']!=a['a']])
in_way=lambda p:np.hypot(*(CURVES-np.array(p)).T).min()<1.45
for name in [k for k in PLACED if k.startswith('sign_') and k in SOLID]+['mirror_post']:PLACED[name]=[q for q in PLACED[name] if not in_way(q[:2])]
SOLIDS[:]=[q for q in SOLIDS if q[2]!=SOLID['sign_limit'][0] and q[2]!=SOLID['mirror_post'][0] or not in_way(q[:2])]

# ---- the valley beyond the wall ----
land=Shell();rng=np.random.default_rng(3);ring_r=np.r_[0.,14,34,64,110,180,290,430];ang=np.linspace(0,2*PI,73)
def valley(x,y):
    d=np.maximum(np.hypot(np.maximum(abs(x)-104,0),np.maximum(np.maximum(y-76,-82-y),0)),0);return height(np.clip(x,-100,100),np.clip(y,-80,76))-3.5-26*smooth(d/170)+5*np.sin(x/70+1)*np.sin(y/55)*smooth(d/120)-.5*smooth(d/10)
def rim(a,r):c,s=math.cos(a),math.sin(a);k=min(106/max(abs(c),1e-6),(84 if s<0 else 78)/max(abs(s),1e-6));return c*(k+r),s*(k+r)
fields=[lin(c) for c in('9c9150','7c8444','b7a35c','6d7a40','a58f4e','87894a','c2ad69')]
for r0,r1 in zip(ring_r,ring_r[1:]):
    for a0,a1 in zip(ang,ang[1:]):P=[rim(a0,r0),rim(a0,r1),rim(a1,r1),rim(a1,r0)];c=np.array(fields[int(rng.integers(7)) if r0>30 else 1])*rng.uniform(.8,1.1);land.quad([(x,y,float(valley(x,y))) for x,y in P],[(x/4,y/4) for x,y in P],'plaster',c,1.,n=np.array((0,0,1.)))
for _ in range(70):
    a=R.uniform(PI*1.02,PI*1.98);x,y=rim(a,R.uniform(16,230));place(R.choice(['cypress','cypress','plane_tree','pine','orange_tree']),(x,y),R.uniform(0,6),float(valley(x,y))-.2,size=(R.uniform(.9,1.3),)*3);SOLIDS.pop()
for a,r in((4.2,70),(4.9,95),(5.4,60),(3.7,120)):
    x,y=rim(a,r);z=float(valley(x,y));land.box((x,y,z+2.5),(1,0),(11,7,6),'plaster',np.array(lin('d9b98a')));[land.quad([(x-6,y+s*4,z+5.3),(x+6,y+s*4,z+5.3),(x+6,y,z+7),(x-6,y,z+7)][::-s],[(0,0),(5,0),(5,2),(0,2)],'roof',np.ones(3)) for s in(-1,1)]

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
    objs=[add(sp,f'part {i}') for i,sp in enumerate(soups)]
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
    for sp in soups+[LIB[k][1] for k in CASTERS]:key.update(sp['p'].tobytes());key.update(sp['c'].tobytes())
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

# A parked car needs its whole bay: drop what stands on the ground inside one.
def footprint(x,y,a,x0,y0,x1,y1):c,s=math.cos(a),math.sin(a);return np.array([(x+c*u-s*v,y+s*u+c*v) for u,v in((x0,y0),(x1,y0),(x1,y1),(x0,y1))])
def overlap(p,q):
    for r in(p,q):
        for e in(r[1]-r[0],r[2]-r[1]):
            a,b=p@e,q@e
            if a.max()<=b.min() or b.max()<=a.min():return False
    return True
BAYS=[footprint(x,y,a,-2.35,-.92,2.35,.92) for x,y,a in PARKED];cleared=defaultdict(int)
for name in PLACED:
    if name in('drain','manhole') or name.startswith(('door_','shop_')):continue   # flat, or part of a house
    q=LIB[name][0]['p'].reshape(-1,3);low,high=q.min(0),q.max(0);keep=[]
    for v in PLACED[name]:
        near=[b for b in BAYS if np.hypot(*(b.mean(0)-v[:2]))<6] if v[2]+low[2]*v[6]<zat(v[:2])+1.5 else []
        if any(overlap(b,footprint(*v[:2],v[3],low[0]*v[4],low[1]*v[5],high[0]*v[4],high[1]*v[5])) for b in near):
            cleared[name]+=1
            if SOLID.get(name):SOLIDS[:]=[k for k in SOLIDS if abs(k[0]-v[0])+abs(k[1]-v[1])>.01]
        else:keep.append(v)
    PLACED[name]=keep
print('CLEARED',dict(cleared))
soups=[s.soup() for s in shells]+[street.soup(),land.soup()];tri=[len(s['p']) for s in soups];print('TRIANGLES',sum(tri),'blocks',tri[:-2],'street',tri[-2]);baked=light(soups)
B=Bin();rnd=lambda v,k=2:[round(float(q),k) for q in v]
meta={'title':'Borgo Vespro','layers':[n for n,_ in LAYERS],'sun':rnd(SUN,4),'sunlight':rnd(SUNLIGHT/SUNLIGHT.max(),3)+[float(SUNLIGHT.max())],'scale':3.,'bounds':[X0,Y0,X1,Y1],'spawn':{'x':-44,'y':round(edge(-44)+WIDTH_H[0]/2-.4,2),'a':0},
 'fronts':[rnd(f) for f in FRONTS],'walls':[rnd(w) for w in WALLS],'solids':[[q if isinstance(q,str) else round(float(q),2) for q in s] for s in SOLIDS],'lanes':LANES,'nodes':[rnd(NODE[i,j]) for j in range(NY) for i in range(NX)],'parked':PARKED,'piazza':[0,16],'probe':rnd((*ROW[2,2].at(14)[0],zat(ROW[2,2].at(14)[0])+1.5)),'tower':rnd((*tower,zat(tower)+22))}
meta['blocks']=[B.mesh(s,b) for s,b in zip(soups[:-2],baked)]
meta['street']=B.mesh(soups[-2],baked[-2]);meta['land']=B.mesh(soups[-1],baked[-1])
# Light on the ground, spread under the houses, as a 1 m grid for cars and props.
g=np.zeros((*gx.shape,4));w=np.zeros(gx.shape);sp=soups[-2];lay=np.isin(sp['look'][:,0,2],[LAYER['cobbles'],LAYER['slabs']]);p=sp['p'][lay].reshape(-1,3);v=baked[-2][lay].reshape(-1,4);i=np.round(p[:,0]-X0).astype(int);j=np.round(p[:,1]-Y0).astype(int);ok=(abs(p[:,0]-X0-i)<.01)&(abs(p[:,1]-Y0-j)<.01)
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
print('UNUSED',[n for n in LIB if n not in PLACED],'PLACED',sum(map(len,PLACED.values())),'parked',len(PARKED),'lanes',len(LANES));print('TOWN',size//1024,'KB bin,',len(json.dumps(meta))//1024,'KB json')
