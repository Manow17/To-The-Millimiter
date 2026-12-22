"""Navetta: narrow town minibus. Ring-lofted skin in four colour bands, wrap-round glass, folding door on the right."""
import sys;from pathlib import Path;sys.path.insert(0,str(Path(__file__).resolve().parent))
from _bottega_kit import *
start();COLORS=['#e06a12','#f0efe8','#2f7a4a','#8fc0dc']
p=bpy.data.materials['paint'].node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(.74,.145,.008,1);p.inputs['Metallic'].default_value=0

AX,WR,HY=1.65,.36,.872
F=curve((.24,2.66),(.32,2.735),(.45,2.775),(.70,2.795),(.95,2.790),(1.12,2.770),(1.25,2.742),(1.70,2.640),(2.05,2.545),(2.28,2.465))
R=curve((.24,-2.68),(.34,-2.745),(.55,-2.775),(1.1,-2.780),(1.7,-2.745),(2.28,-2.69))
W=curve((.24,.915),(.32,.955),(.50,.985),(.80,1.0),(1.10,.999),(1.5,.988),(2.0,.962),(2.28,.940))
B=Rings(F,R,W,curve((.24,.72),(1.0,.74),(2.28,.62)),curve((.24,.34),(2.28,.36)),curve((.24,3.2),(1.0,3.1),(2.28,2.9)),curve((.24,4.),(2.28,3.6)),2.28,2.545,.62,.40,edge=2.7,crown=.05,bow=.004,cols=(46,96,36))
def col(x,z):
    r=B.ring([z])[0];return float(np.argmin(np.abs(r[:,0]-x)+(r[:,1]<.5)*9))/(len(r)-1)
SK,LO,UP=.615,1.135,2.105
Z=np.unique(np.r_[lines(.24,2.28,.034,[.86,.96],(-.022,-.013,-.005,.005,.013,.022))]);G=B.body(Z,44);N=grid_normals(G);N*=np.sign((N*(G-[0,0,1.2])).sum());x,y,z=G[...,0],G[...,1],G[...,2]
d=(np.abs(N[...,1])>.8)*sum(.006*bump(z-k,.022) for k in(.86,.96))*step(x,-2.36,-2.24)*step(-x,-1.98,-1.88)          # pressed waist ribs
d+=(N[...,2]>.8)*sum(.007*bump(y-k,.045) for k in(.14,.42,.68))*step(x,-2.2,-2.0)*step(-x,-1.75,-1.5)               # roof ribs
S=Shell.grid(G+N*d[...,None],None);T_=Shell.grid(B.body(Z,30)).tree()
S,_=arch(S,AX,WR,.402,.45,depth=.32);S,_=arch(S,-AX,WR,.402,.45,depth=.32)
low=B.ring([.262])[0];fl=Shell.grid(np.stack([low*[1,1-t,1] for t in np.linspace(0,1,7)]),(0,0,-1));fl=fl.clip(lambda P:np.maximum(np.minimum(np.hypot(P[:,0]-AX,P[:,2]-WR),np.hypot(P[:,0]+AX,P[:,2]-WR))-.41,.60-P[:,1]))[1];emit(fl,'under','floor')

# ---- colour bands: skirt, body, window band, roof
front=lambda P:P[:,0]>1.9;tail_=lambda P:P[:,0]<-2.2
def waist(P):return P[:,2]-(LO-.235*step(P[:,0],2.10,2.80)*(1-np.clip(np.abs(P[:,1])/.98,0,1)**1.5))
skirt,S,_=split(S,lambda P:P[:,2]-SK);body,S,wp=split(S,waist);band,roof,up=split(S,lambda P:P[:,2]-UP)
BEAD=[(-.010,-.002),(-.009,.004),(-.004,.008),(.004,.008),(.009,.004),(.010,-.002)]

