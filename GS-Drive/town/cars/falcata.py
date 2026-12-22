"""Falcata: low fastback GT. One skin from sill to centreline: spline sections whose control points are curves along x."""
import sys;from pathlib import Path;sys.path.insert(0,str(Path(__file__).resolve().parent))
from _bottega_kit import *
start();COLORS=['#8e1016','#d9a514','#b9bcbf','#14264d','#12351f','#0c0c0e']
p=bpy.data.materials['paint'].node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(.27,.006,.010,1)
AX,WR=1.225,.315;NOSE,TAIL=2.09,-2.26;N0,T0=1.70,-2.15

# ---- body curves along x
sill=curve((-2.26,.345),(-1.9,.262),(-1.2,.185),(0,.165),(1.2,.175),(1.7,.195),(2.09,.21))
half=curve((-2.26,.775),(-1.9,.828),(-1.25,.876),(-.6,.843),(0,.817),(.6,.823),(1.2,.845),(1.55,.830),(1.8,.790),(2.09,.73))
waist=curve((-2.26,.55),(-1.2,.52),(0,.47),(1.2,.48),(1.7,.44),(2.09,.40))
crest=curve((-2.26,.800),(-1.9,.852),(-1.25,.884),(-.65,.838),(0,.806),(.6,.797),(1.2,.788),(1.5,.745),(1.75,.678),(2.09,.575))
beltY=curve((-2.26,.60),(-1.6,.625),(-1.1,.650),(-.6,.662),(0,.668),(.5,.675),(1.2,.665),(1.7,.61),(2.09,.56))
beltZ=curve((-2.26,.825),(-1.7,.880),(-1.1,.888),(-.6,.852),(0,.828),(.5,.815),(1.2,.778),(1.5,.733),(1.75,.668),(2.09,.572))
roofY=curve((-2.26,.54),(-1.9,.50),(-1.5,.462),(-1.1,.468),(-.7,.500),(-.3,.520),(0,.535),(.51,.622),(.60,.61),(1.2,.54),(1.7,.48),(2.09,.44))
roofZ=curve((-2.26,.835),(-1.95,.868),(-1.6,.920),(-1.2,1.012),(-.8,1.088),(-.45,1.122),(-.2,1.118),(.02,1.082),(.50,.820),(.545,.806),(.60,.803),(1.2,.757),(1.5,.713),(1.75,.655),(2.09,.565))
top=curve((-2.26,.862),(-2.12,.858),(-1.95,.878),(-1.6,.957),(-1.2,1.070),(-.8,1.157),(-.45,1.196),(-.22,1.193),(.02,1.148),(.49,.850),(.535,.832),(.60,.826),(.9,.800),(1.2,.768),(1.5,.722),(1.75,.665),(2.09,.575))
bow=curve((-2.26,0),(-2.0,-.03),(-1.5,-.11),(-.9,-.06),(-.45,.02),(0,.13),(.5,.235),(.9,.15),(1.4,.03),(2.09,0))
def net(x):
    z0,W,zw,zc,yb,zb,yr,zr,zt=(f(x) for f in(sill,half,waist,crest,beltY,beltZ,roofY,roofZ,top));h=np.maximum(zr-zb,0);k=step(h,0,.12);o=0*x
    pts=[(o,z0),(.5*W-.08,z0),(W-.17,z0),(W-.065,z0+.004),(W-.018,z0+.11),(W+.004,zw),(W-.006,zw+.14),(W-.055,zc),(yb+.052,zb),(yb-.002,zb+.036*k),((yb+yr)/2+.016*k,zb+(zr-zb)*.52),(yr+.020*k,zr-.034*k),(yr-.050,zr+.016*k),(yr*.5,zr+(zt-zr)*.80),(o,zt)]
    C=np.stack([np.stack([x+0*y,y,z+0*y],1) for y,z in pts],1);g=np.clip(1-(C[:,:,1]/yr[:,None])**2,0,1);g[:,:11]=0;C[:,:,0]+=bow(x)[:,None]*g;return C
