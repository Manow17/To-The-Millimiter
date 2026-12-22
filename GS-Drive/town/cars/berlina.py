"""Berlina: early-seventies three-box saloon, the town taxi."""
import sys;from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from _berlina_kit import *
start()
FRONT,REAR,R,ARCH,AZ=1.255,-1.255,.295,.333,.302
c=Car();c.F,c.R,c.A,c.B,c.waist=1.50,-1.70,.80,-1.33,.60
belt=curve((-2.12,.872),(-1.75,.912),(-1.33,.938),(-1.02,.937),(-.70,.915),(-.3,.906),(.3,.904),(.8,.900),(1.3,.876),(1.75,.838),(1.93,.812))
crease=lambda x:belt(x)-.108
sill=curve((-2.12,.315),(-1.7,.27),(-1.5,.235),(1.5,.235),(1.75,.26),(1.93,.29))
c.lines=[(sill,0),(lambda x:sill(x)+.05,3),(crease,22),(belt,7)]
section=curve((.20,.742),(.25,.766),(.32,.782),(.48,.797),(.64,.8035),(.790,.805),(.797,.804),(.84,.794),(.875,.785),(.893,.776),(.902,.764),(.92,.757))
taper=curve((-2.12,.060),(-1.75,.026),(-1.2,.006),(-.3,0),(.7,.004),(1.25,.016),(1.6,.034),(1.95,.066))
def width(x,z):
    d=np.min([np.hypot(x-w,np.maximum(z-AZ,0))-ARCH for w in(FRONT,REAR)],axis=0)
    return section(z-belt(x)+.905)-taper(x)+.009*np.exp(-(np.maximum(d,0)/.035)**2)
c.width=width
c.nose=curve((.24,1.80),(.32,1.868),(.42,1.893),(.56,1.900),(.70,1.914),(.79,1.925),(.84,1.922))
c.tail=curve((.26,2.02),(.34,2.065),(.46,2.085),(.60,2.098),(.78,2.108),(.86,2.10),(.92,2.09))
c.pn=(.40,.42);c.pt=(.42,.42);c.round=2.6;c.fall=(3.,3.);c.glassy=2.2
c.hood=curve((.8,.040),(1.5,.030));c.boot=curve((-1.33,.030),(-1.7,.026));c.scuttle=curve((.8,.105),(1.5,0));c.shelf=curve((-1.33,-.075),(-1.7,0))
c.roof=[(-1.215,1.095),(-1.09,1.262),(-1.02,1.312),(-.90,1.337),(-.5,1.354),(-.05,1.357),(.20,1.345),(.33,1.315),(.42,1.258),(.60,1.090)]
c.crown=[(.17,.036),(.3,.043),(.65,.043),(.8,.038)];c.bow=[(.17,-.045),(.3,-.02),(.65,.03),(.8,.062)]
def up(x,z):d=np.maximum(z-belt(x),0);return width(x,belt(x))-.022*(1-np.exp(-d/.008))-.185*d-.22*d*d
c.up=up
c.soften=[('hood','nose',2,5),('boot','tail',2,5),('hood','side',1,2),('boot','side',1,2),('top','wall',1,2)]
body=shell(c);tree=body.tree()

# ---- openings ----
_,body,loops=body.split(arches((FRONT,REAR),ARCH,AZ),('side',));wells(loops,.50)
low=lambda a,b:[(x,float(belt(x))+.030) for x in np.linspace(a,b,9)]
front_door=rounded(low(.685,-.142)+[(-.128,1.313),(.06,1.313),(.325,1.293)],[.012]+[0]*7+[.02,.02,.05,.045])
rear_door=rounded(low(-.192,-1.075)+[(-1.035,1.13),(-.955,1.268),(-.88,1.296),(-.60,1.308),(-.178,1.313)],[.02]+[0]*7+[.03,.12,.09,.10,.1,.02])
screen=pane((.682,.938,.975),(.584,1.286,1.330),.036);backlight=pane((.657,.974,1.000),(.562,1.284,1.322),.055)
for name,poly in(('front door',front_door),('rear door',rear_door)):
    g,body,loops=body.split(inside(poly),('wall',));g.offset(-.005).object(name+' glass','glass')
    edge(name+' rubber',loops,flat(.022,.004),'rubber');edge(name+' chrome',[(P+N*.002,N,k) for P,N,k in loops],bead(.013,.006),'chrome')
