"""Paint the two plant layers of the texture array: python GS-Drive/land/plant_textures.py [sprigs] [crops]

Every plant is built leaf by leaf, back to front: each leaf has its own fold, veins and tone and drops a soft shadow on
what lies behind it. plant_cells.py says where each one goes.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'town'))
from plant_cells import CELLS,LEAVES
from textures import np,N,noise,step,save
S=3                                  # supersampling
UP=-np.pi/2
LIGHT=np.array((-.45,-.89))          # falls on the picture from above, so tips are lit
GRAIN=noise(40,90,4).astype(np.float32);PATCH=noise(9,91,4).astype(np.float32)
C=lambda *c:np.array(c,np.float32)/255

class Cell:
    """One plant's canvas: premultiplied colour, coverage and height. Coordinates are final pixels, y down."""
    def __init__(s,w,h):s.w,s.h=w,h;s.c=np.zeros((h*S,w*S,3),np.float32);s.a=np.zeros((h*S,w*S),np.float32);s.z=np.zeros((h*S,w*S),np.float32);s.jobs=[]
    def window(s,x,y,m,dx=0,dy=0):
        """Pixels within m of the line from x,y to x+dx,y+dy, and their offsets from x,y."""
        a,b,c,d=int(max(0,(x+min(0,dx)-m)*S)),int(min(s.w*S,(x+max(0,dx)+m)*S)),int(max(0,(y+min(0,dy)-m)*S)),int(min(s.h*S,(y+max(0,dy)+m)*S))
        if b<=a or d<=c:return None
        return np.s_[c:d,a:b],(np.arange(a,b,dtype=np.float32)[None]+.5)/S-x,(np.arange(c,d,dtype=np.float32)[:,None]+.5)/S-y
    def lay(s,at,m,col,z,shade=None):
        if shade is not None:s.c[at]*=(1-shade)[...,None]
        s.c[at]=s.c[at]*(1-m)[...,None]+col*m[...,None];s.a[at]=s.a[at]+m-s.a[at]*m;s.z[at]=s.z[at]*(1-m)+z*m
    def later(s,depth,fn,*a,**k):s.jobs.append((depth,len(s.jobs),fn,a,k))
    def paint(s):
        """Run the queued strokes back to front; deeper ones are darker."""
        for d,_,fn,a,k in sorted(s.jobs,key=lambda j:j[:2]):fn(*a,deep=d,**k)
        s.jobs=[];return s
    def leaf(s,x,y,ang,l,w,shape,col,deep=1,roll=0.,bend=0.,fold=.5,veins=7,rib=1.35,gloss=0.,soft=.5):
        """One leaf from its foot at x,y. shape(u) = half width 0..1 along the blade; roll narrows it as if turned away."""
        ca,sa=np.cos(ang),np.sin(ang);q=s.window(x,y,w+3+abs(bend)*l,ca*l,sa*l)
        if q is None:return
        at,X,Y=q;u=(X*ca+Y*sa)/l;v=Y*ca-X*sa-bend*l*np.clip(u,0,1.1)**2;w=w*max(.28,abs(np.cos(roll)))
        inside=(u>0)&(u<1);half=w*shape(np.clip(u,0,1));e=np.where(inside,half-abs(v),-np.hypot(np.maximum(-u,u-1)*l,np.maximum(0,abs(v)-half)));m=np.clip(e*S*.8+.5,0,1)
        near=np.clip(1+e/(2.5+w*.35),0,1)**2*soft*(1-m)                                           # soft shadow round the leaf
        side=np.tanh(v*2.5);across=-sa*LIGHT[0]+ca*LIGHT[1];along=ca*LIGHT[0]+sa*LIGHT[1]
        lit=.90+fold*.30*side*across*np.cos(roll)+.26*(u-.35)*along+.10*np.sin(roll);vein=np.cos(2*np.pi*(u*veins-abs(v)/max(w,1)*1.2));lit=lit+.035*vein*np.clip(abs(v)/2,0,1)
        g=GRAIN[at[0].start%N:,at[1].start%N:][:X.shape[1]and Y.shape[0],:X.shape[1]];lit=lit+.22*(np.resize(g,lit.shape)-.5)
        c=col*lit[...,None];mid=np.exp(-(v/(.35+.03*w))**2)*np.clip(1.15-u,0,1);c=c+(col*rib+.05-c)*(mid*.75)[...,None];c=c+gloss*np.clip(side*across*2.2,0,1)[...,None]*np.array((.9,1,1),np.float32)*.5
        s.lay(at,m,np.clip(c*(.30+.70*deep),0,1),deep+.12*np.clip(e/max(w,1),0,1)-.05*mid,near)
    def stick(s,x0,y0,x1,y1,r0,r1,col,deep=1,beads=0,soft=.35):
        """A rounded twig segment; beads give the scaly cords of a cypress."""
        l=max(1e-3,np.hypot(x1-x0,y1-y0));q=s.window(x0,y0,r0+2.5,x1-x0,y1-y0)
        if q is None:return
        at,X,Y=q;ca,sa=(x1-x0)/l,(y1-y0)/l;u=np.clip((X*ca+Y*sa)/l,0,1);dx,dy=X-u*(x1-x0),Y-u*(y1-y0);d=np.hypot(dx,dy);r=r0+(r1-r0)*u
        if beads:r=r*(1+.22*np.cos(u*l*beads))
        m=np.clip((r-d)*S*.9+.5,0,1);t=np.clip((dx*LIGHT[0]+dy*LIGHT[1])/r,-1,1);lit=.80+.34*t
        if beads:lit=lit+.16*np.cos(u*l*beads+1)
        s.lay(at,m,np.clip(col*lit[...,None]*(.30+.70*deep),0,1),deep+.1*np.sqrt(np.clip(1-(d/r)**2,0,1)),np.clip(1-(d-r)/2.2,0,1)**2*soft*(1-m))
    def ball(s,x,y,r,col,deep=1,bloom=0.):
        q=s.window(x,y,r+3)
        if q is None:return
        at,X,Y=q;d=np.hypot(X,Y);m=np.clip((r-d)*S+.5,0,1);t=(X*LIGHT[0]+Y*LIGHT[1])/r;z=np.sqrt(np.clip(1-(d/r)**2,0,1));lit=.5+.4*z+.3*t;c=col*lit[...,None]+bloom*(np.clip(t+.35,0,1)**1.5)[...,None]*np.array((.42,.46,.60),np.float32)
        s.lay(at,m,np.clip(c*(.35+.65*deep),0,1),deep+.2*z,np.clip(1-(d-r)/3,0,1)**2*.5*(1-m))
    def done(s):
        """Back to final size: straight colour, coverage, height."""
        f=lambda a:a.reshape(s.h,S,s.w,S,-1).mean((1,3));a=f(s.a);return np.concatenate([f(s.c)/np.maximum(a,1e-4),a,f(s.z)],2)

