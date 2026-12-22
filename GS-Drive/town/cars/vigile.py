"""Vigile: nineties compact estate of the municipal police."""
import sys;from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from _berlina_kit import *
start()
FRONT,REAR,R,ARCH,AZ=1.27,-1.27,.30,.338,.306
c=Car();c.F,c.R,c.A,c.B,c.waist=1.55,-1.98,.92,-1.96,.50
belt=curve((-2.25,.962),(-1.95,.968),(-1.2,.956),(0,.932),(.92,.906),(1.55,.846),(1.9,.784),(2.11,.738))
sill=curve((-2.3,.250),(-1.9,.215),(-1.5,.195),(1.5,.190),(1.75,.198),(2.12,.225))
shoulder=lambda x:belt(x)-.085
c.lines=[(sill,0),(lambda x:sill(x)+.05,3),(lambda x:.545+0*x,11),(lambda x:.580+0*x,3),(shoulder,10),(belt,8)]
section=curve((.17,.775),(.215,.812),(.30,.836),(.42,.844),(.58,.848),(.74,.846),(.815,.841),(.835,.836),(.88,.824),(.91,.810),(.95,.790))
taper=curve((-2.3,.080),(-1.95,.028),(-1.3,.005),(-.3,0),(.8,.004),(1.3,.014),(1.6,.030),(2.12,.115))
def width(x,z):
    d=np.min([np.hypot(x-w,np.maximum(z-AZ,0))-ARCH for w in(FRONT,REAR)],axis=0)
    return section(np.where(z>.6,z-(belt(x)-.92)*np.clip((z-.6)/.2,0,1),z))-taper(x)+.010*np.exp(-(np.maximum(d,0)/.040)**2)
c.width=width
c.nose=curve((.16,1.99),(.21,2.055),(.30,2.105),(.42,2.128),(.53,2.130),(.560,2.122),(.578,2.096),(.62,2.090),(.70,2.072),(.75,2.045),(.80,1.99))
c.tail=curve((.20,2.18),(.27,2.27),(.38,2.312),(.53,2.320),(.560,2.312),(.580,2.262),(.75,2.256),(.90,2.244),(.97,2.226))
c.pn=(.60,.58);c.pt=(.46,.46);c.round=2.6;c.fall=(2.6,2.4);c.glassy=2.2;c.dense=1.6
c.bend=lambda u,e:1-u**2.1 if e>0 else (1-np.clip(u,0,1)**4.4)**(1/2.8)
c.hood=curve((.92,.046),(1.55,.050));c.boot=curve((-1.96,.010),(-1.98,.010));c.scuttle=curve((.92,.155),(1.3,.05),(1.55,0));c.shelf=curve((-1.96,-.235),(-1.98,-.232))
c.roof=[(-1.952,1.10),(-1.925,1.265),(-1.870,1.375),(-1.74,1.428),(-1.4,1.447),(-.8,1.455),(-.25,1.449),(.05,1.428),(.22,1.385),(.37,1.300),(.62,1.128)]
c.crown=[(.06,.018),(.13,.034),(.25,.042),(.66,.042),(.78,.038),(.88,.040)];c.bow=[(.06,-.232),(.12,-.215),(.19,-.12),(.33,-.02),(.58,.02),(.76,.08)]
def up(x,z):d=np.maximum(z-belt(x),0);return width(x,belt(x))-.016*(1-np.exp(-d/.009))-.215*d-.24*d*d
c.up=up
c.soften=[('hood','nose',3,9),('boot','tail',3,6),('hood','side',3,8),('boot','side',3,6),('top','wall',3,9),('top','boot',2,4),('wall','side',1,2),('wall','side',5,16,lambda V:V[:,0]<-1.84),('top','boot',4,12,lambda V:abs(V[:,1])>.60)]
body=shell(c);tree=body.tree();hull=('side','nose','tail');c.corner={1:2.10,-1:-2.262};nq=around(2.10);tq=around(-2.262);trace=c.trace