for name,poly,ahead in(('windscreen',screen,1),('backlight',backlight,-1)):
    f=inside(poly,'front');g,body,loops=body.split(lambda V:np.where(V[:,0]*ahead>0,f(V),1),('top',));g.offset(-.004).object(name,'glass')
    edge(name+' rubber',loops,flat(.034,.005),'rubber');edge(name+' chrome',[(P+N*.004,N,k) for P,N,k in loops],bead(.011,.005),'chrome')
lining(body,lambda p,t:t in('top','wall') and p[2]>.95,'cream')
grille=rounded([(-.2,.558),(.700,.558),(.716,.765),(-.2,.776)],[0,.03,.03,0])
g,body,loops=body.split(inside(grille,'half'),('nose',));recess('grille walls',loops,.05,'trim',(-1,0,0));Skin(g.V-[.05,0,0],g.F,g.T,g.N).object('grille back','gap')
edge('grille frame',loops,bead(.016,.009),'chrome')
lamp=rounded([(.462,.600),(.735,.600),(.735,.752),(.462,.752)],.012)
g,body,loops=body.split(inside(lamp,'half'),('tail',));recess('tail lamp walls',loops,.016,'chrome',(1,0,0))
body.object('body','paint')
back=Skin(g.V+[.004,0,0],g.F,g.T,g.N)
def colour(p,t):
    y=abs(p[1]);return 'left' if y>.652 and p[1]>0 else 'right' if y>.652 else 'tail' if y>.532 else 'reverse'
for a,b in((.46,.529),(.535,.649),(.655,.76)):
    q,_,ls=back.split(inside(rounded([(a,.59),(b,.59),(b,.77),(a,.77)],.004),'half'),None,0);q.object('tail lamp',colour)
Skin(g.V+[.012,0,0],g.F,g.T,g.N).object('lamp back','trim');edge('tail lamp frame',loops,bead(.010,.007),'chrome')
for s in(1,-1):
    for z in np.arange(.618,.748,.0195):sweep('lamp rib',*[np.array(v) for v in zip(*[(h[0],h[1]) for h in(project(tree,(-3,s*y,z),(1,0,0)) for y in np.linspace(.540,.644,4))])],[(-.0055,-.004),(0,.0045),(.0055,-.004)],'tail')
underside(c,(FRONT,REAR),ARCH+.012,.50)

# ---- front ----
for z in np.arange(.574,.757,.0125):
    P,N=c.plan(1,z,1.6,-.014,140);k=(abs(P[:,1])<.692)&np.all([np.hypot(abs(P[:,1])-y,z-.664)>.088 for y in(.618,.432)],0);i=np.flatnonzero(k)
    for q in np.split(i,np.flatnonzero(np.diff(i)>1)+1):
        if len(q)>2:sweep('grille bar',P[q],N[q],[(-.0023,0),(-.0015,.016),(.0015,.016),(.0023,0)],'iron' if abs(z-.6615)>.007 else 'chrome')
for s in(1,-1):
    for y in(.618,.432):
        P=c.cap(1,np.array([math.asin((y/.77)**(1/.42))]),np.array([.664]))[0];lathe('lamp pod',[(.0,-.050),(.098,-.050),(.098,-.004),(.091,-.001),(.086,-.004)],(P[0]-.004,s*y,.664),'gloss','X',48);headlamp((P[0]-.002,s*y,.664),.079)
    box('indicator bezel',(.022,.150,.052),(1.879,s*.53,.360),'chrome',.008);box('indicator',(.022,.138,.040),(1.884,s*.53,.360),'left' if s>0 else 'right',.008)
def bumper(e,z,x0,out,name):
    P,N=c.plan(e,z,x0,out-.056,130);sec=[(-.040,-.004),(-.050,.014),(-.047,.034),(-.032,.048),(-.012,.0535),(.012,.0535),(.032,.048),(.047,.034),(.050,.014),(.040,-.004)]
    sweep(name,P,N,sec,'chrome');k=slice(3,-3);sweep(name+' rubber',P[k],N[k],flat(.026,.0145,.004,.049),'rubber');sweep(name+' shadow',P,N,[(-.03,-.05),(-.03,0),(.03,0),(.03,-.05)],'trim')
    for s in(1,-1):
        h=min(range(len(P)),key=lambda i:abs(P[i,1]-s*.34));pillow('overrider',(.022,.021,.066),P[h]+N[h]*.055+[0,0,.004],'chrome',.55);pillow('overrider pad',(.012,.0105,.052),P[h]+N[h]*.070+[0,0,.004],'rubber',.5)
