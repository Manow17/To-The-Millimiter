"""Bottega: high-roof bakery van. Nose, bonnet, screen, sides and roof are one continuous ring-lofted skin."""
import sys;from pathlib import Path;sys.path.insert(0,str(Path(__file__).resolve().parent))
from _bottega_kit import *
start();COLORS=['#efe3c4','#f1f0ea','#a9c4d6','#c9962f','#1f3d2c']
paint=bpy.data.materials['paint'];p=paint.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(.40,.56,.68,1);p.inputs['Metallic'].default_value=0

AX,WR,HY=1.475,.32,.838
F=curve((.20,2.09),(.27,2.15),(.40,2.185),(.60,2.195),(.76,2.188),(.85,2.168),(.90,2.13),(.935,2.065),(1.00,1.925),(1.10,1.725),(1.17,1.595),(1.215,1.52),(1.26,1.475),(1.50,1.30),(1.84,1.045))
R=curve((.20,-2.10),(.28,-2.165),(.45,-2.195),(1.0,-2.195),(1.5,-2.17),(1.84,-2.135))
W=curve((.20,.86),(.27,.905),(.40,.932),(.60,.946),(.80,.95),(1.0,.948),(1.2,.941),(1.5,.922),(1.84,.888))
B=Rings(F,R,W,curve((.2,.40),(.8,.42),(1.0,.52),(1.26,.44),(1.84,.40)),curve((.2,.20),(1.84,.20)),curve((.2,4.6),(.85,4.8),(1.1,4.4),(1.3,3.5),(1.84,3.4)),curve((.2,5),(1.84,5)),
        1.84,2.055,.60,.24,edge=3.0,crown=.045,bow=.010,cols=(42,96,28))
def col(x,z,rear=False):
    r=B.ring([z])[0];return float(np.argmin(np.abs(r[:,0]-x)+(r[:,1]<.5)*9))/(len(r)-1)
ribs=[.775,.875];panel_=rounded([(.33,1.115),(.33,1.79),(-1.98,1.79),(-1.98,1.115)],.09)
Z=np.unique(np.r_[lines(.20,.88,.034,ribs+[.585],(-.024,-.014,-.006,.006,.014,.024)),lines(.88,1.26,.016),lines(1.26,1.84,.036,[1.115,1.79],(-.03,-.018,-.006,.006,.018))])
G=B.body(Z,62);N=grid_normals(G);N*=np.sign((N*G).sum())
sideways=(np.abs(N[...,1])>.8)*1.;x,y,z=G[...,0],G[...,1],G[...,2];q=region(panel_,SIDE)(G.reshape(-1,3)).reshape(x.shape)
d=sideways*(-.009*step(-q,-.004,.030)+sum(.0065*bump(z-k,.024) for k in ribs)*step(x,-2.02,-1.93)*step(-x,-.42,-.33))
d+=step(N[...,2],.8,.95)*step(x,-1.95,-1.80)*step(-x,-.62,-.45)*sum(.006*bump(y-k,.034) for k in(0,.17,.34,.51,.66))   # roof corrugation
d+=.009*step(-np.abs(y),-.56,-.46)*step(x,1.60,1.68)*step(-x,-2.10,-2.02)*(z<1.24)*(z>.88)   # raised bonnet centre
S=Shell.grid(G+N*d[...,None],None)

