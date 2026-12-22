"""Rondine: 1960s open two-seat spider with a long tapering tail and scalloped flanks."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from _pulcino_kit import *
start()
WB,R,Y=1.125,.29,.656

# ---- skin ---------------------------------------------------------------------------------------------------
sil=profile(spline([(1.62,.245),(1.80,.305),(1.905,.41),(1.930,.52),(1.892,.625),(1.77,.700),(1.52,.762),(1.15,.815),(.80,.850),(.50,.862),(.0,.850),(-.6,.842),(-1.0,.838),(-1.4,.806),(-1.8,.736),(-2.12,.655),(-2.285,.580),(-2.325,.505),(-2.27,.415),(-2.05,.325),(-1.6,.250),(-.9,.212),(0,.200),(1.0,.205)]),.022)
W=curve([(.18,.690),(.25,.742),(.34,.778),(.46,.800),(.58,.808),(.68,.796),(.76,.758),(.84,.690)],.025)
T=curve([(-2.4,.46),(-2.25,.335),(-2.0,.200),(-1.7,.105),(-1.35,.036),(-1.0,.006),(-.4,0),(.4,0),(.9,.010),(1.25,.042),(1.5,.105),(1.7,.195),(1.85,.31),(1.95,.42)],.06)
bend=curve([(-2.3,-.46),(-1.8,-.34),(-1.1,-.05),(0,0),(.7,.04),(1.3,.18),(1.9,.44)],.08)
FEN=curve([(-2.2,0),(-1.75,.45),(-1.2,.85),(-.8,.45),(-.35,.05),(.15,.05),(.6,.45),(1.1,1.),(1.5,.95),(1.85,.35)],.08)
ZS=curve([(-2.2,.545),(-1.2,.520),(0,.500),(1.2,.505),(1.8,.520)],.1);AS=curve([(-2.25,0),(-1.95,.010),(-1.3,.027),(0,.031),(1.0,.028),(1.5,.015),(1.75,0)],.06)
HB=curve([(.6,0),(.95,.8),(1.4,1),(1.7,.3),(1.9,0)],.05)
def f(p):
    x,y,z=p.T;y=np.abs(y)
    zz=z+.115*y*y-.030*FEN(x)*np.exp(-((y-.55)/.15)**2)-.013*HB(x)*np.exp(-(y/.17)**4)
    side_=y-W(z)+T(x)+AS(x)*np.exp(-((z-ZS(x))/.036)**2);return smax(side_,sil(x+bend(x)*y*y,zz),.105)
cage=((-2.52,0,.05),(2.12,.96,1.02),.50,(.62,.60))
b=Body(f,shell(f,*cage,step=.034))
b.split(lambda p:p[:,2]-.236,'under')
pit=rounded([(.43,.10,.6),(.36,.565,.12),(-.52,.600,.18),(-.735,.40,.25),(-.77,0,.8),(-.735,-.40,.25),(-.52,-.600,.18),(.36,-.565,.12),(.43,-.10,.6)],10)
rim_=b.ring(plan(pit,.6),[(0,-.004),(.006,.007),(.020,.008),(.029,.004),(.031,0)],['trim']*4,None)
skirt('tub',rim_,0,[lambda p:p-[0,0,.035]],['trim'])
ring=np.vstack([pit,pit[:1]]);arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(ring,axis=0),axis=1))];mid=np.array([-.17,0,.5])
wall=lambda u,v:np.c_[np.interp(u,arc,ring[:,0]),np.interp(u,arc,ring[:,1]),.80-.54*v]+0*mid;patch('tub wall',lambda u,v:wall(u,v)*[.997,.997,1],np.linspace(0,arc[-1],52),np.linspace(0,1,4),'seat',lambda V:mid-V)
P=('paint',)
b.line(side(rounded([(.505,.305,.06),(.545,.55,.5),(.520,1.0),(-.545,1.0),(-.570,.55,.5),(-.505,.305,.07)])))
b.line(plan(rounded([(.815,.515,.06),(1.50,.44,.8),(1.755,.315,.10),(1.79,0,1),(1.755,-.315,.10),(1.50,-.44,.8),(.815,-.515,.06)],10),.5))
b.line(plan(rounded([(-1.17,.475,.06),(-1.75,.445,1),(-2.10,.325,.09),(-2.125,0,1),(-2.10,-.325,.09),(-1.75,-.445,1),(-1.17,-.475,.06)],10),.5))
nose=lambda y,z:(lambda s,n:pose(s[0],n[0]))(*cast(f,(2.6,y,z),(-1,0,0))[:2])
tail=lambda y,z:(lambda s,n:pose(s[0],n[0]))(*cast(f,(-2.9,y,z),(1,0,0))[:2])
mouth=sym(rounded([(0,.402),(.135,.404,.03),(.215,.470,.028),(.150,.530,.03),(0,.534)],9,False))
b.ring(ahead(mouth,1.5),[(-.010,-.050),(-.007,-.012),(-.003,.004),(.002,.0085),(.008,.0085),(.0125,0)],['gap']+['chrome']*4,'gap')
for x in(WB,-WB):b.arch(x,R+.004,R+.045,.40,.27,lip=.004,wide=.022)
b.done()

# ---- nose ---------------------------------------------------------------------------------------------------
# grille: four fine bars and a swallow-tail in the middle
for z in(.427,.451,.475,.499):
    w=(.135+(z-.404)/(.470-.404)*.080 if z<.47 else .215-(z-.470)/(.060)*.065)-.004;S,N,_=cast(f,[(2.6,y,z) for y in np.linspace(-w,w,15)],(-1,0,0));sweep('grille bar',S-N*.014,N,round_(.006,.012,8),'chrome',ends=0)
S,N,_=cast(f,[(2.6,s*y,.452+.040*abs(y/.085)**1.15) for s,y in [(-1,v) for v in np.linspace(.085,0,9)]+[(1,v) for v in np.linspace(0,.085,9)[1:]]],(-1,0,0));sweep('swallow',S-N*.001,N,dome(.018,.009),'chrome',scale=np.r_[np.linspace(.25,1.25,9),np.linspace(1.25,.25,9)[1:]])
H=nose(.545,.622);H=pose(H[:3,3],(1,.17,.40));el=lambda k:ellipse(.080*k,.088*k,48)
pair(rim('lamp ring',H,el(1.05),dome(.020,.011),'chrome',f),rim('lamp gap',H,el(.955),dome(.007,.0035,4),'gap',f),pad('lens',H,el(.93),.012,'reflector',1.,(.0115,.0011,0),f,step=.013),pad('beam',H,el(.60),.0165,'head',.8,(.0115,.0011,0),f,step=.012),rim('lens ring',H,el(.63),dome(.005,.0135,5),'chrome',f))
def lamp(name,M,outline,mat,h=.010,other=None,flute=(.010,.0008,1),edge=.6,ring=.0045):
    mir(pad(name,M,outline,h,mat,edge,flute,f),other)
    if ring:pair(rim(name+' rim',M,outline,dome(ring*2,ring*1.3),'chrome',f))
lamp('indicator',nose(.520,.490),ellipse(.036,.021,30),'left',.014,'right')
S,N,_=cast(f,(1.38,2,.600),(0,-1,0));lamp('repeater',pose(S[0],N[0]),ellipse(.022,.010,22),'left',.008,'right',None)
sec=[(-.024,0),(-.026,.005),(-.020,.0115),(-.007,.0145),(.007,.0145),(.020,.0115),(.026,.005),(.024,0),(0,.007)]
for c,a0,a1,z,n in((1.05,.33,.96,.405,34),(-1.30,math.pi-.32,math.pi-.90,.445,34)):
    Pb,Nb=girdle(f,z,(a0,a1),c,n,.032);k=np.r_[np.linspace(.62,1,7),np.ones(n-14),np.linspace(1,.6,7)];pair(sweep('bumper',Pb,Nb,sec,'chrome',scale=k,ends=3))
    for i in(5,16):pair(tube('bumper iron',[Pb[i]-Nb[i]*.05,Pb[i]+Nb[i]*.004],.009,'iron',8))
    M=pose(Pb[4]+Nb[4]*.010,Nb[4]);pair(blob('overrider',M,(.015,.050,.020),'chrome',.8))

# ---- tail ---------------------------------------------------------------------------------------------------
K=tail(.455,.560)
lamp('tail',K,rounded([(.078,.026,.026),(-.030,.026,.004),(-.030,-.026,.004),(.078,-.026,.026)],8) if K[1,0]<0 else rounded([(.030,.026,.004),(-.078,.026,.026),(-.078,-.026,.026),(.030,-.026,.004)],8),'tail',.016,ring=0)
lamp('tail turn',K,rounded([(-.032,.026,.004),(-.078,.026,.026),(-.078,-.026,.026),(-.032,-.026,.004)],8) if K[1,0]<0 else rounded([(.078,.026,.026),(.032,.026,.004),(.032,-.026,.004),(.078,-.026,.026)],8),'left',.015,'right',ring=0)
pair(rim('tail rim',K,rrect(.162,.058,.0285,n=9),dome(.012,.010),'chrome',f))
lamp('reverse',tail(.285,.560),ellipse(.018,n=24),'reverse',.010)
plates((1.945,.330),(-2.352,.475),'FI 90652',(.30,.088));box('plate bracket',(.045,.22,.05),(-2.325,0,.475),'trim',.008);box('plate bracket',(.12,.20,.03),(1.885,0,.330),'trim',.008)
S,N,_=cast(f,(-2.9,0,.566),(1,0,0));M=pose(S[0],N[0]);solid('plate lamp',pose(at(M,(0,0,.008)),N[0]),(.10,.022,.030),.008,'chrome',step=.008);blob('lock',pose(at(M,(0,.050,.004)),N[0]),(.012,.012,.008),'chrome')
S,N,_=cast(f,(-1.99,-.165,2),(0,0,-1));M=pose(at(pose(S[0],N[0],(1,0,0)),(0,0,.007)),N[0],(1,0,0));lettering('script','Rondine',M,.064,'chrome',.003,.22)
for y in(.30,.36):tube('pipe',[(-1.6,y,.235),(-2.05,y,.245),(-2.24,y,.250)],.018,'steel',14);spin('pipe tip',[(.0145,-.03),(.0145,.0),(.021,.001),(.022,-.004),(.022,-.09)],pose((-2.255,y,.2505),(-1,0,.02)),'chrome',22);spin('pipe bore',[(0,-.02),(.0148,-.02)],pose((-2.255,y,.2505),(-1,0,.02)),'gap',18)

# ---- flanks -------------------------------------------------------------------------------------------------
rail('sill strip',f,[(.76,2,.282),(-.76,2,.282)],(0,-1,0),dome(.013,.006),'chrome',step=.06)
S,N,_=cast(f,(-.415,2,.690),(0,-1,0));hd=pose(S[0],N[0]);pair(pad('handle plate',hd,rrect(.125,.022,.0105),.004,'chrome',.8,f=f),sweep('handle',at(hd,[(-.050,0,.002),(-.046,0,.020),(-.01,0,.026),(.025,0,.025),(.046,0,.018)]),hd[:3,1],round_(.013,.012,8),'chrome'),spin('lock',[(0,.012),(.008,.0115),(.0095,.006),(.0095,0)],pose(at(hd,(.050,0,.002)),N[0]),'chrome',16))
S,N,_=cast(f,(-1.235,-.555,2),(0,0,-1));M=pose(S[0],N[0],(1,0,0));spin('fuel cap',[(0,.024),(.018,.0235),(.034,.020),(.042,.013),(.044,.006),(.050,.004),(.052,-.004)],M,'chrome',36);solid('cap lever',pose(at(M,(0,0,.026)),M[:3,2],M[:3,1]),(.018,.070,.008),.003,'chrome',step=.006)
for s in(1,-1):
    S,N,_=cast(f,(.315,s*.70,2),(0,0,-1));q=S[0];tube('mirror stalk',[q,q+[.004,s*.020,.045],q+[.0,s*.032,.078]],.006,'chrome',8);spin('mirror foot',[(0,.008),(.012,.006),(.017,0)],pose(q,N[0],(1,0,0)),'chrome',18);M=pose(q+[-.004,s*.036,.112],(-1,-s*.14,.03));spin('mirror shell',[(0,-.036),(.022,-.031),(.040,-.016),(.047,0),(.048,.005),(.044,.006)],M,'chrome',30);spin('mirror glass',[(0,.0045),(.044,.0045)],M,'reflector',30)

# ---- windscreen ---------------------------------------------------------------------------------------------
sg=np.linspace(-1.05,1.05,85);bx=lambda s:.755-.235*s*s;zg=cast(f,np.c_[bx(sg),.605*sg,np.full(85,2)],(0,0,-1))[0][:,2]
def scr(s,v):
    a=np.c_[bx(s),.605*s,np.interp(s,sg,zg)+.004];c=np.c_[.345-.150*s*s,.530*s,1.232-.030*s*s];return a+(c-a)*v[:,None]+np.c_[.016*4*v*(1-v),np.zeros(len(s)),.010*4*v*(1-v)]
def scn(s,v):
    e=1e-3;n=np.cross(scr(s+e,v)-scr(s-e,v),scr(s,v+e)-scr(s,v-e));n/=np.linalg.norm(n,axis=1,keepdims=True);return np.where(n[:,:1]<0,-n,n)
fr=dense(np.vstack([(o:=rounded([(.60,.0,.035),(.60,.50,.055),(-.60,.50,.055),(-.60,.0,.035)],9)),o[:1]]),.045)[:-1]*[1/.60,2.];gl=fr
for n,out in(('screen',(1,0,.6)),('screen in',(-1,0,-.6))):patch(n,(lambda s,v,o=(-.0025 if 'in' in n else 0):scr(s,v)+scn(s,v)*o),np.linspace(-1,1,31),np.linspace(0,1,11),'glass',out,lambda q:sdf(gl,q))
F=scr(fr[:,0],fr[:,1]);Fn=scn(fr[:,0],fr[:,1]);sweep('screen frame',F,Fn,round_(.021,.024,10),'chrome',True);sweep('screen seal',F+(F.mean(0)-F)*.028,Fn,round_(.012,.014,6),'trim',True)
u=np.linspace(-1.0,1.0,33);Bn=cast(f,np.c_[bx(u)+.012,.605*u,np.full(33,2)],(0,0,-1));sweep('screen foot',Bn[0]+Bn[1]*.001,Bn[1],dome(.040,.012),'trim')
for s in(1,-1):
    q=scr(np.array([s*.995]),np.array([.03]))[0];solid('screen post foot',pose(q+[.004,0,-.004],(.2,s,.1)),(.060,.050,.026),.010,'chrome',step=.010)
for s0 in(-.62,.10):
    A0=Bn[0][np.abs(u-s0-.10).argmin()]+[.040,0,.004];a=np.array([s0+.10,s0+.27]);v=np.array([.02,.42]);tipp=scr(a,v)[1]+scn(a,v)[1]*.022;spin('spindle',[(0,.020),(.008,.018),(.011,.010),(.012,0)],pose(A0,(.3,0,1),(1,0,0)),'chrome',16)
    tube('wiper arm',[A0+[0,0,.016],(A0+tipp)/2+[.012,0,.016],tipp],.0034,'steel',8);t=np.linspace(-.5,.5,11);Q=scr(s0+.27+t*.52,.42+t*.30);Qn=scn(s0+.27+t*.52,.42+t*.30);sweep('blade',Q+Qn*.004,Qn,[(-.003,-.002),(.003,-.002),(.0045,.008),(0,.011),(-.0045,.008)],'trim');sweep('bridge',(Q+Qn*.015)[2:-2],Qn[2:-2],round_(.006,.004,6),'steel')

# ---- cockpit ------------------------------------------------------------------------------------------------
c=pit.mean(0);mesh('floor',[(x,y,.264) for x,y in pit],[tuple(range(len(pit)))],'cloth',False)
solid('tunnel',pose((-.15,0,.315),(0,0,1),(1,0,0)),(.21,1.12,.17),.05,'cloth',step=.045)
for y in(-.30,.30):
    seat(-.20,y,.265,.47,'seat',19,.50,(.058,.008,0),.48,'cream')
# facia: rolled top, walnut board, five dials
yy=np.linspace(-.545,.545,25);xx=.372-.05*(yy/.545)**2;zt=cast(f,np.c_[xx+.07,yy,np.full(25,2)],(0,0,-1))[0][:,2]
sweep('dash roll',np.c_[xx-.012,yy,zt-.022],np.tile((-.35,0,1),(25,1)),round_(.11,.052,14),'trim')
bd=lambda y,v:np.c_[.345-.05*(y/.545)**2+.035*v,y,.785-.175*v-.06*(y/.545)**2*(1-v)];patch('facia',bd,np.linspace(-.54,.54,25),np.linspace(0,1,7),'wood',(-1,0,0));rail_=bd(yy*.985,np.full(25,.985));sweep('facia trim',rail_,(-1,0,0),round_(.010,n=6),'chrome');patch('under dash',lambda y,v:np.c_[.38-.05*(y/.545)**2+.10*v,y,.61-.30*v],np.linspace(-.54,.54,9),np.linspace(0,1,3),'trim',(-1,0,0))
def dial(y,v,r):
    p=bd(np.array([y]),np.array([v]))[0];M=pose(p,(-1,0,-.18));M=pose(p,(-1,0,.10));spin('dial bezel',[(r+.004,-.012),(r+.005,.006),(r+.002,.011),(r-.003,.007),(r-.004,.003)],M,'chrome',32);spin('dial face',[(0,.004),(r-.002,.004)],M,'ink',32)
    for i in range(9):
        t=math.radians(225-i*33.75);d=np.array([math.cos(t),math.sin(t),0]);sweep('tick',at(M,np.array([d*r*.70+[0,0,.0052],d*r*.88+[0,0,.0052]])),M[:3,2],round_(r*.055,.0010,4),'white',ends=0)
    t=math.radians(150);d=np.array([math.cos(t),math.sin(t),0]);sweep('needle',at(M,np.array([-d*r*.15+[0,0,.0065],d*r*.78+[0,0,.0065]])),M[:3,2],round_(r*.05,.0012,4),'red',ends=0);spin('needle cap',[(0,.009),(r*.10,.0085),(r*.12,.005)],M,'trim',14)
for y,r in((.375,.050),(.245,.050)):dial(y,.42,r)
for y in(.085,.0,-.085):dial(y,.44,.030)
for y in(-.055,-.018,.018,.055):spin('switch',[(0,.022),(.005,.021),(.006,.012),(.003,.010),(.003,0)],pose(bd(np.array([y]),np.array([.82]))[0],(-1,0,.1)),'chrome',12)
solid('glovebox lip',pose(bd(np.array([-.32]),np.array([.30]))[0]+[-.004,0,0],(-1,0,.1)),(.080,.014,.014),.004,'chrome',step=.006)
steering((.080,.305,.785),24,.198,(90,215,325),'wood',.0088,'trim','steel',None,.32)
tube('gear lever',[(.105,0,.40),(.085,0,.50),(.050,0,.585)],.0055,'chrome',10);blob('gear knob',pose((.046,0,.600),(-.3,0,1),(1,0,0)),(.021,.021,.023),'wood');spin('gaiter',[(.012,.085),(.022,.060),(.030,.045),(.042,.020),(.056,.004),(.060,0)],pose((.112,0,.390),(-.1,0,1),(1,0,0)),'trim',24)
tube('handbrake',[(-.02,-.055,.41),(-.16,-.055,.455)],.009,'chrome',10);tube('handbrake grip',[(-.13,-.055,.445),(-.22,-.055,.474)],.014,'trim',10)
for s in(1,-1):
    solid('door card',pose((-.02,s*.548,.565),(0,-s,0)),(.80,.26,.022),.010,'seat',step=.06);solid('armrest',pose((-.10,s*.518,.560),(0,-s,0)),(.32,.045,.050),.018,'seat',step=.018);tube('winder',[(.16,s*.538,.555),(.16,s*.520,.555),(.215,s*.512,.530)],.006,'chrome',8);blob('winder knob',pose((.217,s*.503,.529),(0,-s,0)),(.012,.012,.010),'trim');tube('door pull',[(.05,s*.538,.640),(.05,s*.523,.640),(.12,s*.523,.640),(.12,s*.538,.640)],.0055,'chrome',8)
M=pose((.405,0,1.115),(-1,0,-.05));tube('mirror stem',[(.345,0,1.215),(.39,0,1.13)],.005,'chrome',8);solid('rear-view',M,(.170,.046,.020),.010,'chrome',step=.010);pad('rear-view glass',pose(at(M,(0,0,.0095)),M[:3,2]),rrect(.150,.032,.014),.001,'reflector',.2)
# folded hood: a horseshoe of cloth folds behind the seats, with press studs
q=spline([(-.50,.640),(-.63,.622),(-.785,.520),(-.875,.28),(-.895,0),(-.875,-.28),(-.785,-.520),(-.63,-.622),(-.50,-.640)],7,False);S,N,_=cast(f,np.c_[q,np.full(len(q),2)],(0,0,-1));n=len(q);k=np.sin(np.linspace(0,np.pi,n))**.45*.68+.34
t=np.linspace(0,1,34);sx=np.cos(np.pi*(1-t));env=np.sin(np.pi*t)**.55
fold=np.r_[np.c_[sx*.098,.066*env*(1+.17*np.cos(t*np.pi*2*3.0+.4))+.004],[(.075,-.012),(-.075,-.012)]]
sweep('folded hood',S+N*.002,np.tile((0,0,1.),(n,1))*.6+N*.4,fold,'canvas',scale=k,ends=3,angle=70)
for w,h in((.055,.062),(-.012,.074)):tan=np.gradient(q,axis=0);tan/=np.linalg.norm(tan,axis=1,keepdims=True);nn=np.c_[-tan[:,1],tan[:,0]];sweep('hood bow',np.c_[q+nn*w*k[:,None],S[:,2]+h*k],(0,0,1),round_(.012,.012,6),'canvas',scale=k)
for i in range(4,n-4,5):
    d=q[i]-[-.45,0];d/=np.linalg.norm(d);p=q[i]+d*.118*k[i];Sx,Nx,_=cast(f,(*p,2),(0,0,-1));spin('stud',[(0,.006),(.005,.0055),(.008,.002),(.008,0)],pose(Sx[0],Nx[0],(1,0,0)),'chrome',12)

# ---- wheel --------------------------------------------------------------------------------------------------
rm=.186;tyre(R,.158,rm)
spin('rim',[(rm-.030,-.062),(rm-.012,-.068),(rm+.006,-.074),(rm+.008,-.068),(rm-.006,-.056),(rm-.024,-.03),(rm-.028,.020),(rm-.017,.044),(rm-.005,.060),(rm+.004,.0715),(rm+.009,.0690),(rm+.005,.0765),(rm-.004,.0750),(rm-.012,.060)],AXLE,'alloy',60,True)
h=curve([(.03,.050),(.062,.050),(.082,.041),(.100,.036),(.125,.044),(.145,.043),(.160,.030)],.004)
def slot(a):
    o=rounded([(.107,-.013,.010),(.107,.013,.010),(.146,.024,.014),(.146,-.024,.014)],6);return o@np.array([[math.cos(a),math.sin(a)],[-math.sin(a),math.cos(a)]])
disc('disc',h,.03,rm-.022,'alloy',[slot(a) for a in np.arange(10)*np.pi/5],22,150)
spin('hubcap',[(0,.074),(.014,.0735),(.030,.071),(.043,.065),(.051,.057),(.054,.050)],AXLE,'chrome',44,True);spin('hubcap ring',[(.020,.0730),(.0215,.0752),(.0245,.0745),(.026,.0722)],AXLE,'chrome',36,True);bolts(4,.067,.048,.0075,'chrome',.5)
spin('brake disc',[(0,.010),(.120,.010),(.123,.007),(.123,-.004),(.05,-.02)],AXLE,'steel',44,True)
o=solid('caliper',pose((-.095,-.002,.045),(0,1,0)),(.060,.095,.050),.010,'iron',step=.014,wheel=True)
census();w=dict(r=R,w=1)
finish('rondine','Rondine',[dict(x=WB,y=Y,steer=True,**w),dict(x=WB,y=-Y,steer=True,**w),dict(x=-WB,y=Y,steer=False,**w),dict(x=-WB,y=-Y,steer=False,**w)],(1.94,-2.35,.81,1.24),colors=['#b3161a','#eeece4','#a9c6d6','#1f3d2c','#111214'])