# ---- openings ----
_,body,loops=body.split(arches((FRONT,REAR),ARCH,AZ),hull);wells(loops,.545)
lo,hi=c.daylight(-1.868,.815,.050,.022,34);dlo=rounded(lo[1:-1:3]+[lo[-1]]+hi[1:-1:3]+[(-1.60,float(np.interp(-1.60,c.rail[:,0],c.rail[:,2]))-.050),(-1.808,1.352)],[.05]+[0]*(len(lo[1:-1:3])-1)+[.012]+[0]*len(hi[1:-1:3])+[0,.07])
g,body,loops=body.split(inside(dlo),('wall',));edge('window seal',loops,flat(.022,.0045),'rubber')
for a,b in(((-.215,-.115),(-.205,-.125)),((-1.075,-.985),(-1.075,-1.005))):post,g,_=g.split(inside([(a[0],.9),(a[1],.9),(b[1],1.5),(b[0],1.5)]),None,0);post.offset(-.0008).object('pillar','trim')
sail,g,_=g.split(inside([(.640,.9),(1.2,.9),(1.2,1.5),(.640,1.5)]),None,0);sail.offset(-.0005).object('mirror sail','trim');g.offset(-.005).object('side glass','glass')
screen=pane((.742,.944,.988),(.608,1.372,1.422),.045);hatch=pane((.712,1.050,1.030),(.624,1.356,1.396),.055)
for name,poly,ahead in(('windscreen',screen,1),('tailgate glass',hatch,-1)):
    f=inside(poly,'front');g,body,loops=body.split(lambda V:np.where(V[:,0]*ahead>0,f(V),1),('top',));q,rim,_=g.split(lambda V:f(V)+.026,None,0)
    q.offset(-.003).object(name,'glass');rim.offset(-.002).object(name+' frit','gloss');edge(name+' seal',loops,flat(.016,.0035),'rubber')
lining(body,lambda p,t:t in('top','wall') and p[2]>1.0,'cloth')
def opening(name,poly,view,tags,depth,back='gloss',wall='gloss',direction=None,trim=None,fine=2):
    global body
    g,body,loops=body.split(inside(poly,view),tags,fine);recess(name+' walls',loops,depth,wall,direction)
    if back:o=(g.offset(-depth) if direction is None else Skin(g.V+np.array(direction)*depth,g.F,g.T,g.N)).object(name+' back',back);modifier(o,'DECIMATE',ratio=.2);apply(o)
    if trim:edge(name+' trim',loops,*trim)
    return g,loops
lamp=rounded([(.375,.598),(.85,.598),(1.17,.612),(1.225,.700),(1.12,.746),(.72,.722),(.375,.700)],[.012,0,.02,.02,.05,.3,.012]);g,_=opening('headlamp',lamp,nq,('nose','side'),.034,'trim','trim',trim=(flat(.007,.0025),'rubber'))
main,corner,_=g.split(inside([(.3,.5),(.895,.5),(.930,.8),(.3,.8)],nq),None,1)
o=main.offset(-.030).object('lamp shell','reflector');corner.offset(-.003).object('corner indicator',lambda p,t:'left' if p[1]>0 else 'right');trace('lamp divider',1,[(.898,.603),(.918,.733)],-.012,flat(.008,.011),'trim',8)
for q in np.arange(.955,1.16,.024):trace('indicator rib',1,[(q,.616),(q+.018,.700+.14*max(0,.02-abs(q-1.06)*.1))],-.004,bead(.006,.0022),lambda s:'left' if s>0 else 'right',8)
grille=rounded([(-.1,.606),(.330,.606),(.345,.692),(-.1,.698)],[0,.012,.012,0]);opening('grille',grille,'half',('nose',),.04,'gap','trim',(-1,0,0),(bead(.010,.005),'trim'))
low=rounded([(-.1,.262),(.44,.262),(.50,.392),(-.1,.392)],[0,.02,.03,0]);opening('lower intake',low,'half',('nose',),.045,'gap','trim',(-1,0,0),(bead(.008,.003),'trim'))
fog=rounded([(.585,.300),(.745,.312),(.760,.392),(.590,.392)],.018);opening('fog well',fog,nq,('nose',),.030,'trim','trim')
tl=rounded([(.605,.600),(.90,.600),(.965,.62),(.955,.930),(.88,.944),(.655,.940)],[.015,0,.03,.03,.02,.02]);g,body,loops=body.split(inside(tl,tq),('tail','side'),2);recess('tail lamp walls',loops,.012,'trim');edge('tail lamp seal',loops,flat(.007,.002),'rubber');g=g.offset(-.0025)
for i,(z0,z1,m) in enumerate(((.5,.683,'tail'),(.690,.757,'reverse'),(.764,.838,'turn'),(.845,1.0,'tail'))):
    q,g,_=g.split(lambda V:np.maximum(z0-V[:,2],V[:,2]-z1),None,1);q.object('tail lamp',(lambda p,t:'left' if p[1]>0 else 'right') if m=='turn' else m)