# wheel openings, lower second tone
S,arch_f=arch(S,AX,WR,.362);S,arch_r=arch(S,-AX,WR,.362)
floor=B.ring([.22])[0][:,:];fl=Shell.grid(np.stack([floor*[1,1-t,1]+[0,0,.0] for t in np.linspace(0,1,7)]),(0,0,-1));fl=fl.clip(lambda P:np.maximum(np.minimum(np.hypot(P[:,0]-AX,P[:,2]-WR),np.hypot(P[:,0]+AX,P[:,2]-WR))-.37,.55-P[:,1]))[1];emit(fl,'under','floor')
# nose: black lamp and grille band
nose=lambda P:P[:,0]>1.6;tail_=lambda P:P[:,0]<-1.8
band,S,ps=S.clip(region(rounded([(-.865,.628),(.865,.628),(.855,.858),(-.855,.858)],.035),FRONT,nose))
for p in ps:sweep(p,[(.007,-.001),(.005,.003),(-.001,.004),(-.004,.001),(-.005,-.030)],'trim','lamp band edge')
skin=S;full=Shell.grid(B.body(Z,20));T_=full.tree();back=band.lift(-.026)
def lamp(y0,y1,z0,z1,mat,flute=0,r=.016,lift=-.006,bezel='chrome',tree=T_,s=1,wall=-.022,ny=None):
    """Rectangular lens lying in the body surface: fluted lens, side walls and bezel."""
    ys=np.linspace(y0,y1,ny or max(4,int((y1-y0)/.004)));zs=np.linspace(z0,z1,9);P=np.array([[tuple(project(tree,(s*4,a,b),(-s,0,0))[0]) for a in ys] for b in zs])
    if flute:P[...,0]+=s*flute*np.abs(np.sin(np.pi*(ys-y0)/.024))[None]
    l=Shell.grid(P,(s,0,0),False).clip(region(rounded([(y0+.001,z0+.001),(y1-.001,z0+.001),(y1-.001,z1-.001),(y0+.001,z1-.001)],r),FRONT));emit(l[0],mat,'lens','both',lift)
    for p in l[2]:sweep(p,[(.006,wall),(.0065,.001),(.003,.0035),(-.002,.002),(-.003,lift-.004)],bezel,'lamp bezel')
emit(back,'trim','lamp band')
lamp(.475,.735,.650,.838,'reflector',0,lift=-.016,wall=-.024);lamp(.492,.718,.666,.822,'head',.006,r=.012,lift=-.010,bezel='reflector')
def side_lamp(y0,y1,z0,z1,mats,s=1,lift=-.006):
    """Indicator with its own colour name per side."""
    P=np.array([[tuple(project(T_,(s*4,a,b),(-s,0,0))[0]) for a in np.linspace(y0,y1,18)] for b in np.linspace(z0,z1,9)]);P[...,0]+=s*.002*np.abs(np.sin(np.linspace(0,1,18)*np.pi*5))[None]
    l=Shell.grid(P,(s,0,0),False).clip(region(rounded([(y0+.001,z0+.001),(y1-.001,z0+.001),(y1-.001,z1-.001),(y0+.001,z1-.001)],.014),FRONT))
    for m,h in zip(mats,('L','R')):emit(l[0],m,'indicator '+h,h,lift)
    return l
side_lamp(.752,.850,.650,.838,('left','right'))
for z in np.linspace(.655,.833,8):   # grille slats
    P=[project(T_,(4,y,z),(-1,0,0))[0] for y in np.linspace(-.452,.452,40)]
    V=[(p.x+dx,p.y,z+dz) for p in P for dx,dz in((-.024,.006),(-.004,.004),(-.002,0),(-.004,-.004),(-.024,-.002))];flip_out(mesh('slat',V,[(i*5+k,i*5+k+1,i*5+k+6,i*5+k+5) for i in range(39) for k in range(4)],'trim'))
P=strip_path(T_,[(4,y,.848) for y in(-.45,.45)],(-1,0,0));sweep(P,[(-.004,-.001),(-.003,.003),(.003,.003),(.004,-.001)],'chrome','grille bright','one')
low,S,ps=split(S,lambda P:P[:,2]-.585);emit(low,'paint2','lower band')

# glass, doors, bonnet
S,ws=opening(S,region(rounded([(-.835,1.275),(.835,1.275),(.768,1.795),(-.768,1.795)],.085),FRONT,lambda P:P[:,0]>.7),.007,[(-.020,-.008),(-.018,.001),(-.008,.0045),(.004,.0045),(.010,.002),(.012,-.002)])
bon,S,ps=shut(S,region(rounded([(1.560,-.735),(1.585,0),(1.560,.735),(1.86,.785),(2.095,.755),(2.134,.36),(2.140,0),(2.134,-.36),(2.095,-.755),(1.86,-.785)],[.07,1,.07,.5,.06,.6,2,.6,.06,.5]),TOP,lambda P:(P[:,2]>.86)&(P[:,2]<1.27)),.0032)
emit(bon,'paint','bonnet')
door=rounded([(.455,.335),(1.015,.335),(1.065,.47),(1.13,.62),(1.27,.735),(1.375,.92),(1.375,1.175),(.945,1.808),(.455,1.808)],[.04,.05,.3,.25,.2,.16,.09,.06,.05])
pane=rounded([(.525,1.195),(1.255,1.195),(1.255,1.265),(.925,1.745),(.525,1.745)],[.045,.05,.05,.05,.045])
D,S,ps=shut(S,region(door,SIDE,lambda P:P[:,1]>.35),.0032);D,_=opening(D,region(pane,SIDE),.007);emit(D,'paint','front door')
for z0,z1,xx in((1.20,1.53,1.045),):sweep(strip_path(T_,[(xx,3,z0),(xx,3,z1)],(0,-1,0),out=(1,0,0)),[(-.012,-.010),(-.010,.002),(.010,.002),(.012,-.010)],'trim','quarter light bar')
def rear(S):
    """Twin rear doors with windows, over the centre line."""
    d=lambda P:np.maximum(region(rounded([(-.835,.60),(.835,.60),(.80,1.80),(-.80,1.80)],.045),FRONT,tail_)(P),-9)
    D,S,_=shut(S,d,.0034);D,_=opening(D,region(rounded([(.13,1.225),(.675,1.225),(.655,1.66),(.13,1.66)],.055),FRONT,tail_),.007)
    hem=D.clip(lambda P:.0034-P[:,1])[0];emit(hem,'paint','rear doors');return S