# ---- blade outlines: half width along the leaf ----
def oval(k=.8,p=1.):return lambda u:np.sin(np.pi*u**k)**p
def toothed(k,teeth,depth):return lambda u:np.sin(np.pi*u**k)**.9*(1-depth*((u*teeth)%1))
def lobed(n,phase):return lambda u:np.sin(np.pi*np.clip(u,0,1)**1.55)**.62*(.77+.23*np.cos(2*np.pi*(u*n+phase)))+.018   # widest near the tip, round lobes
def path(r,x,y,ang,l,curl,n=8,wander=.05):
    """A twig's course as n+1 points with headings."""
    P=[(x,y,ang)]
    for i in range(n):ang+=curl/n+r.normal(0,wander);x+=np.cos(ang)*l/n;y+=np.sin(ang)*l/n;P.append((x,y,ang))
    return np.array(P)
def draw(s,P,r0,r1,col,deep,**k):
    n=len(P)-1
    for i in range(n):
        if not(3<P[i+1,0]<s.w-3 and 3<P[i+1,1]):break
        s.later(deep+.004*i/n,s.stick,*P[i,:2],*P[i+1,:2],r0+(r1-r0)*i/n,r0+(r1-r0)*(i+1)/n,col,**k)
def on(P,t):
    i=min(len(P)-2,int(t*(len(P)-1)));f=t*(len(P)-1)-i;return P[i]+(P[i+1]-P[i])*f
fits=lambda s,x,y,a,l,m=5:m<x+np.cos(a)*l<s.w-m and m<y+np.sin(a)*l<s.h-m
def tone(r,cols,var=.13):
    c=cols[r.integers(len(cols))]*(1+r.normal(0,var));return np.clip(c*(1+r.normal(0,.022,3)),0,1).astype(np.float32)

