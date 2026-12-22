"""Marea: modern five-door supermini."""
import sys;from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from _berlina_kit import *
start()
FRONT,REAR,R,ARCH,AZ=1.26,-1.26,.31,.345,.318
c=Car();c.F,c.R,c.A,c.B,c.waist=1.45,-1.45,.97,-1.43,.55
belt=curve((-1.95,1.020),(-1.43,1.050),(-.95,1.030),(-.2,.998),(.5,.976),(.97,.958),(1.45,.886),(1.8,.800),(2.07,.722))
sill=curve((-1.95,.235),(-1.65,.20),(-1.2,.175),(1.2,.170),(1.65,.180),(2.07,.215))
shoulder=curve((-1.95,.925),(-1.3,.935),(-.8,.912),(0,.872),(.9,.826),(1.45,.772),(2.07,.640))
scoop=curve((-1.95,.43),(-.9,.475),(0,.385),(.9,.315),(2.07,.33))
c.lines=[(sill,0),(lambda x:sill(x)+.05,3),(scoop,9),(shoulder,18),(belt,9)]
section=curve((.15,.782),(.20,.826),(.27,.852),(.40,.862),(.60,.864),(.76,.860),(.86,.849),(.94,.832),(1.0,.812),(1.07,.786))
taper=curve((-1.95,.105),(-1.6,.032),(-1.2,.004),(-.5,0),(.3,.006),(.9,.014),(1.3,.022),(1.6,.052),(2.05,.13))
on=curve((-1.5,0),(-1.05,.4),(-.75,1),(.65,1),(.9,.4),(1.1,0));ridge=curve((-1.95,.4),(-1.2,1),(.8,.75),(1.35,.5),(1.7,0))
def width(x,z):
    d=np.min([np.hypot(x-w,np.maximum(z-AZ,0))-ARCH for w in(FRONT,REAR)],axis=0);a=z-shoulder(x);b=z-scoop(x)
    return (section(z-(belt(x)-.98)*np.clip((z-.5)/.4,0,1))-taper(x)+.013*np.exp(-(np.maximum(d,0)/.05)**2)
            +ridge(x)*.019*np.where(a<0,np.exp(-(a/.070)**2),np.exp(-(a/.020)**2))-on(x)*.031*np.where(b>0,np.exp(-(b/.12)**2),np.exp(-(b/.020)**2)))
c.width=width
c.nose=curve((.16,1.90),(.21,1.985),(.30,2.040),(.42,2.066),(.54,2.070),(.62,2.060),(.68,2.040),(.73,2.010),(.80,1.95))
c.tail=curve((.20,1.86),(.27,1.925),(.38,1.960),(.52,1.968),(.61,1.955),(.645,1.925),(.70,1.910),(.85,1.905),(.95,1.888),(1.02,1.850),(1.05,1.835))
c.pn=(.74,.70);c.pt=(.60,.62);c.round=2.5;c.fall=(2.4,2.2);c.glassy=2.2;c.dense=1.6
c.bend=lambda u,e:1-u**2.1 if e>0 else (1-np.clip(u,0,1)**3.1)**(1/2.6)
c.hood=curve((.97,.055),(1.45,.075));c.boot=curve((-1.43,.012),(-1.45,.012));c.scuttle=curve((.97,.20),(1.2,.10),(1.45,0));c.shelf=curve((-1.43,-.355),(-1.45,-.352))
c.roof=[(-1.418,1.15),(-1.385,1.265),(-1.315,1.340),(-1.18,1.377),(-.9,1.404),(-.45,1.427),(-.05,1.428),(.16,1.405),(.34,1.348),(.62,1.196)]
c.crown=[(.06,.022),(.13,.036),(.3,.044),(.62,.044),(.74,.040),(.86,.044)];c.bow=[(.06,-.345),(.125,-.318),(.20,-.18),(.33,-.02),(.55,.02),(.72,.10)]
def up(x,z):d=np.maximum(z-belt(x),0);return width(x,belt(x))-.016*(1-np.exp(-d/.010))-.250*d-.32*d*d
c.up=up
c.soften=[('hood','nose',4,14),('boot','tail',3,8),('hood','side',4,14),('boot','side',3,8),('top','wall',4,14),('top','boot',2,4),('wall','side',2,3),('wall','side',6,24,lambda V:V[:,0]<-1.28),('top','boot',5,16,lambda V:abs(V[:,1])>.55)]
body=shell(c);tree=body.tree();hull=('side','nose','tail')

