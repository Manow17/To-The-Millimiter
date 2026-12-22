"""Paint the town's texture set: python GS-Drive/town/textures.py

Every surface is synthesised here, tileable, as one layer of a texture array. Two WebP files per layer land in
dist/assets: town_<name>.webp (colour, alpha for leaves) and town_<name>_n.webp (normal x, normal y, roughness).
layers.py gives the order in the array and the metres one tile covers.
"""
import sys
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from layers import LAYERS, SHOPS

N=1024
OUT=Path(__file__).resolve().parents[1]/'dist'/'assets'
y,x=np.mgrid[0:N,0:N]/N   # y runs down the picture

def noise(freq,seed,octaves=5,gain=.5,stretch=(1,1)):
    """Tileable gradient-free value noise, 0..1."""
    total=np.zeros((N,N));amp=1;norm=0
    for o in range(octaves):
        fx,fy=int(freq*stretch[0])*2**o,int(freq*stretch[1])*2**o
        if max(fx,fy)>N//2:break
        g=np.random.default_rng(seed*31+o).random((fy,fx));u,v=x*fx,y*fy;i,j=u.astype(int),v.astype(int)
        s,t=u-i,v-j;s,t=s*s*(3-2*s),t*t*(3-2*t);at=lambda a,b:g[b%fy,a%fx]
        total+=amp*((at(i,j)*(1-s)+at(i+1,j)*s)*(1-t)+(at(i,j+1)*(1-s)+at(i+1,j+1)*s)*t);norm+=amp;amp*=gain
    return total/norm
step=lambda a,b,v:(lambda t:t*t*(3-2*t))(np.clip((v-a)/(b-a),0,1))
def rgb(c,v=1):return np.asarray(c)[None,None]*(np.asarray(v)[...,None] if np.ndim(v) else v)
def blend(a,b,t):return a+(b-a)*t[...,None]
def normal(height,metres,depth):
    """Tangent-space normal xy (0..1) of a height field 0..1 covering metres, depth metres deep."""
    k=depth*N/metres/2;dx=(np.roll(height,-1,1)-np.roll(height,1,1))*k;dy=(np.roll(height,1,0)-np.roll(height,-1,0))*k
    l=np.sqrt(dx*dx+dy*dy+1);return -dx/l*.5+.5,-dy/l*.5+.5
