"""The town's asset library: about ninety street and façade models, each a small function.

Façade pieces: origin at the foot of the opening on the wall plane, +Y out of the wall, X along it.
Street pieces: origin on the ground, front towards +Y. Every function builds with carkit/kit helpers and may
return extra soups (pictures, leaf cards). build() yields {name: [detailed soup, distant soup]}.
"""
import random, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit import *
PI=math.pi
FINE=True   # False builds the distant version: square edges and half the segments
seg=lambda n:n if FINE or n<=4 else max(4,n//2)
def b(size,at,mat,r=.008):return box('b',size,at,mat,r if FINE else 0,1)
def c(r,h,at,mat,axis='Z',n=12,r2=None):return cylinder('c',r,h,at,mat,axis,seg(n),r2)
def l(profile,at,mat,axis='Z',n=14):return lathe('l',profile,at,mat,axis,n if n<=8 else seg(n))
def t(points,r,mat,n=6,closed=False):return tube('t',points,r,mat,n if FINE else 3,closed)
def e(size,at,mat,n=12):
    n=max(5,seg(n))
    m=bmesh.new();bmesh.ops.create_uvsphere(m,u_segments=n,v_segments=max(4,n*2//3),radius=.5);m.transform(Matrix.Translation(at)@Matrix.Diagonal((*size,1)));return from_bmesh('e',m,mat)
def sheet(rows,mat,thick=0):
    """Smooth grid from rows of points; thick makes it solid."""
    w=len(rows[0]);o=mesh('s',[p for r in rows for p in r],[(i*w+j,i*w+j+1,(i+1)*w+j+1,(i+1)*w+j) for i in range(len(rows)-1) for j in range(w-1)],mat)
    if thick:thicken(o,thick,0)
    return apply(o)
def slab(outline,y0,y1,mat):
    """Extrude an XZ outline (counter-clockwise seen from -Y) from y0 to y1."""
    n=len(outline);V=[(x,y0,z) for x,z in outline]+[(x,y1,z) for x,z in outline];o=mesh('p',V,[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)],mat,False)
    m=bmesh.new();m.from_mesh(o.data);bmesh.ops.recalc_face_normals(m,faces=m.faces);m.to_mesh(o.data);m.free();return o
arc=lambda cx,cz,r,a0,a1,n:[(cx+r*math.cos(a0+(a1-a0)*i/n),cz+r*math.sin(a0+(a1-a0)*i/n)) for i in range(n+1)]
rng=np.random.default_rng(7);R=random.Random(7)
def turned(at,yaw,made):
    """Rotate freshly made objects about Z and move them."""
    m=Matrix.Translation(at)@Matrix.Rotation(yaw,4,'Z')
    for o in made:o.matrix_world=m@o.matrix_world
def group(fn,at=(0,0,0),yaw=0):
    old=set(bpy.data.objects);x=fn();turned(at,yaw,[o for o in bpy.data.objects if o not in old]);bpy.context.view_layer.update();return x

# ---- windows, doors, balconies ----
def casement(w,h,y=-.17,mat='white',rows=3,z=0):
    b((w,.02,h),(0,y-.02,z+h/2),'window',0);f=.055
    for s in(-1,1):b((f,.05,h),(s*(w/2-f/2),y,z+h/2),mat,.006);b((.035,.05,h),(s*.022,y+.006,z+h/2),mat,.006)
    for q in(f/2,h-f/2):b((w,.05,f),(0,y,z+q),mat,.006)
    for i in range(1,rows):b((w,.03,.028),(0,y,z+h*i/rows),mat,0)
def surround(w,h,mat='stone',d=.045,f=.13,sill=True,z=0):
    for s in(-1,1):b((f,d+.02,h+f),(s*(w/2+f/2),d/2,z+(h+f)/2),mat,.008)
    b((w,d+.02,f),(0,d/2,z+h+f/2),mat,.008)
    if sill:b((w+.42,.2,.07),(0,.06,z-.035),mat,.014);b((w+.3,.12,.05),(0,.04,z-.09),mat,.01)
def window_plain():casement(1,1.6);surround(1,1.6)
def window_cornice():
    casement(1,1.6);surround(1,1.6);b((1.42,.16,.06),(0,.07,1.80),'stone',.012);b((1.54,.22,.05),(0,.1,1.855),'stone',.012)
    for s in(-1,1):b((.09,.12,.2),(s*.62,.06,1.67),'stone',.02)
def window_arch():
    casement(1,1.6,rows=4);a=arc(0,1.1,.5,0,PI,14);slab([(.66,0),(.66,1.78),(-.66,1.78),(-.66,0),(-.5,0),*a[::-1],(.5,0)],-.2,.05,'stone');b((.18,.12,.24),(0,.05,1.7),'stone',.02);b((1.5,.2,.07),(0,.06,-.035),'stone',.014)
def window_grille():
    b((.7,.02,.8),(0,-.18,.4),'window',0);surround(.7,.8,f=.1)
    for i in range(5):t([(-.28+i*.14,.03,.02),(-.28+i*.14,.03,.78)],.011,'iron',5)
    for q in(.2,.6):b((.72,.03,.022),(0,.03,q),'iron',0)
def shutter(x,w,h,y,yaw=0):
    def leaf():
        f=.055
        for s in(-1,1):b((f,.035,h),(s*(w/2-f/2),0,h/2),'tint wood',.004)
        for q in(f/2,h*.5,h-f/2):b((w-2*f,.035,f),(0,0,q),'tint wood',.004)
        if not FINE:b((w-.1,.012,h-.1),(0,0,h/2),'tint',0);return
        n=int((h-.2)/.062);V,F=[],[]
        for i in range(n):
            z=.075+i*(h-.15)/n;q=len(V);W=w/2-f;V+=[(-W,.014,z),(W,.014,z),(W,-.016,z+.05),(-W,-.016,z+.05),(-W,.006,z-.004),(W,.006,z-.004)];F+=[(q,q+3,q+2,q+1),(q,q+1,q+5,q+4)]
        mesh('slats',V,F,'tint',False);b((w-.1,.004,h-.1),(0,-.018,h/2),'shade',0)
        b((.03,.05,.012),(w/2-.02,0,h*.15),'iron',0);b((.03,.05,.012),(w/2-.02,0,h*.85),'iron',0)
    group(leaf,(x,y,0),yaw)
def shutters_open():[shutter(s*.78,.5,1.6,.075,s*.05) for s in(-1,1)]
def shutters_closed():[shutter(s*.25,.49,1.6,-.05) for s in(-1,1)]
def shutters_ajar():shutter(-.62,.5,1.6,.24,1.15);shutter(.62,.5,1.6,.2,-.75)
def shutters_tall():[shutter(s*.78,.5,2.3,.075) for s in(-1,1)]
def railing(w,d,h=1.,curl=True):
    P=[(-w/2,.02,0),(-w/2,d,0),(w/2,d,0),(w/2,.02,0)]
    for z,r in((h,.018),(.09,.011),(h-.13,.011)):t([(x,y,z) for x,y,_ in P],r,'iron',6)
    def bars(p,q,n):
        for i in range(n+1):
            x,y=(p[k]+(q[k]-p[k])*i/n for k in(0,1));t([(x,y,.09),(x,y,h-.13)],.008,'iron',4)
            if curl and i%2 and i<n:e((.035,.035,.09),(x,y,h*.48),'iron',6)
    bars(P[0],P[1],max(2,round(d/.13)));bars(P[1],P[2],round(w/.125));bars(P[2],P[3],max(2,round(d/.13)))
def corbel(x,d=.6):slab([(0,0),(0,-.42),(.1,-.38),(.16,-.24),(d*.75,-.1),(d*.85,0)],-.07,.07,'stone').matrix_world=Matrix.Translation((x,0,-.12))@Matrix.Rotation(PI/2,4,'Z')
def balcony_iron():casement(1,2.3,rows=4);surround(1,2.3,sill=False);b((2.1,.78,.1),(0,.39,-.06),'stone',.02);[corbel(s*.75) for s in(-1,1)];railing(2,.74)
def balcony_long():
    casement(1,2.3,rows=4);surround(1,2.3,sill=False);b((3.5,.9,.1),(0,.45,-.06),'stone',.02);[corbel(x,.75) for x in(-1.5,-.5,.5,1.5)];railing(3.4,.86,curl=False);x=[]
    for s in(-1.25,1.3):l([(0,0),(.11,0),(.15,.26),(.17,.27),(.17,.3),(0,.29)],(s,.5,0),'terracotta',n=10);x.append(foliage(rng.normal(0,.13,(12,3))+[s,.5,.5],.34,1,rng))
    return x
def balustrade_run(w,y,h=.86,n=None):
    n=n or round(w/.21);b((w+.1,.2,.09),(0,y,h),'stone',.02);b((w+.1,.2,.08),(0,y,.04),'stone',.015)
    for i in range(n):l([(.05,.08),(.055,.12),(.035,.17),(.07,.32),(.065,.42),(.03,.62),(.032,.68),(.055,.74),(.05,h-.04)],(-w/2+(i+.5)*w/n,y,0),'stone',n=8)
def balcony_stone():
    casement(1,2.3,rows=4);surround(1,2.3,sill=False);b((2.6,.95,.14),(0,.47,-.08),'stone',.03);[corbel(x,.8) for x in(-1,1)];balustrade_run(2.2,.84)
    for s in(-1,1):
        b((.2,.2,.95),(s*1.17,.84,.47),'stone',.015)
        for y in(.2,.42,.63):l([(.05,.08),(.035,.17),(.07,.32),(.03,.62),(.05,.82)],(s*1.17,y,0),'stone',n=7)
        b((.18,.85,.09),(s*1.17,.42,.86),'stone',.015)
def juliet():casement(1,2.3,rows=4);surround(1,2.3);railing(1.12,.12,.95)
def flowerbox():
    b((.95,.2,.17),(0,.17,-.02),'terracotta',.012);t([(-.52,.02,-.1),(-.52,.3,-.1),(.52,.3,-.1),(.52,.02,-.1)],.009,'iron',4);t([(-.52,.02,.1),(-.52,.3,.1),(.52,.3,.1),(.52,.02,.1)],.009,'iron',4)
    return foliage(np.c_[rng.uniform(-.44,.44,16),rng.uniform(.08,.34,16),rng.uniform(.04,.25,16)],.27,1,rng),foliage(np.c_[rng.uniform(-.46,.46,14),rng.uniform(.14,.38,14),rng.uniform(.06,.3,14)],.2,3,rng,colour=(1,.55,.45))
def door_leaves(w,h,mat='tint wood',y=-.16,panels=((.12,.34),(.4,.62),(.68,.95))):
    b((w,.05,h),(0,y,h/2),mat,0)
    for s in(-1,1):
        for p,q in panels:b((w/2-.16,.035,h*(q-p)),(s*w/4,y+.035,h*(p+q)/2),mat,.014)
    b((.045,.04,h),(0,y+.035,h/2),mat,.008);e((.07,.07,.07),(.1,y+.08,1.05),'brass',8)
def door_house():door_leaves(1.1,2.1);b((1.1,.02,.3),(0,-.17,2.27),'window',0);b((1.1,.07,.05),(0,-.15,2.1),'tint wood',.006);surround(1.1,2.4,sill=False);b((1.6,.36,.14),(0,.12,-.03),'stone',.02);b((.12,.02,.2),(.75,.01,1.35),'brass',.005)
def door_plain():b((1.1,.05,2.4),(0,-.15,1.2),'tint wood',0);[b((1,.03,.09),(0,-.115,z),'iron',.004) for z in(.4,1.9)];t([(.34,-.1,1.2),(.34,-.06,1.2),(.34,-.06,1.0),(.34,-.1,1.0)],.012,'iron',6);b((1.5,.12,.24),(0,.02,2.52),'timber',.02);b((1.5,.32,.12),(0,.12,-.03),'stone',.02)
def portone():
    w,h=2.1,3.1;door_leaves(w,h,y=-.17,panels=((.06,.2),(.23,.42),(.45,.64)));a=arc(0,h-w/2,w/2,0,PI,20);o=w/2+.34;slab([(o,0),(o,h+.34),(-o,h+.34),(-o,0),(-w/2,0),*a[::-1],(w/2,0)],-.2,.03,'stone')
    for i in range(11):
        th=PI*(i+.5)/11;r=w/2+.16;v=b((.3,.12,.27),(0,0,0),'stone',.02);v.matrix_world=Matrix.Translation((r*math.cos(th),.03,h-w/2+r*math.sin(th)))@Matrix.Rotation(-th,4,'Y')
    for s in(-1,1):
        for i in range(5):b((.3+.06*(i%2),.1,.37),(s*(w/2+.17),.03,.2+i*.41),'stone',.02)
        for z in(.95,1.35):e((.05,.05,.05),(s*.35,-.1,z),'iron',6)
    t([(-.3+.09*math.cos(q),-.06,1.5+.09*math.sin(q)) for q in np.linspace(0,2*PI,11)[:-1]],.012,'brass',6,True)
def garage():
    n=22
    for i in range(n):b((2.5,.03,2.6/n*.86),(0,-.14+.008*(i%2),(i+.5)*2.6/n),'tint',.006)
    b((2.5,.02,2.6),(0,-.17,1.3),'shade',0);b((2.5,.05,.09),(0,-.12,.05),'steel',.008);b((2.9,.1,.22),(0,.02,2.72),'stone',.015);[b((.18,.08,2.6),(s*1.34,.02,1.3),'stone',.012) for s in(-1,1)]

# ---- shops: opening 2.6 x 2.7, goods on show in a dark recess ----
def shopfront(mat='tint wood'):
    b((2.6,.04,2.7),(0,-.75,1.35),'shade',0);b((2.6,.75,.04),(0,-.37,2.7),'shade',0);b((2.6,.75,.03),(0,-.37,0),'dark wood',0);[b((.04,.75,2.7),(s*1.3,-.37,1.35),'shade',0) for s in(-1,1)]
    for x in(-1.25,.42,1.25):b((.1,.1,2.7),(x,-.06,1.35),mat,.012)
    b((2.6,.12,.12),(0,-.06,2.64),mat,.012);b((2.6,.1,.06),(0,-.06,2.2),mat,.01);b((1.6,.12,.55),(-.42,-.06,.28),mat,.012)
    for x in(-.85,-.02):b((.68,.03,.36),(x,.01,.29),mat,.012)
    b((.74,.04,2.1),(.83,-.5,1.1),mat,.01);b((.5,.05,1.2),(.83,-.49,1.35),'window',0);b((.08,.12,.03),(.58,-.44,1.05),'brass',.005)
    for x in(-.42,.83):b((.12,.12,.03),(x,-.3,2.66),'lamp',0)
def shelves(levels,fill):
    for z in levels:
        b((1.52,.34,.03),(-.42,-.42,z),'pale wood',.004)
        x=-1.1
        while x<.28:x+=fill(x,z+.015)
def shop_bakery():
    shopfront()
    def loaf(x,z):
        k=R.random();w=R.uniform(.16,.3);e((w,.2,.13),(x+w/2,-.4,z+.06),'bread',9) if k<.7 else [t([(x+.04+.04*i,-.5,z+.05),(x+.04+.04*i,-.3,z+.3)],.022,'bread',5) for i in range(3)];return w+.03
    shelves((.62,1.08,1.54),loaf)
def shop_grocer():
    shopfront()
    def jar(x,z):
        k=R.choice(['tomato','lemon','apple','fruit orange','cheese']);h=R.uniform(.14,.3);c(.055,h,(x+.06,-.4,z+h/2),k,n=8);c(.05,.02,(x+.06,-.4,z+h+.01),'brass',n=8);return .135
    shelves((.62,1.05,1.48,1.88),jar)
    for x in(-.9,-.55,-.2):t([(x,-.3,2.2),(x,-.3,2.02)],.004,'black',4);e((.11,.11,.36),(x,-.3,1.95),'tomato',8)
def shop_wine():
    shopfront()
    def bottle(x,z):m=R.choice(['green','black','green','tomato']);l([(0,0),(.038,0),(.038,.17),(.014,.23),(.014,.29),(0,.29)],(x+.05,-.4,z),m,n=8);c(.0385,.07,(x+.05,-.4,z+.09),'paper',n=8);return .095
    shelves((.62,1.0,1.38,1.76),bottle)
def shop_books():
    shopfront()
    def book(x,z):
        w,h=R.uniform(.025,.06),R.uniform(.2,.3);b((w,.17,h),(x+w/2,-.4,z+h/2),R.choice(['red','blue','green','paper','cream','orange','black','yellow']),0);return w+.004
    shelves((.62,1.02,1.42,1.82),book)
def shop_fashion():
    shopfront()
    for x,m in((-.9,'cloth red'),(-.42,'cloth blue'),(.05,'cream')):
        c(.02,.55,(x,-.4,.82),'steel',n=6);c(.13,.02,(x,-.4,.57),'steel',n=12);l([(0,1.05),(.17,1.05),(.12,1.35),(.1,1.42),(.145,1.62),(.12,1.72),(.045,1.77),(.04,1.83),(0,1.83)],(x,-.4,0),m,n=12)
def awning():
    n=13;w=2.9;P=lambda x,s:(x,.04+1.15*s,2.95-.62*s-.05*math.sin(PI*s))
    for i in range(n):
        x0,x1=-w/2+w*i/n,-w/2+w*(i+1)/n;m='tint cloth' if i%2==0 else 'cloth white';sheet([[P(x0,s),P(x1,s)] for s in(0,.33,.67,1)],m,.008)
        z=2.33;slab([(x0,z),(x1,z),(x1,z-.14),*[(x,q) for x,q in arc((x0+x1)/2,z-.14,(x1-x0)/2,0,-PI,6)][1:-1],(x0,z-.14)],1.18,1.19,m)
    for s in(-1,1):t([(s*1.38,.02,2.35),(s*1.38,.62,2.5),(s*1.38,1.17,2.35)],.013,'iron',5)
    t([(-1.45,1.19,2.33),(1.45,1.19,2.33)],.014,'iron',5);c(.06,2.9,(0,.06,2.98),'white','X',8)
def canopy():
    n=9;m=6;rows=[]
    for j in range(m+1):a=PI/2*j/m;rows.append([((-1.35+2.7*i/n),.03+.95*math.sin(a),2.35+.62*math.cos(a)) for i in range(n+1)])
    sheet(rows,'tint cloth',.008)
    for s in(-1,1):slab([(0,0),*[(.95*math.sin(PI/2*j/m),.62*math.cos(PI/2*j/m)) for j in range(m,-1,-1)]],-.004,.004,'tint cloth').matrix_world=Matrix.Translation((s*1.35,.03,2.35))@Matrix.Rotation(PI/2,4,'Z')
    b((2.7,.012,.2),(0,.985,2.26),'cloth white',0)

# ---- on the walls and roofs ----
def lantern(at,s=1):
    x,y,z=at;q=lambda r,h:l([(p*s,k*s) for p,k in r],(x,y,z),h,n=6)
    q([(0,-.02),(.05,0),(.055,.03),(.05,.03)],'iron');q([(.055,.03),(.105,.32)],'lamp');q([(.13,.32),(.12,.36),(.05,.45),(.02,.47),(.02,.53),(0,.55)],'iron')
    for i in range(6):a=PI/3*i;t([(x+.056*s*math.cos(a),y+.056*s*math.sin(a),z+.03*s),(x+.108*s*math.cos(a),y+.108*s*math.sin(a),z+.32*s)],.008*s,'iron',4)
def wall_lamp():b((.1,.03,.36),(0,.015,0),'iron',.008);t([(0,.03,.1),(0,.2,.26),(0,.42,.3),(0,.55,.22),(0,.56,.13)],.014,'iron');t([(0,.03,-.12),(0,.2,-.02),(0,.32,.14),(0,.4,.29)],.009,'iron',5);lantern((0,.56,-.42))
def bracket_sign(k):
    def f():t([(0,.02,.3),(0,.85,.3)],.013,'iron');t([(0,.02,.02),(0,.2,.1),(0,.35,.29)],.009,'iron',5);b((.05,.62,.62),(0,.5,-.08),'iron',.01);[t([(0,y,.3),(0,y,.23)],.006,'iron',4) for y in(.25,.75)];return [panel((s*.028,.5,-.08),(.58,.58),'X' if s>0 else '-X','posters',poster(k)) for s in(1,-1)]
    return f
def neon_cross():
    b((.05,.1,.1),(0,.06,0),'iron');
    for s in((.09,.72,.24),(.09,.24,.72)):b(s,(0,.5,0),'green',.01);b((.1,s[1]-.08,s[2]-.08),(0,.5,0),'lamp',0)
def aircon():b((.8,.3,.56),(0,.2,0),'white',.02);c(.22,.012,(-.12,.357,0),'black','Y',18);[t([(-.12+r*math.cos(q),.366,r*math.sin(q)) for q in np.linspace(0,2*PI,15)[:-1]],.004,'white',4,True) for r in(.08,.15,.21)];[b((.04,.36,.04),(s*.3,.18,-.3),'steel',0) for s in(-1,1)];t([(.36,.1,-.2),(.45,.04,-.3),(.45,.03,-1.1)],.015,'white',5)
def dish():t([(0,.02,0),(0,.3,0),(0,.3,.2)],.016,'steel');o=l([(0,.0),(.15,.015),(.28,.06),(.36,.115),(.365,.105),(.28,.05),(0,-.01)],(0,0,0),'white','Y',18);o.matrix_world=Matrix.Translation((0,.36,.26))@Matrix.Rotation(.45,4,'X');t([(0,.42,.02),(0,.72,.38)],.008,'steel',4);b((.05,.08,.05),(0,.72,.4),'white',.01)
def meters():b((.5,.12,.62),(0,.05,0),'zinc',.012);b((.42,.02,.24),(0,.115,.14),'white',.005);t([(.15,.05,-.3),(.15,.05,-1.6)],.014,'steel',5)
def shrine():
    slab([(-.36,0),(-.36,.72),(0,1.0),(.36,.72),(.36,0)],0,.12,'stone');b((.86,.24,.07),(0,.1,-.03),'stone',.015);b((.46,.03,.56),(0,.12,.35),'shade',0)
    l([(0,0),(.1,0),(.085,.22),(.05,.33),(.055,.36),(0,.38)],(0,.17,.05),'cloth blue',n=10);e((.09,.09,.1),(0,.17,.47),'cream',8);t([(-.05,.17,.55),(0,.17,.57),(.05,.17,.55)],.006,'brass',4);c(.02,.08,(.26,.18,.04),'red',n=6);return foliage(rng.normal(0,.05,(6,3))+[-.26,.17,.1],.14,3,rng)
def letterboxes():b((.62,.12,.5),(0,.06,0),'zinc',.01);[b((.26,.02,.13),(s*.15,.125,-.16+.16*i),'brass',.006) for s in(-1,1) for i in range(3)]
def washing(seed):
    def f():
        q=random.Random(seed);sag=lambda x:-.32*(1-(x/3)**2);t([(x,0,sag(x)) for x in np.linspace(-3,3,13)],.006,'black',4);x=-2.4
        while x<2.2:
            w,h=q.choice([(.5,.62),(.42,.85),(.9,.7),(.35,.4),(.62,.5)]);m=q.choice(['cloth white','cloth white','cloth red','cloth blue','cloth yellow','cloth green','cloth pink']);z=sag(x+w/2);ph=q.random()*6
            wave=lambda u,v:.05*math.sin(5*u+ph)*v+.03*math.sin(9*u+ph*2)*v
            if h==.85:
                for s in(0,1):sheet([[(x+s*.23+.2*i/3,wave(i/3,v),z-h*v) for i in range(4)] for v in(0,.35,.7,1)],m,.006)
            else:
                sheet([[(x+w*i/5,wave(i/5,v),z-h*v) for i in range(6)] for v in(0,.35,.7,1)],m,.006)
                if h==.62:[sheet([[(x+w/2+s*(w/2-.02+.17*i),wave(1,.3)*i,z-.02-.1*i-.17*v) for i in(0,1)] for v in(0,1)],m,.006) for s in(-1,1)]
            [b((.012,.02,.05),(x+w*k,0,z+.005),'pale wood',0) for k in(.12,.88)];x+=w+q.uniform(.08,.3)
    return f
def festoon():
    sag=lambda x:-.5*(1-(x/3)**2);t([(x,0,sag(x)) for x in np.linspace(-3,3,13)],.006,'black',4)
    for x in np.linspace(-2.6,2.6,9):c(.014,.05,(x,0,sag(x)-.03),'black',n=5);e((.07,.07,.09),(x,0,sag(x)-.095),'lamp',7)
def bunting():
    sag=lambda x:-.4*(1-(x/3)**2);t([(x,0,sag(x)) for x in np.linspace(-3,3,13)],.005,'black',4)
    for i,x in enumerate(np.linspace(-2.7,2.7,15)):mesh('f',[(x-.13,0,sag(x)),(x+.13,0,sag(x)),(x,.03,sag(x)-.32),(x,-.03,sag(x)-.32)],[(0,1,2),(1,0,3)],['cloth green','cloth white','cloth red'][i%3],False)
def buttress():
    a=arc(0,-.2,3.05,PI*.14,PI*.86,14);z=1.75;slab([(3.05,z),(-3.05,z),(-3.05,0),*[( -3.05+6.1*i/14,1.15*math.sin(PI*i/14)) for i in range(1,14)],(3.05,0)],-.32,.32,'pietra');b((6.1,.8,.12),(0,0,z+.05),'stone',.02)
def chimney():b((.55,.55,1.3),(0,0,.4),'stucco',.02);b((.7,.7,.09),(0,0,1.05),'stone',.015);[b((.09,.09,.24),(x,y,1.2),'terracotta',0) for x in(-.22,.22) for y in(-.22,.22)];l([(.46,1.32),(.05,1.55),(0,1.55)],(0,0,0),'terracotta',n=4)
def chimney_pots():b((1.1,.5,1.1),(0,0,.3),'stucco',.02);b((1.22,.62,.08),(0,0,.87),'stone',.015);[l([(.11,.9),(.13,.95),(.09,1.3),(.12,1.34),(.12,1.4),(0,1.4)],(x,0,0),'terracotta',n=10) for x in(-.3,.05,.36)]
def flue():c(.09,1.5,(0,0,.6),'zinc',n=10);l([(.17,1.36),(.02,1.5),(0,1.5)],(0,0,0),'zinc',n=10)
def antenna():t([(0,0,-.3),(0,0,2.4)],.018,'steel',5);t([(-.55,0,2.25),(.65,0,2.25)],.01,'steel',4);[t([(x,-.3+.02*i,2.25),(x,.3-.02*i,2.25)],.006,'steel',4) for i,x in enumerate(np.linspace(-.5,.6,8))];t([(-.3,0,1.8),(.3,0,1.8)],.008,'steel',4);[t([(x,-.2,1.8),(x,.2,1.8)],.006,'steel',4) for x in(-.25,0,.25)]
def dormer():b((1.1,1.5,1.0),(0,-.4,.4),'stucco',.01);group(lambda:casement(.7,.7,y=0),(0,.36,.1));[sheet([[(0,.55,1.25),(0,-1.3,1.25)],[(s*.75,.55,.82),(s*.75,-1.3,.82)]],'tile',.05) for s in(-1,1)]
def ivy():P=np.c_[rng.uniform(-1.3,1.3,150),rng.uniform(.03,.16,150),3.6*rng.random(150)**.8];P=P[abs(P[:,0])<1.35*(1-(P[:,2]/4.6)**2)];t([(0,.03,0),(.1,.04,1.2),(-.25,.04,2.6)],.03,'bark',5);return foliage(P,.42,1,rng,centre=(0,-1.5,1.6),tilt=1.2,colour=(.8,.9,.75))
def bougainvillea():
    P=np.concatenate([np.c_[rng.normal(-.9+.75*q,.2,46),rng.uniform(.05,.42,46),1.1+2.1*q+rng.normal(0,.35,46)] for q in np.linspace(0,1,5)]);t([(-1.1,.08,0),(-1,.1,1.1),(-.3,.1,2.4),(.3,.1,3.2)],.035,'bark',6);return foliage(P,.42,3,rng,centre=(0,-1.2,2)),foliage(P[::4]+[0,-.03,-.1],.4,1,rng,centre=(0,-1.2,2))

# ---- street furniture ----
def lamp_post():
    l([(0,0),(.2,0),(.2,.08),(.15,.12),(.13,.5),(.09,.56),(.1,.62),(.055,.7),(.045,2.9),(.07,2.95),(.07,3.0),(.03,3.1),(0,3.1)],(0,0,0),'iron',n=12)
    for s in(-1,1):t([(0,0,2.75),(s*.25,0,2.98),(s*.48,0,3.0),(s*.55,0,2.86)],.018,'iron');t([(0,0,2.5),(s*.14,0,2.62),(s*.27,0,2.95)],.01,'iron',4);lantern((s*.55,0,2.32),1.05)
    lantern((0,0,3.12),1.15)
def bollard_stone():l([(0,0),(.17,0),(.155,.5),(.12,.62),(.05,.68),(0,.69)],(0,0,0),'stone',n=12)
def bench():
    [b((1.7,.055,.03),(0,-.02+.075*i-.1,.44),'wood',.006) for i in range(6)];[b((1.7,.03,.06),(0,-.2-.02*i,.56+.09*i),'wood',.006) for i in range(4)]
    for s in(-1,1):t([(s*.72,.3,0),(s*.72,.26,.38),(s*.72,.3,.43),(s*.72,-.16,.42),(s*.72,-.29,.86)],.02,'iron');t([(s*.72,-.12,.42),(s*.72,-.28,0)],.02,'iron');t([(s*.72,.28,.43),(s*.72,.26,.62),(s*.72,-.2,.64)],.014,'iron')
def bin_iron():c(.04,.95,(0,-.24,.47),'iron',n=8);l([(0,.18),(.17,.18),(.21,.78),(.225,.8),(.2,.8),(.18,.3),(0,.28)],(0,0,0),'green',n=14);l([(.235,.98),(.12,1.06),(0,1.08)],(0,0,0),'iron',n=14);[t([(.2*math.cos(q),.2*math.sin(q),.78),(.2*math.cos(q),.2*math.sin(q),1)],.009,'iron',4) for q in(.8,2.3,3.9,5.5)]
def postbox():b((.46,.32,.86),(0,0,1.05),'red',.045);b((.36,.03,.035),(0,.165,1.32),'black',.005);b((.1,.16,.65),(0,-.02,.32),'iron',.01);b((.5,.36,.05),(0,0,1.5),'red',.02);return panel((0,.163,1.05),(.36,.36),'Y','posters',poster(13))
def chair():
    [t([(x,y,0),(x*.9,y*.9,.45)],.012,'iron',5) for x in(-.2,.2) for y in(-.2,.2)];c(.21,.03,(0,0,.46),'pale wood',n=14)
    t([(-.19,-.17,.45),(-.2,-.24,.8),(-.1,-.27,.92),(.1,-.27,.92),(.2,-.24,.8),(.19,-.17,.45)],.012,'iron',6);[t([(x,-.2,.47),(x*.8,-.265,.9)],.008,'iron',4) for x in(-.08,0,.08)]
def table():c(.34,.028,(0,0,.73),'stone',n=20);c(.03,.7,(0,0,.36),'iron',n=8);[t([(0,0,.12),(.2*math.cos(q),.2*math.sin(q),.1),(.27*math.cos(q),.27*math.sin(q),.01)],.017,'iron',5) for q in(.5,2.6,4.7)]
def cafe_table():
    table();x=[group(chair,(.62*math.cos(q),.62*math.sin(q),0),q+PI/2) for q in(.2,3.3)]
    for q,(px,py) in enumerate(((.15,.06),(-.14,-.08))):c(.055,.008,(px,py,.75),'white',n=10);l([(.018,0),(.034,.045),(.03,.045),(0,.02)],(px,py,.752),'white',n=9)
    b((.05,.05,.12),(0,.16,.8),'tomato',.008)
def parasol():
    c(.026,2.7,(0,0,1.35),'pale wood',n=8);l([(0,0),(.3,0),(.3,.07),(.05,.1),(0,.1)],(0,0,0),'stone',n=16);n=8
    for i in range(n):
        a,d=2*PI*i/n,2*PI*(i+1)/n;P=lambda q,r,z:(r*math.cos(q),r*math.sin(q),z);m='tint cloth';sheet([[P(a,r,z),P((a+d)/2,r*.985,z-.03*r),P(d,r,z)] for r,z in((.03,2.72),(.7,2.52),(1.45,2.24),(1.46,2.08))],m,.006);t([P(a,.05,2.66),P(a,1.44,2.23)],.007,'pale wood',4)
def menu_board():[(lambda o:setattr(o,'matrix_world',Matrix.Translation((0,s*.17,.5))@Matrix.Rotation(s*.17,4,'X')))(b((.62,.03,1.04),(0,0,0),'wood',.006)) for s in(1,-1)];x=panel((0,0,0),(.54,.9),'Y','posters',poster(10));a=.17;y,z=x['p'][...,1].copy(),x['p'][...,2].copy();x['p'][...,1]=y*math.cos(a)-z*math.sin(a)+.19;x['p'][...,2]=z*math.cos(a)+.505;return x
def pot(r,h,at=(0,0,0),mat='terracotta'):l([(0,0),(r*.62,0),(r*.72,.02),(r*.95,h*.8),(r*1.08,h*.82),(r*1.08,h),(r*.92,h),(r*.9,h*.9),(0,h*.9)],at,mat,n=16)
def pot_flowers():
    x=[]
    for px,py,r,h,q in((0,0,.24,.38,3),(.42,.1,.17,.27,1),(-.36,.14,.15,.24,3)):pot(r,h,(px,py,0));x.append(foliage(clump(rng,16,r*.55*np.array((1,1,.7)),(px,py,h+r*.75)),r*1.35,q,rng))
    return x
def pot_olive():
    pot(.36,.6);t([(0,0,.5),(.04,.02,.9),(-.03,0,1.35)],.045,'pale bark',7);[t([(-.02,0,1.2),(.28*math.cos(q),.28*math.sin(q),1.75)],.02,'pale bark',5) for q in(.4,2.5,4.4)];return foliage(clump(rng,70,.3,(0,0,1.95)),.5,0,rng)
def pot_lemon():
    pot(.34,.52);t([(0,0,.45),(.02,.01,1.15)],.035,'bark',7);P=clump(rng,46,.27,(0,0,1.5));[e((.085,.085,.11),tuple(P[i]*1.0+[.0,.0,-.05]),'lemon',7) for i in range(14)];return foliage(P,.42,1,rng,colour=(.75,.85,.7))
def box_hedge():b((1.5,.42,.42),(0,0,.21),'zinc',.015);P=np.c_[rng.uniform(-.7,.7,90),rng.uniform(-.2,.2,90),rng.uniform(.45,.9,90)];return foliage(P,.3,1,rng,centre=(0,0,.4),colour=(.6,.75,.55))
def cypress():t([(0,0,0),(0,0,1.2)],.13,'bark',7);z=rng.random(420)**.85;r=.95*np.sin(np.pi*np.clip(z*.93+.07,0,1))**.7*(1-z*.45)*rng.uniform(.55,1,420);a=rng.uniform(0,6.28,420);return foliage(np.c_[r*np.cos(a),r*np.sin(a),.5+z*9.2],.95,2,rng,centre=(0,0,4),colour=(.75,.9,.7))
def branches(h,spread,n,r,mat):
    q=[t([(0,0,0),(.08,.03,h*.5),(-.04,.05,h)],r,mat,8)]
    for i in range(n):a=2*PI*i/n+R.uniform(-.3,.3);s=spread*R.uniform(.65,1);t([(-.02,.04,h*R.uniform(.82,.98)),(s*.4*math.cos(a),s*.4*math.sin(a),h+.7),(s*math.cos(a),s*math.sin(a),h+R.uniform(1.4,2.2))],r*.4,mat,6)
def pine():
    branches(6.2,2.6,8,.21,'bark');a=rng.uniform(0,6.28,430);r=3.5*np.sqrt(rng.random(430));return foliage(np.c_[r*np.cos(a),r*np.sin(a),7.4+1.5*np.sqrt(np.maximum(0,1-(r/3.6)**2))*rng.uniform(.1,1,430)],1.35,2,rng,centre=(0,0,5.5),colour=(.8,.95,.75))
def clouds(blobs,n,size,quadrant,colour=(1,1,1)):
    """A crown of leaf clouds (x, y, z, radius): dark inside and underneath, light on top."""
    x=[];z0=min(q[2]-q[3] for q in blobs);z1=max(q[2]+q[3] for q in blobs)
    for bx,by,bz,r in blobs:
        v=rng.normal(0,1,(n,3));v/=np.linalg.norm(v,axis=1,keepdims=True);d=rng.uniform(.35,1,(n,1))**.6;P=v*d*[r,r,r*.8]+[bx,by,bz];s=foliage(P,size,quadrant,rng,centre=(bx*.4,by*.4,bz-r*.5),colour=colour)
        shade=(.42+.58*np.clip((P[:,2]-z0)/(z1-z0),0,1))*(.6+.4*d[:,0]);s['c']=s['c']*np.repeat(shade,2)[:,None,None];x.append(s)
    return x
def plane_tree():
    branches(3.1,2.1,7,.2,'pale bark');return clouds([(1.7*math.cos(q),1.7*math.sin(q),4.7+.5*math.sin(3*q),1.15) for q in np.arange(6)*1.05]+[(0,0,6.1,1.4),(.9,.4,5.4,1.2),(-.8,-.5,5.5,1.25)],62,.85,1)
def orange_tree():branches(1.7,.9,5,.09,'bark');v=rng.normal(0,1,(26,3));v/=np.linalg.norm(v,axis=1,keepdims=True);[e((.11,.11,.11),tuple(q),'fruit orange',7) for q in v*[1.15,1.15,.95]+[0,0,2.85]];return clouds([(.62*math.cos(q),.62*math.sin(q),2.6+.2*math.cos(2*q),.62) for q in np.arange(5)*1.26]+[(0,0,3.35,.75),(0,0,2.8,.6)],34,.5,1,(.62,.8,.55))
def tree_grate():b((1.5,1.5,.03),(0,0,.005),'iron',0);b((.9,.9,.035),(0,0,.007),'soil',0)
def scooter():
    for x,s in((.62,1),(-.52,1)):
        l([(.1,-.045),(.185,-.05),(.215,-.02),(.215,.02),(.185,.05),(.1,.045)],(x,0,.215),'rubber','Y',18);c(.11,.08,(x,0,.215),'steel','Y',12)
    sheet([[(.42+.05*math.cos(v*1.6),y*(.8+.2*v),.24+.6*v-.03*abs(y)*8) for y in np.linspace(-.24,.24,7)] for v in np.linspace(0,1,6)],'tint',.02);b((.72,.3,.05),(.13,0,.25),'tint',.02);b((.6,.2,.012),(.13,0,.28),'rubber',.004)
    e((.78,.46,.44),(-.43,0,.46),'tint',14);e((.5,.18,.34),(-.45,.2,.42),'tint',12);e((.5,.18,.34),(-.45,-.2,.42),'tint',12);b((.58,.27,.09),(-.36,0,.74),'dark wood',.04)
    e((.34,.13,.15),(.62,0,.42),'tint',12);t([(.62,0,.24),(.5,0,.62),(.44,0,.98)],.028,'tint',8);e((.2,.16,.15),(.47,0,.99),'tint',10);c(.062,.03,(.565,0,1.0),'chrome','X',14);c(.052,.034,(.568,0,1.0),'white','X',14)
    t([(.44,-.32,1.03),(.45,-.1,1.0),(.45,.1,1.0),(.44,.32,1.03)],.013,'chrome',6);[c(.018,.11,(.44,s*.29,1.03),'rubber','Y',8) for s in(-1,1)];t([(.45,.27,1.03),(.42,.33,1.2)],.005,'chrome',4);e((.02,.1,.07),(.42,.34,1.24),'chrome',8);b((.03,.12,.05),(-.8,0,.52),'red',.01);t([(-.1,.13,.2),(-.05,.2,.02)],.012,'chrome',5);b((.02,.17,.12),(-.82,0,.4),'paper',.003)
def bicycle():
    for x in(-.52,.52):t([(x+.33*math.cos(q),0,.34+.33*math.sin(q)) for q in np.linspace(0,2*PI,25)[:-1]],.016,'rubber',5,True);[t([(x,0,.34),(x+.31*math.cos(q),0,.34+.31*math.sin(q))],.0025,'steel',3) for q in np.linspace(0,2*PI,13)[:-1]]
    F=dict(b=(-.05,0,.3),s=(-.2,0,.8),h=(.36,0,.82),r=(-.52,0,.34),f=(.52,0,.34));[t([F[p],F[q]],.015,'tint',6) for p,q in('bs','bh','sh','br','sr','hf')];t([(.36,0,.82),(.33,0,.98)],.013,'steel',5);t([(.2,-.24,.95),(.33,-.2,1),(.33,.2,1),(.2,.24,.95)],.011,'steel',5);e((.25,.14,.07),(-.23,0,.87),'dark wood',8);b((.34,.26,.2),(.52,0,.86),'pale wood',.01);c(.09,.012,(-.05,.04,.3),'steel','Y',14)
def cone():b((.36,.36,.03),(0,0,.015),'black',.01);l([(.14,.03),(.11,.18)],(0,0,0),'orange');l([(.11,.18),(.085,.32)],(0,0,0),'white');l([(.085,.32),(.065,.42)],(0,0,0),'orange');l([(.065,.42),(.05,.52)],(0,0,0),'white');l([(.05,.52),(.03,.66),(0,.67)],(0,0,0),'orange')
def barrier():
    for i in range(6):b((.3,.03,.24),(-.75+.3*i,0,.88),'red' if i%2==0 else 'white',0)
    [t([(s*.7,q*.28,0),(s*.7,0,.95)],.018,'steel',5) for s in(-1,1) for q in(-1,1)]
def crate(at,fill,yaw=0):
    def f():
        for q in(.05,.15):[b((.5,.012,.07),(0,s*.17,q),'pale wood',0) for s in(-1,1)];[b((.012,.34,.07),(s*.25,0,q),'pale wood',0) for s in(-1,1)]
        b((.49,.33,.012),(0,0,.01),'pale wood',0);[b((.03,.03,.2),(x,y,.1),'pale wood',0) for x in(-.235,.235) for y in(-.155,.155)]
        if fill:b((.47,.31,.1),(0,0,.1),fill,0);[e((.078,.078,.078),(-.2+.08*i+R.uniform(-.01,.01),-.12+.08*j,.165+R.uniform(0,.03)),fill,7) for i in range(6) for j in range(4)]
    group(f,at,yaw)
def crates():crate((0,0,0),'lemon');crate((.02,.02,.21),'fruit orange',.1);crate((.58,.05,0),'tomato',-.15);crate((-.56,0,0),'apple',.05);crate((.56,.02,.21),None,.2)
def stall(goods,cloth='tint cloth'):
    def f():
        [b((.05,.05,2.3+.25*(y<0)),(x,y,1.15+.125*(y<0)),'timber',.005) for x in(-1.2,1.2) for y in(-.6,.7)];n=12
        for i in range(n):x0,x1=-1.4+2.8*i/n,-1.4+2.8*(i+1)/n;m=cloth if i%2==0 else 'cloth white';sheet([[(x0,-.75,2.62),(x1,-.75,2.62)],[(x0,.1,2.46),(x1,.1,2.46)],[(x0,1,2.3),(x1,1,2.3)],[(x0,1.01,2.1),(x1,1.01,2.1)]],m,.008)
        b((2.5,1.1,.04),(0,.05,.72),'pale wood',.006);sheet([[(-1.25,.61,.74),(1.25,.61,.74)],[(-1.25,.62,.1),(1.25,.62,.1)]],cloth,.006);return goods()
    return f
def fruit():
    for i,m in enumerate(['lemon','fruit orange','tomato','apple','aubergine']):crate((-1+.5*i,.34,.75),m);crate((-1+.5*i,-.08,.9),['tomato','apple','lemon','aubergine','fruit orange'][i])
    b((2.5,.36,.14),(0,-.08,.82),'pale wood',.004)
def cheeses():
    for i in range(9):x=-1.05+.26*i;l([(0,0),(.12,0),(.13,.05),(.12,.1),(0,.1)],(x,.33,.74),'cheese',n=12);l([(0,0),(.12,0),(.13,.05),(.12,.1),(0,.1)],(x,.05,.74),R.choice(['cheese','bread','cream']),n=12);i%2 or l([(0,0),(.1,0),(.11,.05),(.1,.1),(0,.1)],(x,.05,.84),'cheese',n=12)
    t([(-1.2,-.3,1.9),(1.2,-.3,1.9)],.015,'timber');[(t([(x,-.3,1.9),(x,-.3,1.74)],.004,'black',4),e((.1,.1,.34),(x,-.3,1.58),'tomato',8)) for x in np.linspace(-1,1,8)]
def flowers():
    x=[]
    for i in range(6):
        for j in range(2):px,py,z=-1.05+.42*i,.38-.45*j,.74+.12*j;l([(0,0),(.1,0),(.13,.24),(0,.24)],(px,py,z),'zinc',n=10);x.append(foliage(rng.normal(0,.09,(9,3))+[px,py,z+.36],.25,[3,1,3][(i+j)%3],rng,colour=[(1,1,1),(1,.8,.3),(.9,.5,1),(1.3,.9,.9)][(i*2+j)%4]))
    return x
def barrel():l([(0,0),(.24,0),(.3,.22),(.32,.42),(.3,.62),(.24,.84),(0,.84)],(0,0,0),'wood',n=18);[l([(r,z-.02),(r+.008,z-.02),(r+.008,z+.02),(r,z+.02)],(0,0,0),'iron',n=18) for r,z in((.262,.08),(.303,.24),(.303,.6),(.262,.76))]
def kiosk():
    [l([(r,z0),(r,z1)],(0,0,0),m,n=8) for r,z0,z1,m in((1.35,0,.95,'green'),(1.32,.95,2.2,'shade'),(1.42,2.2,2.5,'green'))];l([(1.75,2.5),(1.75,2.58),(1.1,2.85),(.35,3.25),(.12,3.4),(.12,3.55),(0,3.7)],(0,0,0),'green',n=8);l([(1.35,.0),(1.42,0),(1.42,.1),(1.35,.12)],(0,0,0),'iron',n=8)
    [t([(1.37*math.cos(q),1.37*math.sin(q),.95),(1.37*math.cos(q),1.37*math.sin(q),2.2)],.04,'green',6) for q in np.arange(8)*PI/4];b((1.1,.55,.05),(0,1.4,.98),'pale wood',.008);x=[panel((0,1.27,1.6),(1,.95),'Y','posters',poster(15)),panel((1.27,0,1.6),(.95,.95),'X','posters',poster(15)),panel((-1.27,0,1.6),(.95,.95),'-X','posters',poster(15))]
    x.append(panel((0,1.32,2.35),(.95,.2),'Y','signs',board(17)));[b((.26,.2,.02+.02*i),(-.4+.27*i,1.45,1.02),['paper','red','blue','yellow'][i],0) for i in range(4)];return x
def phone_box():
    b((.95,.95,.1),(0,0,.05),'stone',.01);[b((.06,.06,2.2),(x,y,1.2),'red',.008) for x in(-.42,.42) for y in(-.42,.42)];b((.95,.95,.22),(0,0,2.38),'red',.03);b((.84,.02,2.1),(0,-.42,1.15),'window',0);[b((.02,.84,1.7),(s*.42,0,1.35),'window',0) for s in(-1,1)];b((.3,.2,.5),(0,-.3,1.35),'steel',.015);t([(-.18,-.2,1.5),(-.24,-.12,1.2),(-.1,-.15,1.05)],.012,'black',5)
def fountain():
    n=8;P=[(3.3*math.cos(PI/4*i+PI/8),3.3*math.sin(PI/4*i+PI/8)) for i in range(n)]
    l([(3.75,0),(3.75,.16),(3.55,.17),(3.55,.32),(3.25,.33),(3.2,.42),(3.1,.5),(3.12,.86),(3.3,.92),(3.3,1.0),(2.9,1.0),(2.86,.9),(2.86,.4),(0,.4)],(0,0,0),'stone',n=8);l([(2.87,.82),(0,.82)],(0,0,0),'water',n=8)
    l([(.75,.4),(.7,1.0),(.45,1.15),(.35,1.7),(.42,1.95),(.9,2.12),(1.5,2.3),(1.62,2.42),(1.5,2.44),(.9,2.3),(.35,2.25),(.28,2.5),(.2,2.9),(.27,3.1),(.62,3.22),(.8,3.34),(.72,3.36),(.3,3.28),(.12,3.4),(.16,3.62),(.1,3.8),(0,3.85)],(0,0,0),'stone',n=24);l([(1.5,2.38),(0,2.38)],(0,0,0),'water',n=24)
    for i in range(8):q=PI/4*i;t([(1.58*math.cos(q),1.58*math.sin(q),2.4),(1.85*math.cos(q),1.85*math.sin(q),2.1),(2.0*math.cos(q),2.0*math.sin(q),1.5),(2.08*math.cos(q),2.08*math.sin(q),.8)],.016,'white',5)
    for i in range(4):q=PI/2*i+PI/4;e((.42,.42,.36),(.72*math.cos(q),.72*math.sin(q),1.3),'stone',10);e((.2,.2,.2),(.98*math.cos(q),.98*math.sin(q),1.36),'stone',8);t([(1.05*math.cos(q),1.05*math.sin(q),1.34),(1.5*math.cos(q),1.5*math.sin(q),1.15),(1.75*math.cos(q),1.75*math.sin(q),.8)],.014,'white',5)
def nasone():l([(0,0),(.2,0),(.2,.08),(.16,.1),(.155,.95),(.18,.98),(.15,1.06),(.06,1.14),(0,1.15)],(0,0,0),'iron',n=14);t([(0,.15,.78),(0,.3,.78),(0,.34,.68)],.018,'brass',6);t([(0,.34,.68),(0,.36,.1)],.008,'white',4);l([(.26,.02),(.26,.09),(.22,.09),(.2,.04),(0,.04)],(0,.36,0),'stone',n=12)
def statue():
    b((1.9,1.9,.25),(0,0,.12),'stone',.02);b((1.5,1.5,.2),(0,0,.34),'stone',.02);b((1.1,1.1,1.7),(0,0,1.28),'stone',.02);b((1.3,1.3,.14),(0,0,2.18),'stone',.03);m='copper';l([(.3,2.25),(.34,2.3),(.27,2.9),(.2,3.35),(.27,3.7),(.24,3.86),(.08,3.93),(.07,4.02),(0,4.02)],(0,0,0),m,n=14);e((.24,.26,.32),(0,.02,4.16),m,12)
    t([(.24,0,3.78),(.42,.12,3.5),(.4,.4,3.42)],.06,m,8);t([(-.24,0,3.78),(-.4,.1,4.1),(-.5,.3,4.45)],.055,m,8);b((.2,.05,.28),(.4,.45,3.44),m,.01);e((.44,.42,.06),(0,.02,4.3),m,12);return panel((0,.56,1.4),(.7,.7),'Y','posters',poster(6))
def sign_post(k,k2=None,round_=True):
    def f():
        c(.03,2.75,(0,0,1.37),'steel',n=8);x=[]
        for i,q in enumerate([k]+([k2] if k2 is not None else [])):
            z=2.45-i*.66;c(.31,.02,(0,.04,z),'aluminium','Y',22) if q in(0,2,4) else b((.6,.02,.6),(0,.04,z),'aluminium',.01)
            s=np.linspace(0,2*PI,23)[:-1]
            if q in(0,2,4):
                p=poster(q);u,v=(p[0]+p[2])/2,(p[1]+p[3])/2;r=(p[2]-p[0])/2*.985;A=np.stack([.3*np.cos(s),np.full(22,.052),z+.3*np.sin(s)],1);U=np.stack([u-r*np.cos(s),v-r*np.sin(s)],1);x.append(quads([[A[0],A[i],A[i+1],A[i+2]] for i in range(1,20,2)],[(0,1,0)]*10,[[U[0],U[i],U[i+1],U[i+2]] for i in range(1,20,2)],'posters'))
            else:x.append(panel((0,.052,z),(.58,.58),'Y','posters',poster(q)))
        return x
    return f
def mirror_post():c(.035,2.9,(0,0,1.45),'red',n=8);l([(0,.1),(.2,.085),(.36,.04),(.39,.03),(.39,0),(0,-.01)],(0,.06,2.6),'chrome','Y',20);l([(.385,.05),(.42,.05),(.42,-.01),(.385,-.01)],(0,.06,2.6),'red','Y',20)
def manhole():l([(0,.012),(.33,.012),(.34,.004)],(0,0,0),'iron',n=22);[b((.5-abs(i)*.1,.03,.008),(0,i*.1,.014),'steel',0) for i in(-2,-1,0,1,2)]
def drain():b((.5,.32,.012),(0,0,.004),'iron',0);[b((.03,.26,.008),(-.2+.08*i,0,.012),'shade',0) for i in range(6)]
def well():l([(1,0),(1,.12),(.85,.14),(.8,.85),(.92,.88),(.92,1),(.62,1),(.62,.1),(0,.1)],(0,0,0),'pietra',n=16);[t([(s*.75,0,.95),(s*.72,0,2.2),(s*.3,0,2.62),(0,0,2.7)],.03,'iron',6) for s in(-1,1)];c(.12,.07,(0,0,2.5),'iron','Y',12);t([(.0,0,2.45),(0,0,1.5)],.01,'pale wood',4);l([(0,0),(.12,0),(.15,.26),(.14,.26),(.11,.03),(0,.03)],(0,0,1.2),'zinc',n=12)
def balustrade():balustrade_run(3.,0,.9);b((.3,.3,1.02),(-1.6,0,.51),'stone',.02);e((.24,.24,.24),(-1.6,0,1.14),'stone',10)
def flower_cart():
    b((1.5,.8,.06),(0,0,.68),'wood',.01);[b((1.5,.03,.22),(0,s*.4,.8),'wood',.008) for s in(-1,1)];[b((.03,.8,.22),(s*.75,0,.8),'wood',.008) for s in(-1,1)]
    for s in(-1,1):t([(-.25+.42*math.cos(q),s*.48,.43+.42*math.sin(q)) for q in np.linspace(0,2*PI,19)[:-1]],.025,'wood',5,True);[t([(-.25,s*.48,.43),(-.25+.4*math.cos(q),s*.48,.43+.4*math.sin(q))],.014,'wood',4) for q in np.linspace(0,2*PI,9)[:-1]];t([(.7,s*.3,.68),(1.5,s*.3,.78)],.02,'wood',5);t([(.6,s*.3,.66),(.6,s*.3,0)],.02,'wood',5)
    P=np.c_[rng.uniform(-.65,.65,40),rng.uniform(-.32,.32,40),rng.uniform(.9,1.2,40)];return foliage(P,.3,3,rng),foliage(P[::2]-[0,0,.1],.3,1,rng)
def ladder():[t([(s*.2,.55,0),(s*.17,0,3)],.02,'wood',5) for s in(-1,1)];[t([(-.2,.55*(1-z/3),z),(.2,.55*(1-z/3),z)],.013,'wood',5) for z in np.arange(.3,2.9,.3)]
def gas_bottles():[(l([(0,0),(.14,0),(.15,.04),(.15,.42),(.09,.52),(.04,.54),(0,.54)],(x,0,0),m,n=14),t([(x+.08*math.cos(q),.08*math.sin(q),.6) for q in np.linspace(0,2*PI,9)[:-1]],.01,'steel',4,True)) for x,m in((-.17,'orange'),(.17,'cream'))]
def sacks():[e((.55,.36,.24),(x,y,z),'pale wood',9) for x,y,z in((-.3,0,.11),(.3,.02,.11),(0,.02,.32))]
def cable_reel():[c(.45,.05,(0,s*.25,.45),'pale wood','Y',18) for s in(-1,1)];c(.25,.46,(0,0,.45),'black','Y',14)
def pigeon():e((.27,.12,.12),(0,0,.14),'zinc',9);e((.09,.08,.09),(.12,0,.24),'steel',7);e((.18,.05,.07),(-.03,.055,.15),'steel',7);e((.18,.05,.07),(-.03,-.055,.15),'steel',7);b((.14,.07,.015),(-.17,0,.12),'iron',0);b((.03,.012,.012),(.175,0,.235),'black',0);[t([(.0,s*.03,.09),(.01,s*.03,0)],.005,'red',3) for s in(-1,1)]

# ---- landmarks (one or two copies each) ----
def church():
    """Façade block of the church, 17 m wide, doors at y=0."""
    b((15,16,14),(0,-8.2,7),'pietra',.05);slab([(-7.7,14),(7.7,14),(0,18.6)],-16.2,-.05,'pietra')
    for s in(-1,1):sheet([[(0,.5,18.95),(0,-16.6,18.95)],[(s*8.3,.5,14),(s*8.3,-16.6,14)]],'tile',.18);b((1.15,.5,14),(s*6.9,.15,7),'stone',.05);b((.9,.4,14),(s*3.4,.12,7),'stone',.05)
    [b((15.6,.7,.35),(0,.2,z),'stone',.06) for z in(.35,8.2,14)];slab([(-8.1,14.2),(-7.2,14.2),(0,18.5),(7.2,14.2),(8.1,14.2),(0,19.1)],-.05,.45,'stone')
    l([(1.75,-.12),(2.05,-.1),(2.1,.14),(1.9,.24),(1.7,.1)],(0,.05,11.2),'stone','Y',32);c(1.72,.1,(0,.02,11.2),'window','Y',32);[t([(0,.1,11.2),(1.7*math.cos(q),.1,11.2+1.7*math.sin(q))],.06,'stone',5) for q in np.linspace(0,2*PI,13)[:-1]];l([(.42,-.05),(.42,.12),(.3,.12),(.3,-.05)],(0,.08,11.2),'stone','Y',16)
    for x,w,h in((0,2.6,5.2),(-5.1,1.5,3.6),(5.1,1.5,3.6)):
        a=arc(x,h-w/2,w/2,0,PI,16);o=w/2+.4;slab([(x+o,.4),(x+o,h+.55),(x-o,h+.55),(x-o,.4),(x-w/2,.4),*a[::-1],(x+w/2,.4)],.05,.42,'stone');b((w,.1,h),(x,.05,h/2+.4),'dark wood',0);[b((w/2-.2,.06,h*.2),(x+s*w/4,.11,.9+h*q),'dark wood',.02) for s in(-1,1) for q in(.05,.3,.52)];slab([(x-o-.2,h+.6),(x+o+.2,h+.6),(x,h+1.5)],.05,.5,'stone')
    [b((9+i*.9,1.4+i*.75,.17),(0,.7,.34-.17*i+.02),'stone',.02) for i in range(3)];t([(0,.2,19),(0,.2,20.4)],.05,'iron');t([(-.4,.2,19.9),(.4,.2,19.9)],.05,'iron')
    [e((.7,.7,1.5),(s*7.3,.2,15.2),'stone',10) for s in(-1,1)]
def campanile():
    w=5;b((w,w,20),(0,0,10),'pietra',.05);[b((w+.5,w+.5,.4),(0,0,z),'stone',.06) for z in(6,13,20)]
    [b((.9,.9,5.2),(x,y,22.6),'pietra',.04) for x in(-2.05,2.05) for y in(-2.05,2.05)];b((3.6,3.6,.2),(0,0,20.2),'stone',0)
    for q in range(4):
        def side():a=arc(0,23.6,1.6,0,PI,14);slab([(1.7,22.8),(1.7,25.4),(-1.7,25.4),(-1.7,22.8),(-1.6,22.8),*a[::-1],(1.6,22.8)],2.0,2.45,'stone');b((3.2,.2,.8),(0,2.3,20.7),'stone',.03);c(1.25,.12,(0,2.56,16.6),'stone','Y',28);b((.7,.1,2),(0,2.5,9.6),'shade',0);surround(.7,2,z=8.6) if 0 else None
        group(side,yaw=q*PI/2)
    l([(0,21.6),(.95,21.6),(.85,21.9),(.62,22.7),(.45,23.2),(0,23.3)],(0,0,0),'copper',n=18);b((4,.2,.2),(0,0,23.5),'timber',.02);b((w+.9,w+.9,.45),(0,0,25.6),'stone',.08);l([(4.05,25.8),(.12,30.6),(0,30.6)],(0,0,0),'tile',n=4).matrix_world=Matrix.Rotation(PI/4,4,'Z');t([(0,0,30.4),(0,0,32)],.05,'iron');e((.4,.4,.4),(0,0,31.2),'brass',10);t([(-.4,0,31.7),(.4,0,31.7)],.04,'iron')
    s=np.linspace(0,2*PI,25)[:-1];x=[]
    for q in range(4):
        r=Matrix.Rotation(q*PI/2,3,'Z');p=poster(11);u,v=(p[0]+p[2])/2,(p[1]+p[3])/2;k=(p[2]-p[0])/2;A=[tuple(r@Vector((1.12*math.cos(a),2.625,16.6+1.12*math.sin(a)))) for a in s];U=[(u-k*math.cos(a),v-k*math.sin(a)) for a in s];x.append(quads([[A[0],A[i],A[i+1],A[i+2]] for i in range(1,22,2)],[tuple(r@Vector((0,1,0)))]*11,[[U[0],U[i],U[i+1],U[i+2]] for i in range(1,22,2)],'posters'))
    return x
def gate():
    """Town gate over a 6 m street; legs stand in the walls either side."""
    h=9;a=arc(0,3.4,2.75,0,PI,20);slab([(4.6,-.5),(4.6,h),(-4.6,h),(-4.6,-.5),(-2.75,-.5),*a[::-1],(2.75,-.5)],-1.3,1.3,'pietra')
    for i in range(13):
        th=PI*(i+.5)/13
        for y in(-1.33,1.33):v=b((.62,.1,.6),(0,0,0),'stone',.03);v.matrix_world=Matrix.Translation((3.05*math.cos(th),y,3.4+3.05*math.sin(th)))@Matrix.Rotation(-th,4,'Y')
    b((9.6,3,.35),(0,0,h-.6),'stone',.05);[b((.95,2.7,1.1),(-4.1+1.64*i,0,h+.4),'pietra',.03) for i in range(6)]

# ---- backs of the houses, seen from the country ----
def window_small():casement(.7,.8,rows=2);surround(.7,.8,f=.09)
def loggia():
    """An open gallery of three arches under the eaves, 3.4 x 2.3."""
    b((3.4,.05,2.3),(0,-1.5,1.15),'stucco',0);b((3.4,1.5,.04),(0,-.75,.0),'terracotta',0);b((3.4,1.5,.04),(0,-.75,2.29),'dark wood',0);[b((.04,1.5,2.3),(s*1.69,-.75,1.15),'stucco',0) for s in(-1,1)];[b((.09,1.45,.12),(x,-.75,2.21),'timber',0) for x in np.linspace(-1.35,1.35,6)]
    r=.47;line=[(1.7,1.55)]
    for x in(1.12,0,-1.12):line+=arc(x,1.55,r,0,PI,12)
    slab([(1.7,2.3),(-1.7,2.3),(-1.7,1.55),*line[:0:-1],(1.7,1.55)],-.24,.02,'stucco');b((3.4,.24,.86),(0,-.12,.43),'stucco',0);b((3.5,.34,.07),(0,-.1,.89),'stone',.012)
    for x in(-.56,.56):l([(.12,.93),(.12,.98),(.085,1.02),(.075,1.4),(.11,1.46),(.13,1.55)],(x,-.11,0),'stone',n=10)
    b((.9,.04,1.95),(-.55,-1.46,.98),'dark wood',.01);b((.7,.03,.9),(.75,-1.46,1.35),'window',0);return foliage(np.c_[rng.uniform(.5,1.5,14),rng.uniform(-.2,.05,14),rng.uniform(.95,1.2,14)],.3,3,rng),foliage(np.c_[rng.uniform(-1.5,-.4,12),rng.uniform(-.2,.08,12),rng.uniform(.9,1.15,12)],.28,1,rng)
def washing_rack(seed):
    """Iron arms under a window with three lines of washing."""
    def f():
        [t([(s*.95,.02,0),(s*.95,.78,.04)],.012,'iron',5) for s in(-1,1)];[t([(s*.95,.02,-.3),(s*.95,.5,.02)],.008,'iron',4) for s in(-1,1)];q=random.Random(seed)
        for y in(.3,.53,.76):
            t([(-.95,y,.03),(0,y,.0),(.95,y,.03)],.005,'black',4);x=-.9
            while x<.55:w,h=q.choice([(.34,.45),(.5,.6),(.26,.3),(.62,.75)]);m=q.choice(['cloth white','cloth white','cloth blue','cloth red','cloth yellow','cloth pink','cloth green']);w=min(w,.92-x);p=q.random()*6;sheet([[(x+w*i/4,y+.03*math.sin(5*i/4+p)*v,.01-h*v) for i in range(5)] for v in(0,.5,1)],m,.006);x+=w+q.uniform(.03,.2)
    return f
def ivy_wall():
    """Ivy over the sloping foot and up the town wall, 6 m wide; z = 0 at the string course."""
    n=420;x=rng.normal(0,1.35,n);z=-4.5+9*rng.random(n)**.9;keep=abs(x)<3.1*(1-((z+4.5)/10.5)**1.5);x,z=x[keep],z[keep];y=.12+np.interp(z,[-4.5,-1.2,0,.4],[.72,.2,.12,.02])+rng.uniform(0,.24,len(x))
    [t([(dx*.2,.8,-4.6),(dx*.5,.3,-1.5),(dx*.8,.1,.6),(dx,.08,2.6)],.04,'bark',5) for dx in(-1.1,.1,1.2)];return foliage(np.c_[x,y,z],.62,1,rng,centre=(0,-2.4,-.5),tilt=1.3,colour=(.72,.86,.66))
def caper():
    """A tuft that grows out of the joints of the wall."""
    P=np.c_[rng.normal(0,.3,26),rng.uniform(.03,.34,26),rng.normal(-.2,.27,26)];return foliage(P,.34,1,rng,centre=(0,-.6,.2),tilt=1.2,colour=(.85,1,.75))

# ---- gates and towers: town.py cuts them finer and bakes their light. Out of town is +Y, the road z = 0 ----
TOWN.update({k:(linear(h),r,0,LAYER[y],0) for k,h,r,y in(('brick','e2f0ea',.92,'brick'),('old brick','c4cfc8',.94,'brick'),('rubble','cfc6b4',.94,'ashlar'),('dark stone','a79c88',.92,'ashlar'),('paving','c9c4b8',.85,'slabs'))})
def put(o,x=0,y=0,z=0,yaw=0):o.matrix_world=Matrix.Translation((x,y,z))@Matrix.Rotation(yaw,4,'Z')@o.matrix_world;return o
def soft(o,angle=24):o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons));return sharpen(o,angle)
def vault(a,spring,crown,n=30):
    """Arch line from the right springing over the crown to the left: round, flat (low crown) or pointed (high crown)."""
    h=crown-spring
    if h>a+.01:R=(a*a+h*h)/(2*a);k=math.asin(h/R);q=[(a-R+R*math.cos(k*i/(n//2)),spring+R*math.sin(k*i/(n//2))) for i in range(n//2+1)];return q+[(-x,z) for x,z in q[-2::-1]]
    R=(a*a+h*h)/(2*h);k=math.atan2(spring-crown+R,a);return arc(0,crown-R,R,k,PI-k,n)
def pierced(w,z0,h,line,y0,y1,mat):
    """A wall 2w wide from z0 up to h with an arch line cut out of it."""
    a=line[0][0];return soft(slab([(w,z0),(w,h),(-w,h),(-w,z0),(-a,z0),*line[::-1],(a,z0)],y0,y1,mat))
def rim(line,y,wide,deep=.16,n=17,mats=('stone',),long=0,r=.03):
    """Cut stones around an arch line; every other one may be longer."""
    P=np.array(line);s=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];at=lambda m:np.array([np.interp(m,s,P[:,k]) for k in(0,1)]);g=s[-1]/n
    for i in range(n):
        m=g*(i+.5);d=at(m+g*.4)-at(m-g*.4);d/=np.hypot(*d);o=np.array((d[1],-d[0]));w=wide+(long if i%2==0 else 0);x,z=at(m)+o*w/2;b((w,deep,g*1.0+w/9),(0,0,0),mats[i%len(mats)],r).matrix_world=Matrix.Translation((x,y,z))@Matrix.Rotation(-math.atan2(o[1],o[0]),4,'Y')
def quoins(x,y,z0,z1,mat='stone',s=1,w=.62,deep=.16,h=.44):   # rounded only where you pass close by
    """Corner stones up an edge at x, long and short in turn; s says which way they reach."""
    n=max(1,round((z1-z0)/h));[b((w*(1 if i%2 else .62),deep,(z1-z0)/n-.025),(x+s*w*(1 if i%2 else .62)/2,y,z0+(i+.5)*(z1-z0)/n),mat,.025*(z1<3)) for i in range(n)]
def footing(w,d,out=1.5,mat='rubble',top=-.3,bottom=-9.5):
    """Sloping foundation under a block 2w x 2d, down into the hillside."""
    V=[(x*(w+o),y*(d+o),z) for z,o in((bottom,out),(top,0)) for x,y in((-1,-1),(1,-1),(1,1),(-1,1))];mesh('foot',V,[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]+[(4,5,6,7)],mat,False)
def drum(profile,n,layer,colour,at=(0,0),step=1.25):
    """Round masonry: a profile [(radius, z)...] turned about a post, courses kept level."""
    T=TILE[LAYER[layer]];q=np.linspace(0,2*PI,n+1);big=max(r for r,_ in profile);C,N,U=[],[],[]
    for (r0,z0),(r1,z1) in zip(profile,profile[1:]):
        m=max(1,math.ceil(math.hypot(r1-r0,z1-z0)/step));k=np.array((z1-z0,-(r1-r0)));k=k/np.hypot(*k)
        for i in range(m):
            (ra,za),(rb,zb)=((r0+(r1-r0)*f,z0+(z1-z0)*f) for f in(i/m,(i+1)/m))
            for a,d in zip(q,q[1:]):
                ring=((a,ra,za),(d,ra,za),(d,rb,zb),(a,rb,zb));C.append([(at[0]+r*math.cos(v),at[1]+r*math.sin(v),z) for v,r,z in ring]);N.append([(math.cos(v)*k[0],math.sin(v)*k[0],k[1]) for v,_,_ in ring]);U.append([(v*big/T,-z/T) if abs(k[0])>.3 else (r*math.cos(v)/T,r*math.sin(v)/T) for v,r,z in ring])
    return quads(C,N,U,layer,colour,.92)
ASHLAR,RUBBLE,BRICK=linear('d6ccb8'),linear('c6bca8'),linear('dfeee8')
def tiles(A,B,C,D,step=1.7):
    """A roof slope: eaves from A to B, top edge from D to C, with the tile rows running down it."""
    A,B,C,D=(np.array(p,float) for p in(A,B,C,D));T=TILE[LAYER['roof']];w=np.linalg.norm(B-A);h=np.linalg.norm((C+D)/2-(A+B)/2);n,m=max(1,round(w/step)),max(1,round(h/step));k=np.cross(B-A,(C+D)/2-A);k/=np.linalg.norm(k);p=lambda f,g:(A+(B-A)*f)*(1-g)+(D+(C-D)*f)*g;x=(B-A)/w
    F=[(i/n,(i+1)/n,j/m,(j+1)/m) for i in range(n) for j in range(m)];Q=[[p(a,c),p(d,c),p(d,e_),p(a,e_)] for a,d,c,e_ in F];return quads(Q,[k]*len(Q),[[((v-A)@x/T,-g*h/T) for v,g in zip(q,(c,c,e_,e_))] for q,(a,d,c,e_) in zip(Q,F)],'roof',(.96,.93,.90),.9)
def hip(w,d,z,h,over=.45,ridge=0):
    """Hipped roof over a block 2w x 2d; ridge is half its length."""
    W,D=w+over,d+over;P=[(-W,-D,z),(W,-D,z),(W,D,z),(-W,D,z)];L,M=(-ridge,0,z+h),(ridge,0,z+h);b((2*W,2*D,.1),(0,0,z-.05),'timber',.01);[t([p,q],.1,'terracotta',6) for p,q in zip(P,(L,M,M,L))];ridge and t([L,M],.11,'terracotta',6)
    [b((.1,.34,.12),(x,s*(D-.18),z-.15),'timber',0) for x in np.arange(-W+.3,W,.7) for s in(-1,1)];return [tiles(P[0],P[1],M,L),tiles(P[1],P[2],M,M),tiles(P[2],P[3],L,M),tiles(P[3],P[0],L,L)]
def spire(r,z,h,n=24,at=(0,0)):
    """Tiled cone with a stone eaves ring."""
    T=TILE[LAYER['roof']];q=np.linspace(0,2*PI,n+1);C,N,U=[],[],[];s=math.hypot(r,h)
    for a,d in zip(q,q[1:]):
        for f,g in((0,.36),(.36,.7),(.7,1)):ring=((a,f),(d,f),(d,g),(a,g));C.append([(at[0]+r*(1-k)*math.cos(v),at[1]+r*(1-k)*math.sin(v),z+h*k) for v,k in ring]);N.append([(math.cos(v)*h/s,math.sin(v)*h/s,r/s) for v,_ in ring]);U.append([(v*r/T,-k*s/T) for v,k in ring])
    l([(r-.5,-.22),(r-.12,-.2),(r+.02,-.08),(r+.02,.0)],(*at,z),'stone',n=24);l([(0,h-.1),(.16,h-.1),(.1,h+.12),(.17,h+.3),(0,h+.5)],(*at,z),'terracotta',n=10);return quads(C,N,U,'roof',(.96,.93,.90),.9)
def merlon(x,y,z,yaw=0,style='plain',mat='pietra',w=1.05,h=1.15,deep=.44):
    if style=='swallow':return put(slab([(-w/2,0),(w/2,0),(w/2,h+.32),(w*.3,h+.2),(0,h-.22),(-w*.3,h+.2),(-w/2,h+.32)],-deep/2,deep/2,mat),x,y,z,yaw)
    put(b((w,deep,h),(0,0,h/2),mat,0),x,y,z,yaw);put(slab([(-deep/2-.05,0),(deep/2+.05,0),(deep/2+.05,.07),(0,.22),(-deep/2-.05,.07)],-w/2-.04,w/2+.04,'stone'),x,y,z+h,yaw+PI/2)
def bracket(w,out,h,mat='stone'):
    """Stepped stone corbel, wall face at y = 0, top at z = 0."""
    return put(slab([(0,0),(0,-h),(out*.28,-h*.94),(out*.34,-h*.62),(out*.62,-h*.56),(out*.68,-h*.26),(out,-h*.2),(out,0)],-w/2,w/2,mat),yaw=PI/2)
def bay(w,out,h,mat):
    """Little arch between two corbels, carrying the parapet."""
    r=(w-.24)/2;return slab([(w/2,0),(w/2,h),(-w/2,h),(-w/2,0),*arc(0,0,r,0,PI,8)[::-1]],0,out,mat)
def crown(w,d,z,out=.55,style='plain',mat='pietra',gap=.95,top=.95,arches='stone'):
    """Corbelled battlements around a block 2w x 2d, starting at z."""
    b((2*w,2*d,.9),(0,0,z+.4),mat,0)
    for yaw,W,D in((0,w,d),(PI/2,d,w),(PI,w,d),(-PI/2,d,w)):
        def side():
            L=2*(W+out);n=round(L/gap);g=L/n
            for i in range(n):
                x=-L/2+g*i;put(bay(g,out,.55,mat),x+g/2,D,z+.3);0<i<n and abs(x)<W-.1 and put(bracket(.24,out*.97,.72,arches),x,D,z+.33)
            b((L,.4,top),(0,D+out-.2,z+.95+top/2),mat,0);m=max(2,round(L/2.05));g=(L-1.05)/(m-1);[merlon(-L/2+.525+g*i,D+out-.22,z+.95+top,0,style,mat) for i in range(m-1)]
        group(side,yaw=yaw)
    b((2*(w+out)+.14,2*(d+out)+.14,.15),(0,0,z+.9),'stone',.03)
def crown_round(r,z,out=.55,style='plain',mat='pietra',layer='ashlar',colour=None,top=.95,n=None,at=(0,0),arches='stone'):
    n=n or round(2*PI*r/.95);g=2*PI*(r+out*.55)/n;x=[drum([(r,z),(r,z+.85)],36,layer,ASHLAR if colour is None else colour,at),drum([(r+out,z+.8),(r+out,z+.95+top),(r+out-.4,z+.95+top),(r+out-.4,z+.9)],36,layer,ASHLAR if colour is None else colour,at)]
    for i in range(n):q=2*PI*i/n;put(bay(g,out,.55,mat),*(at[k]+(r-.02)*f(q) for k,f in enumerate((math.cos,math.sin))),z+.3,q-PI/2);q+=PI/n;put(bracket(.24,out*.97,.72,arches),*(at[k]+(r-.03)*f(q) for k,f in enumerate((math.cos,math.sin))),z+.33,q-PI/2)
    l([(0,.82),(r+out+.07,.82),(r+out+.07,.97),(0,.97)],(*at,z),'stone',n=36);m=round(2*PI*(r+out)/2.0);[merlon(at[0]+(r+out-.22)*math.cos(q),at[1]+(r+out-.22)*math.sin(q),z+.95+top,q-PI/2,style,mat,.98) for q in 2*PI*np.arange(m)/m];return x
def slit(x,y,z,yaw=0,h=1.25):
    """Arrow slit in its stone frame. Parts meet but never sink into each other: a buried corner would bake black."""
    def f():[b((.2,.14,h-.01),(s*.17,.0,0),'stone',.02) for s in(-1,1)];[b((.54,.14,.2),(0,0,s*(h/2+.1)),'stone',.02) for s in(-1,1)];b((.16,.03,h),(0,.012,0),'shade',0)
    group(f,(x,y,z),yaw)
def holes(xs,zs,y,yaw=0):
    """Putlog holes left by the builders' scaffolding."""
    def f():[b((.2,.05,.2),(x,y,z),'shade',0) for x in xs for z in zs];[b((.28,.09,.07),(x,y,z-.13),'dark stone',0) for x in xs for z in zs]
    group(f,yaw=yaw)
def bifora(x,y,z,yaw=0,w=1.7,h=2.3):
    """Two-light window under a round arch."""
    def f():
        a=arc(0,h-w/2,w/2,0,PI,16);o=w/2+.24;slab([(o,0),(o,h-w/2),*arc(0,h-w/2,o,0,PI,16)[1:],(-o,0),(-w/2,0),*a[::-1],(w/2,0)],-.05,.12,'stone');b((w,.03,h),(0,.0,h/2),'window',0);r=w/4-.05
        slab([(w/2,h-w*.62),(w/2,h-w/2),*a[1:],(-w/2,h-w*.62),*arc(-w/4,h-w*.62,r,0,PI,8)[::-1],*arc(w/4,h-w*.62,r,0,PI,8)[::-1]],.0,.08,'stone');l([(.09,.0),(.06,.08),(.055,h-w*.62-.16),(.1,h-w*.62)],(0,.06,0),'stone',n=10);b((w+.75,.3,.14),(0,.08,-.07),'stone',.03);l([(.14,.03),(.14,.09),(.08,.09)],(0,.0,h-.42),'dark stone','Y',12)
    group(f,(x,y,z),yaw)
def crest(x,y,z,yaw=0,s=1.):
    """Coat of arms: a shield with three balls and a band, a crown above it, in a moulded frame."""
    def f():
        b((1.73*s,.1,2.44*s),(0,.0,.105*s),'pietra',0);[b((.16*s,.2,2.45*s),(k*.95*s,.04,.105*s),'stone',.03) for k in(-1,1)];b((2.3*s,.3,.16*s),(0,.06,1.42*s),'stone',.04);b((2.2*s,.26,.14*s),(0,.05,-1.2*s),'stone',.04)
        slab([(-.6*s,.7*s),(-.6*s,-.1*s),*[(.6*s*math.cos(q),-.1*s+.85*s*math.sin(q)) for q in np.linspace(PI,2*PI,11)[1:-1]],(.6*s,-.1*s),(.6*s,.7*s),(0,.62*s)],.03,.16,'stone')
        o=b((1.35*s,.06,.2*s),(0,0,0),'red',.02);o.matrix_world=Matrix.Translation((0,.17,.08*s))@Matrix.Rotation(.55,4,'Y');[e((.24*s,.18,.24*s),(px*s,.17,pz*s),'brass',10) for px,pz in((-.3,-.35),(.3,.45),(.12,-.55))]
        slab([(-.5*s,.82*s),(.5*s,.82*s),(.58*s,1.2*s),(.29*s,1.02*s),(0,1.26*s),(-.29*s,1.02*s),(-.58*s,1.2*s)],.03,.14,'stone')
    group(f,(x,y,z),yaw)
def dial(x,y,z,r,yaw=0):
    """Clock face in a stone ring, hands painted on the picture."""
    def f():
        l([(r*.97,-.02),(r*1.16,-.02),(r*1.2,.1),(r*1.08,.16),(r*.97,.1)],(x,y,z),'stone','Y',32);s=np.linspace(0,2*PI,25)[:-1];p=poster(11);u,v=(p[0]+p[2])/2,(p[1]+p[3])/2;k=(p[2]-p[0])/2;A=[(x-r*math.cos(a),y+.05,z+r*math.sin(a)) for a in s];U=[(u+k*math.cos(a),v-k*math.sin(a)) for a in s]
        return [np.array([[A[0],A[i],A[i+1],A[i+2]] for i in range(1,22,2)]),[[U[0],U[i],U[i+1],U[i+2]] for i in range(1,22,2)]]
    P,U=group(f,yaw=yaw);m=np.array(Matrix.Rotation(yaw,3,'Z'));return quads(P@m.T,[m@(0,1,0)]*11,U,'posters')
def flag(x,y,z,m0='cloth red',m1='cloth yellow'):
    c(.05,3.6,(x,y,z+1.8),'timber',n=8);e((.2,.2,.2),(x,y,z+3.7),'brass',10);wave=lambda i,j:(x+.06+1.7*i/8,y+.13*math.sin(i*.95+j*.4)*i/5,z+3.45-.5*j-.03*i);[sheet([[wave(i,j+k*.5) for i in range(9)] for k in(0,1,2)],m,.008) for j,m in((0,m0),(1,m1))]
def gate_leaves(a,line,y,mat='dark wood'):
    """The town's oak gate, two leaves folded back along the passage walls."""
    P=np.array(line);n=len(P)//2
    for s in(-1,1):
        top=[(y-(a-x),z-.08) for x,z in line[:n+1]];k=s*(a+.36);put(slab([(y-a,.06),(y,.06),*top],-.06,.06,mat),k,yaw=PI/2)
        for z in(.7,1.9,3.1,4.3):
            y0=y if z<line[0][1] else y-(a-float(np.interp(z+.1,P[:n+1,1],P[:n+1,0])));b((.05,y0-(y-a)-.12,.12),(k-s*.08,(y0+y-a)/2,z),'iron',.012);[e((.09,.1,.1),(k-s*.1,q,z+.28),'iron',6) for q in np.arange(y-a+.3,y0-.15,.55)]
def passage(w,y0,y1,front,back,mat,hall=4.3,top=7.9):
    """Gateway through a block 2w wide: an outer arch, a taller hall with the oak leaves, an inner arch."""
    room=vault(hall,5.7,7.3,20);pierced(w,-1,top,front,y1-1.25,y1,mat);pierced(w-.1,-1,top,room,y0+1,y1-1.25,'old brick');pierced(w,-1,top,back,y0,y0+1,mat);[b((.2,y1-y0-2.25,top+1),(s*(w-.1),(y0+y1-.25)/2,top/2-.5),mat,0) for s in(-1,1)];gate_leaves(3.8,front,y1-1.3)
    for y in np.linspace(y0+1.35,y1-1.6,3):pierced(hall+.12,5.2,7.55,vault(hall-.28,5.55,7.02,20),y-.2,y+.2,'stone')
    t([(0,(y0+y1)/2,7.3),(0,(y0+y1)/2,6.75)],.012,'iron',5);lantern((0,(y0+y1)/2,6.1),1.2)
def gate_tower():
    """West: a tall square gate tower with machicolations."""
    w,y0,y1=7.,-3.4,3.4;L=vault(3.8,2.2,6.0,36);passage(w,y0,y1,L,L,'pietra');footing(w+.25,3.65);b((2*w,y1-y0,6.3),(0,0,11.0),'pietra',.03);x=[]
    for s in(-1,1):   # sloping plinth beside the road, front and back
        for y,k in((y1,1),(y0,-1)):put(slab([(0,-1.2),(.42,-1.2),(.34,.25),(.12,1.5),(0,1.56)],-1.6,1.6,'dark stone'),s*5.42,y,0,PI/2 if k>0 else -PI/2)
        put(slab([(0,-1.2),(.42,-1.2),(.34,.25),(.12,1.5),(0,1.56)],-3.5,3.5,'dark stone'),s*w,0,0,0 if s>0 else PI)
    for y,k in((y1+.03,0),(y0-.03,PI)):
        def face():
            rim(L,y1+.03,.72,.2,21,('stone','pietra'),.22);b((.62,.42,1.15),(0,y1+.1,6.55),'stone',.05);quoins(3.8,y1+.03,.0,2.2,s=1);quoins(-3.8,y1+.03,.0,2.2,s=-1);b((2*w+.3,.3,.26),(0,y1+.06,7.95),'stone',.05);b((2*w+.24,.22,.18),(0,y1+.05,13.2),'stone',.04);[quoins(s*w,y1+.02,1.6,13.1,'stone',-s,.7,.1) for s in(-1,1)]
        group(face,yaw=k)
    crest(0,y1+.04,9.85);[b((.3,.1,2.3),(s*1.75,y1+.0,9.3),'shade',0) for s in(-1,1)];[b((.1,.18,2.5),(s*1.75+k*.2,y1+.03,9.3),'stone',.015) for s in(-1,1) for k in(-1,1)];[b((.62,.26,.2),(s*1.75,y1+.05,z),'stone',.02) for s in(-1,1) for z in(8.1,10.55)]
    [bifora(s*4.35,y1,9.6) for s in(-1,1)];[bifora(k,y0,9.7,PI) for k in(-4.2,0,4.2)];[slit(s*5.35,y1+.02,4.4) for s in(-1,1)];[slit(s*w,0,z,-s*PI/2) for s in(-1,1) for z in(4.8,10.6)];holes(np.array((-6.2,-2.9,2.9,6.2)),(12.6,),y1+.0);holes((-6.2,-2.1,2.1,6.2),(8.9,12.6),y1,PI)
    crown(w,3.4,13.9,.62);x+=hip(4.6,2.2,17.2,1.9,.5,2.2);b((9.2,4.4,2.6),(0,0,15.9),'brick',.02);[b((.8,.06,.9),(k,s*2.2,16.4),'window',0) for k in(-3,0,3) for s in(-1,1)];flag(5.9,2.6,15.8)
    [group(wall_lamp,(s*5.4,y0,4.3),PI) for s in(-1,1)];return x
def gate_twin():
    """East: a pointed arch between two round towers under tiled cones."""
    L=vault(3.8,2.1,6.3,36);w=7.2;y0,y1=-3.3,2.5;passage(w,y0,y1,L,L,'pietra',top=8.);footing(w,2.9);b((2*w,y1-y0,2.4),(0,-.4,9.1),'brick',.02);x=[]
    for s in(-1,1):
        at=(s*7.35,1.1);x+=[drum([(5.0,-9.5),(4.05,-2.4),(3.62,0),(3.5,1.2)],32,'ashlar',RUBBLE,at),drum([(3.5,1.2),(3.5,7.7)],32,'ashlar',ASHLAR,at),drum([(3.5,7.7),(3.5,11.2)],32,'brick',BRICK,at)];l([(3.45,0),(3.62,.04),(3.72,.16),(3.62,.28),(3.45,.32)],(*at,7.55),'stone',n=32);l([(3.45,0),(3.7,.05),(3.76,.16),(3.6,.26),(3.45,.3)],(*at,1.05),'stone',n=32)
        x+=crown_round(3.5,11.,.5,mat='brick',layer='brick',colour=BRICK,at=at);x+=[drum([(2.75,11.9),(2.75,14.6)],24,'brick',BRICK,at),spire(3.15,14.7,3.3,24,at)]
        for q in(PI/2,PI/2-s*.95,PI/2-s*1.75):slit(at[0]+3.5*math.cos(q),at[1]+3.5*math.sin(q),4.2,q-PI/2);slit(at[0]+3.5*math.cos(q),at[1]+3.5*math.sin(q),9.4,q-PI/2,1)
        for q in np.arange(6)*PI/3+.3:put(b((.5,.08,.8),(0,0,0),'window',.0),at[0]+2.75*math.cos(q),at[1]+2.75*math.sin(q),13.4,q-PI/2)
    for y,k in((y1,0),(-y0,PI)):
        def face():rim(L,y+.03,.6,.18,23,('stone','brick'),.0);rim([(p*1.18,2.1+(z-2.1)*1.165) for p,z in L],y+.05,.14,.24,25,('stone',));quoins(3.8,y+.03,0,2.1,s=1,w=.5);quoins(-3.8,y+.03,0,2.1,s=-1,w=.5);b((14.4,.26,.2),(0,y+.04,8.0),'stone',.04);b((14.4,.24,.16),(0,y+.04,10.25),'stone',.04)
        group(face,yaw=k)
    crest(0,y1+.04,9.2,s=.62);[slit(s*2.6,y1+.02,9.1,h=.9) for s in(-1,1)]
    for yaw,y in((0,y1),(PI,-y0)):
        def top():b((14.4,.42,.9),(0,y-.21,10.75),'brick',0);[merlon(q,y-.21,11.2,0,'swallow','brick') for q in(np.linspace(-2.7,2.7,4) if yaw==0 else np.linspace(-6.5,6.5,8))]
        group(top,yaw=yaw)
    b((14.3,5.6,.16),(0,-.4,10.3),'paving',0);[bifora(q,y0,8.4,PI,1.1,1.5) for q in(-3,0,3)];holes((-6.3,-4.6,4.6,6.3),(3.2,5.2,7.2),-y0,PI);[group(wall_lamp,(s*5.6,y0,4.3),PI) for s in(-1,1)];flag(-6.3,-2.2,10.3,'cloth green','cloth white');return x
def gate_clock():
    """North: a plain brick gate with stone bands, a clock over the arch and a bell on the ridge."""
    w,d=6.7,2.6;L=vault(3.8,2.2,6.05,36);passage(w,-d,d,L,L,'brick',top=7.7);footing(w,d);b((2*w,2*d,2.7),(0,0,9.05),'brick',.02);x=[]
    for yaw in(0,PI):
        def face():
            rim(L,d+.04,.62,.2,19,('stone',),.3);b((.7,.36,1.05),(0,d+.1,6.6),'stone',.05)
            for s in(-1,1):   # rusticated pilasters
                [b((1.25 if i%2 else 1.05,.3,.5),(s*5.75,d+.08,.3+i*.54),'stone',.05) for i in range(13)];b((1.5,.44,.3),(s*5.75,d+.12,7.42),'stone',.05);b((1.6,.44,.5),(s*5.75,d+.1,-.05),'stone',.05);quoins(s*3.8,d+.04,.0,2.2,s=s,w=.6)
            b((2*w+.3,.5,.34),(0,d+.12,7.75),'stone',.06);b((2*w+.1,.24,.3),(0,d+.05,7.42),'stone',.03);[b((.26,.4,.2),(q,d+.08,10.2),'stone',.02) for q in np.linspace(-6.4,6.4,17)];b((2*w+.5,.7,.22),(0,d+.1,10.42),'stone',.05)
            slab([(-1.59,10.54),(1.59,10.54),(1.59,12.03),(1.35,12.21),(1.1,13.0),(0,13.35),(-1.1,13.0),(-1.35,12.21),(-1.59,12.03)],d-.5,d+.12,'stucco');[l([(0,0),(.2,0),(.12,.1),(.24,.34),(.2,.52),(0,.62)],(s*1.68,d-.18,12.12),'stone',n=10) for s in(-1,1)];[b((.3,.72,1.49),(s*1.75,d-.18,11.285),'stone',.03) for s in(-1,1)];b((4.1,.8,.16),(0,d-.18,12.12),'stone',.03)
        group(face,yaw=yaw);x.append(dial(0,d+.12,11.35,.78,yaw))
    crest(0,d+.03,9.05,s=.8);[bifora(s*3.4,d,8.25,0,1.2,1.7) for s in(-1,1)];[bifora(s*3.2,-d,8.25,PI,1.2,1.7) for s in(-1,0,1)];x+=hip(w,d,10.55,1.35,.55,w-d);[b((13.2,.5,.3),(0,s*(d-.1),10.45),'timber',0) for s in(-1,1)]
    slab([(.95,11.3),(.95,14.6),(0,15.35),(-.95,14.6),(-.95,11.3),(-.5,11.3),(-.5,12.6),*arc(0,13.6,.5,0,PI,12)[::-1],(.5,12.6),(.5,11.3)],-.28,.28,'brick');b((1.05,.56,1.3),(0,0,11.95),'brick',0);slab([(-1.2,14.55),(-1.15,14.45),(0,15.35),(1.15,14.45),(1.2,14.55),(0,15.52)],-.42,.42,'terracotta')
    l([(.0,13.72),(.09,13.72),(.13,13.6),(.2,13.3),(.3,13.05),(.33,13.0),(0,13.02)],(0,0,0),'copper',n=16);t([(-.5,0,13.78),(.5,0,13.78)],.04,'iron',6);t([(0,0,15.4),(0,0,16.5)],.03,'iron',5);t([(-.26,0,16.15),(.26,0,16.15)],.025,'iron',5);[group(wall_lamp,(s*4.75,-d-.02,4.6),PI) for s in(-1,1)];holes((-6.2,-2,2,6.2),(9.7,),d);return x
def tower_round():
    """South-west bastion: broad, battered, with a machicolated crown."""
    r=4.9;x=[drum([(r+1.6,-9.5),(r+.75,-4),(r+.15,-.6),(r,.2)],40,'ashlar',RUBBLE),drum([(r,.2),(r,8.)],40,'ashlar',ASHLAR)];[l([(r-.05,0),(r+.14,.05),(r+.22,.16),(r+.12,.28),(r-.05,.32)],(0,0,z),'stone',n=40) for z in(.05,5.6)];x+=crown_round(r,7.7,.65)
    for q in np.arange(9)*2*PI/9+.2:slit(r*math.cos(q),r*math.sin(q),2.9,q-PI/2)
    for q in np.arange(7)*2*PI/7+.5:slit(r*math.cos(q),r*math.sin(q),6.7,q-PI/2,1.)
    for q in np.arange(16)*PI/8:
        for z,k in((1.6,0),(4.5,.2)):put(b((.2,.06,.2),(0,0,0),'shade',0),r*math.cos(q+k),r*math.sin(q+k),z,q+k-PI/2)
    x+=[drum([(1.5,8.5),(1.5,11.4)],16,'brick',BRICK,(-2.3,1.2)),spire(1.8,11.4,1.5,16,(-2.3,1.2))];flag(1.6,-.8,8.6);return x
def tower_house():
    """South-east: a square tower turned dwelling, with an open belvedere under its tiled roof."""
    w=3.7;footing(w,w,1.7);b((2*w,2*w,9.4),(0,0,4.4),'pietra',.03);b((2*w,2*w,3.),(0,0,10.5),'brick',.02);x=[];[b((2*w+.3,2*w+.3,.24),(0,0,z),'stone',.05) for z in(.15,9.1,12.05)]
    for q in range(4):
        def side():
            L=[(w,12.1),(w,15.),(-w,15.),(-w,12.1)]
            for k in(-1,0,1):L+=[(k*2.25-.85,12.1),*arc(k*2.25,13.6,.85,0,PI,12)[::-1],(k*2.25+.85,12.1)]
            slab(L,w-.5,w-.02,'brick');b((.56,.56,2.95),(w-.28,w-.28,13.55),'brick',0);b((2*w-.6,.2,.85),(0,w-.2,12.5),'brick',0);b((2*w-.5,.34,.1),(0,w-.2,12.97),'stone',.02);[quoins(s*w,w+.01,.4,12.,'stone',-s,.66,.1) for s in(-1,1)]
            for k in(-1,0,1):rim(arc(k*2.25,13.6,.85,0,PI,16),w+.02,.2,.1,11,('stone',),r=0)
        group(side,yaw=q*PI/2);group(lambda:(bifora(0,w,9.45,0,1.3,1.9),slit(0,w+.02,3.2)),yaw=q*PI/2)
        def dovecote():[b((.2,.06,.24),(-1.35+.45*i,w,7.1+.42*j),'shade',0) for i in range(7) for j in range(2)];b((3.6,.24,.1),(0,w+.05,6.85),'stone',.02);b((3.6,.2,.1),(0,w+.05,8.),'stone',.02)
        q in(1,2) or group(dovecote,yaw=q*PI/2)
    b((2*w-.2,2*w-.2,.12),(0,0,12.1),'terracotta',0);b((2*w-.3,2*w-.3,.1),(0,0,14.95),'dark wood',0);x+=hip(w,w,15.1,1.9,.7);b((.6,.6,1.3),(1.4,1.2,16.2),'brick',.02);b((.75,.75,.1),(1.4,1.2,16.9),'stone',.02);return x
def tower_slim():
    """North-east: a slender watch tower with swallow-tailed merlons."""
    w=2.75;footing(w+.2,w+.2,1.6);b((2*w,2*w,13.6),(0,0,6.6),'pietra',.03);b((2*w,2*w,5),(0,0,15.8),'brick',.02);[b((2*w+.26,2*w+.26,.22),(0,0,z),'stone',.05) for z in(.1,7.1,13.3)]
    for q in range(4):put(slab([(0,-1.3),(.45,-1.3),(.34,.2),(.1,1.7),(0,1.8)],-w-.1,w+.1,'dark stone'),*[(w,0),(0,w),(-w,0),(0,-w)][q],0,q*PI/2);group(lambda:(bifora(0,w,14.4,0,1.3,2.),slit(0,w+.02,4.2),slit(0,w+.02,9.8)),yaw=q*PI/2);holes((-1.9,1.9),(3,5.6,8.4,11.2),w,q*PI/2)
    crown(w,w,17.9,.55,'swallow','brick');flag(1.6,1.6,18.9);return []
def tower_octagon():
    """North-west: eight sides, banded in brick and stone, with a low tiled roof behind its battlements."""
    r=4.5;n=8;x=[];turn=PI/8
    for z0,z1,m in((.2,2.6,'pietra'),(2.6,3.2,'brick'),(3.2,5.6,'pietra'),(5.6,6.2,'brick'),(6.2,8.9,'pietra')):put(l([(r,z0),(r,z1)],(0,0,0),m,n=8),yaw=turn)
    put(l([(r+1.7,-9.5),(r+.7,-3.6),(r+.12,-.5),(r+.05,.2)],(0,0,0),'rubble',n=8),yaw=turn);[put(l([(r-.05,0),(r+.18,.04),(r+.22,.18),(r-.05,.26)],(0,0,z),'stone',n=8),yaw=turn) for z in(.08,7.9)];h=r*math.cos(turn)
    for q in np.arange(8)*PI/4:
        def side():
            g=2*(r+.5)*math.sin(turn)/4;[put(bay(g,.5,.5,'pietra'),-1.5*g+g*i,h-.02,8.35) for i in range(4)];[put(bracket(.24,.48,.7),-g+g*i,h-.03,8.4) for i in range(3)];L=2*(r+.55)*math.sin(turn);b((L,.4,1.),(0,h+.3,9.35),'pietra',0);b((L+.05,.6,.14),(0,h+.24,8.9),'stone',.02);[merlon(k*L*.27,h+.28,9.85,0,'plain','brick',.95) for k in(-1,1)];slit(0,h+.02,4.4) if round(q/(PI/4))%2==0 else slit(0,h+.02,6.95,h=1.)
        group(side,yaw=q)
    c(r+.4,.12,(0,0,8.92),'paving',n=24);x.append(spire(3.2,9.7,1.7,24));x.append(drum([(2.9,8.9),(2.9,9.7)],24,'brick',BRICK));return x
def tower_brick():
    """Along the straight runs: a lower round tower, its upper half rebuilt in brick."""
    r=3.6;x=[drum([(r+1.5,-9.5),(r+.7,-4),(r+.14,-.6),(r,.2)],32,'ashlar',RUBBLE),drum([(r,.2),(r,4.6)],32,'ashlar',ASHLAR),drum([(r,4.6),(r,7.)],32,'brick',BRICK)];[l([(0,0),(r+.14,.0),(r+.22,.13),(r+.12,.26),(0,.26)],(0,0,z),'stone',n=36) for z in(.05,4.5)]
    x+=crown_round(r,6.6,.5,mat='brick',layer='brick',colour=BRICK);[slit(r*math.cos(q),r*math.sin(q),2.6,q-PI/2) for q in(.5,PI/2,PI-.5)];[slit(r*math.cos(q),r*math.sin(q),5.7,q-PI/2,.8) for q in(1.05,PI-1.05)];return x
def tower_bastion():
    """West: a low five-sided bastion with a tiled guard house on top."""
    P=[(-4.4,-2.2),(4.4,-2.2),(4.4,1.8),(0,5.4),(-4.4,1.8)];x=[]
    def prism(z0,z1,o0,o1,mat):
        q=np.array(P);k=lambda o:q*(1+o/4.6);V=[(*p,z0) for p in k(o0)]+[(*p,z1) for p in k(o1)];return mesh('prism',V,[(i,(i+1)%5,(i+1)%5+5,i+5) for i in range(5)]+[(5,6,7,8,9)],mat,False)
    prism(-9.5,.15,1.7,0,'rubble');prism(.1,.36,.2,.2,'stone');prism(.3,5.4,0,0,'pietra');prism(5.4,5.65,.25,.25,'stone');prism(5.6,6.6,.12,.12,'brick')
    for p,q in zip(P,P[1:]+P[:1]):
        p,q=np.array(p)*1.026,np.array(q)*1.026;d=q-p;L=np.hypot(*d);yaw=math.atan2(d[1],d[0]);n=max(2,round(L/2.));inn=np.array((-d[1],d[0]))/L*.24;[merlon(*(p+d*(i+.5)/n+inn),6.6,yaw,'plain','brick') for i in range(n)];o=np.array((d[1],-d[0]))/L;m=(p+q)/2/1.026
        if m[1]>-2:slit(*(m+o*.02),2.7,math.atan2(o[1],o[0])-PI/2)
    b((5.6,3.4,2.4),(0,-.1,7.7),'stucco',.02);x+=hip(2.8,1.7,8.95,1.25,.5,1.2);[b((.7,.06,1.),(s*1.5,1.61,7.8),'window',0) for s in(-1,1)];[b((.9,.12,.1),(s*1.5,1.65,7.25),'stone',.01) for s in(-1,1)];return x
def turret():
    """Round lookout where the wall steps down to the belvedere."""
    r=1.75;x=[drum([(r+1.3,-9.5),(r+.5,-3.4),(r+.08,-.4),(r,.2)],24,'ashlar',RUBBLE),drum([(r,.2),(r,6.4)],24,'ashlar',ASHLAR),spire(r+.42,7.6,1.9,24)];[l([(0,0),(r+.13,0),(r+.18,.1),(r+.1,.22),(0,.22)],(0,0,z),'stone',n=24) for z in(.05,4.6,6.3)];l([(r-.12,6.5),(r-.12,7.6),(0,7.6)],(0,0,0),'shade',n=24);[put(b((.34,.34,1.1),(0,0,0),'brick',.02),(r-.17)*math.cos(q),(r-.17)*math.sin(q),7.03,q) for q in np.arange(8)*PI/4];l([(r-.02,7.4),(r+.04,7.42),(r+.04,7.62),(r-.02,7.62)],(0,0,0),'stone',n=24)
    for q in np.arange(5)*2*PI/5+.4:slit(r*math.cos(q),r*math.sin(q),2.8,q-PI/2,.9)
    return x
def noble_tower(w,h,top):
    """A family's tower among the roofs, h high: bare masonry, a few windows, holes where galleries once hung."""
    def f():
        x=[];m=h*.62;b((2*w,2*w,m+1),(0,0,m/2-.5),'pietra',.03);b((2*w,2*w,h-m),(0,0,(h+m)/2),'brick' if top!='roof' else 'pietra',.02)
        for q in range(4):
            def side():
                for z in(m-3.5,h-4.4):bifora(0,w,z,0,1.2,1.9) if z>m or q%2 else slit(0,w+.02,z+1)
                holes((-w*.62,w*.62),(m-6,m-3.,m+.8,h-2.6),w);b((1.5,.12,.2),(0,w+.03,m-6.4),'stone',.02);b((.8,.05,1.5),(0,w,m-7.3),'shade',0);[b((.2,.14,1.7),(s*.5,w+.02,m-7.3),'stone',0) for s in(-1,1)]
            group(side,yaw=q*PI/2)
        b((2*w+.2,2*w+.2,.2),(0,0,m),'stone',.04)
        if top=='roof':b((2*w+.3,2*w+.3,.25),(0,0,h),'stone',.04);return hip(w,w,h+.2,1.7,.6)
        if top=='battlements':crown(w,w,h-.4,.45,'swallow','brick',.9);return x
        b((2*w+.5,2*w+.5,.3),(0,0,h),'stone',.05);[b((2*w+.3,.3,1.),(0,s*(w),h+.6),'brick',0) for s in(-1,1)];[b((.3,2*w-.3,1.),(s*w,0,h+.6),'brick',0) for s in(-1,1)];[b((2*w+.5,.44,.1),(0,s*w,h+1.13),'stone',.02) for s in(-1,1)];[b((.44,2*w-.44,.1),(s*w,0,h+1.13),'stone',.02) for s in(-1,1)];b((2*w-.3,2*w-.3,.3),(0,0,h+.3),'soil',0);return x
    return f
def road_pier():
    """Stone post with a ball where the walled ramp ends."""
    footing(.42,.42,.9,'pietra',-.1);b((.8,.8,1.21),(0,0,.77),'pietra',.02);b((.94,.94,.16),(0,0,.08),'stone',.02);b((.96,.96,.14),(0,0,1.45),'stone',.03);b((.7,.7,.1),(0,0,1.56),'stone',.02);l([(.0,0),(.2,0),(.13,.08),(.3,.26),(.34,.42),(.3,.58),(.16,.72),(0,.76)],(0,0,1.6),'stone',n=16)
def buttress_up_to(top,mat='pietra'):
    """Sloping pier against the wall's foot, ending in a stone slope at top."""
    s=lambda z:.62+(top-z)*.155
    def f():put(slab([(-.3,-9.5),(s(-9.5),-9.5),(s(top-1),top-1),(.02,top),(-.3,top)],-.85,.85,mat),yaw=PI/2);k=s(top-1);put(slab([(k-.02,top-1.1),(k+.09,top-1.04),(k+.09,top-.92),(.02,top+.18),(-.1,top+.18),(-.1,top)],-.94,.94,'stone'),yaw=PI/2)
    return f

FACADE={'window_plain':window_plain,'window_cornice':window_cornice,'window_arch':window_arch,'window_grille':window_grille,'shutters_open':shutters_open,'shutters_closed':shutters_closed,'shutters_ajar':shutters_ajar,'shutters_tall':shutters_tall,
 'balcony_iron':balcony_iron,'balcony_long':balcony_long,'balcony_stone':balcony_stone,'juliet':juliet,'flowerbox':flowerbox,'door_house':door_house,'door_plain':door_plain,'portone':portone,'garage':garage,
 'shop_bakery':shop_bakery,'shop_grocer':shop_grocer,'shop_wine':shop_wine,'shop_books':shop_books,'shop_fashion':shop_fashion,'awning':awning,'canopy':canopy,'wall_lamp':wall_lamp,'sign_poste':bracket_sign(13),'sign_menu':bracket_sign(10),'neon_cross':neon_cross,
 'aircon':aircon,'dish':dish,'meters':meters,'shrine':shrine,'letterboxes':letterboxes,'washing_a':washing(1),'washing_b':washing(5),'washing_c':washing(9),'festoon':festoon,'bunting':bunting,'buttress':buttress,
 'chimney':chimney,'chimney_pots':chimney_pots,'flue':flue,'antenna':antenna,'dormer':dormer,'ivy':ivy,'bougainvillea':bougainvillea,'window_small':window_small,'loggia':loggia,'washing_rack_a':washing_rack(4),'washing_rack_b':washing_rack(11),'washing_rack_c':washing_rack(17),'ivy_wall':ivy_wall,'caper':caper}
STREET={'lamp_post':lamp_post,'bollard_stone':bollard_stone,'bench':bench,'bin':bin_iron,'postbox':postbox,'cafe_table':cafe_table,'chair':chair,'parasol':parasol,'menu_board':menu_board,
 'pot_flowers':pot_flowers,'pot_olive':pot_olive,'pot_lemon':pot_lemon,'box_hedge':box_hedge,'cypress':cypress,'pine':pine,'plane_tree':plane_tree,'orange_tree':orange_tree,'tree_grate':tree_grate,'scooter':scooter,'bicycle':bicycle,'cone':cone,'barrier':barrier,
 'crates':crates,'stall_fruit':stall(fruit),'stall_cheese':stall(cheeses),'stall_flowers':stall(flowers),'barrel':barrel,'kiosk':kiosk,'phone_box':phone_box,'fountain':fountain,'nasone':nasone,'statue':statue,
 'sign_no_entry':sign_post(0),'sign_one_way':sign_post(1),'sign_limit':sign_post(2),'sign_parking':sign_post(3),'sign_no_parking':sign_post(4,1),'mirror_post':mirror_post,'manhole':manhole,'drain':drain,'well':well,'balustrade':balustrade,'flower_cart':flower_cart,
 'ladder':ladder,'gas_bottles':gas_bottles,'sacks':sacks,'cable_reel':cable_reel,'pigeon':pigeon,'church':church,'campanile':campanile,'gate':gate}
BIG={'gate_tower':gate_tower,'gate_twin':gate_twin,'gate_clock':gate_clock,'tower_round':tower_round,'tower_house':tower_house,'tower_slim':tower_slim,'tower_octagon':tower_octagon,'tower_brick':tower_brick,'tower_bastion':tower_bastion,'turret':turret,'wall_buttress':buttress_up_to(3.6),'road_pier':road_pier,'noble_garden':noble_tower(2.8,28,'garden'),'noble_tall':noble_tower(2.6,36,'battlements'),'noble_short':noble_tower(2.4,22,'roof'),'terrace_buttress':buttress_up_to(-.6)}   # become part of the town's own mesh
WHOLE={'church','campanile','gate','fountain',*BIG}                     # always drawn in full

def build(only=None):
    out={}
    for name,fn in {**FACADE,**STREET,**BIG}.items():
        if only and name not in only:continue
        near=make(fn);out[name]=[near,near if name in WHOLE else make(fn,False)]
    return out
def make(fn,fine=True):
    """Run one model function in an empty scene and gather everything it made."""
    global FINE,rng,R
    FINE=fine;rng=np.random.default_rng(7);R=random.Random(7);clear();extra=[]
    def walk(v):
        if isinstance(v,dict):extra.append(v if fine else sparse(v))
        elif isinstance(v,(list,tuple)):[walk(q) for q in v]
    walk(fn());solid=[]
    if any(o.type=='MESH' for o in bpy.data.objects):
        P,N,M=carkit._gather(False);solid=[soup(*(carkit._reduce(P,N,M,700) if not fine and len(P)>900 else (P,N,M)),TOWN)]
    return join(solid+extra)
def sparse(s):
    """Distant foliage: every second leaf card, a little larger."""
    if s['k'][0,0]!=KINDS.index('leaf'):return s
    q={f:s[f].reshape(-1,2,*s[f].shape[1:])[::2].copy() for f in FIELDS};m=q['p'].mean((1,2),keepdims=True);q['p']=m+(q['p']-m)*1.4
    return {f:q[f].reshape(-1,*s[f].shape[1:]) for f in FIELDS}
if __name__=='__main__':
    begin();A=build(sys.argv[sys.argv.index('--')+1].split(',') if '--' in sys.argv else None)
    for k,(n,f) in A.items():print('ASSET',k,len(n['p']),len(f['p']),np.round(n['p'].reshape(-1,3).min(0),2),np.round(n['p'].reshape(-1,3).max(0),2))
    print('TOTAL',len(A),'assets')