# ---- openings ----
_,body,loops=body.split(arches((FRONT,REAR),ARCH,AZ),hull);wells(loops,.555)
lo,hi=c.daylight(-1.0,.86,.052,.022);dlo=rounded([(-1.225,1.150),(-1.03,1.052)]+lo[1:-1:3]+[lo[-1]]+hi[1:-1:3]+[hi[-1],(-1.13,float(np.interp(-1.13,c.rail[:,0],c.rail[:,2]))-.052),(-1.262,1.262)],[.05,.05]+[0]*len(lo[1:-1:3])+[.012]+[0]*(len(hi[1:-1:3])+1)+[.03,.06])
g,body,loops=body.split(inside(dlo),('wall',));edge('window seal',loops,flat(.020,.005),'gloss')
post,g,_=g.split(inside([(-.232,.9),(-.128,.9),(-.140,1.5),(-.226,1.5)]),None,0);post.offset(-.0005).object('centre pillar','gloss')
tip,g,ls=g.split(inside([(-1.4,.9),(-1.055,.9),(-1.085,1.5),(-1.4,1.5)]),None,0);tip.offset(-.0015).object('hidden handle panel','gloss')
sail,g,_=g.split(inside([(.655,.9),(1.2,.9),(1.2,1.5),(.655,1.5)]),None,0);sail.offset(-.0005).object('mirror sail','gloss');g.offset(-.005).object('side glass','glass')
screen=pane((.758,.990,1.045),(.598,1.350,1.418),.045);hatch=pane((.700,1.115,1.090),(.592,1.318,1.366),.06)
for name,poly,ahead in(('windscreen',screen,1),('hatch glass',hatch,-1)):
    f=inside(poly,'front');g,body,loops=body.split(lambda V:np.where(V[:,0]*ahead>0,f(V),1),('top',))
    inner=lambda V:f(V)+.030
    q,rim,_=g.split(inner,None,0);q.offset(-.003).object(name,'glass');rim.offset(-.002).object(name+' frit','gloss');edge(name+' seal',loops,flat(.011,.002),'rubber')
lining(body,lambda p,t:t in('top','wall') and p[2]>1.06,'cloth')
skirt,body,ls=body.split(lambda V:V[:,2]-sill(V[:,0])-.048,('side',),0);tint('side skirt',skirt,ls,'trim')
nq=around(2.07);tq=around(-1.968)
def opening(name,poly,view,tags,depth,back='gloss',wall='gloss',direction=None,trim=None):
    global body
    g,body,loops=body.split(inside(poly,view),tags,2);recess(name+' walls',loops,depth,wall,direction)
    o=(g.offset(-depth) if direction is None else Skin(g.V+np.array(direction)*depth,g.F,g.T,g.N)).object(name+' back',back);modifier(o,'DECIMATE',ratio=.15);apply(o)
    if trim:edge(name+' trim',loops,*trim)
    return g,loops
lamp=rounded([(.455,.652),(.72,.628),(.98,.640),(1.20,.722),(1.395,.812),(1.32,.828),(1.05,.772),(.76,.722),(.455,.692)],[.015,.1,.1,.2,.012,.05,.3,.3,.015])
opening('headlamp',lamp,nq,('nose','side'),.040,trim=(flat(.006,.002),'gloss'))
grille=rounded([(-.1,.272),(.575,.272),(.665,.325),(.600,.462),(.545,.492),(-.1,.492)],[0,.03,.04,.05,.03,0]);opening('grille',grille,'half',('nose',),.055,'gap','gloss',(-1,0,0),(bead(.012,.005),'gloss'))
slit=rounded([(-.1,.668),(.415,.660),(.430,.684),(.40,.699),(-.1,.706)],[0,.008,.008,.01,0]);opening('upper slot',slit,'half',('nose',),.03,'gap','gloss',(-1,0,0),(bead(.006,.003),'chrome'))
vent=rounded([(.845,.325),(1.035,.345),(1.085,.475),(.895,.455)],[.03,.04,.025,.03]);opening('corner vent',vent,nq,('nose','side'),.03)
tail_lamp=rounded([(.475,.842),(.80,.830),(1.03,.848),(1.345,.932),(1.325,.958),(1.02,.970),(.80,.966),(.50,.958)],[.02,.2,.2,.012,.02,.2,.2,.03])
g,body,loops=body.split(inside(tail_lamp,tq),('tail','side'),2);recess('tail lamp walls',loops,.012,'gloss');edge('tail lamp seal',loops,flat(.007,.0015),'gloss');g=g.offset(-.0035)
band,g,ls=g.split(inside(rounded([(.40,.884),(.80,.880),(1.10,.898),(1.13,.918),(.80,.910),(.40,.914)],[0,.1,.01,.01,.1,0]),tq),None,1);band.offset(-.004).object('lamp band','gloss');recess('band walls',ls,.004,'gloss');g.object('tail lamp','tail')
diff=rounded([(-.1,.10),(.60,.10),(.70,.30),(.62,.385),(-.1,.385)],[0,0,.05,.05,0]);opening('diffuser',diff,'half',('tail',),.018,'trim','trim',(1,0,0))
panel=rounded([(-.1,.668),(.300,.668),(.330,.795),(-.1,.795)],[0,.02,.02,0]);opening('plate recess',panel,'half',('tail',),.016,'paint','paint',(1,0,0))
body.object('body','paint');underside(c,(FRONT,REAR),ARCH+.012,.555)