g.offset(-.002).object('lamp joints','trim')
for z in(*np.arange(.616,.68,.0185),*np.arange(.706,.752,.0185),*np.arange(.782,.834,.0185),*np.arange(.862,.93,.0185)):
    a=.62+max(0,z-.60)*.13;trace('lamp rib',-1,[(a+.008,z),(.940,z)],-.0035,[(-.0045,-.003),(0,.0045),(.0045,-.003)],'tail' if z<.69 or z>.84 else 'reverse' if z<.76 else (lambda s:'left' if s>0 else 'right'),9)
panel=rounded([(-.1,.625),(.300,.625),(.300,.775),(-.1,.775)],[0,.02,.02,0]);opening('plate recess',panel,'half',('tail',),.014,'paint','paint',(1,0,0))
valance,body,ls=body.split(lambda V:V[:,2]-sill(V[:,0])-.060,hull,0);tint('valance',valance,ls,'trim')
band,body,ls=body.split(lambda V,f=inside([(-2.40,.602),(1.98,.602),(1.98,.764),(.9,.782),(-2.40,.806)]):np.maximum(f(V),np.where(V[:,0]>1.5,1.15-nq(V)[:,0],-1)),hull,1);tint('blue band',band,ls,'blue')
edgeband,body,ls=body.split(lambda V:np.maximum(1.775-.10*abs(V[:,1]/.8)**2-V[:,0],.10-V[:,2]),('hood',),1);tint('bonnet band',edgeband,ls,'blue')
body.object('body','paint');underside(c,(FRONT,REAR),ARCH+.012,.545)

# ---- front and rear ----
for q in(.505,.735):
    p,_=c.at(1,q,.652 if q<.6 else .656,-.012)
    for s in(1,-1):
        a=(float(p[0]),s*float(p[1]),float(p[2]));lathe('lamp bowl',[(.044,.004),(.040,-.004),(.028,-.022),(.016,-.027)],a,'reflector','X',36);lathe('bowl ring',[(.0435,-.012),(.0465,.004),(.0445,.006),(.0420,.002)],a,'steel','X',36);lens('lamp glass',(a[0]-.020,a[1],a[2]),.026,.017,'head',1,.0012,.008,7,28)
for q in np.arange(.392,.89,.0165):trace('lamp flute',1,[(q,.604),(q+.004,.700+max(0,q-.72)*.06)],-.007,[(-.0016,-.001),(0,.0012),(.0016,-.001)],'reflector',6)
trace('side light',1,[(.400,.612),(.60,.610),(.87,.612)],-.026,bead(.010,.008),'reflector',30)
for s in(1,-1):p,_=c.at(1,.672,.350,-.022);a=(float(p[0]),s*float(p[1]),float(p[2]));headlamp((a[0]+.012,a[1],a[2]),.030,'trim',.6)
for z in(.628,.651,.674):P,N=c.plan(1,z,1.8,-.016,120);k=abs(P[:,1])<.338;sweep('grille bar',P[k],N[k],[(-.0045,0),(-.0055,.014),(-.002,.018),(.003,.016),(.0045,0)],'paint' if z==.651 else 'trim')
for z in np.arange(.284,.385,.024):P,N=c.plan(1,z,1.8,-.030,120);k=abs(P[:,1])<.47;sweep('intake bar',P[k],N[k],flat(.007,.014,.002),'trim')
strip_section=[(-.030,-.004),(-.032,.006),(-.026,.013),(.026,.013),(.032,.006),(.030,-.004)]
P,N=c.plan(1,.497,1.655,0,150);sweep('front bumper strip',P,N,strip_section,'trim');P,N=c.plan(-1,.497,-1.655,0,150);sweep('rear bumper strip',P,N,strip_section,'trim')
P,N=c.plan(-1,.571,-2.02,-.004,110);k=abs(P[:,1])<.70;sweep('load sill',P[k],N[k],[(-.012,.0),(-.010,.040),(.006,.040),(.012,.0)],'trim')
plates((2.146,.497),(-2.252,.698),'VG 118 PM',(.40,.100));box('plate handle',(.026,.34,.022),(-2.262,0,.772),'trim',.007)
o=text('bonnet lettering','POLIZIA',(0,0,0),.205,'blue','X',.0004);o.data.transform(Matrix.Translation((1.44,0,1.2))@Matrix.Rotation(-math.pi/2,4,'Y'));drape(o,tree,(0,0,-1),.0012)
drape(text('tail lettering','POLIZIA',(-2.3,0,.880),.092,'blue','-X',.0005),tree,(1,0,0),.0012)
for s in(1,-1):
    f='Y' if s>0 else '-Y'
    for body_text,x in(('POLIZIA',.295),('MUNICIPALE',-.590)):drape(text('door lettering',body_text,(x,s*.9,.690 if x>0 else .695),.098,'white',f,.0005),tree,(0,-s,0),.0012)