# ---- front and rear glass, destination panels
SEAL3=[(-.022,-.008),(-.020,.001),(-.009,.0055),(.005,.0055),(.012,.002),(.014,-.003)]
wsr=region(rounded([(.022,1.175),(.835,1.205),(.800,2.040),(.022,2.055)],[.045,.12,.12,.045]),FRONT,front);band,_=opening(band,wsr,.008,SEAL3)
rw=region(rounded([(-.735,1.29),(.735,1.29),(.715,1.985),(-.715,1.985)],.11),FRONT,tail_);band,_=opening(band,rw,.008,SEAL3)
sg=region(rounded([(-.56,2.140),(.56,2.140),(.545,2.352),(-.545,2.352)],.045),FRONT,lambda P:P[:,0]>1.5);a,roof,ps=roof.clip(sg);emit(a,'gloss','destination','both',-.004);[sweep(p,SEAL3,'rubber','destination frame') for p in ps]
rg=region(rounded([(-.20,2.140),(.20,2.140),(.195,2.352),(-.195,2.352)],.035),FRONT,lambda P:P[:,0]<-1.5);a,roof,ps=roof.clip(rg);emit(a,'gloss','rear number','both',-.004);[sweep(p,SEAL3,'rubber','number frame') for p in ps]
DIN='C:/Windows/Fonts/bahnschrift.ttf'
lettering('CENTRO',(4,-.085,2.245),.185,'yellow','X',T_,.001,DIN,1.12);lettering('4',(4,.425,2.245),.205,'white','X',T_,.001,DIN);lettering('4',(-4,0,2.245),.215,'yellow','-X',T_,.001,DIN)

# ---- sides
SIDE_=lambda P:P[:,1]>.35
def window(s,x0,x1,side,slider=True,z0=1.215,z1=2.030,r=.075):
    s,_=opening(s,region(rounded([(x0,z0),(x1,z0),(x1,z1),(x0,z1)],r),SIDE,SIDE_),.007,SEAL3,side=side)
    if slider:
        m=z1-.24;sweep(strip_path(T_,[(x0+.01,3,m),(x1-.01,3,m)],(0,-1,0)),[(-.010,-.008),(-.009,.0),(.009,.0),(.010,-.008)],'alloy','slider bar',side)
        xm=(x0+x1)/2;sweep(strip_path(T_,[(xm,3,m),(xm,3,z1-.005)],(0,-1,0),out=(1,0,0)),[(-.008,-.008),(-.007,.0),(.007,.0),(.008,-.008)],'alloy','slider bar',side)
    return s
dr=region(rounded([(1.66,1.215),(2.395,1.215),(2.315,2.030),(1.66,2.030)],[.07,.08,.10,.07]),SIDE,SIDE_)
L,Rb=band,band.copy();L,_=opening(L,dr,.007,SEAL3,side='L');Rb,_=opening(Rb,region(rounded([(1.33,1.215),(2.395,1.215),(2.315,2.030),(1.33,2.030)],[.07,.08,.10,.07]),SIDE,SIDE_),.007,SEAL3,side='R')
for x0,x1 in((.80,1.575),(-.06,.715),(-.92,-.145),(-1.78,-1.005)):L=window(L,x0,x1,'L')
L=window(L,-2.43,-1.865,'L',False)
for x0,x1 in((-.615,.215),(-1.53,-.70)):Rb=window(Rb,x0,x1,'R')
Rb=window(Rb,-2.43,-1.615,'R',False)
bodyL,bodyR=body,body.copy();skL,skR=skirt,skirt.copy()
flap,bodyL,_=shut(bodyL,region(rounded([(-2.28,.70),(-2.06,.70),(-2.06,.90),(-2.28,.90)],.025),SIDE,SIDE_),.0025,'L');emit(flap,'paint','fuel flap','L')
# folding door
DX=(.300,1.215);fold=region(rounded([(DX[0],.335),(DX[1],.335),(DX[1],2.070),(DX[0],2.070)],.045),SIDE,SIDE_);XM=sum(DX)/2
for piece,mat,name in((skR,'paint2','skirt'),(bodyR,'paint','body'),(Rb,'paint2','band')):
    a,b,_=shut(piece,fold,.0045,'R');emit(b,mat,name,'R')
    for x0,x1 in((DX[0]+.055,XM-.045),(XM+.045,DX[1]-.055)):
        z0,z1=(1.195,2.005) if name=='band' else (.70,1.085)
        if name!='skirt':a,_=opening(a,region(rounded([(x0,z0),(x1,z0),(x1,z1),(x0,z1)],.05),SIDE,SIDE_),.007,SEAL3,side='R')
    emit(a,mat,'door '+name,'R')
