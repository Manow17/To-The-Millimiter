"""Calabrone: three-wheeled mini pickup with a load of citrus."""
import sys,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from _pulcino_kit import *
start();random.seed(4)
XF,XR,R,YR=.82,-.82,.22,.492
ORANGE='orange' if 'orange' in PALETTE else 'yellow'

# ---- cab ----------------------------------------------------------------------------------------------------
sil=profile(spline([(1.00,.375),(1.075,.44),(1.108,.56),(1.112,.70),(1.088,.83),(1.025,.945),(.93,1.10),(.835,1.27),(.745,1.42),(.655,1.515),(.52,1.565),(.33,1.592),(.12,1.588),(.005,1.555),(-.045,1.47),(-.058,1.25),(-.06,.9),(-.058,.5),(-.03,.36),(.08,.325),(.5,.322),(.88,.335)]),.02)
W=curve([(.30,.50),(.40,.548),(.55,.578),(.72,.590),(.86,.588),(.925,.570),(1.0,.557),(1.2,.532),(1.4,.492),(1.6,.43)],.016)
T=curve([(-.1,.012),(.1,.002),(.4,.004),(.65,.022),(.85,.070),(1.0,.135),(1.12,.215)],.05)
bend=curve([(-.1,-.05),(.2,0),(.6,.16),(1.1,.40)],.06)
def pod(p,a,b,r):
    a,b=np.array(a),np.array(b);t=np.clip((p-a)@(b-a)/((b-a)@(b-a)),0,1);return np.linalg.norm(p-a-t[:,None]*(b-a),axis=1)-r
def f(p):
    x,y,z=p.T;y=np.abs(y);L=smax(y-W(z)+T(x),sil(x+bend(x)*y*y,z+.13*y*y),.075);q=np.c_[x,y,z]
    return smin(smin(L,pod(q*[1,.82,1],(.90,0,.505),(1.03,0,.478),.128),.07),pod(q,(.90,.355,.70),(1.032,.355,.712),.066),.035)
cage=((-.16,0,.2),(1.32,.74,1.74),.85,(.30,.42))
b=Body(f,shell(f,*cage,step=.027))
b.split(lambda p:p[:,2]-.345,'under');b.split(lambda p:np.maximum(abs(p[:,0]-XF)-.24,p[:,1]-.105),None,'under')
door_w=rounded([(.165,.985,.035),(.80,.985,.05),(.60,1.415,.09),(.155,1.440,.05)])
screen=sym(rounded([(0,.968),(.25,.970,.6),(.462,.985,.055),(.392,1.415,.07),(.2,1.442,.5),(0,1.445)],closed=False));back=sym(rounded([(0,1.06),(.37,1.06,.05),(.345,1.40,.05),(0,1.405)],closed=False))
views=[side(door_w),ahead(screen,.4),behind(back,.0)]
for v in views:b.window(v,.016,0,.005)
b.line(side(rounded([(.105,.385,.05),(.77,.385,.05),(.845,.93,.18),(.625,1.475,.10),(.105,1.492,.05)]),.50))
b.line(ahead(sym(rounded([(0,.60),(.23,.60,.05),(.25,.90,.05),(0,.90)],closed=False)),.9),.0018)
b.done();liner(f,cage,views,'cream')
well=lambda u,v:np.c_[XF+.24*np.cos(u),v,.33+.165*np.sin(u)]
patch('front well',well,np.linspace(0,np.pi,33),np.linspace(-.105,.105,5),'under',(0,0,-1),lambda q:f(well(q[:,0],q[:,1]))+.002)
for y in(-.105,.105):wall=lambda u,v:np.c_[XF+.24*u,np.full(len(u),y),.33+.165*v*np.sqrt(np.maximum(1-u*u,0))];patch('well side',wall,np.linspace(-1,1,25),np.linspace(0,1,4),'under',(0,-np.sign(y),0),lambda q:f(wall(q[:,0],q[:,1]))+.002)
rail('gutter',f,[(.60,.72,1.60),(.50,.72,1.64),(.3,.73,1.67),(.1,.73,1.665),(.02,.72,1.64)],(0,-.8,-.6),dome(.013,.010),'paint',step=.03,smooth=True)
rail('waist strip',f,[(.95,2,.905),(.6,2,.915),(.05,2,.918)],(0,-1,0),dome(.011,.005),'chrome',step=.05,smooth=True)
rail('sill rubber',f,[(.76,2,.432),(.02,2,.432)],(0,-1,0),dome(.020,.007),'trim',step=.06)