S=rear(S);put([(-2.187,-.012,.60),(-2.187,.012,.60),(-2.13,.012,1.80),(-2.13,-.012,1.80)],None,[(0,3,2,1)],'gap','centre gap','one')

# sides: sign, sliding door on the right with its rail
sign=region(rounded([(.02,1.165),(.02,1.745),(-1.70,1.745),(-1.70,1.165)],.10),SIDE,lambda P:P[:,1]>.4)
def flank(s,side):
    a,b,ps=s.clip(sign);emit(pull(a,sign,.0003),'paint2','sign',side);emit(pull(b,sign,.0003),'paint','flank',side)
    ring,_,_=pull(a,sign,.0003).clip(lambda P:sign(P)+.018);_,ring,_=ring.clip(lambda P:sign(P)+.028);emit(ring,'red','sign line',side,.0009)
L,Rr=S,S.copy()
flap=region(rounded([(-1.90,.905),(-1.74,.905),(-1.74,1.06),(-1.90,1.06)],.02),SIDE,lambda P:P[:,1]>.4)
a,L,_=shut(L,flap,.0024,'L');emit(a,'paint','fuel flap','L');flank(L,'L')
SD=region(rounded([(.415,.335),(.415,1.808),(-.80,1.808),(-.80,.335)],[.04,.05,.05,.04]),SIDE,lambda P:P[:,1]>.4)
a,Rr,_=shut(Rr,SD,.0034,'R');flank(a,'R');flank(Rr,'R')
for x0,s_ in((.455,'both'),(.415,'R'),(-.80,'R')):sweep(strip_path(T_,[(x0,3,.34),(x0,3,.57)],(0,-1,0),out=(1,0,0)),[(-.0032,.0006),(.0032,.0006)],'gap','low shut',s_)
sweep(strip_path(T_,[(1.0,3,.335),(.455,3,.335)],(0,-1,0)),[(-.0032,.0006),(.0032,.0006)],'gap','low shut');sweep(strip_path(T_,[(.415,3,.335),(-.80,3,.335)],(0,-1,0)),[(-.0032,.0006),(.0032,.0006)],'gap','low shut','R')
rail=strip_path(T_,[(-.83,3,1.065),(-2.03,3,1.065)],(0,-1,0))
sweep(rail,[(-.030,.0008),(.030,.0008)],'gap','rail slot','R');sweep(rail,[(.034,-.001),(.034,.010),(.024,.017),(.012,.017),(.012,.012),(.022,.010),(.024,.001)],'steel','rail','R',cap=True)
sweep(rail,[(-.034,-.001),(-.034,.007),(-.026,.010),(-.022,.001)],'paint','rail lip','R',cap=True)
box('rail roller',(.09,.03,.045),(-.86,-.957,1.065),'trim',.008)