q=strip_path(T_,[(XM,3,.345),(XM,3,2.060)],(0,-1,0),out=(1,0,0));sweep(q,[(-.016,-.001),(-.014,.005),(-.004,.007),(0,.002),(.004,.007),(.014,.005),(.016,-.001)],'rubber','door edge','R')
for x0 in(DX[0]+.012,DX[1]-.012):
    for z0 in(.55,1.13,1.95):h=project(T_,(x0,3,z0),(0,-1,0))[0];cylinder('door hinge',.012,.08,(x0,-h.y-.006,z0),'steel','Z',14)
for x0 in(XM-.075,XM+.075):h=project(T_,(x0,3,1.14),(0,-1,0))[0].y;tube('door grip',[(x0,-h+.004,1.02),(x0,-h-.035,1.045),(x0,-h-.035,1.235),(x0,-h+.004,1.26)],.010,'chrome',10)
emit(skL,'paint2','skirt','L');emit(bodyL,'paint','body','L');emit(L,'paint2','band','L');emit(roof,'paint','roof')

# ---- mouldings and bumpers
ch=lambda z:[(0,z-.013),(.008,z-.011),(.012,z),(.008,z+.011),(0,z+.013)]
A=.426;c=lambda v:col(v,SK)
for a,b,side in((c(AX-A),c(-AX+A),'L'),(c(-AX-A),1,'both'),(0,c(AX+A),'both'),(c(DX[0]-.012),c(-AX+A),'R')):B.band(ch(SK),a,b,'chrome','skirt bead',side)
for p in wp:
    for keep,side in((lambda P:P[:,0]>-9,'L'),(lambda P:P[:,0]>DX[1]+.012,'R'),(lambda P:P[:,0]<DX[0]-.012,'R')):
        q=p.part(keep);sweep(q,BEAD,'chrome','waist bead',side)
for p in up:sweep(p,[(-.008,-.002),(-.006,.007),(.004,.012),(.013,.012),(.013,.008),(.006,.004),(.006,-.002)],'paint','gutter')
FB=[(-.01,.335),(.035,.340),(.060,.355),(.070,.385),(.070,.445),(.060,.475),(.035,.490),(-.01,.495)]
B.band(FB,0,col(AX+.425,.42),'chrome','front bumper');B.band(FB,col(-AX-.425,.42),1,'chrome','rear bumper')
RI=[(.066,.395),(.078,.398),(.081,.415),(.078,.432),(.066,.435)]
B.band(RI,0,col(AX+.46,.42),'rubber','bumper insert');B.band(RI,col(-AX-.46,.42),1,'rubber','bumper insert')

# ---- face
def headlamp(yy,zz,r):
    h=project(T_,(4,yy,zz),(-1,0,0))
    for s in(1,-1):
        o=[lathe('lamp ring',[(r-.006,-.006),(r-.003,.014),(r+.004,.020),(r+.013,.016),(r+.018,.0),(r+.020,-.09)],(0,0,0),'chrome','X',36),lathe('lamp bowl',[(r-.003,.006),(r-.012,.0)],(0,0,0),'reflector','X',36),
           lathe('headlamp',[(0,.030),(r*.3,.0285),(r*.6,.022),(r*.85,.011),(r-.004,.002)],(0,0,0),'head','X',32)]
        aim(o,(h[0]+Vector((.010,0,0)),h[1]),s,.55)