xs=lines(T0,N0,.028,[.545,.50,.52,.02],(-.022,-.011,0,.011,.022))
xs=np.sort(np.r_[xs[~(((xs>.535)&(xs<.775))|((xs>.782)&(xs<.928)))],np.linspace(.54,.77,27),np.linspace(.786,.923,19)])
nx,nt=nose_steps(40,NOSE-N0,.55,2.5);tx,tt=nose_steps(34,T0-TAIL,.55,4.6)
PER=[1,2,2,3,5,8,10,8,6,4,8,6,4,8,9]
def body(xs,per):
    X=np.r_[T0-tx[::-1],xs,N0+nx];P=sections(net(X),per);one=np.ones(len(xs));c=lambda t,e:pw(np.clip(np.cos(t),0,1),e)
    sy=np.r_[c(tt,2/4.6)[::-1],one,c(nt,2/2.45)][:,None];sz=np.r_[c(tt,2/4.6)[::-1],one,c(nt,2/3.0)][:,None]
    zc=np.where(X>0,.385,.62)[:,None];P[...,1]*=sy;P[...,2]=zc+(P[...,2]-zc)*sz
    n=len(tt);f=np.clip((T0-P[...,0])/(T0-TAIL),0,1);P[...,0]+=f*.16*np.clip(.84-P[...,2],0,1)                       # tail leans forward below its lip
    f=np.clip((P[...,0]-N0)/(NOSE-N0),0,1);P[...,0]-=f*.30*np.clip(.36-P[...,2],0,1);return P
G=body(xs,PER);N=grid_normals(G);N*=np.sign((N*(G-[0,0,.5])).sum());x,y,z=G[...,0],G[...,1],G[...,2]
d=.021*np.exp(-((y-.265)/.075)**4)*step(-x,-1.72,-1.42)*step(x,.80,.98)*(N[...,2]>.4)                                # power bulges
swage=.565+.045*step(-x,-1.2,1.6);d+=.0065*np.where(z>swage,bump(z-swage,.10),bump(z-swage,.035))*(np.abs(N[...,1])>.7)*step(x,-1.95,-1.55)*step(-x,-1.62,-1.25)   # flank line
d+=-.022*step(-region(rounded([(-.70,.545),(.70,.545),(.69,.725),(-.69,.725)],.06),FRONT)(G.reshape(-1,3)).reshape(x.shape),0,.028)*(x<-1.95)
S=Shell.grid(G+N*d[...,None],None);T_=S.tree()

LIP=[(.024,-.0015),(.016,.0025),(.009,.006),(.002,.008),(-.004,.007),(-.005,-.004),(-.004,-.03)]
S,_=arch(S,AX,WR+.002,.348,.4,LIP,.27,zmin=.205);S,_=arch(S,-AX,WR+.004,.348,.4,LIP,.27,zmin=.205)
fl,S,_=S.clip(lambda P:np.max([P[:,2]-sill(P[:,0])-.007,P[:,0]-1.66,-P[:,0]-1.95],0));emit(fl,'under','floor')

# ---- glass
def at(f,x,d=0):return float(f(x))+d
lo=[(x,at(beltZ,x,.040+.012*step(-x,.3,.9))) for x in np.linspace(.350,-.93,24)];hi=[(x,at(roofZ,x,-.050)) for x in np.linspace(-.90,.40,34) if roofZ(x)-.050>beltZ(x)+.056]
side=np.array(lo+[(-.965,.955)]+hi);dlo=region(rounded([side[0],*side[1:24],side[24],*side[25:]],[.02]+[1]*22+[.03,.05,.03]+[1]*(len(hi)-2)+[.015]),SIDE,lambda P:P[:,1]>.3)
SEAL2=[(-.010,-.006),(-.0095,.0005),(-.005,.002),(.000,.0015)];CHROME=[(-.004,-.002),(-.004,.004),(.000,.007),(.005,.0065),(.009,.003),(.010,-.002)]
S,ps=opening(S,dlo,.005,SEAL2);[sweep(p,CHROME,'chrome','window chrome') for p in ps]
ws=region(rounded([(-.592,.866),(0,.874),(.592,.866),(.488,1.108),(0,1.128),(-.488,1.108)],[.03,2,.03,.045,2,.045]),FRONT,lambda P:(P[:,0]>-.1)&(P[:,0]<.86)&(P[:,2]>.835))
S,ps=opening(S,ws,.005,SEAL2);[sweep(p,CHROME,'chrome','screen chrome') for p in ps]
bl=region(rounded([(-.93,-.385),(-.90,0),(-.93,.385),(-1.60,.352),(-1.665,0),(-1.60,-.352)],[.05,2,.05,.06,1.5,.06]),TOP,lambda P:P[:,2]>.86)
S,ps=opening(S,bl,.005,SEAL2);[sweep(p,CHROME,'chrome','backlight chrome') for p in ps]
zz=np.linspace(at(beltZ,-.60,.045),at(roofZ,-.56,-.052),12)
Q=strip_path(T_,[(-.605+.045*(t-zz[0])/(zz[-1]-zz[0]),3,t) for t in zz],(0,-1,0),out=(1,0,0));sweep(Q,[(-.011,-.007),(-.010,.002),(0,.0045),(.010,.002),(.011,-.007)],'chrome','window bar')

