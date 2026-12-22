"""Scatola: 1980s utilitarian hatchback with flat glass, plastic cladding and a strapped suitcase on the roof."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from _pulcino_kit import *
start()
WB,R,Y=1.08,.275,.640

# ---- skin ---------------------------------------------------------------------------------------------------
low=profile(rounded([(1.56,.235,.09),(1.622,.36,.12),(1.640,.58,1.5),(1.612,.812,.075),(1.32,.898,1.6),(.98,.960,.8),(0,.972,8),(-1.1,.970,3),(-1.612,.955,.07),(-1.652,.62,1.6),(-1.63,.35,.12),(-1.56,.235,.09)],9),.012)
high=profile(rounded([(1.075,.90),(.775,1.170,3),(.515,1.392,.075),(.10,1.428,2.5),(-.60,1.440,5),(-1.375,1.424,.085),(-1.535,1.150,2.),(-1.620,.90),(-1.5,.65),(.9,.65)],9),.012)
W=curve([(.22,.690),(.32,.722),(.50,.733),(.70,.735),(.85,.729),(.95,.716)],.02)
T=curve([(-1.66,.065),(-1.45,.028),(-1.1,.008),(-.4,0),(.3,0),(.9,.010),(1.3,.030),(1.52,.058),(1.66,.09)],.05)
WG=curve([(.88,.707),(1.0,.692),(1.2,.660),(1.38,.624),(1.5,.60)],.02)
TG=curve([(-1.62,.055),(-1.3,.018),(-.8,.003),(.1,.003),(.5,.016),(1.0,.052)],.06)
bend=curve([(-1.6,-.085),(-1.2,-.05),(-.5,0),(.4,.01),(.8,.075),(1.6,.12)],.08)
def f(p):
    x,y,z=p.T;y=np.abs(y);b=bend(x)*y*y
    L=smax(y-W(z)+T(x),low(x+b,z+.045*y*y),.050);G=smax(y-WG(z)+TG(x),high(x+b,z+.060*y*y),.052);return smin(L,G,.018)
cage=((-1.80,0,.1),(1.80,.88,1.58),.68,(.52,.52))
b=Body(f,shell(f,*cage,step=.036))
b.split(lambda p:p[:,2]-.262,'under')
b.ring(lambda p:p[:,2]-.485,[(-.020,.011),(-.007,.0105),(-.001,.004),(0,0)],['trim']*3,'trim')
door_w=rounded([(.790,.992,.02),(.765,1.012,.03),(.418,1.352,.05),(-.275,1.368,.03),(-.290,.992,.03)])
rear_w=rounded([(-.370,.992,.03),(-.358,1.368,.03),(-1.215,1.358,.05),(-1.385,.992,.04)])
screen=sym(rounded([(0,.985),(.3,.986,2),(.612,.992,.035),(.545,1.358,.045),(.3,1.369,2),(0,1.371)],closed=False));back=sym(rounded([(0,.985),(.3,.986,2),(.575,.992,.04),(.522,1.345,.045),(.3,1.353,2),(0,1.354)],closed=False))
views=[side(door_w),side(rear_w),ahead(screen,.3),behind(back,-1.2)]
for v in views:b.window(v,.017,0,.004)
P=('paint','trim')
b.line(side(rounded([(.665,.300,.05),(.735,.55,.4),(.846,.96,.12),(.428,1.405,.06),(-.318,1.424,.03),(-.330,.300,.05)]),.575),on=P)
hood=rounded([(1.02,.60,.04),(1.655,.60,.05),(1.655,-.60,.05),(1.02,-.60,.04)]);b.line(lambda p:np.where((p[:,2]>.70)&(p[:,0]>.9),sdf(hood,np.c_[p[:,0]+np.maximum(.825-p[:,2],0),p[:,1]]),.5))
b.line(behind(sym(rounded([(0,.560),(.500,.560,.03),(.500,.875,.05),(.632,.965,.06),(.548,1.372,.05),(.3,1.391,2),(0,1.394)],closed=False)),-1.1))
# grille: slatted on the driver's side only

# the skin is mirrored, so the opening is cut on both halves and the plain half is closed again by a badge panel
b.ring(ahead(rrect(.66,.150,.018,(0,.690)),1.3),[(-.007,-.035),(-.0035,-.008),(0,0)],['paint']*2,'gap')
for x in(WB,-WB):b.arch(x,R+.004,R+.050,.42,.29,lip=.005,wide=.024)
b.done();liner(f,cage,views)

# ---- front --------------------------------------------------------------------------------------------------
nose=lambda y,z:(lambda s,n:pose(s[0],n[0]))(*cast(f,(2.2,y,z),(-1,0,0))[:2])
def lamp(name,M,outline,mat,h=.008,other=None,flute=None,both=True,edge=.35):
    o=pad(name,M,outline,h,mat,edge,flute,f)
    if both:mir(o,other)
    return o
H=nose(.485,.690);H[:3,:3]=pose((0,0,0),(1,.03,0))[:3,:3]
pair(rim('lamp frame',H,rrect(.232,.152,.022),dome(.020,.012),'trim',f));lamp('lens',H,rrect(.218,.138,.017),'reflector',.013,None,(.0125,.0011,0));lamp('beam',H,rrect(.158,.096,.016),'head',.0165,None,(.0125,.0011,0),edge=.3)
I=nose(.640,.690);lamp('indicator',I,rrect(.056,.140,.014),'left',.010,'right',(.011,.0008,1));pair(rim('indicator frame',I,rrect(.064,.150,.017),dome(.010,.007),'trim',f))
G=nose(0,.690)
for i in range(6):
    z=.690+(i-2.5)*.0245;S,Nn,_=cast(f,[(2.2,y,z) for y in np.linspace(-.075,.333,9)],(-1,0,0));sweep('slat',S-Nn*.007,Nn,[(-.0095,-.012),(-.0090,-.002),(-.004,.004),(.006,.0052),(.0085,.002),(.004,-.006),(-.004,-.016)],'paint',ends=0)
pad('badge panel',pose(G[:3,3]-[0,.206,0],(1,0,0)),rrect(.247,.146,.014),.0035,'paint',.12,f=f)
rim('badge line',pose(G[:3,3]-[0,.206,0],(1,0,0)),rrect(.249,.148,.015),dome(.004,.0012,4),'gap',f)
M=nose(-.206,.690);M[:3,3]=at(M,(0,0,.004));lettering('badge','Scatola',M,.050,'steel',.002)
P,Nr=girdle(f,.425,(-.80,.80),.80,90,-.006)
B=[(-.105,-.01),(-.106,.028),(-.094,.046),(-.050,.057),(-.004,.059),(.010,.0525),(.018,.0575),(.060,.055),(.093,.043),(.104,.022),(.104,-.01)]
sweep('bumper F',P,Nr,B,'trim',ends=3,angle=50)
for y in(-.40,-.30,-.20,.20,.30,.40):
    i=abs(P[:,1]-y).argmin();sweep('bumper slot',[P[i]+Nr[i]*.0575+[0,u,-.056] for u in(-.032,.032)],Nr[i],round_(.018,.004,8),'gap')
P2,N2=girdle(f,.425,(math.pi-.80,math.pi+.80),-.82,90,-.006);sweep('bumper R',P2,N2,B,'trim',ends=3,angle=50)
for y,z in((.44,.36),(-.44,.36)):spin('tow eye',[(.012,0),(.012,.006),(.020,.006),(.020,0)],pose((1.690,y,z),(1,0,0)),'iron',16)

# ---- tail ---------------------------------------------------------------------------------------------------
tail=lambda y,z:(lambda s,n:pose(s[0],n[0]))(*cast(f,(-2.2,y,z),(1,0,0))[:2])
K=tail(.592,.725);K[:3,:3]=pose((0,0,0),(-1,.06,.05))[:3,:3]
pair(pad('cluster back',K,rrect(.128,.262,.018),.006,'trim',.15,f=f))
for n,z,h,m,o in(('tail',.077,.088,'tail',None),('turn',-.012,.076,'left','right'),('reverse',-.090,.066,'reverse',None)):lamp(n,K,rrect(.110,h,.010,(0,z)),m,.014,o,(.0145,.0008,1),edge=.25)
plates((1.705,.440),(-1.708,.440),'TO B41 730',(.34,.095))
Q=tail(0,.80);solid('hatch grip',Q,(.20,.032,.030),.010,'trim',step=.009);spin('hatch lock',[(0,.022),(.010,.021),(.012,.016),(.012,0)],pose(at(Q,(0,-.045,0)),Q[:3,2]),'steel',18)
M=tail(.33,.640);M[:3,3]=at(M,(0,0,.003));lettering('script','Scatola',M,.052,'steel',.002);M=tail(-.36,.640);M[:3,3]=at(M,(0,0,.003));lettering('script','4x2',M,.044,'steel',.002)
wiper(f,(-2.2,.02,.968),(-2.2,.20,1.075),(1,0,-.05),.34,(0,.95,.12),lift=.010)
tube('pipe',[(-1.2,.36,.27),(-1.50,.36,.245),(-1.68,.36,.235)],.019,'iron',14);spin('pipe bore',[(0,.0005),(.0155,.0005)],pose((-1.6805,.36,.235),(-1,0,-.05)),'gap',16)

# ---- sides --------------------------------------------------------------------------------------------------
rail('gutter',f,[(.42,.86,1.665),(.2,.86,1.695),(-.5,.86,1.712),(-1.20,.86,1.700),(-1.32,.86,1.675)],(0,-.72,-.69),dome(.017,.011),'trim',step=.05,smooth=True)
S,N,_=cast(f,(-.222,2,.855),(0,-1,0));hd=pose(S[0],N[0]);pair(pad('handle dish',hd,rrect(.135,.052,.010),.004,'trim',.2,f=f),solid('handle',pose(at(hd,(-.008,.006,.014)),N[0]),(.100,.022,.016),.006,'trim',step=.007),spin('lock',[(0,.010),(.008,.0095),(.009,.003)],pose(at(hd,(.052,0,.002)),N[0]),'steel',14))
for s in(1,-1):
    S,N,_=cast(f,(.765,s*2,1.000),(0,-s,0));M=pose((.745,s*.800,1.030),(-1,-s*.10,.02));solid('mirror',pose((.768,s*.800,1.030),(-1,-s*.10,.02)),(.150,.098,.075),.022,'trim',step=.014);pad('mirror glass',pose(at(M,(0,0,.022)),M[:3,2]),rrect(.122,.074,.014),.001,'reflector',.2)
    tube('mirror arm',[S[0]-N[0]*.01,(.775,s*.745,1.006),(.772,s*.790,1.020)],.013,'trim',10)
F=(lambda s,n:pose(s[0],n[0]))(*cast(f,(-1.06,-2,.80),(0,1,0))[:2]);rim('fuel gap',F,rrect(.152,.142,.018),dome(.006,.0012,4),'gap',f);pad('fuel flap',F,rrect(.146,.136,.016),.0028,'paint',.12,f=f);spin('fuel lock',[(0,.008),(.009,.0075),(.010,.002)],pose(at(F,(-.045,0,0)),F[:3,2]),'steel',16)
for x in(1.02,):rail('repeater',f,[(1.445,2,.640),(1.490,2,.640)],(0,-1,0),dome(.024,.010),'left',both=False,step=.015);o=bpy.context.scene.collection.objects[-1];mir(o,'right')
for x in(-1.452,-1.428,-1.404):rail('vent',f,[(x-.028,2,1.005),(x,2,1.105)],(0,-1,0),dome(.009,.002),'gap',step=.03)
# one long wiper, washer jets, cowl grille
wiper(f,(1.4,-.10,.972),(1.4,.05,1.190),(-1,0,-.2),.60,(-.3,.60,.62),lift=.013)
for y in(-.26,.26):spin('washer',[(0,.012),(.007,.010),(.010,0)],pose((lambda s:s[0])(cast(f,(1.12,y,1.6),(0,0,-1))[0]),(0,0,1),(1,0,0)),'trim',12)
for i in range(4):rail('cowl slot',f,[(1.065+i*.014,-.50,1.6),(1.065+i*.014,-.16,1.6)],(0,0,-1),dome(.007,.0015),'gap',both=True,step=.08)

# ---- roof rack and suitcase ---------------------------------------------------------------------------------
top=lambda x,y:cast(f,(x,y,2),(0,0,-1))[0][0][2]
XS=(-.98,-.66,-.34,-.02);zr=1.500
for x in XS:tube('rack bar',[(x,-.50,zr),(x,.50,zr)],.0095,'steel',10)
for y in(-.50,.50):
    tube('rack rail',[(-1.06,y,zr),(.06,y,zr)],.0105,'steel',10);tube('rack rail',[(-1.06,y,zr+.062),(.06,y,zr+.062)],.0085,'steel',10)
    for x in(-1.06,-.70,-.34,.06):tube('rack post',[(x,y,zr),(x,y,zr+.062)],.008,'steel',8)
    for x in(-.92,-.08):
        z=top(x,y*1.08);tube('rack foot',[(x,y,zr),(x,y*1.06,z+.02),(x,y*1.09,z+.004)],.011,'steel',10);solid('foot pad',pose((x,y*1.09,z+.006),(0,np.sign(y)*.3,1),(1,0,0)),(.045,.06,.016),.006,'rubber',step=.01)
for x in(-1.06,.06):tube('rack end',[(x,-.50,zr+.062),(x,.50,zr+.062)],.0085,'steel',10);tube('rack end',[(x,-.50,zr),(x,.50,zr)],.0095,'steel',10)
def case(cx,cy,z,w,d,h,mat,turn,straps):
    M=pose((cx,cy,z+h/2+.010),(0,0,1),(math.sin(turn),math.cos(turn),0));solid('case',M,(w,d,h),.034,mat,step=.026)
    sweep('case seam',at(M,np.c_[rrect(w+.001,d+.001,.034,n=6),np.full(24,h*.10)]),M[:3,2],round_(.012,.012,6),'trim',True)
    for u in straps:sweep('strap',at(M,np.c_[np.full(28,u),rrect(d+.004,h+.004,.030,n=7)]),M[:3,0],[(-.0035,-.018),(.0035,-.018),(.0035,.018),(-.0035,.018)],'canvas',True);solid('buckle',pose(at(M,(u,-d/2-.004,.02)),-M[:3,1],M[:3,2]),(.050,.034,.010),.003,'chrome',step=.008)
    for a in(-1,1):
        for c in(-1,1):blob('corner',pose(at(M,(a*(w/2-.043),c*(d/2-.043),h/2-.036)),M[:3,2],M[:3,1]),(.040,.040,.035),'wood',.8,(12,8))
    sweep('handle',at(M,[(-.07,-d/2,0),(-.062,-d/2-.030,0),(.062,-d/2-.030,0),(.07,-d/2,0)]),M[:3,2],round_(.018,.014,8),'trim')
    for u in(-w*.27,w*.27):solid('latch',pose(at(M,(u,-d/2-.002,.018)),-M[:3,1],M[:3,2]),(.034,.044,.012),.004,'steel',step=.008)
case(-.44,.05,zr+.008,.74,.50,.205,'seat',math.pi/2+.05,(-.17,.17))
tube('blanket',[(-.905,-.36,zr+.082),(-.905,.38,zr+.082)],.072,'cloth',18)
for y in(-.20,.22):sweep('blanket strap',np.c_[-.905+.0735*np.cos(np.linspace(0,2*np.pi,24,endpoint=False)),np.full(24,y),zr+.082+.0735*np.sin(np.linspace(0,2*np.pi,24,endpoint=False))],(0,1,0),[(-.003,-.014),(.003,-.014),(.003,.014),(-.003,.014)],'seat',True)

# ---- cabin --------------------------------------------------------------------------------------------------
for y in(-.32,.32):seat(.02,y,.36,.48,'cloth',17,.50,(.11,.006,0),.46);solid('headrest',pose((-.345,y,1.02),(.96,0,.27)),(.26,.13,.08),.035,'cloth',step=.03);tube('rest post',[(-.33,y,.86),(-.345,y,1.0)],.009,'steel',6)
solid('bench',pose((-.82,0,.52),(0,0,1),(1,0,0)),(1.16,.44,.15),.05,'cloth',(.145,.006,0),.06);solid('bench back',pose((-1.09,0,.78),(.95,0,.30),(-.30,0,.95)),(1.18,.46,.12),.05,'cloth',(.145,.006,0),.06)
solid('dash',pose((.80,0,.90),(-1,0,.12)),(1.26,.13,.20),.035,'trim',step=.04);solid('dash shelf',pose((.68,-.12,.775),(0,0,1),(1,0,0)),(1.0,.16,.045),.018,'cloth',step=.03);solid('binnacle',pose((.655,.32,.985),(-1,0,.25)),(.30,.12,.12),.02,'trim',step=.02)
D=pose((.590,.32,.995),(-1,0,.25));pad('gauge',D,rrect(.24,.080,.010),.001,'ink',.1);[spin('gauge ring',[(.030,.001),(.032,.004),(.034,.001)],pose(at(D,(u,0,.001)),D[:3,2]),'steel',22) for u in(-.065,.065)]
steering((.485,.32,.945),32,.19,(200,340,270),'trim',.011,length=.30);box('parcel shelf',(.34,1.16,.02),(-1.35,0,.90),'cabin',.005)
tube('mirror stem',[(.50,0,1.35),(.49,0,1.31)],.006,'trim',6);solid('rear-view',pose((.485,0,1.285),(-1,0,0)),(.19,.055,.022),.01,'trim',step=.012)
tube('gear lever',[(.36,.0,.42),(.33,.0,.66)],.007,'steel',8);blob('knob',pose((.33,0,.675),(0,0,1),(1,0,0)),(.022,.022,.026),'trim')

# ---- wheel --------------------------------------------------------------------------------------------------
rm=.172;tyre(R,.146,rm)
spin('rim',[(rm-.032,-.056),(rm-.012,-.062),(rm+.006,-.068),(rm+.008,-.062),(rm-.006,-.050),(rm-.024,-.03),(rm-.026,.026),(rm-.012,.046),(rm-.002,.058),(rm+.006,.0665),(rm+.009,.0635),(rm+.004,.0700),(rm-.004,.0675),(rm-.011,.054)],AXLE,'alloy',56,True)
h=curve([(.03,.050),(.075,.047),(.095,.034),(.115,.029),(.135,.038),(.146,.034)],.004)
hole=lambda a:rrect(.024,.040,.009)@np.array([[math.cos(a),math.sin(a)],[-math.sin(a),math.cos(a)]])+[.121*math.cos(a),.121*math.sin(a)]
disc('disc',h,.03,rm-.020,'alloy',[hole(a) for a in np.arange(12)*np.pi/6],18,120)
spin('centre cap',[(0,.068),(.022,.0675),(.044,.065),(.058,.060),(.067,.052),(.070,.046),(.070,.036)],AXLE,'trim',44,True);spin('cap ring',[(.026,.0672),(.028,.0690),(.031,.0685),(.033,.0660)],AXLE,'alloy',36,True)
for i in range(4):
    a=i*math.pi/2+math.pi/4;M=AXLE.copy();M[:3,3]=at(AXLE,(.050*math.cos(a),.050*math.sin(a),.0605));spin('cap dimple',[(0,.0035),(.0075,.0035),(.0085,.001)],M,'steel',12,True)
spin('drum',[(0,.014),(.118,.014),(.124,.004),(.124,-.03),(.05,-.035)],AXLE,'iron',40,True)
census();w=dict(r=R,w=1)
finish('scatola','Scatola',[dict(x=WB,y=Y,steer=True,**w),dict(x=WB,y=-Y,steer=True,**w),dict(x=-WB,y=Y,steer=False,**w),dict(x=-WB,y=-Y,steer=False,**w)],(1.70,-1.71,.745,1.44),colors=['#d9ccb0','#2f4a35','#b62a22','#eeede6','#2c5a70'])
