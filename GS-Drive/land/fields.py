"""Fields and woods: parcels with their crops, hedges and trees, the colour of the ground and the shade the trees throw."""
import numpy as np
from terrain import *

ESTATE=520                                   # size of an estate in metres
KINDS=('meadow','pasture','stubble','ploughed','vines','olives','sunflowers','lavender','wild')
#         seen from above (sRGB)   soil  dry
LOOK={'meadow':((.60,.57,.33),.05,.15),'pasture':((.43,.47,.23),0,0),'stubble':((.79,.67,.40),.10,.9),'ploughed':((.60,.49,.38),.95,0),'vines':((.40,.43,.21),.45,.05),
      'olives':((.57,.54,.33),.3,.25),'sunflowers':((.50,.46,.17),.55,.1),'lavender':((.47,.41,.42),.6,.1),'wild':((.53,.50,.29),.1,.2)}
TALL={'cypress_a':(13,2.2),'cypress_b':(9,1.8),'olive_a':(5,5),'olive_b':(4.8,5),'oak_a':(11,11),'oak_b':(9,9),'forest_a':(14,8),'forest_b':(13,8),'pine':(13,10),'poplar':(17,4)}   # height, width

def parcels(x,y,rng):
    """Farmland: estates of all shapes, each cut into strips and the strips into fields. Gives every field's middle, which field a point is in and how far its border is."""
    n=int(2*HALF/ESTATE)+3;sx,sy=np.meshgrid(np.arange(n),np.arange(n));sites=np.stack([(sx-1+rng.uniform(.1,.9,sx.shape))*ESTATE-HALF,(sy-1+rng.uniform(.1,.9,sx.shape))*ESTATE-HALF],-1).astype('f4')
    u,v=x+38*noise(x,y,420,41,3),y+38*noise(x,y,420,42,3);u,v=u.astype('f4'),v.astype('f4');i,j=((u+HALF)//ESTATE).astype(int)+1,((v+HALF)//ESTATE).astype(int)+1
    d1=np.full(x.shape,1e9,'f4');d2=d1.copy();who=np.zeros(x.shape,int)
    for dj in(-1,0,1):
        for di in(-1,0,1):
            a,b=np.clip(i+di,0,n-1),np.clip(j+dj,0,n-1);q=sites[b,a];d=np.hypot(u-q[...,0],v-q[...,1]);w=d<d1;d2=np.where(w,d1,np.minimum(d2,d));d1=np.where(w,d,d1);who=np.where(w,b*n+a,who)
    border=(d2-d1)/2;lean=rng.uniform(0,np.pi,n*n)[who];deep=rng.uniform(105,185,n*n)[who];q=sites.reshape(-1,2)[who];du,dv=u-q[...,0],v-q[...,1];a,b=du*np.cos(lean)+dv*np.sin(lean),dv*np.cos(lean)-du*np.sin(lean)
    row=np.floor(b/deep+16.5).astype(int);f=b/deep+16.5-row;border=np.minimum(border,np.minimum(f,1-f)*deep);key=who*40+row;wide=rng.uniform(95,260,n*n*40)[key];col=np.floor(a/wide+16.5).astype(int);f=a/wide+16.5-col;border=np.minimum(border,np.minimum(f,1-f)*wide)
    _,first,field=np.unique(key*40+col,return_index=True,return_inverse=True);field=field.reshape(x.shape);size=np.bincount(field.ravel())
    return np.c_[np.bincount(field.ravel(),x.ravel())/size,np.bincount(field.ravel(),y.ravel())/size],field,border,lean.ravel()[first]
def pick(a,x,y):
    """Map value at world points."""
    i,j=(np.clip(((np.asarray(q)+HALF)/MSTEP).astype(int),0,MN-1) for q in(x,y));return a[j,i]
def scatter(rng,step,jitter=.42):
    """One point in every square of the world."""
    a=np.arange(-HALF+step/2,HALF,step);x,y=np.meshgrid(a,a);return (x+rng.uniform(-jitter,jitter,x.shape)*step).ravel(),(y+rng.uniform(-jitter,jitter,x.shape)*step).ravel()

def build(x,y,ground,side,net,sites,placed):
    rng=np.random.default_rng(12);gy,gx=np.gradient(ground,MSTEP);slope=np.hypot(gx,gy);where,who,border,lean=parcels(x,y,rng);town=outside(WALL,x,y)[0]
    wet=np.minimum(along(x,y,river,60)[0],along(x,y,outlet,60)[0]);lake=(shore(x,y)-1)*300;water=np.minimum(wet-9,lake);clear=np.full(x.shape,1e3)
    for q in sites:clear=np.minimum(clear,np.hypot(x-q['at'][0],y-q['at'][1])-q['room'])
    # woods climb the slopes, scrub joins them to the fields
    n1=noise(x,y,520,51,5);wood=smooth((ground-0)/90)*.50+smooth((slope-.24)/.25)*.42+n1*1.25+smooth((np.hypot(x,y*1.12)-1550)/800)*.35-.44
    wood=np.minimum.reduce([wood,(side-7)/14,(water-6)/16,(clear-5)/14,(town-70)/60]);forest=smooth(wood/.10)
    # what each parcel grows
    kind=np.zeros(len(where),int);turn=np.zeros(len(where));k={name:i for i,name in enumerate(KINDS)}
    for i,(px,py) in enumerate(where):
        if max(abs(px),abs(py))>HALF-4:kind[i]=k['wild'];continue
        s,g=pick(slope,px,py),(pick(gx,px,py),pick(gy,px,py));turn[i]=(lean[i]+(np.pi/2 if rng.random()<.4 else 0))%np.pi if s<.16 else np.arctan2(g[0],-g[1])%np.pi;r=rng.random();far=pick(town,px,py)
        vine=min(np.hypot(px-a,py-b) for a,b in((150,-430),(-120,-390),(-640,480),(-1080,-420),(-420,-640),(240,560)))<300
        if far<250:c='olives' if r<.62 else 'meadow'
        elif s>.30:c='wild'
        elif vine and r<.68:c='vines'
        else:c=str(rng.choice(['stubble','ploughed','pasture','meadow','olives','sunflowers','vines','lavender'],p=[.27,.15,.17,.12,.09,.09,.07,.04]))
        kind[i]=k[c]
    for (px,py),c in(((40,-560),'sunflowers'),((330,-560),'lavender'),((560,-330),'sunflowers'),((-300,-480),'stubble'),((250,-200),'stubble'),((90,-250),'ploughed'),((-800,-420),'sunflowers'),((820,-420),'stubble'),((-820,-60),'lavender'),((-300,250),'stubble'),((250,180),'pasture')):
        kind[np.argmin(np.hypot(*(where-(px,py)).T))]=k[c]                    # the views everybody drives past
    crop=kind[who];field=smooth((border-3.4)/1.6)*(1-smooth(wood/.06+.8))*smooth((side-3.5)/1.5)*smooth((water-5)/3)*smooth((clear-1)/2)*smooth((town-14)/4);angle=turn[who]
    # colour
    mottled=noise(x,y,60,61,3);broad=noise(x,y,330,62,3);fine=noise(x,y,11,63,2);tint=np.empty((*x.shape,3));grass=np.array(LOOK['wild'][0])+np.stack([broad*.10+mottled*.05,broad*.035+mottled*.045,broad*.03+mottled*.02],-1)
    base=np.array([LOOK[q][0] for q in KINDS])[crop];tone=(np.random.default_rng(3).normal(0,.035,(len(where),1))+np.random.default_rng(4).normal(0,.012,(len(where),3)))[who]
    across=x*np.sin(angle)-y*np.cos(angle);lines=np.where(np.isin(crop,[k['stubble'],k['ploughed']]),(abs((across/21)%1-.5)<.035)*1.,0)
    base=base+tone+mottled[...,None]*.035+fine[...,None]*.022-lines[...,None]*.075
    tint=grass+(base-grass)*field[...,None];tint+=(np.array((.33,.34,.18))+mottled[...,None]*.05-tint)*forest[...,None]*.85
    rock=smooth((slope-.62)/.25)*(1-.5*forest);tint+=(np.array((.63,.59,.51))+fine[...,None]*.08+mottled[...,None]*.04-tint)*rock[...,None]
    lush=smooth(1-water/26)*(1-forest*.5);tint+=(np.array((.37,.43,.20))+mottled[...,None]*.04-tint)*lush[...,None]*.8;gravel=smooth(1-(water-1)/5);tint+=(np.array((.64,.60,.51))+fine[...,None]*.06-tint)*gravel[...,None]
    dust=smooth(1-side/2.6);yard=smooth(1-(clear+4)/7);track=np.full(x.shape,1e3)
    for q in sites:   # a farm track to the road
        a,b=np.array(q['at'][:2]),np.array(q['road']);n=np.array((a[1]-b[1],b[0]-a[0]))*.12
        for t in np.linspace(0,1,int(np.hypot(*(b-a))/1.5)+2):p=a+(b-a)*t+n*np.sin(t*np.pi);i,j=((p+HALF)/MSTEP).astype(int);s=np.s_[max(j-4,0):j+5,max(i-4,0):i+5];track[s]=np.minimum(track[s],np.hypot(x[s]-p[0],y[s]-p[1]))
    way=smooth(1-(track-1.3)/1.1);bare=np.maximum.reduce([dust,yard*(.8+.2*mottled),way]);tint+=(np.array((.70,.64,.51))+fine[...,None]*.05+mottled[...,None]*.03-tint)*np.clip(bare,0,1)[...,None]*.85
    soil=np.array([LOOK[q][1] for q in KINDS])[crop]*field;dry=np.array([LOOK[q][2] for q in KINDS])[crop]*field+.35*(1-field)*smooth(.5+broad*1.2)*(1-lush)
    soil,dry,floor=(np.where(bare>q,bare,q) if q is soil else q*(1-np.clip(bare,0,1)) for q in(soil,dry,forest*(1-rock)));soil=np.maximum(soil,gravel)
    rows=np.where((field>.5)&(bare<.3)&(gravel<.3),np.round(64+angle/np.pi*190),40)   # 40: nothing runs in rows here
    # plants: (x, y, size, turn 0..1, shade -1..1)
    plants={};keep=np.ones(x.shape,bool)&(side>2)&(clear>1)&(track>3)&(town>4)
    def plant(names,px,py,size=(.8,1.15),yaw=None,room=0,share=None):
        px,py=np.asarray(px,float),np.asarray(py,float);ok=pick(keep,px,py)&(pick(side,px,py)>room)&(pick(clear,px,py)>min(room,3))&(np.maximum(abs(px),abs(py))<HALF-3)&(pick(water,px,py)>.6);px,py=px[ok],py[ok];n=len(px)
        which=rng.choice(len(names),n,p=share);turn_=rng.random(n) if yaw is None else np.broadcast_to(np.asarray(yaw)[ok] if np.ndim(yaw) else yaw,(n,))/(2*np.pi)%1;s=rng.uniform(*size,n)
        for i,name in enumerate(names):w=which==i;plants.setdefault(name,[]).append(np.c_[px[w],py[w],s[w],turn_[w],rng.uniform(-1,1,w.sum())])
    px,py=scatter(rng,9.2);w=pick(wood,px,py);inside=(w>.03)&(rng.random(len(px))<.35+smooth(w/.25));high=pick(ground,px,py)>150
    plant(['forest_a','forest_b','oak_a','oak_b','pine','cypress_b'],px[inside&~high],py[inside&~high],(.72,1.2),room=6,share=[.36,.34,.10,.13,.03,.04]);plant(['forest_a','forest_b','oak_b'],px[inside&high],py[inside&high],(.6,1.0),room=6)
    px,py=scatter(rng,7.);w=pick(wood,px,py);edge=(w>-.16)&(w<.07)&(rng.random(len(px))<.42)|(pick(rock,px,py)>.3)&(rng.random(len(px))<.12);plant(['bush_a','bush_b','broom'],px[edge],py[edge],(.7,1.35),room=2.5,share=[.42,.38,.20])
    hedge=(border<2.6)&(wood<-.05)&(water>16);px,py=scatter(rng,5.2);b=pick(hedge,px,py)&(pick(noise(x,y,150,71,2),px,py)>.02);r=rng.random(len(px))
    plant(['bush_a','bush_b','broom'],px[b&(r<.55)],py[b&(r<.55)],(.7,1.3),room=3,share=[.45,.45,.10]);plant(['oak_a','oak_b','cypress_a','cypress_b','forest_a'],px[b&(r>.90)],py[b&(r>.90)],(.7,1.1),room=6,share=[.3,.35,.1,.1,.15])
    px,py=scatter(rng,48);lone=(pick(np.isin(crop,[k['pasture'],k['meadow'],k['wild']]),px,py))&(rng.random(len(px))<.3)&(pick(wood,px,py)<-.05);plant(['oak_a','oak_b','pine','olive_a'],px[lone],py[lone],(.8,1.15),room=8,share=[.4,.3,.15,.15])
    def rows_of(name,names,apart,step,size=(.92,1.08),inset=3.2,share=None,jitter=0.):
        for i in np.flatnonzero(kind==k[name]):
            facing=turn[i]+np.pi*(name=='sunflowers' and np.dot([-np.sin(turn[i]),np.cos(turn[i])],SUN[:2])<0)   # heads towards the light
            a=np.arange(-170,170,apart);b=np.arange(-170,170,step);u,v=np.meshgrid(b,a);u,v=u.ravel()+rng.normal(0,jitter,u.size),v.ravel()+rng.normal(0,jitter,u.size);c,s=np.cos(turn[i]),np.sin(turn[i]);px,py=where[i,0]+u*c-v*s,where[i,1]+u*s+v*c
            ok=(np.maximum(abs(px),abs(py))<HALF-6);px,py=px[ok],py[ok];ok=(pick(who,px,py)==i)&(pick(border,px,py)>inset)&(pick(field,px,py)>.95);plant(names,px[ok],py[ok],size,None if name=='olives' else facing,inset,share)
    rows_of('vines',['vines'],2.5,5.,(1,1.0001),4.5);rows_of('sunflowers',['sunflowers'],2.2,4.,(.88,1.05));rows_of('lavender',['lavender'],1.7,4.,(.9,1.1));rows_of('olives',['olive_a','olive_b'],7.6,6.8,(.8,1.15),5,jitter=.5)
    bank=(water>.6)&(water<4.5);px,py=scatter(rng,2.6);b=pick(bank,px,py)&(pick(noise(x,y,46,72,2),px,py)>-.05);plant(['reeds'],px[b],py[b],(.7,1.2),room=3);bank=(water>7)&(water<22);px,py=scatter(rng,7.5);b=pick(bank,px,py)&(pick(noise(x,y,120,73,2),px,py)>.05);plant(['poplar','forest_a','bush_a'],px[b],py[b],(.7,1.1),room=5,share=[.5,.25,.25])
    for e in net['edges']:   # avenues
        p=resample(e['p'][e['skip']+5:],1.);t=np.gradient(p,axis=0);t/=np.hypot(*t.T)[:,None];off=e['width']/2
        for name,apart,step,kinds in(('viale',3.6,9,['cypress_a','cypress_a','cypress_b']),('strada bianca',3.2,13,['cypress_a','cypress_b']),('lago',5.5,17,['pine']),('crinale',3.8,21,['cypress_b','oak_b'])):
            if e['name']==name:
                for s in(1,-1):
                    i=np.arange(8 if s>0 else 8+step//3,len(p)-14,step)
                    if name!='viale':i=i[noise(p[i,0],p[i,1],260,74+(s>0),1)>-.12]
                    plant(kinds,p[i,0]-t[i,1]*(off+apart)*s,p[i,1]+t[i,0]*(off+apart)*s,(.86,1.12),room=2.4)
    for q in sites:          # farms sit among cypresses, pines and oaks
        n=int(rng.integers(9,15));a=rng.uniform(0,2*np.pi,n);r=q['room']+rng.uniform(3.4,11,n);plant(['cypress_a','cypress_b','pine','oak_b','olive_a','bush_b'],q['at'][0]+r*np.cos(a),q['at'][1]+r*np.sin(a),(.8,1.15),room=5,share=[.34,.18,.14,.12,.12,.10])
    plants={n:np.vstack(q) for n,q in plants.items()}
    bales=[]                 # straw on the stubble
    for i in np.flatnonzero(kind==k['stubble']):
        q=where[i]+rng.uniform(-70,70,(14,2));q=q[np.maximum(abs(q[:,0]),abs(q[:,1]))<HALF-8]
        for a,b in q:
            if pick(who,a,b)==i and pick(border,a,b)>7 and pick(field,a,b)>.99:bales.append([a,b,float(pick(ground,a,b)),turn[i]+rng.normal(0,.3),1.,1.,0.])
    placed['rotoballa']=bales
    # the trees' shade on the ground, for distances the live shadows do not reach
    dark=np.zeros(MN*MN);ray=SUN[:2]/SUN[2]
    for name,(tall,wide) in TALL.items():
        q=plants.get(name,np.zeros((0,5)));i0,j0=(((q[:,c]+HALF)/MSTEP).astype(int) for c in(0,1));m=int(tall*1.4/MSTEP)+4
        for dj in range(-m,m+1):
            for di in range(-m,m+1):
                u,v=di*MSTEP,dj*MSTEP;t=np.clip(-(u*ray[0]+v*ray[1])/(ray@ray),tall*.2,tall);d=np.hypot(u+ray[0]*t,v+ray[1]*t);f=np.clip(1.25-d/(wide/2)*(1.05-.2*t/tall),0,1)*.75
                if f>.02:i,j=i0+di,j0+dj;ok=(i>=0)&(j>=0)&(i<MN)&(j<MN);dark+=np.bincount(j[ok]*MN+i[ok],np.full(ok.sum(),-np.log(1-f*.95)),MN*MN)
    print('plants',{n:len(q) for n,q in plants.items()},'bales',len(bales))
    return np.clip(tint,0,1),np.clip(np.dstack([soil,dry,floor]),0,1),rows,np.exp(-dark.reshape(x.shape)),plants
def export(plants,raw):
    """Seven bytes each, sorted by 128 m squares: x and y in 1/16 m, size, turn, shade."""
    out={}
    for name,q in plants.items():
        q=q[np.lexsort((q[:,0],q[:,1]//32,q[:,0]//128,q[:,1]//128))];pos=np.round((q[:,:2]+HALF)*15.99).astype('<u2');small=np.c_[np.round(q[:,2]*128),np.floor(q[:,3]*256),np.round(q[:,4]*127+128)].clip(0,255).astype('u1');out[name]=[len(q),raw(pos.T),raw(small.T)]
    return out