def bough(r,s,leaf,cols,wood,spread,reach,sides=11,gap=13,trunk=330,sub=(2,4),open_=(.55,1.15)):
    """A leafy branch: a wandering stem, side twigs left and right, short shoots on those, leaves along every shoot."""
    main=path(r,s.w/2,s.h-2,UP+r.normal(0,.06),trunk,r.normal(0,.25),12,.06);draw(s,main,4.2,1.6,wood,.42);shoots=[(main[7:],.75)]
    for i in range(sides):
        t=.10+.88*i/(sides-1)+r.normal(0,.02);p=on(main,min(.999,max(.03,t)));sd=1 if i%2 else -1;l=reach*(1-.50*t**1.5)*r.uniform(.80,1.12);d=r.uniform(.28,.95)
        a=p[2]+sd*r.uniform(*spread);P=path(r,p[0],p[1],a,l,-sd*r.uniform(.1,.75),9,.07);draw(s,P,2.3,1.,wood,d*.8);shoots.append((P,d))
        for j in range(r.integers(*sub)):
            q=on(P,r.uniform(.3,.85));k=1 if j%2 else -1;e=float(np.clip(d+r.normal(0,.13),.15,1));Q=path(r,q[0],q[1],q[2]+k*r.uniform(.45,.9),l*r.uniform(.30,.5),-k*.3,6,.08);draw(s,Q,1.5,.9,wood,e*.8);shoots.append((Q,e))
    for P,d in shoots:
        n=max(3,int(np.hypot(*(P[-1,:2]-P[0,:2]))/gap));hue=1+r.normal(0,.03,3)+r.normal(0,.05)
        for i in range(n+4):
            t=min(.999,.16+.84*i/n);p=on(P,t);k=(1 if i%2 else -1)*(1 if i<n else r.choice((-.4,.5,1)));a=p[2]+k*r.uniform(*open_);out=np.hypot(p[0]-s.w/2,p[1]-s.h)/s.h
            leaf(p[0],p[1],a,np.array([(c*hue)*min(1.12,.72+.42*out) for c in cols]),float(np.clip(d+r.normal(0,.10)+.12*t,.05,1.08)))
    return s.paint()

def oak():
    r=np.random.default_rng(101);s=Cell(512,512);cols=[C(108,126,66),C(96,116,60),C(126,138,74),C(86,104,54),C(138,142,80)]
    def leaf(x,y,a,cols,d):
        l=r.uniform(36,58)
        if fits(s,x,y,a,l):s.later(d,s.leaf,x,y,a,l,l*r.uniform(.30,.37),lobed(r.uniform(2.6,3.4),r.uniform(-.1,.25)),tone(r,cols),roll=r.normal(0,.6),bend=r.normal(0,.12),fold=r.uniform(.2,.9),veins=4,gloss=r.uniform(0,.10))
    return bough(r,s,leaf,cols,C(120,100,78),(.55,1.1),262,12,11.5)
def olive():
    r=np.random.default_rng(102);s=Cell(512,512);cols=[C(112,126,90),C(100,116,80),C(126,140,102),C(168,180,152),C(92,108,72),C(184,194,170)]
    def leaf(x,y,a,cols,d):
        l=r.uniform(38,60)
        if fits(s,x,y,a,l):s.later(d,s.leaf,x,y,a,l,l*r.uniform(.066,.092),oval(.85,.8),tone(r,cols,.10),roll=r.normal(0,.5),bend=r.normal(0,.12),fold=r.uniform(.2,.7),veins=0,rib=1.25,gloss=r.uniform(0,.12),soft=.42)
    return bough(r,s,leaf,cols,C(150,142,124),(.35,1.05),270,15,6.6,360,(3,6),(.35,.85))
def broad():
    r=np.random.default_rng(103);s=Cell(512,512);cols=[C(102,126,62),C(90,114,54),C(120,140,70),C(82,104,54),C(134,146,76),C(108,122,70)]
    def leaf(x,y,a,cols,d):
        l=r.uniform(32,54)
        if fits(s,x,y,a,l):s.later(d,s.leaf,x,y,a,l,l*r.uniform(.25,.33),toothed(r.uniform(.68,.8),12,.10),tone(r,cols),roll=r.normal(0,.65),bend=r.normal(0,.13),fold=r.uniform(.2,.9),veins=8,gloss=r.uniform(0,.12))
    return bough(r,s,leaf,cols,C(112,98,82),(.45,1.1),268,13,11)