def save(name,colour,height,rough,depth,alpha=None):
    size=dict(LAYERS)[name];nx,ny=normal(height,size,depth)
    c=np.clip(colour,0,1)*255;c=c if alpha is None else np.dstack([c,alpha*255])
    Image.fromarray(c.round().astype(np.uint8)).save(OUT/f'town_{name}.webp',quality=86,method=6,exact=True)
    n=np.dstack([nx,ny,np.clip(rough*np.ones((N,N)),0,1)])*255
    Image.fromarray(n.round().astype(np.uint8)).save(OUT/f'town_{name}_n.webp',quality=88,method=6)
    print(name,(OUT/f'town_{name}.webp').stat().st_size//1024,'+',(OUT/f'town_{name}_n.webp').stat().st_size//1024,'KB')

def cells(px,py,nx,ny,jitter,seed,stagger=.5):
    """Voronoi stones on a staggered nx x ny lattice (ny even): edge distance, stone id."""
    r=np.random.default_rng(seed);ox,oy=(r.random((2,ny,nx))-.5)*jitter;u,v=px*nx,py*ny;row=np.floor(v).astype(int)
    f1=np.full(u.shape,9.);f2=f1.copy();who=np.zeros(u.shape,int)
    for dj in(-1,0,1):
        j=row+dj;shift=stagger*(j%2);col=np.floor(u-shift).astype(int)
        for di in(-1,0,1):
            i=col+di;a,b=j%ny,i%nx;d=np.maximum(abs(u-shift-(i+.5+ox[a,b])),abs(v-(j+.5+oy[a,b])))*.75+.25*np.hypot(u-shift-(i+.5+ox[a,b]),v-(j+.5+oy[a,b]))
            near=d<f1;f2=np.where(near,f1,np.minimum(f2,d));who=np.where(near,a*nx+b,who);f1=np.where(near,d,f1)
    return f2-f1,who
def courses(rows,seed,widths,wobble=0):
    """Masonry of uneven courses: joint distance in tile units, block id. rows: relative heights."""
    r=np.random.default_rng(seed);h=np.cumsum([0,*rows]);h=h/h[-1];yy=(y+wobble)%1;d=np.full((N,N),9.);who=np.zeros((N,N),int);k=0
    for a,b in zip(h,h[1:]):
        w=r.uniform(*widths,64);w=w[:max(2,int(np.searchsorted(np.cumsum(w),1)))];c=np.cumsum([0,*w]);c=c/c[-1];off=r.random()
        xx=(x+off+wobble)%1;row=(yy>=a)&(yy<b);i=np.clip(np.searchsorted(c,xx[row],'right')-1,0,len(w)-1)
        d[row]=np.minimum(np.minimum(xx[row]-c[i],c[i+1]-xx[row]),np.minimum(yy[row]-a,b-yy[row]));who[row]=k+i;k+=len(w)
    return d,who
per=lambda who,seed:np.random.default_rng(seed).random(who.max()+1)[who]

def plain():
    n=noise(64,1,3);save('plain',rgb((1,1,1),.97+.03*n),n,.5,.0002)
def plaster():
    big,fine,streak=noise(3,2),noise(64,3,4),noise(24,4,4,stretch=(1,.12));trowel=noise(9,5,4,stretch=(1,.6))
    c=blend(rgb((1,1,1),.86+.12*big+.05*(fine-.5)),rgb((.80,.76,.70)),step(.52,.8,streak)*.38);c=blend(c,rgb((.93,.89,.82)),step(.55,.75,trowel)*.5)
    crack=np.exp(-(abs(noise(5,6,5)-.5)/.0035)**2)*step(.5,.62,noise(3,7));c*=(1-.35*crack)[...,None]
    save('plaster',c,.55*trowel+.35*fine+.1*big-.5*crack,.86+.1*(fine-.5),.007)
def brick_field():
    warp=(noise(10,8)-.5)*.004;rows=26;v=(y+warp)*rows;j=np.floor(v).astype(int)%rows;u=(x+warp)*8+.5*(j%2);i=np.floor(u).astype(int)%8
    d=np.minimum(np.minimum(u%1,1-u%1)*.25,np.minimum(v%1,1-v%1)*.077);who=j*8+i;face=step(.003,.0085,d)
    a,b=per(who,9),per(who,10);grain=noise(80,11,3);c=blend(rgb((.52,.27,.17)),rgb((.68,.43,.29)),a);c=blend(c,rgb((.36,.20,.15)),step(.8,1,b)*.7)*(.86+.28*grain)[...,None]
    return blend(rgb((.62,.57,.49),.85+.3*grain),c,face),face*(.75+.25*a)+.15*grain,.9-.05*face
def brick():c,h,r=brick_field();save('brick',c,h,r,.011)
def peeling():
    b,bh,br=brick_field();f=noise(3,12,7,.55);edge=step(.545,.56,f);rim=step(.50,.545,f)*(1-edge);fine=noise(64,13,4);streak=noise(20,14,4,stretch=(1,.12))
    c=rgb((.93,.90,.84),.82+.16*noise(4,15)+.06*(fine-.5));c=blend(c,rgb((.66,.60,.52)),step(.45,.8,streak)*.45);c=blend(c,rgb((.72,.67,.60)),rim*.8)
    save('peeling',blend(c,b*.95,edge),(1-edge)*(.75+.2*fine)+edge*bh*.55,.88,.022)
def ashlar():
    d,who=courses([1,1.25,.9,1.1,1.3,.95,1.1],16,(.14,.30),(noise(6,17)-.5)*.012);face=step(.002,.011,d);a,b=per(who,18),per(who,19);g=noise(28,20,5);p=noise(90,21,3)
    c=blend(rgb((.60,.54,.44)),rgb((.76,.71,.61)),a);c=blend(c,rgb((.52,.50,.47)),step(.75,1,b)*.8)*(.76+.42*g)[...,None]
    save('ashlar',blend(rgb((.50,.45,.37),.8+.3*g),c,face),face*(.55+.25*a)+.3*g+.05*p,.9-.06*a,.035)
def cobbles():
    arc=np.sqrt(np.maximum(0,.55-((x*2)%1-.5)**2))*.42;wob=(noise(8,22)-.5)*.006;e,who=cells(x+wob,(y+arc+wob)%1,24,24,.34,23);face=step(.05,.30,e)
    a,b=per(who,24),per(who,25);g=noise(60,26,4);dirt=noise(4,27)
    c=blend(rgb((.27,.265,.265)),rgb((.45,.43,.41)),a);c=blend(c,rgb((.44,.35,.30)),step(.72,1,b)*.7)*(.80+.34*g)[...,None];j=rgb((.24,.21,.17),.75+.5*g)
    c=blend(j,c,step(.04,.16,e))*(.82+.30*dirt)[...,None];save('cobbles',c,face*(.72+.28*a)+.10*g,.86-.26*face*(.6+.4*a)+.1*dirt,.019)
def slabs():
    d,who=courses([1.1,.9,1.2,1,.85],28,(.20,.36),(noise(5,29)-.5)*.006);face=step(.0012,.006,d);a,b=per(who,30),per(who,31);g=noise(40,32,5);worn=noise(5,33)
    c=blend(rgb((.45,.43,.40)),rgb((.60,.57,.52)),a);c=blend(c,rgb((.40,.41,.43)),step(.7,1,b)*.7)*(.80+.34*g)[...,None]
    save('slabs',blend(rgb((.22,.20,.17)),c,face)*(.86+.24*worn)[...,None],face*(.8+.15*a)+.12*g,.80-.18*face*worn,.012)
def roof():
    cols,rows=10,6;u,v=x*cols,y*rows;i=np.floor(u).astype(int)%cols;s=abs(u%1-.5)*2;cover=np.sqrt(np.maximum(0,1-(s/.62)**2));pan=.16*(1-np.sqrt(np.maximum(0,1-((1-s)/.42)**2)));on=s<.62
    jog=np.random.default_rng(34).random(cols)[i]*.12;vv=v+jog+np.where(on,0,.5);j=np.floor(vv).astype(int)%rows;t=vv%1
    who=j*cols+i+np.where(on,0,rows*cols);a,b=per(who,35),per(who,36);g=noise(30,37,5);moss=noise(6,38,6)
    c=blend(rgb((.60,.31,.19)),rgb((.78,.50,.33)),a);c=blend(c,rgb((.46,.30,.23)),step(.7,1,b)*.7);c=blend(c,rgb((.50,.47,.36)),step(.56,.72,moss)*.55)*(.78+.4*g)[...,None]
    shade=np.where(on,.55+.45*cover,.40)*(1-.5*np.exp(-t*14));save('roof',c*shade[...,None],np.where(on,.25+.6*cover,pan)+.15*t,.9,.075)
def planks():
    k=8;u=x*k;i=np.floor(u).astype(int)%k;e=np.minimum(u%1,1-u%1);face=step(.015,.06,e);a=np.random.default_rng(39).random(k)[i];grain=noise(48,40,4,stretch=(1,.06));wear=noise(6,41,5)
    c=rgb((1,1,1),(.78+.18*a)*(.72+.42*grain));c=blend(rgb((.12,.11,.10)),c,face);save('planks',blend(c,c*rgb((.80,.76,.70)),step(.55,.75,wear)*.6),face*.8+.2*grain,.62+.25*grain,.006)
def fabric():
    w=.5+.25*np.sin(x*N*np.pi/4)*np.cos(y*N*np.pi/4)+.25*noise(48,42,3);save('fabric',rgb((1,1,1),.88+.12*w),w,.92,.0006)
def travertine():
    band=noise(5,43,6,stretch=(.35,2.4));hole=step(.70,.76,noise(36,44,3,stretch=(.6,1.6)))*step(.45,.6,band);fine=noise(70,45,3)
    c=blend(rgb((.80,.74,.63)),rgb((.93,.89,.80)),band)*(.93+.1*fine)[...,None];save('travertine',c*(1-.24*hole)[...,None],.6+.2*fine-.6*hole,.62+.3*hole,.006)
def asphalt():
    g=noise(256,46,2);m=noise(120,47,3);big=noise(4,48);patch=step(.60,.605,noise(2,49,3));crack=np.exp(-(abs(noise(6,50,5)-.5)/.004)**2)*step(.48,.6,noise(3,51))
    c=rgb((.25,.245,.24),(.72+.35*g+.2*(m-.5))*(.85+.25*big)*(1-.22*patch))*(1-.5*crack)[...,None];save('asphalt',c,.6*g+.3*m-.8*crack,.93-.05*patch,.006)

def leaves():
    """Four foliage clusters: olive, broad leaf, pine needles, bougainvillea."""
    S=2;im=Image.new('RGBA',(N*S,N*S));d=ImageDraw.Draw(im);r=np.random.default_rng(52);H=N*S//2
    def leaf(cx,cy,l,w,a,c):
        t=np.linspace(0,1,9);side=np.sin(np.pi*t**.8)*w;ca,sa=np.cos(a),np.sin(a);P=[(l*t_,s_) for t_,s_ in zip(t,side)]+[(l*t_,-s_) for t_,s_ in zip(t[::-1],side[::-1])]
        d.polygon([(cx+p*ca-q*sa,cy+p*sa+q*ca) for p,q in P],fill=(*[int(v) for v in c],255));d.line([(cx,cy),(cx+l*.92*ca,cy+l*.92*sa)],fill=(*[int(min(255,v*1.25)) for v in c],255),width=max(1,int(w*.16)))
    def tone(c):return np.clip(np.array(c)*r.uniform(.62,1.25)*(1+r.normal(0,.05,3)),0,255)
    for q,(n,l,w,cols) in enumerate([(420,150,19,[(104,122,82),(134,148,108),(82,102,62)]),(210,190,62,[(74,108,38),(98,132,48),(56,86,32)]),(900,230,5,[(48,82,40),(68,102,46),(38,66,36)]),(330,105,40,[(196,38,112),(214,64,136),(168,26,94),(74,104,44)])]):
        x0,y0=(q%2)*H+H/2,(q//2)*H+H/2
        for k in range(n):
            rad=H*.36*r.random()**.75;a=r.random()*2*np.pi;leaf(x0+rad*np.cos(a),y0+rad*np.sin(a),l*r.uniform(.55,1)*.8,w*r.uniform(.7,1.1),a+r.normal(0,.9),tone(cols[r.integers(len(cols))]))
    im=im.resize((N,N),Image.LANCZOS);a=np.asarray(im)/255.;al=a[...,3];blur=np.asarray(im.filter(ImageFilter.GaussianBlur(14)))/255.;w=blur[...,3:];c=np.where(al[...,None]>.4,a[...,:3],blur[...,:3]/np.maximum(w,.02))
    save('leaves',c,a[...,:3].mean(2),.72,.003,al)

FONT=Path('C:/Windows/Fonts')
def font(name,size):return ImageFont.truetype(str(FONT/name),size)
def signs():
    """Twenty shop boards, 2 columns x 10 rows, each 512 x 102 px."""
    styles=[((38,66,48),(236,222,184),'georgiab.ttf'),((120,28,26),(245,232,200),'georgiab.ttf'),((236,226,200),(120,40,30),'BOD_BLAR.TTF'),((22,44,78),(240,232,210),'georgiab.ttf'),((30,28,26),(214,176,92),'georgiaz.ttf'),((228,214,176),(44,62,44),'georgiab.ttf')]
    im=Image.new('RGB',(N,N),(30,28,26));d=ImageDraw.Draw(im)
    for k,t in enumerate(SHOPS):
        bg,fg,f=styles[k%6];f=f if (FONT/f).exists() else 'georgiab.ttf';X,Y=(k%2)*512,k//2*102;d.rectangle((X,Y,X+511,Y+101),fill=bg);d.rectangle((X+9,Y+9,X+502,Y+92),outline=fg,width=3);s=64
        while d.textlength(t,font(f,s))>462:s-=2
        d.text((X+256,Y+50),t,fg,font(f,s),anchor='mm')
    a=np.asarray(im)/255.*(.90+.12*noise(20,53))[...,None];save('signs',a,noise(40,54,3),.45,.0006)
def posters():
    """A 4 x 4 atlas of 256 px cells: road signs, street-name slabs, posters, menus, dials, tiles."""
    im=Image.new('RGB',(N,N),(236,232,222));d=ImageDraw.Draw(im);B='arialbd.ttf';G='georgiab.ttf';box=lambda k:((k%4)*256,(k//4)*256)
    def T(k,s,yy,size,c,f=B,x0=128):X,Y=box(k);d.text((X+x0,Y+yy),s,c,font(f,size),anchor='mm')
    def disc(k,r,c,c2=None,w=0):X,Y=box(k);d.ellipse((X+128-r,Y+128-r,X+128+r,Y+128+r),fill=c,outline=c2,width=w)
    def rect(k,a,b,c,e,col):X,Y=box(k);d.rectangle((X+a,Y+b,X+c,Y+e),fill=col)
    disc(0,127,(190,20,24));rect(0,40,104,216,152,(245,245,240))                                         # no entry
    rect(1,0,0,255,255,(20,70,150));X,Y=box(1);d.polygon([(X+40,Y+104),(X+150,Y+104),(X+150,Y+62),(X+222,Y+128),(X+150,Y+194),(X+150,Y+152),(X+40,Y+152)],fill=(245,245,240))   # one way
    disc(2,127,(245,245,240),(190,20,24),26);T(2,'30',128,118,(20,20,22))                                # limit
    rect(3,0,0,255,255,(20,70,150));T(3,'P',132,220,(245,245,240))
    disc(4,127,(20,70,150),(190,20,24),24);X,Y=box(4);d.line((X+44,Y+44,X+212,Y+212),fill=(190,20,24),width=24)   # no parking
    for k,(a,b) in {5:('VIA DEI','TIGLI'),6:('PIAZZA','DEL POZZO')}.items():
        rect(k,0,0,255,255,(232,226,212));X,Y=box(k);d.rectangle((X+10,Y+10,X+245,Y+245),outline=(60,58,54),width=4);T(k,a,92,44,(40,38,36),G);T(k,b,156,44 if len(b)<8 else 38,(40,38,36),G)
    for k,(bg,fg,h,l) in {7:((206,70,38),(250,236,200),'SAGRA',['DEL','LIMONE','12-14 LUGLIO']),8:((28,62,88),(244,214,130),'CIRCO',['ORIONE','OGNI SERA','ORE 21']),9:((230,186,70),(60,30,24),'OPERA',['IN PIAZZA','SABATO','ORE 20'])}.items():
        rect(k,0,0,255,255,bg);X,Y=box(k);d.ellipse((X+72,Y+92,X+184,Y+204),fill=tuple(int(v*.8+30) for v in bg));T(k,h,50,64,fg,G);[T(k,t,120+i*44,32,fg,G) for i,t in enumerate(l)]
    rect(10,0,0,255,255,(28,30,28));T(10,'OGGI',36,40,(240,236,220),G);[T(10,t,84+i*40,26,(226,222,206),G) for i,t in enumerate(['Ribollita  8','Pici al ragù  11','Tagliata  18','Tiramisù  6'])]
    disc(11,126,(238,232,214),(70,64,56),10);X,Y=box(11)                                               # clock face
    for h in range(12):a=h*np.pi/6;d.line((X+128+92*np.sin(a),Y+128-92*np.cos(a),X+128+110*np.sin(a),Y+128-110*np.cos(a)),fill=(40,36,32),width=9 if h%3==0 else 5)
    for a,l,w in((10.15*np.pi/6,58,10),(np.pi/3,88,7)):d.line((X+128,Y+128,X+128+l*np.sin(a),Y+128-l*np.cos(a)),fill=(30,28,26),width=w)
    X,Y=box(12)                                                                                          # majolica
    for i in range(4):
        for j in range(4):a,b=X+i*64,Y+j*64;d.rectangle((a,b,a+63,b+63),fill=(238,234,220),outline=(196,190,176));d.ellipse((a+14,b+14,a+50,b+50),outline=(28,74,142),width=6);d.polygon([(a+32,b+20),(a+44,b+32),(a+32,b+44),(a+20,b+32)],fill=(222,164,40))
    rect(13,0,0,255,255,(196,24,28));T(13,'POSTE',128,58,(246,240,226));rect(14,0,0,255,255,(30,120,60));T(14,'+',116,300,(246,246,240))
    X,Y=box(15)
    for i in range(6):rect(15,8+i%3*82,8+i//3*124,82+i%3*82,124+i//3*124,[(212,60,44),(240,234,214),(46,84,120),(232,190,84),(96,120,70),(120,70,96)][i]);[rect(15,16+i%3*82,60+i//3*124+q*12,72+i%3*82,65+i//3*124+q*12,(60,56,50)) for q in range(4)];rect(15,16+i%3*82,18+i//3*124,72+i%3*82,50+i//3*124,(140,132,120))
    save('posters',np.asarray(im)/255.,noise(40,55,3),.55,.0004)

def valley():
    """The view from the belvedere as a full panorama: evening sky, thin cloud and seven ridges of hazy hills."""
    W,H=4096,1024;u=np.arange(W)/W;el=(.5-np.arange(H)/H)*np.pi;E=el[:,None]*np.ones((1,W));rng=np.random.default_rng(60)   # rows cover -90..90 degrees
    t=np.clip(E/1.2,0,1)**.55;sky=np.array((.93,.83,.70))+(np.array((.27,.47,.76))-np.array((.93,.83,.70)))*t[...,None]
    big=noise(4,61,8,.55);h=np.maximum(np.tan(np.clip(E,.03,1.5)),.03);az=u[None]*2*np.pi;px,py=np.cos(az)/h*.16,np.sin(az)/h*.16
    c=big[(py*N).astype(int)%N,(px*N).astype(int)%N];c=step(.50,.74,c)*step(.02,.16,E)*.75;sky=blend(sky,rgb((1.,.95,.88),.93+.07*c),c)
    def ridge(seed,base,amp,f):
        y=sum(amp/2**o*np.interp((u*f*2**o)%(f*2**o),np.arange(f*2**o+1),np.r_[(r:=np.random.default_rng(seed*9+o).random(f*2**o)),r[:1]]) for o in range(6));return base+y
    for k in range(7):
        far=1-k/6;top=ridge(70+k,.012-.034*k,.12*(.35+.65*far),4+k);col=np.array((.33,.37,.20))*(1-far)+np.array((.66,.69,.72))*far;m=step(0,.0022,top[None]-E)
        tex=noise(10+4*k,80+k,5,stretch=(1,3))[(np.arange(H)*3)%N][:,(np.arange(W)*(2+k))%N];sky=blend(sky,rgb(col,1)*(1+.5*(tex-.5)*(1-far*.7))[...,None],m)
    im=Image.fromarray((np.clip(sky,0,1)*255).astype(np.uint8));im.save(OUT/'town_sky.webp',quality=84,method=6);print('sky',(OUT/'town_sky.webp').stat().st_size//1024,'KB')

if __name__=='__main__':
    for name,_ in LAYERS:
        if len(sys.argv)<2 or name in sys.argv[1:]:globals()[name]()
    if len(sys.argv)<2 or 'valley' in sys.argv:valley()