# ---- lamps ----
trace=c.trace
trace('led signature',1,[(.480,.664),(.74,.645),(.97,.656),(1.16,.720),(1.33,.796)],-.012,bead(.011,.007),'head')
trace('led carrier',1,[(.475,.661),(.74,.641),(.97,.651),(1.17,.716),(1.345,.798)],-.0125,flat(.022,.003,base=-.020),'chrome')
trace('indicator strip',1,[(1.07,.754),(1.18,.780),(1.30,.812)],-.018,bead(.010,.006),lambda s:'left' if s>0 else 'right')
trace('lamp brow',1,[(.50,.680),(.74,.706),(1.02,.752),(1.2,.790)],-.022,flat(.012,.010),'alloy')
for q,r in((.655,.0265),(.795,.0285)):
    p,_=c.at(1,q,.682 if q<.7 else .690,-.034)
    for s in(1,-1):
        a=(float(p[0]),s*float(p[1]),float(p[2]));lathe('projector ring',[(r+.007,-.02),(r+.007,.008),(r+.004,.012),(r+.001,.010),(r,.0),(r-.001,-.01)],a,'chrome','X',36);lens('projector',(a[0]-.002,a[1],a[2]),r,.017,'head',1,0,.01,8,32)
        lathe('projector shroud',[(r+.007,-.004),(r+.014,-.010),(r+.015,-.03)],a,'trim','X',36)
trace('day light',1,[(.905,.355),(.935,.440)],-.012,bead(.014,.006),'head',12);trace('day light',1,[(.945,.360),(.978,.446)],-.014,bead(.009,.005),'alloy',12)
for z in np.arange(.292,.485,.0235):
    w=.60 if z<.40 else .60-.45*(z-.40);P,N=c.plan(1,z,1.6,-.030,90);k=abs(P[:,1])<w;sweep('grille blade',P[k],N[k],[(-.004,0),(-.0055,.016),(-.002,.020),(.004,.018),(.0045,0)],'gloss')
P,N=c.plan(1,.384,1.6,-.026,70);k=abs(P[:,1])<.625;sweep('grille accent',P[k],N[k],bead(.006,.022,0),'chrome')
P,N=c.plan(1,.232,1.6,-.006,90);k=abs(P[:,1])<.76;sweep('front splitter',P[k],N[k],[(-.012,-.01),(-.010,.010),(-.004,.016),(.006,.014),(.012,-.01)],'trim')
trace('reverse lamp',-1,[(.50,.899),(.60,.8975),(.70,.8965)],-.008,bead(.016,.005),'reverse',16);trace('rear indicator',-1,[(.73,.8963),(.90,.900),(1.09,.908)],-.008,bead(.013,.005),lambda s:'left' if s>0 else 'right',30)
trace('tail light bar',-1,[(.50,.853),(.80,.842),(1.05,.862),(1.29,.930)],-.003,bead(.008,.003),'tail');trace('rear reflector',-1,[(.50,.432),(.66,.432)],-.001,bead(.022,.004),'tail',16)
for s in(1,-1):
    tube('exhaust',[(-1.80,s*.46-.0,.268),(-1.945,s*.46,.268)],.026,'chrome',20) if s<0 else None