# mouldings
G_=.392;rub=[(0,.552),(.012,.556),(.0165,.570),(.0165,.598),(.012,.612),(0,.616)]
for a,b in((0,col(AX+G_,.58)),(col(AX-G_,.58),col(-AX+G_,.58)),(col(-AX-G_,.58),1)):B.band(rub,a,b,'trim','rub strip')
bump_=[(-.01,.300),(.030,.306),(.046,.325),(.050,.36),(.050,.385),(.042,.392),(.042,.402),(.050,.410),(.050,.47),(.044,.500),(.028,.515),(-.01,.517)]
B.band(bump_,0,col(AX+.375,.42),'trim','front bumper');B.band(bump_,col(-AX-.375,.42),1,'trim','rear bumper')
B.band([(0,1.800),(.010,1.803),(.016,1.812),(.016,1.822),(.012,1.822),(.010,1.812),(0,1.815)],col(.93,1.80),col(-2.02,1.80),'paint','gutter')

# rear lamps, hinges, handles, plates
def tail_lamp(z0,z1,mats):
    P=np.array([[tuple(project(T_,(-4,a,b),(1,0,0))[0]) for a in np.linspace(.862,.9395,12)] for b in np.linspace(z0,z1,10)]);l=Shell.grid(P,(-1,0,0),False)
    if len(mats)==1:emit(l,mats[0],'tail lens','both',.012)
    else:
        for m,h in zip(mats,'LR'):emit(l,m,'tail lens '+h,h,.012)
for z0,z1,m in((.645,.80,('tail',)),(.806,.91,('left','right')),(.916,1.0,('reverse',))):tail_lamp(z0,z1,m)
box_=strip_path(T_,[(-4,y,z) for y,z in rounded([(.858,.638),(.940,.638),(.940,1.007),(.858,1.007)],.012,4)]+[(-4,.870,.638)],(1,0,0),.010,True,(0,0,0))
sweep(Path.on(box_.P,box_.N,True,lambda P:region([(.858,.638),(.940,.638),(.940,1.007),(.858,1.007)],FRONT)(P)),[(.010,-.004),(.009,.012),(.004,.015),(-.003,.0145),(-.004,.002)],'trim','lamp housing')
for z in(.74,1.12,1.70):
    for s in(1,-1):
        y=.842-.028*(z>1.5)
        h=project(T_,(-4,y,z),(1,0,0));o=cylinder('hinge',.011,.075,h[0]+h[1]*.010+Vector((0,0,0)),'paint','Z',14);o.location.y=0
        if s<0:o.matrix_world=Matrix.Translation((h[0].x*0,-2*(h[0].y+h[1].y*.010),0))
        a=project(T_,(-4,y-.09,z),(1,0,0))[0];b_=box('hinge strap',(.010,.12,.045),(a.x-.004,s*(y-.055),z),'paint',.004)
hx=float(R(1.0));box('rear handle',(.030,.135,.034),(hx-.018,.10,1.09),'trim',.010,3);box('rear handle base',(.012,.17,.062),(hx-.004,.10,1.09),'trim',.006,3);cylinder('rear lock',.010,.014,(hx-.012,.155,1.052),'steel','X',14)
for z0,z1 in((.70,1.60),):tube('lock rod',[(float(R(z))-.012,-.055,z) for z in np.linspace(z0,z1,8)],.0075,'steel',8)
box('plate lamp',(.045,.20,.028),(hx-.020,.40,.872),'trim',.008,3)
plates((2.247,.445),(-2.203,.79),'RI 417 BK',(.36,.105))
for o in[o for o in bpy.data.objects if o.name.startswith(('plate -X','number -X'))]:o.matrix_world=Matrix.Translation((0,.40,0))@o.matrix_world
tube('exhaust',[(-1.7,-.52,.24),(-2.05,-.52,.24),(-2.20,-.52,.225)],.024,'iron',14)

# door furniture
def handle(x,z,side):
    h=project(T_,(x,3,z),(0,-1,0))[0].y;s=1 if side=='L' else -1
    box('handle cup',(.15,.012,.062),(x,s*(h+.001),z),'trim',.012,3);box('handle',(.125,.022,.026),(x-.004,s*(h+.018),z+.008),'trim',.009,3);cylinder('lock',.009,.012,(x+.055,s*(h+.008),z-.017),'steel','Y',14)
handle(.56,1.03,'L');handle(.56,1.03,'R');handle(.30,1.03,'R')
for s in(1,-1):
    tube('mirror arm',[(1.26,s*.915,1.30),(1.275,s*1.00,1.335),(1.27,s*1.055,1.36)],.011,'trim',10);tube('mirror arm',[(1.26,s*.92,1.23),(1.275,s*1.00,1.245),(1.27,s*1.055,1.28)],.011,'trim',10)
    box('mirror foot',(.07,.02,.13),(1.255,s*.922,1.265),'trim',.008,3);box('mirror',(.07,.175,.255),(1.272,s*1.095,1.33),'trim',.030,5);box('mirror glass',(.006,.150,.225),(1.236,s*1.095,1.33),'chrome',.003,2)