# ---- lamps, mouth, vents
slant=lambda f:lambda P:f(np.c_[P[:,0]-P[:,2],P[:,1],P[:,2]])
lamp=slant(region(spline([(1.375,.612),(1.352,.690),(1.27,.735),(1.13,.735),(1.00,.695),(.915,.640),(.96,.590),(1.10,.553),(1.25,.535),(1.345,.548)]),(0,1),lambda P:P[:,2]>.40))
cover,S,ps=pocket(S,lamp,(-.035,0,-.135),'paint','paint')
CH2=[(-.007,-.003),(-.006,.005),(.005,.0055),(.008,-.001)]
emit(cover,'glass','lamp cover','both',-.001);[sweep(p,CH2,'chrome','lamp chrome') for p in ps]
for s in(1,-1):
    cx,cy,cz=1.772,s*.640,.582
    lathe('bowl',[(0,-.050),(.028,-.046),(.050,-.028),(.064,-.002)],(cx,cy,cz),'reflector','X',30);lathe('headlamp',[(0,.016),(.022,.0145),(.045,.009),(.063,.0)],(cx,cy,cz),'head','X',30)
    lathe('lamp ring',[(.062,-.012),(.063,.004),(.068,.007),(.074,.003),(.076,-.02),(.073,-.05)],(cx,cy,cz),'chrome','X',30)
mouth=region(ellipse(0,.352,.485,.0875,72,2.5),FRONT,lambda P:P[:,0]>1.5)
a,S,ps=pocket(S,mouth,(-.15,0,0),'trim','gap')
[sweep(p,[(-.008,-.012),(-.008,.003),(-.003,.0085),(.004,.0085),(.009,.003),(.010,-.002)],'chrome','mouth ring') for p in ps]
def grille_x(y,z=.352):return project(T_,(4,y,z),(-1,0,0))[0].x-.050
def blade(pts,t=.0016,deep=.028):
    P=[Vector(p) for p in pts];V=[];F=[]
    for i,p in enumerate(P):
        d=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized();n=d.cross(Vector((1,0,0))).normalized()*t;V+=[p+n,p-n,p-n-Vector((deep,0,0)),p+n-Vector((deep,0,0))]
    for i in range(len(P)-1):F+=[(i*4+k,i*4+(k+1)%4,i*4+4+(k+1)%4,i*4+4+k) for k in range(4)]
    sharpen(flip_out(mesh('grille blade',V,F,'steel')),30)
for k in range(-13,14):
    Y=k*.0345;h=.0875*max(0,1-(abs(Y)/.485)**2.5)**.4
    if h>.01:blade([(grille_x(Y,.352+q),Y,.352+q) for q in np.linspace(-h,h,6)])
for dz in(-.052,-.026,0,.026,.052):
    w=.485*max(0,1-(abs(dz)/.0875)**2.5)**.4;blade([(grille_x(Y,.352+dz)+.001,Y,.352+dz) for Y in np.linspace(-w,w,31)])
h=project(T_,(4,0,.525),(-1,0,0));o=lathe('nose badge',[(0,.005),(.016,.0045),(.024,.002),(.026,-.006)],(0,0,0),'chrome','X',32);o.matrix_world=Matrix.Translation(h[0])@Vector((1,0,0)).rotation_difference(h[1]).to_matrix().to_4x4()
for s,m in((1,'left'),(-1,'right')):   # round indicators beside the mouth
    yy=.600;h=project(T_,(4,yy,.452),(-1,0,0));o=lathe('indicator',[(0,.016),(.014,.014),(.022,.006),(.024,0)],(0,0,0),m,'X',24);o2=lathe('indicator ring',[(.022,-.004),(.023,.004),(.029,.005),(.032,0),(.032,-.012)],(0,0,0),'chrome','X',24)
    n=(h[1]*.85+Vector((1,0,0))*.15).normalized();R3=Vector((1,0,0)).rotation_difference(Vector((n.x,n.y*s,n.z))).to_matrix().to_4x4()
    for q in(o,o2):q.matrix_world=Matrix.Translation((h[0].x,h[0].y*s,h[0].z))@R3