cylinder('exhaust bore',.022,.004,(-1.946,-.46,.268),'gap','X',20);[box('diffuser fin',(.10,.012,.085),(-1.90,y,.30),'trim',.004) for y in(-.27,-.09,.09,.27)]
plates((2.077,.535),(-1.899,.728),'MA 206 RE',(.40,.095));box('plate handle',(.022,.36,.018),(-1.902,0,.787),'gloss',.006)
drape(text('badge','M A R E A',(-1.90,0,.862),.040,'chrome'),tree,(1,0,0));box('plate base',(.02,.42,.105),(2.066,0,.535),'gloss',.006)

# ---- shut lines ----
side,down=(0,-1,0),(0,0,-1);at=lambda pts:[(x,2,z) for x,z in pts]
seam('front door',tree,at(spline([(.905,.985),(.900,.90),(.865,.70),(.838,.50),(.815,.235)],40)),side)
seam('door split',tree,at(spline([(-.182,1.01),(-.186,.70),(-.176,.45),(-.160,.235)],30)),side)
seam('rear door',tree,at(spline([(-1.150,1.12),(-1.120,.98),(-1.045,.80),(-.955,.68),(-.880,.52),(-.862,.36),(-.858,.235)],50)),side)
seam('sill line',tree,at([(-.858,.235),(.815,.235)]),side)
seam('bonnet side',tree,[(1.02+.955*math.sin(t)**.95,.70*math.cos(t)**.55,2) for t in np.linspace(.0,math.pi/2,90)],down)
P=np.array([(1.02+.16*(1-(y/.70)**2.1),y,2) for y in np.abs(np.linspace(-.70,.70,40))])*np.stack([np.ones(40),np.sign(np.linspace(-.7,.7,40)),np.ones(40)],1);seam('cowl',tree,P,down,.022,both=False)
hq=spline([(.80,.660),(.83,.75),(.885,.86),(.93,.96),(.937,1.03),(.905,1.080),(.872,1.108)],70);hp=[(*c.at(-1,q,min(z,1.03))[0][:2],z) for q,z in hq];cast('hatch side',tree,hp,(1,-.9,0));seam('hatch base',tree,[(-3,y,.655) for y in np.linspace(-.70,.70,50)],(1,0,0),.007,both=False)
seam('bumper split rear',tree,at([(-1.60,.655),(-1.95,.655)]),side,.004)
seam('fuel flap',tree,at(rounded([(-1.43,.80),(-1.28,.80),(-1.28,.925),(-1.43,.925)],.03)),side,.004,both=False,closed=True)
for dx,sec,m in((0,flat(.017,.0016,.0007),'gap'),(.013,bead(.007,.005),'trim')):strip('rear handle',tree,at([(-1.112+dx+t*.016,1.105+.12*t) for t in np.linspace(0,1,9)]),sec,m)
# ---- handles, mirrors, spoiler, aerial, wipers ----
for s in(1,-1):
    z=.905;y=float(width(-.045,z));pillow('handle well',(.055,.004,.022),(-.045,s*(y-.001),z-.004),'gap',.6);pillow('handle',(.095,.011,.0125),(-.045,s*(y+.018),z),'paint',.5,.03);[pillow('handle foot',(.016,.014,.012),(-.045+q,s*(y+.007),z),'paint',.6,n=12) for q in(-.075,.075)]
    pillow('mirror arm',(.040,.060,.016),(.725,s*.845,1.005),'gloss',.6);pillow('mirror shell',(.058,.092,.057),(.695,s*.955,1.048),'paint',.72,.06,-s*.10,30);pillow('mirror lower',(.052,.085,.028),(.692,s*.955,1.010),'gloss',.7,.05,-s*.1,26)
    pillow('mirror glass',(.012,.078,.044),(.637,s*.957,1.046),'reflector',.55,0,-s*.05);pillow('mirror lamp',(.006,.055,.0055),(.752,s*.972,1.030),'left' if s>0 else 'right',.6,0,-s*.25)