tube('exhaust',[(-1.95,-.46,.222),(-2.22,-.46,.222),(-2.315,-.46,.214)],.022,'steel',18);cylinder('exhaust bore',.018,.004,(-2.316,-.46,.214),'gap','X',18)

# ---- shut lines, trims, handles ----
side,down,aft=(0,-1,0),(0,0,-1),(1,0,0);at=lambda pts:[(x,2,z) for x,z in pts]
seam('front door',tree,at(spline([(.835,.925),(.835,.80),(.822,.55),(.795,.255)],40)),side);seam('door split',tree,at([(-.165,.94),(-.165,.255)]),side)
seam('rear door',tree,at(spline([(-1.045,.965),(-1.035,.84),(-.985,.71),(-.905,.57),(-.880,.42),(-.876,.255)],50)),side);seam('sill line',tree,at([(-.876,.255),(.795,.255)]),side)
seam('bonnet side',tree,[(x,y,2) for x,y in spline([(.965,.715),(1.3,.690),(1.6,.655),(1.80,.610),(1.93,.57)],70)],down);cast('bonnet front',tree,[(2.05,y,.738) for y in np.linspace(-.52,.52,60)],(-1,0,-.6),both=False);cast('bonnet corner',tree,[(1.925,.571,.80),(1.975,.560,.775),(2.015,.540,.755),(2.045,.518,.738)],(-1,0,-1))
Y=np.linspace(-.715,.715,60);seam('cowl',tree,[(.965+.125*(1-abs(y/.715)**2.1),y,2) for y in Y],down,.018,both=False)
hp=[(*c.at(-1,q,min(z,.95))[0][:2],z) for q,z in spline([(.592,.590),(.60,.70),(.640,.94),(.70,.985),(.745,1.02)],60)];cast('tailgate side',tree,hp,(1,-.35,0));seam('tailgate base',tree,[(-3,y,.592) for y in np.linspace(-.60,.60,50)],aft,.007,both=False)
seam('fuel flap',tree,at(rounded([(-1.80,.825),(-1.655,.825),(-1.655,.925),(-1.80,.925)],.018)),side,.004,both=False,closed=True)
strip('side strip',tree,at([(x,.497) for x in np.linspace(-.925,.925,80)]),strip_section,'trim')
for s in(1,-1):
    for x in(-.045,-.915):
        z=.857;y=float(width(x,z));pillow('handle well',(.068,.005,.024),(x,s*(y-.001),z),'gap',.4);pillow('handle flap',(.066,.010,.015),(x,s*(y+.004),z+.008),'paint',.4);cylinder('lock',.008,.005,(x-.088,s*(y+.001),z),'steel','Y',14)
    pillow('mirror arm',(.035,.055,.015),(.700,s*.815,.955),'trim',.55);pillow('mirror shell',(.056,.092,.058),(.675,s*.918,.990),'trim',.6,.05,-s*.1,28);pillow('mirror glass',(.012,.078,.046),(.620,s*.920,.990),'reflector',.45,0,-s*.05);pillow('repeater',(.024,.006,.011),(1.52,s*(float(width(1.52,.55))+.002),.555),'left' if s>0 else 'right',.6)
    # roof rails with three feet each, just inside the roof edge
    y=lambda x:float(np.interp(x,c.rail[:,0],c.rail[:,1]))-.030;zr=lambda x:project(tree,(x,y(x),3),down)[0].z;xs=np.linspace(-1.72,.02,26);T=[Vector((x,s*y(x),zr(x)+.050-.052*abs(np.clip(abs((x+.85)/.87),.86,1)-.86)/.14)) for x in xs];tube('roof rail',T,.0125,'trim',12)
    for x in(-.62,-1.15):pillow('rail foot',(.050,.014,.026),(x,s*y(x),zr(x)+.022),'trim',.6)