BUMP=[(-.024,-.006),(-.024,.010),(-.017,.021),(0,.026),(.017,.021),(.024,.010),(.024,-.006)]
# side gills
gill=[region(rounded([(.722-i*.064,.425),(.754-i*.064,.425),(.728-i*.064,.612),(.696-i*.064,.612)],.013),SIDE,lambda P:P[:,1]>.4) for i in range(3)]
a,S,ps=pocket(S,any_of(*gill),(0,-.0055,0),None,'gap');[sweep(p,[(-.002,-.006),(-.001,.005),(.008,.0045),(.011,-.001)],'chrome','gill trim') for p in ps]
vent=[region(rounded([(.902+i*.046,.195),(.928+i*.046,.195),(.928+i*.046,.335),(.902+i*.046,.335)],.008),TOP,lambda P:P[:,2]>.6) for i in range(3)]
a,S,ps=pocket(S,any_of(*vent),(0,0,-.02),'gap','gap');[sweep(p,[(-.001,-.004),(-.001,.0015),(.003,.0025),(.007,-.0005)],'paint','vent lip') for p in ps]

# ---- shut lines
bon,S,_=shut(S,region(rounded([(.835,0),(.800,.30),(.700,.505),(1.30,.475),(1.72,.425),(1.90,.30),(1.925,0),(1.90,-.30),(1.72,-.425),(1.30,-.475),(.700,-.505),(.800,-.30)],[2,.8,.035,3,.6,.15,2,.15,.6,3,.035,.8]),TOP,lambda P:P[:,2]>.52),.0024);emit(bon,'paint','bonnet')
tp,S,ps=S.clip(region(rounded([(-.690,.548),(.690,.548),(.680,.720),(-.680,.720)],.055),FRONT,lambda P:P[:,0]<-1.95));emit(tp,'gloss','tail panel')
for p in ps:sweep(p,[(-.005,-.003),(-.004,.004),(.001,.0055),(.005,.003),(.006,-.002)],'chrome','tail panel trim')
boot,S,_=shut(S,region(rounded([(-1.755,0),(-1.735,.36),(-1.72,.475),(-2.165,.47),(-2.175,0),(-2.165,-.47),(-1.72,-.475),(-1.735,-.36)],[3,1,.04,.05,3,.05,.04,1]),TOP,lambda P:P[:,2]>.75),.0024);emit(boot,'paint','boot lid')
roofline=[(x,at(roofZ,x,-.010)) for x in np.linspace(-.545,.42,16)]
door=rounded([(.470,.835),(.475,.60),(.440,.30),(.38,.262),(-.52,.262),(-.625,.40),(-.655,.60),(-.612,.856)]+roofline,[.03,.3,.10,.03,.10,.2,.3,.2,.03]+[1]*15)
D,S,_=shut(S,region(door,SIDE,lambda P:(P[:,1]>.3)),.0024);emit(D,'paint','door')
emit(S,'paint','body')

# ---- tail
xt=lambda y,z:project(T_,(-4,y,z),(1,0,0))[0].x
for s in(1,-1):
    for y,r,m in((.575,.060,'tail'),(.425,.060,'left' if s>0 else 'right')):
        X=xt(y,.632);lathe('tail bezel',[(r+.014,.012),(r+.013,-.010),(r+.008,-.016),(r+.001,-.012),(r-.003,.004)],(X,s*y,.632),'chrome','X',30)
        lathe('tail lens',[(0,-.017),(.020,-.0155),(.0205,-.012),(.024,-.012),(r*.75,-.008),(r-.001,.002)],(X,s*y,.632),m,'X',30);lathe('tail centre',[(0,-.021),(.012,-.020),(.017,-.015)],(X,s*y,.632),'reverse' if m!='tail' else 'tail','X',14)