bumper(1,.462,1.655,.082,'front bumper');bumper(-1,.470,-1.655,.078,'rear bumper')
F=np.linspace(-.3,.3,30);box('front intake',(.03,.62,.075),(1.862,0,.355),'trim',.012)
for z in(.338,.356,.374):box('intake slat',(.036,.60,.006),(1.865,0,z),'iron',.002)
plates((2.002,.462),(-2.121,.672),'BE 41772',(.36,.105))
box('plate lamp',(.03,.20,.022),(-2.122,0,.745),'chrome',.007)
drape(text('badge rear','Berlina',(-2.104,-.33,.572),.046,'steel'),tree,(1,0,0))

# ---- shut lines, trims ----
side,down,aft,fwd=(0,-1,0),(0,0,-1),(1,0,0),(-1,0,0)
at=lambda pts:[(x,2,z) for x,z in pts]
seam('front door',tree,at(spline([(.742,.900),(.744,.72),(.735,.50),(.712,.300)],30)),side)
seam('door split',tree,at([(-.166,.900),(-.166,.300)]),side)
seam('rear door',tree,at(spline([(-1.100,.938),(-1.075,.84),(-1.005,.70),(-.925,.56),(-.893,.42),(-.890,.300)],40)),side)
seam('sill line',tree,at([(-.89,.300),(.712,.300)]),side)
P=c.rail
seam('rear door frame',tree,at(spline([(-1.100,.955),(-1.075,1.09),(-1.00,1.25),(-.93,1.318)],24)),side,.004)
seam('bonnet side',tree,[(x,.672-.03*(x-.8),2) for x in np.linspace(.845,1.80,40)],down);slant('bonnet corner',tree,(1.795,.6423,.845),(1.915,.640,.797),(-1,0,-1));seam('bonnet rear',tree,[(.845+.10*(1-(y/.672)**2),y,2) for y in np.linspace(-.672,.672,40)],down,.012,both=False)
seam('lid side',tree,[(x,.640+.02*(x+1.4),2) for x in np.linspace(-1.425,-2.045,30)],down);seam('lid rear',tree,[(-3,y,.800) for y in np.linspace(-.630,.630,40)],aft,both=False)
seam('lid front',tree,[(-1.425-.05*(1-(y/.64)**2),y,2) for y in np.linspace(-.64,.64,40)],down,both=False);slant('lid corner',tree,(-2.10,.627,.812),(-2.045,.627,.890),(1,0,-1))
seam('fuel flap',tree,at(rounded([(-1.70,.70),(-1.56,.70),(-1.56,.80),(-1.70,.80)],.016)),side,.004,both=False,closed=True)
strip('sill chrome',tree,at([(x,.283) for x in np.linspace(-.888,.888,60)]),bead(.016,.006),'chrome')
for a,b in((-.93,.93),(1.60,1.80),(-1.98,-1.62)):
    strip('side strip',tree,at([(x,.545) for x in np.linspace(a,b,60)]),flat(.020,.006),'rubber');strip('side bead',tree,at([(x,.545) for x in np.linspace(a,b,60)]),bead(.007,.003,.0055),'chrome')
strip('waist chrome',tree,at([(x,float(belt(x))-.015) for x in np.linspace(-1.93,1.74,110)]),bead(.009,.005),'chrome',lift=-.001)
strip('lid trim',tree,[(-3,y,.779) for y in np.linspace(-.72,.72,60)],bead(.014,.007),'chrome',aft,both=False)
for s in(1,-1):
    k=slice(4,-4);T=c.rail[k]*[1,s,1];sweep('drip rail',T,np.tile([0,s*.75,.66],(len(T),1)),[(-.006,-.006),(-.007,.006),(-.004,.011),(.004,.011),(.007,.006),(.006,-.006)],'chrome')
    for x in(-.03,-.945):
        z=float(crease(x))+.040;y=float(width(x,z));pillow('handle well',(.075,.006,.019),(x,s*(y-.001),z),'trim',.5);pillow('handle',(.078,.008,.009),(x,s*(y+.016),z+.004),'chrome',.5)
        for q in(-.066,.066):pillow('handle foot',(.012,.013,.012),(x+q,s*(y+.006),z+.003),'chrome',.6,n=10)
        cylinder('lock',.008,.006,(x-.10,s*(y+.001),z),'chrome','Y',16)
    y=float(up(.44,1.0));tube('vent bar',[(.452,s*(float(up(.45,.94))+.001),.94),(.432,s*(float(up(.43,1.22))+.001),1.215)],.0075,'chrome')
    pillow('mirror head',(.022,.070,.048),(.63,s*.868,.985),'chrome',.62);pillow('mirror glass',(.006,.060,.039),(.610,s*.868,.985),'reflector',.6);tube('mirror stalk',[(.665,s*.758,.921),(.655,s*.80,.940),(.638,s*.845,.965)],.008,'chrome')
    pillow('mirror foot',(.028,.016,.010),(.665,s*.756,.918),'chrome',.7);pillow('side repeater',(.022,.006,.011),(1.06,s*(float(width(1.06,.70))+.001),.70),'left' if s>0 else 'right',.6)