for y0,y1 in((-.10,.33),(-.72,-.24)):
    a=Vector((4,y0*1.0,1.262));wiper(T_,(4,y0-.05,1.258),(4,y1,1.300),(0,1,.03),.52,(-1,0,0),.010)
for i in range(9):   # cowl louvres
    y=-.42+i*.105;P=strip_path(T_,[(1.538,y-.035,3),(1.538,y+.035,3)],(0,0,-1),out=(1,0,0));sweep(P,[(-.006,.001),(.006,.001)],'gap','cowl slot','one')

# lettering and emblem
St=dict.fromkeys('LR',S.tree());SX=-.84
def flat(pts,mat,side,lift=.0014,name='emblem'):
    """Small painted shape given in sign coordinates (x to the reader's right, z)."""
    s=1 if side=='L' else -1;P=[Vector((SX-s*a,s*1.2,b)) for a,b in pts];h=[project(St[side],p,(0,-s,0)) for p in P];V=[p[0]+Vector((0,s*lift,0)) for p in h];f=list(range(len(V)))
    o=mesh(name,V,[f],mat);n=o.data.polygons[0].normal
    if n.y*s<0:o.data.flip_normals()
for side in'LR':
    face='Y' if side=='L' else '-Y';lettering('PANIFICIO',(SX,1.2 if side=='L' else -1.2,1.462),.245,'red',face,St[side]);lettering('FRATELLI RICCI',(SX,1.2 if side=='L' else -1.2,1.265),.125,'ink',face,St[side])
    c=(0,1.655);flat([(c[0]+.115*pw(math.cos(t),.85),c[1]-.020+.052*pw(math.sin(t),.8)*(1 if math.sin(t)>0 else .45)) for t in np.linspace(0,2*np.pi,36,endpoint=False)],'seat',side)
    for k in(-1,0,1):flat([(c[0]+k*.052+a,c[1]-.012+b) for a,b in ellipse(0,0,.010,.026,14)+np.c_[np.sin(np.linspace(0,6.28,14))*.010,np.zeros(14)]],'cream',side,.0024)
    for m in(1,-1):   # two wheat ears bowing round the loaf
        stem=spline([(.03,1.590),(.115,1.598),(.185,1.640),(.215,1.700)],False,6)
        flat([(m*a,b+.0022) for a,b in stem]+[(m*a,b-.0022) for a,b in stem[::-1]],'yellow',side)
        for i in range(6):
            a,b=stem[6+i*2];t=stem[min(7+i*2,len(stem)-1)]-stem[5+i*2];g=math.atan2(t[1],t[0])
            for e in(-1,1):
                w=g+e*.62;flat([(m*(a+math.cos(w)*(u+.017)-math.sin(w)*v),b+math.sin(w)*(u+.017)+math.cos(w)*v) for u,v in ellipse(0,0,.0175,.0068,12)],'yellow',side,.0019)
text('tail name','BOTTEGA',(hx-.004,-.45,1.09),.062,'trim','-X',.002)

# roof: vents, rack and ladder
def top_z(x,y):return project(T_,(x,y,4),(0,0,-1))[0].z
z=top_z(-1.35,0);lathe('roof vent',[(.10,-.02),(.10,.03),(.085,.036),(.085,.050),(.155,.050),(.160,.058),(.150,.075),(.10,.094),(.05,.102),(0,.104)],(-1.35,0,z),'steel','Z',40)
z=top_z(-.40,0);box('hatch',(.42,.42,.045),(-.40,0,z+.018),'trim',.018,3);box('hatch lid',(.36,.36,.03),(-.40,0,z+.045),'white',.014,3)
RZ=2.18
for s in(1,-1):
    tube('rack rail',[(.42,s*.70,RZ-.03),(.38,s*.70,RZ),(-1.86,s*.70,RZ),(-1.90,s*.70,RZ-.03)],.014,'steel',10)
    for x in(.25,-.42,-1.09,-1.76):
        h=project(T_,(x,s*3,1.93),(0,-s,0))[0];tube('rack foot',[(x,h.y-s*.002,1.93),(x,s*(abs(h.y)+.012),1.99),(x,s*.76,2.12),(x,s*.70,RZ)],.011,'steel',8);box('rack clamp',(.06,.02,.05),(x,h.y,1.93),'trim',.006)