def cypress():
    """Feathery upright spray: cords of scale leaves branching three times, all sweeping up."""
    r=np.random.default_rng(104);s=Cell(256,512);cols=[C(94,116,66),C(80,104,58),C(110,130,72),C(70,92,52)];main=path(r,128,511,UP,482,.05,14,.03);draw(s,main,3.2,1.2,C(104,92,62),.4)
    def cord(x,y,a,l,rad,d,c):
        if fits(s,x,y,a,l,4):P=path(r,x,y,a,l,(UP-a)*.45,3,.05);draw(s,P,rad,rad*.72,c,d,beads=1.5,soft=.3);return P
    for i in range(46):
        t=.02+.96*i/45;p=on(main,min(.999,t));sd=1 if i%2 else -1;d=r.uniform(.25,1);l=(178*(1-t)**.62+34)*r.uniform(.62,1.12)*min(1,.6+t*2);a=UP+sd*r.uniform(.42,.86);P=path(r,p[0],p[1],a,l,-sd*.62,7,.05);hue=tone(r,cols,.10);draw(s,P,1.9,1.2,hue*.9,d*.8,beads=1.5)
        for j in range(int(l/5.2)):
            u=.10+.90*j/(l/5.2);q=on(P,min(.999,u));k=1 if j%2 else -1;e=float(np.clip(d+r.normal(0,.1)+.12*u,.1,1.05));Q=cord(q[0],q[1],q[2]+k*r.uniform(.35,.7),(8+17*np.sin(np.pi*min(1,u*.75+.2)))*r.uniform(.7,1.25),1.55,e,hue*r.uniform(.85,1.2)*(1+.22*u))
            if Q is not None:
                for v in(.35,.7):w=on(Q,v);k=-k;cord(w[0],w[1],w[2]+k*r.uniform(.4,.7),r.uniform(6,12),1.3,min(1.08,e+.05),hue*r.uniform(1.0,1.38))
    return s.paint()
def pine():
    """Umbrella pine: bare twigs that end in upward brushes of long needles."""
    r=np.random.default_rng(105);s=Cell(256,512);cols=[C(120,146,76),C(104,132,66),C(136,158,86),C(92,118,60)];wood=C(142,112,84);main=path(r,128,511,UP,430,r.uniform(-.1,.1),10,.04);draw(s,main,3.4,1.6,wood,.45);ends=[(*main[-1],.95)]
    for i in range(21):
        t=.10+.88*i/20;p=on(main,min(.99,t));sd=1 if i%2 else -1;l=(118-44*t)*r.uniform(.45,1.1);P=path(r,p[0],p[1],p[2]+sd*r.uniform(.6,1.1),l,-sd*.7,6,.06);d=r.uniform(.3,1);draw(s,P,1.9,1.4,wood,d*.75);ends.append((*P[-1],d));q=on(P,.55);ends.append((q[0],q[1],q[2]+sd*.3,d*.8))
    for x,y,a,d in ends:
        hue=tone(r,cols,.08)
        for k in range(74):
            back=r.random()**1.5*24;b=a+r.normal(0,.62)*(1.1-back/60);l=r.uniform(34,56)*(1-.25*abs(b-a)/1.5);u,v=x-np.cos(a)*back,y-np.sin(a)*back
            if fits(s,u,v,b,l,3):P=path(r,u,v,b,l,r.normal(0,.12)+(UP-b)*.12,2,.01);e=float(np.clip(d+r.normal(0,.13),.05,1.08));c=hue*r.uniform(.75,1.28);[s.later(e,s.stick,*P[i,:2],*P[i+1,:2],(1.05,.95)[i],(.95,.6)[i],c*(.86,1.12)[i],soft=.22) for i in(0,1)]
    return s.paint()