# ---- face ---------------------------------------------------------------------------------------------------
L=pose((1.108,.355,.714),(1,.07,.03));pair(*headlamp(L,.056,bezel=.014,bulge=.014,flute=(.009,.0009,0)))
def lamp(name,p,d,outline,mat,h=.012,other=None,ring=.006,flute=(.008,.0007,1),body=f):
    S,N,_=cast(body,p,d);M=pose(S[0],N[0]);o=pad(name,M,outline,h,mat,.9,flute,body);mir(o,other)
    if ring:pair(rim(name+' rim',M,outline,dome(ring*2,ring),'chrome',body))
lamp('indicator',(1.8,.345,.575),(-1,0,0),ellipse(.026,n=28),'left',.014,'right')
# five pressed vents, name script, tow eye and a rubbing strip on the nose
for i in range(5):
    z=.655+i*.030;rail('vent',f,[(2,-.15,z),(2,.15,z)],(-1,0,0),dome(.013,.0025),'gap',both=False,step=.05);rail('vent hood',f,[(2,-.16,z+.009),(2,.16,z+.009)],(-1,0,0),dome(.012,.008),'paint',both=False,step=.05)
S,N,_=cast(f,(2,0,.845),(-1,0,0));M=pose(S[0]+N[0]*.0045,N[0]);lettering('script','Calabrone',M,.074,'chrome',.0025,.18)
P,Nr=girdle(f,.43,(-.86,.86),.62,44,.004);sweep('nose rubber',P,Nr,dome(.034,.014),'trim')
wiper(f,(1.06,.12,.985),(.93,-.02,1.19),(-1,0,-.3),.38,(-.2,-.34,.8),both=False)
for s in(1,-1):
    M=pose((.80,s*.695,1.105),(-1,-s*.16,.02));tube('mirror stalk',[(.80,s*.552,.955),(.805,s*.60,1.0),(.802,s*.665,1.04),(.80,s*.692,1.075)],.0065,'trim',8)
    spin('mirror shell',[(0,-.026),(.03,-.023),(.052,-.012),(.060,0),(.061,.005),(.056,.006)],M,'trim',28);spin('mirror glass',[(0,.0045),(.056,.0045)],M,'reflector',28)
S,N,_=cast(f,(.185,2,.845),(0,-1,0));hd=pose(S[0],N[0]);pair(pad('handle plate',hd,rrect(.10,.034,.0165),.004,'chrome',.8,f=f),sweep('handle',at(hd,[(-.02,0,.002),(-.02,0,.028),(.02,0,.032),(.066,0,.030)]),hd[:3,1],round_(.014,.012,8),'chrome'))
for z in(.50,.80):S,N,_=cast(f,(.795+(z-.5)*.10,2,z),(0,-1,0));pair(tube('door hinge',[S[0]-[0,0,.024],S[0]+[0,0,.024]],.008,'paint',10))

# ---- cabin --------------------------------------------------------------------------------------------------
seat(.315,0,.47,.56,'seat',10,.44,depth=.38);steering((.565,0,.99),42,.165,(90,210,330),'trim',.0095,length=.42)
solid('dash',pose((.80,0,.915),(-1,0,.2)),(.88,.10,.16),.04,'trim',step=.03);D=pose((.715,0,.975),(-1,0,.5));spin('binnacle',[(.050,-.05),(.054,0),(.050,.010),(.044,.006)],D,'trim',26);spin('dial',[(0,.004),(.045,.004)],D,'ink',26);sweep('dial ring',at(D,np.c_[ellipse(.044,n=30),np.full(30,.006)]),D[:3,2],round_(.005,n=6),'chrome',True)
box('cab floor',(.50,.86,.02),(.30,0,.385),'rubber',.004)