for x in(.25,-.42,-1.09,-1.76):tube('rack bar',[(x,-.70,RZ),(x,.70,RZ)],.012,'steel',8)
for y in(-.60,-.27):box('ladder rail',(2.35,.022,.060),(-.80,y,RZ+.044),'alloy',.006)
for x in np.linspace(.28,-1.88,9):tube('rung',[(x,-.60,RZ+.044),(x,-.27,RZ+.044)],.013,'alloy',10)
for x in(-.42,-1.09):box('ladder strap',(.03,.42,.004),(x,-.435,RZ+.078),'red',.001,1)

# cab
inner=Shell.grid(Rings(F,R,W,B.af,B.ar,B.nf,B.nr,1.84,2.055,.60,.24,3.0,.045,.010,(24,44,8)).body(np.r_[.90:1.84:16j],16))
for f in(region(pane,SIDE),region(rounded([(-.82,1.29),(.82,1.29),(.755,1.78),(-.755,1.78)],.085),FRONT,lambda P:P[:,0]>.7),region(rounded([(.14,1.235),(.665,1.235),(.645,1.65),(.14,1.65)],.055),FRONT,tail_)):inner=inner.clip(f)[1]
i=inner.lift(-.035);put(i.V,-i.N,[f[::-1] for f in i.F],'cabin','lining')
box('bulkhead',(.02,1.72,1.45),(.30,0,1.20),'cabin',0);box('load wall',(.02,1.62,1.1),(-1.98,0,1.27),'cabin',0);box('cab floor',(1.6,1.70,.03),(1.05,0,.50),'cabin',0)
box('dash',(.40,1.64,.24),(1.28,0,1.09),'trim',.06,4);box('binnacle',(.20,.38,.09),(1.16,.40,1.235),'trim',.03,3);box('dash shelf',(.03,.55,.06),(1.075,-.35,1.12),'cabin',.01)
seat(.68,.42,.86,'cloth',.50,.60,.14);seat(.68,-.42,.86,'cloth',.50,.60,.14);steering(.99,.42,1.17,.205,.62)

# steel wheel
light_tyre(WR,.185,.192);RW=.194
lathe('rim',[(RW,-.080),(RW-.002,-.086),(RW-.016,-.03),(RW-.016,.050),(RW-.010,.074),(RW-.001,.080),(RW+.004,.084),(RW+.006,.080),(RW,.074)],(0,0,0),'steel','Y',44,True)
rs=np.r_[.180,.168,.155,.145,.133,.122,.111,.099,.088,.076,.062,.05];ys=curve((.05,.058),(.062,.058),(.080,.060),(.092,.052),(.12,.036),(.145,.038),(.165,.050),(.180,.046))(rs)
D=polar(rs,ys,60);holes=any_of(*[circle(.122*math.sin(a),.122*math.cos(a),.0165,WHEEL) for a in np.arange(10)*2*np.pi/10]);_,D,ps=D.clip(holes);emit(D,'steel','wheel disc','one',wheel=True)
for p in ps:sweep(p,[(.002,.0005),(-.001,.0),(-.0015,-.012)],'steel','hole lip','one',wheel=True)
lathe('hub cap',[(0,.092),(.022,.091),(.040,.086),(.050,.076),(.054,.060),(.054,.050)],(0,0,0),'trim','Y',24,True)
for a in np.arange(5)*2*np.pi/5+.3:cylinder('nut',.0095,.018,(.072*math.sin(a),.066,.072*math.cos(a)),'chrome','Y',6,wheel=True)
lathe('drum',[(0,.010),(.15,.010),(.165,.000),(.168,-.06),(0,-.06)],(0,0,0),'iron','Y',20,True)
lathe('inner barrel',[(RW-.012,.04),(RW-.012,-.078)],(0,0,0),'iron','Y',24,True)
W_=[{'x':x,'y':s*HY,'r':WR,'w':1.,'steer':x>0} for x in(AX,-AX) for s in(1,-1)]
done('bottega','Bottega',W_,(2.24,-2.24,.95,2.10),colors=COLORS)