def palmate(s,x,y,ang,R,col,deep=1,fold=.5,seed=0):
    """A vine leaf: five toothed lobes round the stalk, veins running to their tips."""
    q=s.window(x,y,R*1.12+3)
    if q is None:return
    at,X,Y=q;j=np.random.default_rng(seed);sq=j.uniform(.6,1.);ca,sa=np.cos(ang),np.sin(ang);U=X*ca+Y*sa+R*.18;V=(Y*ca-X*sa)/sq;th=np.arctan2(V,U);rho=np.hypot(U,V);edge=np.zeros_like(rho);rib=edge.copy();lobe=edge.copy()
    for k,(t,g) in enumerate(((0,1.),(.98,.86),(-.98,.86),(2.0,.62),(-2.0,.62))):
        t+=j.normal(0,.05);d=(th-t+np.pi)%(2*np.pi)-np.pi;b=g*np.clip(1-.40*(abs(d)/.49)**1.25,0,1);edge=np.maximum(edge,b);line=np.exp(-(rho*np.sin(d)/(.55+.010*R))**2)*(np.cos(d)>0)*np.clip(1.05-rho/R/g,0,1);rib=np.maximum(rib,line)
        lobe=np.where(b>=edge-1e-6,np.clip(d/.5,-1,1),lobe)
    edge=np.where(abs(th)>2.55,edge*np.clip((np.pi+.12-abs(th))/.7,.12,1),edge)*(1-.10*((abs(th)*6.5)%1));e=(edge*R*.92-rho);m=np.clip(e*S*.7+.5,0,1);near=np.clip(1+e/6,0,1)**2*.5*(1-m)
    side=np.tanh(V*.4);across=-sa*LIGHT[0]+ca*LIGHT[1];along=ca*LIGHT[0]+sa*LIGHT[1];lit=.90+fold*.26*side*across+.24*(U/R-.3)*along+.05*np.cos(lobe*np.pi)+.03*np.cos(rho/R*26+abs(lobe)*5)
    g=PATCH[at[0].start%700:,at[1].start%700:][:lit.shape[0],:lit.shape[1]];g=np.resize(g,lit.shape);c=col*lit[...,None];c=c*(1+(g-.5)[...,None]*np.array((.7,.3,.1),np.float32));c=c+(col*1.32+.06-c)*(rib*.7)[...,None]
    s.lay(at,m,np.clip(c*(.30+.70*deep),0,1),deep+.1*np.clip(e/R*3,0,1)-.04*rib,near)
def grapes(r,s,x,y,l,d,cols):
    n=int(l*.92);P=[]
    for k in range(n):t=(k+.5)/n;w=l*.30*np.sin(np.pi*min(1,(.16+.84*t))**.75)**.8*(1.08-.55*t);a=r.uniform(-1,1);P.append((x+a*w,y+t*l*.92+r.normal(0,1.5),r.random()*.5+.5*(1-abs(a))))
    for px,py,q in P:s.later(d+.10*q,s.ball,px,py,r.uniform(5.6,7.4),tone(r,cols,.12),bloom=r.uniform(.25,.75))
def vine():
    r=np.random.default_rng(106);s=Cell(512,512);cols=[C(112,140,50),C(94,126,44),C(132,152,60),C(150,152,62),C(80,110,42)];wood=C(140,112,70)
    for i in range(9):                                                                             # shoots stand in the upper part
        P=path(r,46+i*52+r.normal(0,8),338,UP+r.normal(0,.16),292*r.uniform(.72,1.02),r.normal(0,.25),10,.06);d=r.uniform(.3,.9);draw(s,P,2.4,1.1,wood,d*.7)
        for j in range(24):
            p=on(P,min(.99,.01+j/24));k=1 if j%2 else -1;a=p[2]+k*r.uniform(.6,1.4);l=r.uniform(12,30);x,y=p[0]+np.cos(a)*l,p[1]+np.sin(a)*l;R=r.uniform(34,56)*(1-.42*j/24);e=float(np.clip(d+r.normal(0,.2),.05,1.05))
            if R*.95<x<512-R*.95 and R*.95<y<333-R*.7:s.later(e*.8,s.stick,*p[:2],x,y,1.2,1.,C(150,140,70));s.later(e,palmate,s,x,y,a*.45+(np.pi/2)*.55*r.choice((.6,1))+r.normal(0,.4),R,tone(r,cols),fold=r.uniform(.2,1),seed=int(r.integers(1e6)))
    for i,(x,l) in enumerate(((88,118),(196,142),(322,128),(428,136))):s.later(.45,s.stick,x,318,x,354,1.8,1.5,wood);grapes(r,s,x,350+r.uniform(-12,4),l,.55+.1*(i%2),[C(66,48,84),C(82,56,96),C(54,42,74),C(92,62,88)])
    for i in range(20):x=r.uniform(40,472);R=r.uniform(26,44);s.later(float(r.uniform(.4,1)),palmate,s,x,r.uniform(334,376),np.pi/2+r.normal(0,.7),R,tone(r,cols),fold=r.uniform(.2,1),seed=int(r.integers(1e6)))
    return s.paint()