# ---- chassis ------------------------------------------------------------------------------------------------
for y in(-.27,.27):box('frame rail',(1.62,.05,.075),(-.76,y,.475),'iron',.008);
for x in(-.10,-.50,-1.10,-1.50):box('frame cross',(.05,1.02,.05),(x,0,.515),'iron',.006)
solid('engine',pose((-.86,-.02,.33),(0,0,1),(1,0,0)),(.30,.36,.24),.05,'iron',(.03,.006,1),.03);solid('gearbox',pose((-.86,.0,.25),(0,0,1),(1,0,0)),(.17,.70,.10),.04,'steel',step=.02)
tube('half shaft',[(XR,-.45,.225),(XR,.45,.225)],.020,'iron',12)
for s in(1,-1):
    tube('swing arm',[(-.50,s*.33,.42),(-.66,s*.37,.30),(XR,s*.41,.225)],.022,'iron',10);tube('damper',[(XR+.02,s*.39,.25),(XR+.05,s*.36,.52)],.020,'trim',10)
    # rear guards, flaps, lamps
    g=lambda u,v:np.c_[XR+(.262+.010*np.clip(1-abs(v)*1.0,0,1)**.5)*np.cos(u),s*(.495+v*.085),R+.008+(.262+.010*np.clip(1-abs(v),0,1)**.5)*np.sin(u)]
    c=np.array([XR,s*.495,R]);patch('guard',g,np.linspace(-.05,np.pi*1.02,30),np.linspace(-1,1,7),'paint',lambda V:(V-c)*[1,0,1]);patch('guard lining',lambda u,v:g(u,v)*[1,1,1]-np.c_[np.cos(u),np.zeros(len(u)),np.sin(u)]*.006,np.linspace(-.05,np.pi*1.02,30),np.linspace(-1,1,5),'under',lambda V:(c-V)*[1,0,1])
    t=np.linspace(-.05,np.pi*1.02,30);sweep('guard bead',np.c_[XR+.262*np.cos(t),np.full(30,s*.580),R+.008+.262*np.sin(t)],(0,s,0),round_(.012,n=8),'paint')
    box('guard stay',(.04,.05,.10),(XR,s*.49,.535),'iron',.006)
    fx=XR-.283;patch('mudflap',lambda u,v:np.c_[fx-.018*v**2,s*.495+u*.088,.255-v*.165],np.linspace(-1,1,5),np.linspace(0,1,8),'rubber',(-1,0,0));patch('mudflap front',lambda u,v:np.c_[fx-.018*v**2+.006,s*.495+u*.088,.255-v*.165],np.linspace(-1,1,5),np.linspace(0,1,8),'rubber',(1,0,0));box('flap clamp',(.014,.176,.022),(fx,s*.495,.250),'steel',.004)
    box('lamp bracket',(.03,.20,.085),(-1.555,s*.44,.505),'trim',.008)
    for y,m,r in((.485,'tail',.034),(.40,('left' if s>0 else 'right'),.030)):
        M=pose((-1.571,s*y,.505),(-1,0,0));spin('lamp base',[(r+.010,-.004),(r+.010,.006),(r+.004,.010),(r-.002,.006)],M,'chrome',28);pad('lamp lens',M,ellipse(r,n=28),.020,m,1.,step=.011)
tube('exhaust',[(-.95,-.16,.28),(-1.15,-.20,.265),(-1.30,-.20,.265)],.014,'iron',10);cylinder('silencer',.045,.26,(-1.36,-.20,.265),'iron','X',22);tube('tail pipe',[(-1.48,-.20,.255),(-1.59,-.21,.245)],.013,'steel',12)
solid('fuel tank',pose((-.33,.42,.47),(0,1,0)),(.30,.17,.20),.03,'trim',step=.025);spin('fuel cap',[(0,.03),(.022,.028),(.026,.02),(.026,0)],pose((-.33,.515,.51),(0,1,0)),'chrome',20);solid('battery box',pose((-.33,-.42,.47),(0,-1,0)),(.26,.16,.18),.02,'trim',step=.025)
box('plate rear',(.006,.20,.13),(-1.592,0,.485),'plate',.003);[lettering('number',t,pose((-1.5958,0,z),(-1,0,0)),.055,'ink',.001) for t,z in(('LE 7',.517),('4193',.455))];box('plate holder',(.05,.22,.15),(-1.565,0,.485),'trim',.006);solid('plate lamp',pose((-1.60,0,.568),(-1,0,0)),(.08,.018,.03),.006,'chrome',step=.006)