wiper(tree,(.40,.990),(.24,1.085),.24,.56);wiper(tree,(-.24,1.000),(-.40,1.085),.26,.52)
def rearpoint(y,z,l):h=project(tree,(-4,y,z),aft);return h[0]+h[1]*l
tube('rear wiper',[rearpoint(-.02,1.02,.02),rearpoint(-.06,1.055,.018),rearpoint(-.33,1.095,.014)],.006,'trim',8);cylinder('rear wiper hub',.017,.02,rearpoint(-.02,1.02,.01),'trim','X',18)
z=project(tree,(-1.55,0,3),down)[0].z;pillow('aerial foot',(.030,.016,.012),(-1.55,0,z+.004),'trim',.7);tube('aerial',[(-1.55,0,z+.01),(-1.68,0,z+.21),(-1.80,0,z+.38)],.0025,'trim',6)
# ---- light bar on the rails ----
X=-.13;zb=project(tree,(X,0,3),down)[0].z+.052;w=.60
sec=[(X-.060,zb-.012),(X-.060,zb+.010),(X-.050,zb+.018),(X+.050,zb+.018),(X+.060,zb+.010),(X+.060,zb-.012)];k=len(sec);V=[(a,y,b) for y in(-w,w) for a,b in sec]
o=mesh('light bar',V,[(i,(i+1)%k,k+(i+1)%k,k+i) for i in range(k)]+[tuple(range(k))[::-1],tuple(range(k,2*k))],'steel');b=bmesh.new();b.from_mesh(o.data);bmesh.ops.recalc_face_normals(b,faces=b.faces);b.to_mesh(o.data);b.free();sharpen(o,30)
for s in(1,-1):
    pillow('bar foot',(.065,.022,.045),(X,s*(w-.03),zb-.025),'trim',.5);pillow('bar end',(.064,.012,.020),(X,s*w,zb+.003),'trim',.5);y=s*.425
    lathe('beacon base',[(0,.018),(.098,.018),(.100,.024),(.100,.040),(.094,.046),(.085,.046)],(X,y,zb),'trim','Z',48)
    lathe('beacon dome',[(.092,.044),(.0925,.060),(.0905,.061),(.0915,.077),(.0890,.078),(.0895,.094),(.0865,.095),(.0865,.111),(.082,.113),(.080,.127),(.072,.142),(.054,.154),(.028,.160),(0,.161)],(X,y,zb),'beacon','Z',48)
pillow('speaker body',(.050,.150,.050),(X-.012,0,zb+.068),'white',.35);[box('speaker slot',(.006,.230,.0055),(X+.0385,0,zb+.042+.0125*i),'gap',.002) for i in range(5)];box('speaker foot',(.09,.26,.012),(X,0,zb+.020),'trim',.004)
cabin(c,.12,-.72,.66,'cloth',.29,.90)
lx=np.linspace(-1.93,-1.12,20);V=[(x,s*(float(width(x,belt(x)))-.05),.80) for x in lx for s in(1,-1)];o=mesh('load cover',V,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(19)],'cabin');o.data.polygons[0].normal.z>0 or o.data.flip_normals()

# ---- wheel: steel rim under a seven-window cover ----
tyre(R,.185,.190)
lathe('rim',[(.178,-.080),(.200,-.089),(.200,-.082),(.178,-.065),(.170,0),(.172,.060),(.182,.076),(.190,.089),(.1985,.0915),(.2015,.087)],(0,0,0),'steel','Y',64,True)
wins=[inside(rounded([(r*math.cos(a+d),r*math.sin(a+d)) for r,d in((.104,-.19),(.150,-.27),(.155,0),(.150,.27),(.104,.19))],[.014,.016,0,.016,.014])) for a in np.arange(7)*2*math.pi/7+math.pi/2]
disc(.040,.181,lambda r,a:.070+.012*np.exp(-((r-.055)/.030)**2)-.010*np.exp(-((r-.172)/.010)**2)+.004*np.cos(7*(a-math.pi/2)+math.pi)*np.exp(-((r-.13)/.03)**2),lambda V:np.min([h(V) for h in wins],0),.022,'alloy','alloy',18,140,.002)
lathe('centre',[(.044,.074),(.042,.083),(.034,.087),(.030,.0855),(0,.0865)],(0,0,0),'alloy','Y',40,True);lathe('centre ring',[(.034,.0868),(.032,.0885),(.030,.0860)],(0,0,0),'trim','Y',40,True);bolts(4,.068,.079,.008,'steel',math.pi/4)
lathe('disc wheel',[(0,.035),(.165,.030),(.172,.020)],(0,0,0),'gap','Y',40,True)
wheels=[dict(x=FRONT,y=s*.738,r=R,w=1,steer=True) for s in(1,-1)]+[dict(x=REAR,y=s*.745,r=R,w=1,steer=False) for s in(1,-1)]
finish('vigile','Vigile',wheels,(2.145,-2.325,.85,1.50),colors=('#f3f3ef',))