plates((project(T_,(4,0,.25),(-1,0,0))[0].x+.024,.208),(xt(0,.632)-.006,.632),'FA 68 RC',(.34,.10))
def corner(z,x1,y0,front=False,h=1.):
    s=1 if front else -1;H=[project(T_,(s*4,y,z),(-s,0,0)) for y in np.linspace(y0,.60,14)]
    c=Vector((s*1.55,.30,z))
    a0=math.atan2(.60-.30,abs(H[-1][0].x)-1.55);a1=math.atan2(float(half(s*x1))-.30,x1-1.55)
    for a in np.linspace(a0,a1,18)[1:]:v=Vector((s*math.cos(a),math.sin(a),0));H.append(project(T_,c+v*3,-v))
    H=[q for q in H if q];sweep(Path.on([q[0] for q in H],[q[1] for q in H],False,out=(0,0,1),every=.016),[(a*h,b*h) for a,b in BUMP],'chrome','quarter bumper',cap=True)
corner(.470,1.80,.24);corner(.300,1.76,.505,True,.85)
for s in(1,-1):
    box('overrider',(.030,.034,.095),(xt(.26,.47)-.030,s*.26,.470),'chrome',.012,4)
    for y in(.30,.385):
        tube('exhaust',[(-1.75,s*y,.235),(-2.12,s*y,.232),(-2.245,s*y,.228)],.027,'chrome',14);lathe('exhaust mouth',[(.027,0),(.0245,-.004),(.022,0),(.021,.05),(0,.05)],(-2.246,s*y,.228),'iron','X',20)
box('silencer',(.50,1.0,.13),(-1.83,0,.265),'iron',.05,4)

# ---- trims
for s in(1,-1):   # door pulls, mirrors
    h=project(T_,(-.44,3,.735),(0,-1,0));tube('door pull',[(-.49,s*(h[0].y-.002),.735),(-.48,s*(h[0].y+.017),.736),(-.44,s*(h[0].y+.021),.737),(-.39,s*(h[0].y+.017),.737),(-.375,s*(h[0].y-.002),.737)],.0065,'chrome',10);cylinder('lock',.009,.008,(-.455,s*(h[0].y+.003),.690),'chrome','Y',16)
    h=project(T_,(.40,.70,3),(0,0,-1))[0];M=Vector((.375,s*.785,.915));tube('mirror stalk',[(h.x,s*h.y,h.z-.004),(h.x-.004,s*(h.y+.030),h.z+.045),(M.x+.010,M.y,M.z-.02)],.0075,'chrome',10);lathe('mirror foot',[(0,.010),(.016,.008),(.021,0)],(h.x,s*h.y,h.z),'chrome','Z',18)
    lathe('mirror',[(.050,-.020),(.056,-.018),(.056,-.010),(.050,.018),(.034,.038),(.014,.048),(0,.050)],M,'chrome','X',32);lathe('mirror glass',[(0,-.017),(.052,-.017)],M,'reflector','X',32)
    rk=strip_path(T_,[(.86,3,.232),(-.86,3,.232)],(0,-1,0));sweep(rk,[(-.010,-.002),(0,.0075),(.010,-.002)],'chrome','sill strip','L' if s>0 else 'R',cap=True)
def screen(y,z,h):q=project(T_,(4,y,z),(-1,0,0));return q[0]+q[1]*h
for y0,ya,yb in((.43,.33,-.09),(-.01,-.11,-.50)):
    ym=(ya+yb)/2;tube('wiper arm',[screen(y0,.853,.006),screen(y0*.75+ym*.25,.872,.022),screen(ym,.894,.016)],.0042,'chrome',7)
    tube('wiper blade',[screen(y,.894-.010*((y-ym)/.2)**2-.012*(y-ym)/.2*(1 if ym>0 else .3),.007) for y in np.linspace(ya,yb,13)],.0042,'rubber',6);lathe('wiper pivot',[(0,.012),(.009,.010),(.012,-.002)],screen(y0,.853,0),'chrome','Z',14)