# ---- load bed -----------------------------------------------------------------------------------------------
X0,X1,ZB,ZT,HW=-.135,-1.565,.585,.905,.622
def plate_(name,M,p,size):o=box(name,size,p,'steel',.004,2);o.data.transform(Matrix(M.tolist()));return o
def panel(name,M,w,h,cols):
    """Pressed drop side: raised rounded ribs outside, matching channels inside, rolled top, hinges and latches."""
    a,c=(w/cols-.075)/2,.027;U=[-w/2+w/cols*(i+.5) for i in range(cols)];Z=[-h/2+h*(j+.55)/3 for j in range(3)];k=np.array([0,.008,.016])
    def hgt(u,v):
        d=np.max([np.minimum(a-abs(u-p),c-abs(v-q)) for p in U for q in Z],0);t=np.clip(d/.016,0,1);return .011*t*t*(3-2*t)
    us=np.unique(np.r_[-w/2,w/2,[p+s*(a-q) for p in U for s in(-1,1) for q in k]]);vs=np.unique(np.r_[-h/2,h/2,[p+s*(c-q) for p in Z for s in(-1,1) for q in k]])
    patch(name,lambda u,v:at(M,np.c_[u,v,hgt(u,v)]),us,vs,'paint',M[:3,2]);patch(name+' in',lambda u,v:at(M,np.c_[u,v,hgt(u,v)-.018]),us,vs,'paint',-M[:3,2])
    tube(name+' roll',[at(M,(-w/2,h/2,-.009)),at(M,(w/2,h/2,-.009))],.0155,'paint',12);tube(name+' foot',[at(M,(-w/2,-h/2,-.009)),at(M,(w/2,-h/2,-.009))],.0125,'paint',10)
    for e in(-1,1):tube(name+' edge',[at(M,(e*w/2,-h/2,-.009)),at(M,(e*w/2,h/2,-.009))],.0115,'paint',10)
    for i in range(3 if w>1.3 else 2):
        n=3 if w>1.3 else 2;u=(-.5+(i+.5)/n)*w*.86;tube('hinge',[at(M,(u-.035,-h/2-.014,.004)),at(M,(u+.035,-h/2-.014,.004))],.010,'steel',10);plate_('hinge strap',M,(u,-h/2+.03,.004),(.036,.085,.012))
        for q in(.012,.045):spin('rivet',[(0,.0045),(.004,.004),(.006,.001)],pose(at(M,(u,-h/2+q,.0095)),M[:3,2]),'steel',10)
    for e in(-1,1):
        s_=at(M,(e*(w/2-.030),h/2-.045,.006));plate_('latch',M,(e*(w/2-.030),h/2-.045,.006),(.034,.060,.014));tube('latch lever',[s_+M[:3,2]*.012-M[:3,1]*.02,s_+M[:3,2]*.022-M[:3,1]*.055],.0055,'steel',8)
mid=(X0+X1)/2
for s in(1,-1):panel('drop side',pose((mid,s*HW,(ZB+ZT)/2),(0,s,0)),X0-X1-.05,ZT-ZB-.03,3)
panel('tailgate',pose((X1,0,(ZB+ZT)/2),(-1,0,0)),2*HW-.07,ZT-ZB-.03,3)
panel('headboard',pose((X0+.018,0,(ZB+ZT)/2),(1,0,0)),2*HW-.07,ZT-ZB-.03,3)
for x in(X0,X1):
    for y in(-HW+.012,HW-.012):box('corner post',(.036,.036,ZT-ZB+.035),(x,y,(ZB+ZT)/2+.004),'paint',.009)
box('bed rail',(X0-X1+.03,2*HW-.03,.035),(mid,0,ZB-.022),'paint',.010)
for i in range(9):box('plank',(X0-X1-.03,.126,.014),(mid,(i-4)*.131,ZB+.004),'wood',.004)
tube('ladder rack',[(X0+.005,-.50,ZT-.05),(X0+.005,-.50,1.16),(X0+.005,-.46,1.21),(X0+.005,.46,1.21),(X0+.005,.50,1.16),(X0+.005,.50,ZT-.05)],.0125,'iron',10)
for y in(-.25,0,.25):tube('rack bar',[(X0+.005,y,ZT),(X0+.005,y,1.21)],.008,'iron',8)

# ---- citrus -------------------------------------------------------------------------------------------------
def slat(size,p,M,mat='wood'):
    o=box('slat',size,p,mat,.0025,1);o.data.transform(M);return o