headlamp(.635,.775,.100)
def oval_lamp(yy,zz,a,b,mats,face=1,out=.016,rim='chrome',bias=0):
    h=project(T_,(4*face,yy,zz),(-face,0,0))
    for s,m in zip((1,-1),mats):
        o=lathe('lens',[(0,out),(.35,out*.92),(.7,out*.6),(.93,out*.2),(1,-.004)],(0,0,0),m,'X',28);q=lathe('lens ring',[(.98,-.004),(1.0,.006),(1.08,.008),(1.16,.004),(1.18,-.012)],(0,0,0),rim,'X',28);aim([o,q],h,s,bias)
        for k in(o,q):k.matrix_world=k.matrix_world@Matrix.Diagonal((1,a,b,1))
oval_lamp(.870,.790,.034,.060,('left','right'))
P=lambda yy,zz,dd:project(T_,(4,yy,zz),(-1,0,0))[0]+Vector((dd,0,0))
Vv=rounded([(-.40,.690),(.40,.690),(.455,.840),(-.455,.840)],.055);pth=strip_path(T_,[(4,a,b) for a,b in Vv]+[(4,*Vv[0])],(-1,0,0),.012,True,(0,0,0))
pth=Path.on(pth.P,pth.N,True,region(Vv,FRONT));sweep(pth,[(-.012,.002),(-.011,.010),(-.003,.014),(.005,.010),(.007,-.002)],'chrome','grille frame','one')
ys=np.linspace(-.44,.44,45);tile=Shell.grid(np.array([[tuple(P(a,b,.0015)) for a in ys] for b in np.linspace(.692,.838,9)]),(1,0,0),False).clip(region(Vv,FRONT))[0];put(tile.V,tile.N,tile.F,'gap','grille back','one')
for zz in np.linspace(.716,.814,5):
    w=.40+.055*(zz-.69)/.15-.012;q=strip_path(T_,[(4,a,zz) for a in np.linspace(-w,w,30)],(-1,0,0));sweep(q,[(-.007,.002),(-.006,.009),(0,.012),(.006,.009),(.007,.002)],'chrome','grille bar','one',cap=True)
lettering('Navetta',(4,0,.985),.120,'gloss','X',T_,.004,'C:/Windows/Fonts/georgiaz.ttf',1.02)
plates((float(F(.42))+.084,.415),(float(R(.8))-.012,.800),'NA 4 21 VT',(.36,.105));box('plate lamp',(.05,.22,.03),(float(R(.88))-.018,0,.882),'chrome',.010,3)

# ---- tail
for zz,m,a in((.985,('left','right'),.047),(.870,('tail','tail'),.050),(.755,('reverse','reverse'),.040)):oval_lamp(.800,zz,a,a,m,-1,.018)
for i in range(6):
    zz=.935+i*.030;q=strip_path(T_,[(-4,y,zz) for y in np.linspace(-.42,.42,20)],(1,0,0));sweep(q,[(-.009,.0012),(.009,.0012)],'gap','engine louvre','one');sweep(q,[(.008,-.001),(.010,.008),(.014,.006),(.016,-.001)],'paint','louvre lip','one',cap=True)
lid=rounded([(-.60,.665),(.60,.665),(.60,1.215),(-.60,1.215)],.05);q=strip_path(T_,[(-4,a,b) for a,b in lid]+[(-4,*lid[0])],(1,0,0),.015,True,(0,0,0));sweep(q,[(-.003,.0008),(.003,.0008)],'gap','engine lid','one')
tube('exhaust',[(-2.2,.52,.24),(-2.66,.52,.24),(-2.80,.52,.225)],.026,'iron',14)