GOLD=[C(250,190,24),C(244,176,16),C(252,204,44),C(236,160,14)]
def head(r,s,x,y,R,deep=1.,squash=1.,ripe=.4,back=False):
    """A sunflower face of radius R, or its green back."""
    n=max(14,int(R*.20)+14)
    for ring in(0,1):
        for i in range(n):a=(i+ring*.5)*2*np.pi/n+r.normal(0,.07);l=R*r.uniform(.60,.70);p=.40*R;s.leaf(x+np.cos(a)*p*squash,y+np.sin(a)*p,np.arctan2(np.sin(a),np.cos(a)*squash)+r.normal(0,.08),l*r.uniform(.86,1)*np.hypot(np.cos(a)*squash,np.sin(a)),R*.115,oval(.72,.8),tone(r,GOLD,.07)*(.80 if back else 1),deep*(.62+.3*ring),fold=.5,veins=0,rib=.86,bend=r.normal(0,.1),soft=.35)
    if back:
        for ring,k in((0,.70),(1,.56)):
            for i in range(15):a=(i+ring*.5)*2*np.pi/15+r.normal(0,.08);s.leaf(x+np.cos(a)*R*.2,y+np.sin(a)*R*.2,a,R*k*.72,R*.13,oval(.55,.9),tone(r,[C(116,140,62),C(98,124,54)],.08),deep*(.7+.25*ring),fold=.4,veins=0)
        s.ball(x,y,R*.36,C(140,156,84),deep);s.stick(x,y,x+R*.03,y+R*.55,R*.075,R*.07,C(138,152,80),deep);return
    q=s.window(x,y,R*.6)
    if q is None:return
    at,X,Y=q;X=X/squash;d=np.hypot(X,Y)/(R*.50);m=np.clip((1-d)*R*.5*S*.6+.5,0,1);th=np.arctan2(Y,X);k=d*d*300;w=np.cos(th*21+np.sqrt(k)*5.2)*np.cos(th*34-np.sqrt(k)*6.6)   # crossing spirals of florets
    c=C(70,42,22)+(C(156,96,28)-C(70,42,22))*step(.45,.86,d+.08*w)[...,None];c=c+(C(104,110,46)-c)*(step(.42,.1,d)*(1-ripe))[...,None];c=c*(.82+.34*w)[...,None]*(1.05-.25*d+.1*(X*LIGHT[0]+Y*LIGHT[1])/(R*.5))[...,None]
    s.lay(at,m,np.clip(c*deep,0,1),deep+.35*np.sqrt(np.clip(1-d*d,0,1))+.06*w,np.clip(1-(d-1)*2.6,0,1)**2*.5*(1-m))
HEART=lambda u:np.sin(np.pi*u**.52)**.85*(1-.05*((u*11)%1))
def sunleaf(r,s,x,y,a,l,d,cols):s.later(d,s.leaf,x,y,a,l,l*r.uniform(.36,.44),HEART,tone(r,cols,.10),roll=r.normal(0,.55),bend=r.normal(0,.12),fold=r.uniform(.3,1),veins=6)
SUN=[C(112,138,52),C(98,126,48),C(128,150,62),C(88,112,44)]
def stalk():
    """Leaves on long stalks, clear of each other so a model can cut single ones."""
    r=np.random.default_rng(107);s=Cell(256,512);P=path(r,128,511,UP,500,0,12,.006);draw(s,P,5,3.6,C(138,156,78),.8)
    for x,y,a,l in LEAVES:
        a=np.radians(a);k=-1 if x<128 else 1;Q=np.array([(128,y+10),(128+k*16,y-1),(x+4*np.cos(a),y+4*np.sin(a))]);draw(s,Q,2.4,1.7,C(142,156,82),.9)
        s.leaf(x,y,a,l,l*.44,HEART,tone(r,SUN,.08),r.uniform(.85,1),bend=r.normal(0,.05),fold=r.uniform(.3,.8),veins=6)
    return s.paint()