def crate(x,y,z,turn,fruit,full=True,w=.43,d=.345,h=.185):
    M=Matrix.Translation((x,y,z))@Matrix.Rotation(turn,4,'Z')
    for sx in(-1,1):
        for sy in(-1,1):slat((.022,.022,h+.012),(sx*(w/2-.018),sy*(d/2-.018),h/2+.006),M,'cream')
    for k in range(3):
        q=.030+k*.062
        for sy in(-1,1):slat((w,.008,.048),(0,sy*(d/2-.003),q),M,'cream')
        for sx in(-1,1):slat((.008,d-.012,.048),(sx*(w/2-.003),0,q),M,'cream')
    slat((w-.02,d-.02,.010),(0,0,h-.075 if full else .012),M)
    if not full:return
    r=.0385 if fruit=='orange' else .033;nx,ny=5,4
    for lay in(0,1):
        for i in range(nx-lay):
            for j in range(ny-lay):
                if lay and random.random()<.22:continue
                px=(i-(nx-1-lay)/2)*(w-.052)/nx+random.uniform(-.004,.004);py=(j-(ny-1-lay)/2)*(d-.05)/ny+random.uniform(-.004,.004);pz=h-.032+lay*r*1.25+random.uniform(0,.006);a=random.uniform(0,6.28)
                F=np.array(M@Matrix.Translation((px,py,pz))@Matrix.Rotation(a,4,'Z')@Matrix.Rotation(random.uniform(-.5,.5),4,'X'))
                if fruit=='orange':blob('orange',F,(r,r,r*.96),ORANGE,1.,(10,7))
                else:spin('lemon',[(0,-r*1.40),(r*.24,-r*1.25),(r*.62,-r*.86),(r*.97,-r*.25),(r*.94,r*.36),(r*.55,r*.95),(r*.22,r*1.30),(0,r*1.45)],pose(F[:3,3],F[:3,0]),'yellow',9,angle=80)
    for _ in range(5):
        px,py=random.uniform(-w*.38,w*.38),random.uniform(-d*.36,d*.36);a=random.uniform(0,6.28);F=np.array(M@Matrix.Translation((px,py,h+.035))@Matrix.Rotation(a,4,'Z')@Matrix.Rotation(random.uniform(-.4,.5),4,'Y'))
        patch('leaf',lambda u,v:at(F,np.c_[u*.036,v*.015*(1-u*u)**.7,.010*(1-u*u)-.006*abs(v)]),np.linspace(-.99,.99,7),np.linspace(-1,1,4),'canvas',F[:3,2])
FR=[['lemon','orange','lemon'],['orange','lemon','orange'],['lemon','orange','lemon']];zb=ZB+.012
for i in range(3):
    for j in range(3):
        top=i==0 or(i==1 and j==2);t=lambda:random.uniform(-.035,.035);crate(-.385-i*.462,(j-1)*.378,zb,t(),FR[i][j],not top)
        if top:crate(-.385-i*.462,(j-1)*.378+random.uniform(-.01,.01),zb+.199,t(),FR[(i+1)%3][j])

# ---- wheel --------------------------------------------------------------------------------------------------
rm=.127;tyre(R,.105,rm)
for s in(1,-1):spin('rim',[(rm-.030,.030),(rm-.012,.040),(rm-.002,.046),(rm+.006,.0515),(rm+.009,.0495),(rm+.004,.0545),(rm-.004,.0525),(rm-.010,.040)],pose((0,0,0),(0,s,0)),'white',44,True)
spin('rim bed',[(rm-.028,-.032),(rm-.028,.032)],AXLE,'steel',44,True)
h=curve([(.02,.034),(.045,.034),(.06,.024),(.085,.018),(.098,.026),(.104,.024)],.003)
hole=lambda a:ellipse(.007,.013,16)@np.array([[math.cos(a),math.sin(a)],[-math.sin(a),math.cos(a)]])+[.080*math.cos(a),.080*math.sin(a)]
disc('disc',h,.0,rm-.014,'white',[hole(a) for a in np.arange(8)*np.pi/4],16,96);bolts(4,.050,.032,.0075,'steel',.5)
spin('hub cap',[(0,.062),(.016,.061),(.026,.055),(.031,.044),(.032,.034)],AXLE,'chrome',32,True);spin('drum',[(0,-.038),(.05,-.038),(.075,-.030),(.082,-.010),(.082,.010),(0,.012)],AXLE,'iron',36,True)
I=pose((0,0,0),(0,-1,0));spin('inner cap',[(0,.052),(.02,.050),(.03,.040),(.032,.030)],I,'steel',24,True)
tube('fork arm',[(XF-.02,-.083,.45),(XF-.05,-.083,.33),(XF,-.083,.22)],.018,'iron',10);spin('fork hub',[(0,.03),(.03,.028),(.038,.01),(.038,0)],pose((XF,-.066,.22),(0,-1,0)),'iron',22);tube('fork spring',[(XF+.03,-.083,.25),(XF+.03,-.083,.45)],.017,'trim',10)
census()
w=dict(r=R,w=1)
finish('calabrone','Calabrone',[dict(x=XR,y=YR,steer=False,**w),dict(x=XR,y=-YR,steer=False,**w),dict(x=XF,y=0,steer=True,**w)],(1.17,-1.58,.63,1.6),colors=['#b5cfae','#8dbddb','#eeeee8','#df7a26','#9b9f9d'])