# ---- mirrors, wipers, hatch
for s in(1,-1):
    h=project(T_,(2.42,3,1.93),(0,-1,0))[0];g=project(T_,(2.45,3,1.17),(0,-1,0))[0];M=Vector((2.66,s*1.215,1.56))
    tube('mirror arm',[(h.x,s*(h.y-.004),h.z),(2.50,s*1.02,1.955),(2.60,s*1.14,1.93),(2.655,s*1.205,1.85),(M.x,M.y,1.35)],.011,'chrome',10);tube('mirror stay',[(g.x,s*(g.y-.004),g.z),(2.56,s*1.06,1.235),(2.65,s*1.19,1.33),(M.x,M.y,1.40)],.009,'chrome',10)
    box('mirror',(.060,.185,.330),M+Vector((.012,0,.03)),'trim',.028,5);box('mirror glass',(.006,.160,.300),M+Vector((-.019,0,.03)),'chrome',.003,2)
    box('mirror foot',(.05,.02,.05),(h.x,s*h.y,h.z),'trim',.008,3);box('mirror foot',(.05,.02,.05),(g.x,s*g.y,g.z),'trim',.008,3)
def glassy(y,z,h):q=project(T_,(4,y,z),(-1,0,0));return q[0]+q[1]*h
for s in(1,-1):
    tube('wiper arm',[glassy(s*.30,1.135,.010),glassy(s*.28,1.20,.032),glassy(s*.20,1.52,.022)],.0055,'trim',8);tube('wiper blade',[glassy(s*(.13+.12*t),1.24+.56*t,.010) for t in np.linspace(0,1,12)],.0055,'rubber',6);lathe('wiper pivot',[(0,.02),(.014,.018),(.018,0)],glassy(s*.30,1.135,0),'chrome','X',16)
top=lambda x,y:project(T_,(x,y,4),(0,0,-1))[0].z
box('roof hatch frame',(.78,.66,.05),(.35,0,top(.35,0)+.012),'trim',.022,4);box('roof hatch',(.70,.58,.045),(.35,0,top(.35,0)+.044),'white',.022,4)
box('air scoop',(.62,.50,.09),(-1.35,0,top(-1.35,0)+.025),'paint2',.040,5);[box('scoop slot',(.012,.10,.030),(-1.035,k*.12,top(-1.35,0)+.035),'gap',.004) for k in(-1,0,1)]

# ---- saloon
inner=Shell.grid(Rings(F,R,W,B.af,B.ar,B.nf,B.nr,2.28,2.545,.62,.40,2.7,.05,.004,(18,40,12)).body(np.linspace(.80,2.28,24),14))
sL=[region(rounded([(a,1.225),(b,1.225),(b,2.02),(a,2.02)],.07),SIDE,SIDE_) for a,b in((.81,1.565),(-.05,.705),(-.91,-.155),(-1.77,-1.015),(-2.42,-1.875))]+[dr]
sR=[region(rounded([(a,1.225),(b,1.225),(b,2.02),(a,2.02)],.07),SIDE,SIDE_) for a,b in((-.605,.205),(-1.52,-.71),(-2.42,-1.625))]+[region(rounded([(1.34,1.225),(2.39,1.225),(2.31,2.02),(1.34,2.02)],.08),SIDE,SIDE_),region(rounded([(DX[0]+.01,.60),(DX[1]-.01,.60),(DX[1]-.01,2.03),(DX[0]+.01,2.03)],.04),SIDE,SIDE_)]
for f in(wsr,rw):inner=inner.clip(f)[1]
for lst,side in((sL,'L'),(sR,'R')):
    q=inner.clip(any_of(*lst))[1].lift(-.040);put(q.V,-q.N,[f[::-1] for f in q.F],'cream','lining',side)