Y=np.linspace(-.575,.575,60);arc=1-(abs(Y)/.575)**2.6;h=[project(tree,(-1.50+.0*y,y,2),down)[0] for y in Y];P=np.stack([-1.50-.05*arc,Y,[v.z+.001 for v in h]],1)
sec=[(.075,-.004),(.03,.0045),(-.04,.0045),(-.12,-.001),(-.165,-.012),(-.172,-.019),(-.166,-.026),(-.10,-.036),(.0,-.085),(.075,-.075)];sweep('spoiler',P,np.tile([0,0,1.],(60,1)),sec,'paint',sharp=50)
for s in(1,-1):pillow('spoiler end',(.105,.008,.030),(-1.560,s*.578,float(P[0,2])-.030),'gloss',.5,-.10)
k=slice(17,-17);sweep('high brake lamp',P[k]+[-.1712,0,-.0195],np.tile([-1.,0,0],(60-34,1)),bead(.010,.003),'tail')
fin=[(-1.115,0),(-1.14,.018),(-1.18,.037),(-1.225,.050),(-1.250,.050),(-1.255,.036),(-1.262,0)];zf=project(tree,(-1.18,0,3),down)[0].z-.006;V=[];n=len(fin)
for sgn in(1,-1):V+=[(x,sgn*(.021*(1-(z/.066)**1.3)+.0022),zf+z) for x,z in fin]
o=mesh('shark fin',V,[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n)],'gloss');b=bmesh.new();b.from_mesh(o.data);bmesh.ops.recalc_face_normals(b,faces=b.faces);b.to_mesh(o.data);b.free();bevel(o,.006,3,25);sharpen(o,40)
wiper(tree,(.47,1.040),(.30,1.135),.26,.62);wiper(tree,(-.20,1.055),(-.36,1.135),.30,.50)
tube('rear wiper',[(-1.795,.0,1.10),(-1.80,-.02,1.115),(-1.79,-.26,1.150)],.006,'trim',8);cylinder('rear wiper hub',.018,.02,(-1.795,0,1.10),'trim','X',18)
cabin(c,.12,-.70,.70,'cloth',.29,.93)

# ---- wheel: five double spokes, machined face over gloss sides ----
tyre(R,.205,.218)
lathe('rim',[(.205,-.085),(.226,-.098),(.228,-.09),(.206,-.075),(.198,0),(.200,.070),(.207,.082),(.215,.094),(.224,.0995),(.2295,.0985),(.230,.092)],(0,0,0),'alloy','Y',72,True)
lathe('rim well',[(.1985,-.08),(.1975,.07)],(0,0,0),'gloss','Y',56,True)
deg=math.pi/180;pol=lambda pts,o,rad:rounded([(r*math.cos((a+o)*deg),r*math.sin((a+o)*deg)) for r,a in pts],rad);H=[]
for i in range(5):
    o=72*i+90;H.append(inside(pol([(.088,23),(.150,15.5),(.196,14.5),(.199,25),(.200,36),(.199,47),(.196,57.5),(.150,56.5),(.088,49),(.083,36)],o,[.010,.05,.008,0,0,0,.008,.05,.010,.02])));H.append(inside(pol([(.106,-2.6),(.194,-6.4),(.197,0),(.194,6.4),(.106,2.6)],o,[.003,.006,0,.006,.003])))
disc(.040,.2035,lambda r,a:.060+.026*np.clip((r-.05)/.15,0,1)**1.6-.010*np.exp(-((r-.055)/.022)**2),lambda V:np.min([h(V) for h in H],0),.034,'alloy','gloss',22,190,.0018)
lathe('centre cap',[(.044,.052),(.043,.060),(.036,.0635),(.031,.062),(0,.063)],(0,0,0),'gloss','Y',40,True);lathe('cap ring',[(.036,.0630),(.034,.0650),(.031,.0630)],(0,0,0),'alloy','Y',40,True);bolts(5,.056,.049,.0075,'iron',18*deg)
lathe('brake disc',[(.05,.022),(.142,.022),(.146,.018),(.146,-.004),(.05,-.004)],(0,0,0),'steel','Y',56,True);box('caliper',(.10,.06,.075),(-.10,.012,.085),'iron',.014,wheel=True);cylinder('hub',.05,.06,(0,.02,0),'iron','Y',32,wheel=True)
wheels=[dict(x=FRONT,y=s*.752,r=R,w=1,steer=True) for s in(1,-1)]+[dict(x=REAR,y=s*.757,r=R,w=1,steer=False) for s in(1,-1)]
finish('marea','Marea',wheels,(2.075,-1.97,.87,1.47),colors=('#c3c7ca','#f1f2f1','#15171a','#7c1118','#1d4a86','#4b5055'))