def row():
    """What a field looks like from the road: stalks, a wall of leaves and faces above."""
    r=np.random.default_rng(108);s=Cell(256,512);tops=[(50,74),(130,54),(208,78),(88,132),(172,140)]
    for i,(x,y) in enumerate(tops):
        d=1. if i<3 else .8;P=path(r,x,511,UP,512-y,0,8,.012);draw(s,P,3,2.2,C(138,156,78),.4*d)
        for j in range(12):
            t=.18+.74*j/11;p=on(P,t);k=1 if j%2 else -1;a=UP+k*r.uniform(1.0,2.0);l=r.uniform(42,66)
            if fits(s,*p[:2],a,l,4):sunleaf(r,s,*p[:2],a,l,float(np.clip(d*(.62+.42*t)+r.normal(0,.1),.2,1)),SUN)
    s.paint()
    for i in(3,4,0,1,2):head(r,s,*tops[i],46 if i<3 else 40,1. if i<3 else .86,r.uniform(.85,1),.6)
    return s
def flower(seed,squash,ripe,back=False):s=Cell(256,256);head(np.random.default_rng(seed),s,128,128,121,1.,squash,ripe,back);return s
flower_a=lambda:flower(109,1.,.25);flower_b=lambda:flower(110,.93,.85);flower_back=lambda:flower(111,1.,0,True)
def lavender():
    """A tuft: grey-green needles below, a fan of stalks with whorled purple spikes above."""
    r=np.random.default_rng(112);s=Cell(256,512);green=[C(134,144,112),C(116,128,94),C(150,158,128)];cols=[C(124,96,176),C(106,80,158),C(146,118,196),C(92,70,142)]
    for i in range(170):x=128+r.normal(0,42);a=UP+(x-128)/150+r.normal(0,.28);y=r.uniform(330,511);l=r.uniform(40,96);x+=(y-511)*.0;(8<x<248 and fits(s,x,y,a,l,4)) and s.later(float(r.uniform(.2,.75)),s.leaf,x,y,a,l,2.6,oval(.8,.7),tone(r,green,.1),veins=0,rib=1.1,bend=r.normal(0,.1),soft=.3)
    for i in range(46):
        x=128+r.uniform(-1,1)*60;a=UP+(x-128)/128*.42+r.normal(0,.06);l=r.uniform(300,492)*(1-.22*abs(x-128)/60);d=float(r.uniform(.4,1));P=path(r,x,505,a,l,r.normal(0,.08),8,.012)
        if not(10<P[-1,0]<246):continue
        draw(s,P,1.5,1.2,C(142,152,112),d*.8);z=r.uniform(76,118)/l;c=tone(r,cols,.08);m=int(z*l/7.5)
        for j in range(m):
            p=on(P,min(.999,1-z+z*j/m));w=5.6*np.sin(np.pi*(.18+.72*j/m))+1.8
            for k in(-1,-.35,.4,1):b=p[2]+k*.85;s.later(min(1.08,d+.05*(1-abs(k))),s.leaf,p[0],p[1],b,w*r.uniform(1.4,2.),2.8,oval(.9,.7),np.clip(c*r.uniform(.8,1.28),0,1),veins=0,rib=1.1,soft=.25)
    return s.paint()
def broom():
    """Rush-green switches of Spanish broom, the upper half hung with yellow pea flowers."""
    r=np.random.default_rng(113);s=Cell(256,512);cols=[C(98,126,58),C(84,112,50),C(116,140,70)];gold=[C(252,218,48),C(248,208,36),C(254,230,96),C(236,190,34)];tips=[]
    for i in range(30):
        a=UP+r.normal(0,.13);d=float(r.uniform(.3,1));P=path(r,128+r.normal(0,14),511,a,r.uniform(330,488),r.normal(0,.35),10,.025);draw(s,P,1.9,1.2,tone(r,cols,.1),d*.8);tips.append((P,d))
        for j in range(5):q=on(P,r.uniform(.3,.8));k=r.choice((-1,1));e=float(np.clip(d+r.normal(0,.12),.1,1));Q=path(r,q[0],q[1],q[2]+k*r.uniform(.2,.42),r.uniform(80,170),-k*.2,6,.03);draw(s,Q,1.5,1.15,tone(r,cols,.1),e*.8);tips.append((Q,e))
    for P,d in tips:
        for j in range(9 if len(P)>8 else 6):
            p=on(P,r.uniform(.60 if len(P)>8 else .25,.999));x,y=p[0]+r.normal(0,2.5),p[1]+r.normal(0,2.5)
            if not(12<x<244 and 12<y<340) or r.random()<(y/340)**2*.7:continue
            c=tone(r,gold,.06);a=p[2]+r.choice((-1,1))*r.uniform(.3,1.1);e=float(np.clip(d+r.normal(0,.12)+.1,.3,1.08))
            for b,l,w in((0,11,4.6),(.75,8,3.4),(-.75,8,3.4)):s.later(e,s.leaf,x,y,a+b,l*r.uniform(.8,1.15),w,oval(.62,.6),c*r.uniform(.86,1.1),veins=0,rib=.92,soft=.3)
    return s.paint()