box('saloon floor',(4.95,1.78,.04),(-.12,0,.66),'cabin',0);box('step',(.86,.42,.05),(.757,-.74,.40),'steel',.008);box('step riser',(.86,.03,.26),(.757,-.53,.53),'cabin',0)
def bench(x,y,w):
    box('seat cushion',(.42,w,.10),(x,y,1.02),'blue',.035,3);o=box('seat back',(.085,w,.60),(0,0,.30),'blue',.035,3);o.matrix_world=Matrix.Translation((x-.21,y,1.03))@Matrix.Rotation(-.16,4,'Y')
    box('seat frame',(.30,w*.7,.28),(x,y,.83),'steel',.02);tube('seat grab',[(x-.31,y-w*.42,1.50),(x-.335,y-w*.42,1.68),(x-.335,y+w*.42,1.68),(x-.31,y+w*.42,1.50)],.012,'chrome',8)
for x0 in(1.02,.27,-.48,-1.23,-1.98):bench(x0,.52,.72)
for x0 in(-.30,-1.10,-1.98):bench(x0,-.66,.42)
for x0,y0 in((1.30,-.30),(.22,-.36),(-.86,.10),(-1.62,-.38)):tube('grab pole',[(x0,y0,.68),(x0,y0,2.46)],.017,'yellow',12)
for y0 in(-.34,.24):tube('ceiling rail',[(1.25,y0,2.30),(-2.30,y0,2.30)],.015,'yellow',10)
box('partition',(.03,.80,.62),(1.42,.52,1.00),'cream',.01);seat(1.92,.50,1.06,'cloth',.48,.60,.16);box('dash',(.42,1.62,.30),(2.36,0,1.02),'trim',.09,5);box('binnacle',(.22,.44,.10),(2.26,.50,1.19),'trim',.035,4);steering(2.10,.50,1.24,.215,.95);box('ticket machine',(.16,.18,.34),(2.02,-.05,1.20),'yellow',.025,3)

# ---- wheel with a domed trim
light_tyre(WR,.195,.215);RW=.217
lathe('rim',[(RW,-.086),(RW-.020,-.02),(RW-.018,.050),(RW-.012,.076),(RW-.001,.083),(RW+.004,.087),(RW+.006,.083),(RW,.076)],(0,0,0),'steel','Y',44,True)
rs=np.r_[.199,.190,np.linspace(.174,.125,5),.115,.105,.075,.04,0];ys=curve((0,.092),(.05,.090),(.090,.081),(.115,.068),(.130,.061),(.165,.066),(.182,.070),(.199,.060))(rs)
D=polar(rs,ys,60);sl=[region(rounded([(.133*math.sin(a-.09),.133*math.cos(a-.09)),(.133*math.sin(a+.09),.133*math.cos(a+.09)),(.169*math.sin(a+.115),.169*math.cos(a+.115)),(.169*math.sin(a-.115),.169*math.cos(a-.115))],.008),WHEEL) for a in np.arange(12)*2*np.pi/12]
_,D,ps=D.clip(any_of(*sl));emit(D,'alloy','hub trim','one',wheel=True)
for p in ps:sweep(p,[(.002,.0003),(-.001,-.001),(-.0015,-.014)],'alloy','slot lip','one',wheel=True)
lathe('trim ring',[(.118,.0665),(.114,.074),(.109,.0745),(.105,.071)],(0,0,0),'chrome','Y',36,True);lathe('trim boss',[(0,.101),(.018,.100),(.030,.096),(.034,.088)],(0,0,0),'paint2','Y',20,True)
lathe('drum',[(0,.02),(.17,.02),(.19,.01),(.19,-.07),(0,-.07)],(0,0,0),'iron','Y',20,True)
W_=[{'x':x,'y':s*HY,'r':WR,'w':1.,'steer':x>0} for x in(AX,-AX) for s in(1,-1)]
done('navetta','Navetta',W_,(2.86,-2.84,1.0,2.60),colors=COLORS)