# ---- cabin
inner=Shell.grid(body(np.linspace(T0,N0,70),[1,1,1,1,2,2,2,2,2,1,3,2,1,3,3]))
inner=inner.clip(lambda P:np.maximum(np.abs(P[:,0]+.42)-1.2,.72-P[:,2]))[0]
for f in(dlo,ws,bl):inner=inner.clip(lambda P,f=f:f(P)-.004)[1]
i=inner.lift(-.026);put(i.V,-i.N,[f[::-1] for f in i.F],'cabin','lining')
box('floor',(2.5,1.46,.03),(-.40,0,.25),'cabin',0);box('firewall',(.03,1.40,.52),(.74,0,.52),'cabin',0);box('shelf',(.95,1.22,.03),(-1.25,0,.80),'cabin',0);box('seat wall',(.03,1.30,.55),(-.83,0,.55),'cabin',0)
box('tunnel',(1.45,.22,.26),(0,0,.36),'seat',.05,4);seat(-.17,.35,.40,'seat',.46,.50,.52,False);seat(-.17,-.35,.40,'seat',.46,.50,.52,False)
box('dash',(.24,1.14,.15),(.47,0,.735),'trim',.06,5);box('binnacle',(.15,.40,.06),(.42,.33,.812),'trim',.03,4)
for y in(.25,.41):lathe('dial',[(0,-.002),(.040,-.002),(.043,-.006),(.047,0)],(.338,y,.805),'gloss','X',24)
steering(.225,.35,.745,.185,.42,'wood',3,'alloy');lathe('horn',[(0,-.022),(.03,-.018),(.035,0)],(.235,.35,.743),'gloss','X',20);tube('gear lever',[(.10,0,.47),(.07,0,.60)],.006,'chrome',8);lathe('gear knob',[(0,.024),(.016,.016),(.020,0),(.014,-.016),(0,-.02)],(.07,0,.615),'wood','Z',16)

# ---- wheel: five spokes, deep rim, three-eared spinner
light_tyre(WR,.200,.192);RW=.195
lathe('rim',[(RW,-.092),(RW-.020,-.03),(RW-.020,.045),(RW-.014,.082),(RW-.004,.090),(RW+.004,.094),(RW+.007,.090),(RW,.082)],(0,0,0),'chrome','Y',40,True)
rs=np.r_[.178,.168,np.linspace(.158,.075,6),.045];ys=curve((.045,.050),(.075,.050),(.12,.040),(.158,.030),(.178,.022))(rs)
D=polar(rs,ys,55);r=np.hypot(D.V[:,0],D.V[:,2]);a=np.arctan2(D.V[:,0],D.V[:,2]);sp=np.abs((a/(2*np.pi/5)+.5)%1-.5)*2*np.pi/5*r;D.V[:,1]+=.010*np.clip(1-(sp/.030)**2,0,1)*step(r,.06,.09)*step(-r,-.172,-.150)
win=[]
for k in range(5):
    c=2*np.pi/5*(k+.5);q=lambda r,t:(r*math.sin(c+t),r*math.cos(c+t));win.append(region(rounded([q(.082,-.16),q(.120,-.35),q(.160,-.445),q(.167,-.22),q(.169,0),q(.167,.22),q(.160,.445),q(.120,.35),q(.082,.16)],[.010,.2,.014,.3,.3,.3,.014,.2,.010]),WHEEL))
_,D,ps=D.clip(any_of(*win));emit(D,'alloy','spokes','one',wheel=True)
for p in ps:sweep(p,[(.001,.0002),(-.002,-.004),(-.004,-.030)],'alloy','spoke edge','one',wheel=True)
lathe('hub',[(.050,.044),(.048,.060),(.036,.070),(.030,.082),(.018,.090),(0,.092)],(0,0,0),'chrome','Y',18,True)
for k in range(3):
    a=2*math.pi*k/3+.4;V=[];
    o=box('spinner ear',(.022,.014,.055),(0,0,0),'chrome',.006,1,wheel=True);o.matrix_world=Matrix.Rotation(a,4,'Y')@Matrix.Translation((0,.074,.046))@Matrix.Rotation(.35,4,'X')
lathe('disc',[(.060,.004),(.150,.004),(.152,0),(.150,-.010),(.060,-.010)],(0,0,0),'steel','Y',20,True);lathe('disc bell',[(0,.018),(.055,.018),(.062,.004)],(0,0,0),'iron','Y',16,True)
o=box('caliper',(.06,.05,.13),(.118,-.002,.03),'iron',.012,1,wheel=True)
lathe('barrel',[(RW-.016,.03),(RW-.018,-.088)],(0,0,0),'iron','Y',24,True)
W_=[{'x':AX,'y':s*.735,'r':WR,'w':1.,'steer':True} for s in(1,-1)]+[{'x':-AX,'y':s*.752,'r':WR,'w':1.12,'steer':False} for s in(1,-1)]
done('falcata','Falcata',W_,(2.10,-2.27,.88,1.20),colors=COLORS)