def bark():
    """Deeply furrowed bark, light and neutral so every species can tint it. Models mirror it up the trunk, so it needs no seam."""
    cut=lambda f,s,st,o=5:noise(f,s,o,.55,st)[256:768,256:768];warp=(cut(5,120,(1,1))-.5)*60;y,x=np.mgrid[0:512,0:512].astype(float)
    g=noise(16,121,4,.5,(1,.28));a=abs(g[(y.astype(int)*1+256)%N,(x+warp+256).astype(int)%N]-.5)*2;b=abs(noise(30,122,4,.5,(1,.35))[(y+256).astype(int)%N,(x+warp*.7).astype(int)%N]-.5)*2
    h=np.clip(step(0,.22,a)*.75+.25*step(0,.3,b),0,1);fine=cut(90,123,(1,.6),3);big=cut(4,124,(1,1));c=np.array((.33,.28,.235))[None,None]*(1-h[...,None])+np.array((.74,.68,.605))[None,None]*h[...,None]
    c=c*(.74+.34*fine+.22*(big-.5))[...,None];c=c+(np.array((.60,.61,.52))-c)*(step(.56,.72,cut(9,125,(1,1)))*.45)[...,None];f=lambda v:v.reshape(256,2,256,2,-1).mean((1,3));return np.concatenate([f(c),np.ones((256,256,1)),f(h*.9+.2*fine)],2)

def bleed(c,a):
    """Fill the empty pixels with the colour of the leaves around them, coarse to fine, so shrunken copies keep clean edges."""
    if len(a)<=4:return (c*a[...,None]).sum((0,1))/max(a.sum(),1e-4)*np.ones_like(c)
    q=lambda v:v.reshape(len(v)//2,2,v.shape[1]//2,2,-1).mean((1,3));w=q(a[...,None]);low=bleed(q(c*a[...,None])/np.maximum(w,1e-4),np.clip(w[...,0]*2,0,1));up=low.repeat(2,0).repeat(2,1);up=(up+np.roll(up,1,0)+np.roll(up,1,1)+np.roll(up,(1,1),(0,1)))/4;k=np.clip(a*1.6,0,1)[...,None];return c*k+up*(1-k)
def coverage(a):
    """Share of a cell that survives the game's cut-off at each mip level."""
    out=[]
    for _ in range(6):out.append(round(float((a>.42).mean()),3));a=a.reshape(len(a)//2,2,a.shape[1]//2,2).mean((1,3))
    return out
def cell(k):q=globals()[k]();return q.done() if isinstance(q,Cell) else q
def layer(name,pool):
    c,al,z=np.zeros((N,N,3)),np.zeros((N,N)),np.zeros((N,N))
    for (k,(x,y,w,h)),q in zip(CELLS[name].items(),pool.map(cell,CELLS[name])):
        v=np.s_[y:y+h,x:x+w];al[v]=q[...,3];c[v]=q[...,:3]
        if min(w,h)==max(w,h):c[v]=bleed(q[...,:3],q[...,3])
        else:c[v]=np.concatenate([bleed(t,b) for t,b in((q[:w,:,:3],q[:w,:,3]),(q[w:,:,:3],q[w:,:,3]))])
        z[v]=q[...,4];print(' ',k,'coverage by mip',coverage(q[...,3]))
    save(name,c,z,np.where(al>.5,.74,.8) if name=='sprigs' else .76,.0045,al)
if __name__=='__main__':
    with ProcessPoolExecutor(6) as pool:
        for n in CELLS:
            if len(sys.argv)<2 or n in sys.argv[1:]:layer(n,pool)