wiper(tree,(.30,.968),(.18,1.09),.62,.44);wiper(tree,(-.26,.968),(-.38,1.09),.62,.44)
for i in range(41):
    y=-.50+.025*i;h=project(tree,(.885+.10*(1-(y/.672)**2),y,2),down);pillow('scuttle slot',(.022,.0065,.0012),h[0]+h[1]*.0003,'gap',.4,.05,n=10)
tube('aerial',[(.93,-.690,.905),(.93,-.692,.93),(.80,-.70,1.40),(.70,-.705,1.72)],.0022,'steel',6);cylinder('aerial foot',.013,.02,(.93,-.690,.908),'chrome','Z',16)
tube('exhaust',[(-1.85,.44,.25),(-2.05,.44,.25),(-2.135,.44,.243)],.021,'steel',16);cylinder('exhaust bore',.017,.004,(-2.136,.44,.243),'gap','X',16)
# ---- roof sign ----
b=bmesh.new();bmesh.ops.create_cube(b,size=1)
for v in b.verts:v.co=Vector((v.co.x*(.105 if v.co.z<0 else .055),v.co.y*(.40 if v.co.z<0 else .35),v.co.z*.115))+Vector((.02,0,1.468))
bmesh.ops.bevel(b,geom=b.edges[:],offset=.016,segments=4,profile=.5,affect='EDGES');from_bmesh('taxi sign',b,'yellow');box('sign foot',(.12,.42,.020),(.02,0,1.407),'trim',.006)
for f,x,t in(('X',1,-12),('-X',-1,12)):
    o=text('taxi '+f,'TAXI',(0,0,0),.098,'ink',f);o.data.transform(Matrix.Translation((.02+x*.0415,0,1.470))@Matrix.Rotation(math.radians(t),4,'Y'))
cabin(c,.17,-.62,.62,'seat')

# ---- wheel: slotted steel disc, chrome cap ----
tyre(R,.168,.178)
lathe('rim',[(.172,-.075),(.189,-.080),(.189,-.074),(.166,-.05),(.158,.0),(.160,.046),(.170,.062),(.166,.060),(.157,.040)],(0,0,0),'steel','Y',64,True)
slots=[rounded([(r*math.cos(a+d),r*math.sin(a+d)) for r,d in((.118,-.20),(.143,-.18),(.143,.18),(.118,.20))],.011) for a in np.arange(8)*math.pi/4]
hole=[inside(p,'side') for p in slots];disc(.05,.1585,lambda r,a:.044-.030*np.exp(-((r-.155)/.026)**2)+.014*np.exp(-((r-.098)/.018)**2),lambda V:np.min([h(V) for h in hole],0),.012,'steel')
lathe('hub cap',[(.090,.050),(.093,.054),(.091,.062),(.080,.070),(.058,.076),(.052,.082),(.030,.087),(0,.088)],(0,0,0),'chrome','Y',56,True);lathe('trim ring',[(.150,.044),(.154,.052),(.164,.066),(.174,.078),(.183,.0838),(.189,.0838),(.1905,.079)],(0,0,0),'chrome','Y',72,True)
lathe('drum',[(0,.0),(.13,.0),(.135,-.008),(.135,-.05),(0,-.05)],(0,0,0),'iron','Y',40,True);cylinder('valve',.0035,.03,(.150,.066,.03),'rubber','Y',8,wheel=True)
wheels=[dict(x=FRONT,y=s*.702,r=R,w=1,steer=True) for s in(1,-1)]+[dict(x=REAR,y=s*.708,r=R,w=1,steer=False) for s in(1,-1)]
finish('berlina','Berlina',wheels,(1.995,-2.185,.805,1.40),colors=('#f2f1ec','#e4d9bb','#1b2946','#57131f'))
