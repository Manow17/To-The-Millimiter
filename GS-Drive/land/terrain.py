"""Shape the country around Borgo Vespro: python GS-Drive/land/terrain.py

Noise and running water make the hills, roads.py draws the roads and cuts them into the slopes, fields.py parcels the
land and plants it. Writes dist/assets/land.json, land.bin (heights, roads, plants), land_tint.webp (the ground's
colour seen from above; alpha = direction of the rows), land_cover.webp (soil, dry crop, forest floor; alpha = distance
to the road edge) and land_light.webp (sky seen, sun past the hills, sun past the trees).
"""
import gzip, json, sys
import numpy as np
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent))
HERE=Path(__file__).resolve().parent;OUT=HERE.parent/'dist'/'assets';BUILD=HERE/'build'
N,STEP=1025,4.;HALF=(N-1)*STEP/2            # the ground you can drive on
FN,FSTEP=257,64.;FHALF=(FN-1)*FSTEP/2      # mountains out to the horizon
MN,MSTEP=2048,2.                            # maps: 2 m per pixel, first row in the south
LAKE=-72.;SUN=np.array((.62,-.50,.60));SUN/=np.linalg.norm(SUN)
smooth=lambda t:(lambda q:q*q*(3-2*q))(np.clip(t,0,1))

def noise(x,y,size,seed,octaves=1,gain=.5,ridged=False):
    """Gradient noise, about -1..1; size is the longest wave in metres."""
    total=0;amp=1;norm=0
    for o in range(octaves):
        a=np.random.default_rng(seed*97+o).random((256,256))*2*np.pi;gx,gy=np.cos(a),np.sin(a);u,v=x/size*2**o+o*17.3,y/size*2**o-o*9.1
        i,j=np.floor(u).astype(int),np.floor(v).astype(int);fx,fy=u-i,v-j;s,t=(q*q*q*(q*(q*6-15)+10) for q in(fx,fy))
        dot=lambda di,dj:gx[(j+dj)&255,(i+di)&255]*(fx-di)+gy[(j+dj)&255,(i+di)&255]*(fy-dj)
        n=((dot(0,0)*(1-s)+dot(1,0)*s)*(1-t)+(dot(0,1)*(1-s)+dot(1,1)*s)*t)*1.55;total=total+amp*((1-2*abs(n)) if ridged else n);norm+=amp;amp*=gain
    return total/norm

# ---- the town: its street level (as in town/town.py) and its wall ----
def hill(x,y):return 6.5*smooth((y+75)/150)+.9*np.sin(x/38+.6)+.5*np.sin(y/27+x/60)
def street(x,y):
    z=hill(x,y)
    for cx,cy,r0,r1 in((0,16,20,52),(38,-16.5,14,34)):w=smooth((r1-np.hypot(x-cx,y-cy))/(r1-r0));z=z+(hill(cx,cy)-z)*w
    return z
WALL=np.array([(-112,-84),(-58,-84),(-58,-82),(56,-82),(56,-84.5),(108,-84),(116,-66),(115,-20),(117,20),(114,62),(104,84),(60,86),(14,87),(-30,85),(-80,87),(-108,80),(-117,50),(-114,10),(-116,-40),(-118,-68)],float)
def outside(poly,x,y):
    """Distance to a polygon, negative inside, and the nearest point on it."""
    best=np.full(np.shape(x),1e9);px,py=np.zeros_like(best),np.zeros_like(best);inner=np.zeros(np.shape(x),bool)
    for (ax,ay),(bx,by) in zip(poly,np.roll(poly,-1,0)):
        t=np.clip(((x-ax)*(bx-ax)+(y-ay)*(by-ay))/((bx-ax)**2+(by-ay)**2),0,1);qx,qy=ax+(bx-ax)*t,ay+(by-ay)*t;d=np.hypot(x-qx,y-qy);near=d<best
        best=np.where(near,d,best);px=np.where(near,qx,px);py=np.where(near,qy,py);inner^=((ay>y)!=(by>y))&(x<(bx-ax)*(y-ay)/(by-ay if by!=ay else 1e-9)+ax)
    return np.where(inner,-best,best),px,py

# ---- water ----
RIVER=np.array([(-2600,-560),(-2050,-640),(-1750,-760),(-1500,-700),(-1330,-745),(-1120,-850),(-900,-800),(-700,-800),(-520,-850),(-330,-930),(-160,-960)],float)
OUTLET=np.array([(500,-1000),(700,-950),(860,-985),(1000,-985),(1180,-960),(1400,-1080),(1650,-1040),(2050,-1150),(2700,-1100)],float)
def spline(points,step):
    """Smooth curve through points, resampled every step metres."""
    p=np.vstack([2*points[0]-points[1],points,2*points[-1]-points[-2]]);out=[]
    for a,b,c,d in zip(p,p[1:],p[2:],p[3:]):t=np.linspace(0,1,40,endpoint=False)[:,None];out.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return resample(np.vstack([*out,points[-1:]]),step)
def resample(p,step):
    s=np.r_[0,np.cumsum(np.hypot(*np.diff(p[:,:2],axis=0).T))];q=np.linspace(0,s[-1],max(2,round(s[-1]/step)+1));return np.c_[tuple(np.interp(q,s,c) for c in p.T)]
def along(x,y,path,reach):
    """Distance to a path and the index of its nearest point, within reach (blocks keep it quick)."""
    d=np.full(np.shape(x),1e9);k=np.zeros(np.shape(x),int);xs,ys=x[0],y[:,0]
    for i,(px,py) in enumerate(path[:,:2]):
        a,b=np.searchsorted(xs,(px-reach,px+reach));c,e=np.searchsorted(ys,(py-reach,py+reach))
        if a==b or c==e:continue
        q=np.hypot(x[c:e,a:b]-px,y[c:e,a:b]-py);w=q<d[c:e,a:b];d[c:e,a:b][w]=q[w];k[c:e,a:b][w]=i
    return d,k
river,outlet=spline(RIVER,5),spline(OUTLET,5)
river_level=lambda p:LAKE+.0022*np.maximum(0,-160-p[:,0]);outlet_level=lambda p:LAKE-.0016*np.maximum(0,p[:,0]-500)
def shore(x,y):
    """Lake shape: below 1 is water."""
    a=np.arctan2(y+985,x-180);return np.hypot((x-180)/400,(y+985)/(205+30*np.sin(a*3+.6)))+.10*noise(x,y,260,31,3)

def base(x,y):
    """Hills before roads and town."""
    warp=noise(x,y,900,1,2)*160;u,v=x+warp,y+noise(x,y,900,2,2)*160
    north=smooth((v-230)/1750);west=smooth((-u-1050)/1100);east=smooth((u-1250)/1000);south=smooth((-v-1420)/700);far=smooth((np.hypot(x,y)-1700)/3600)
    rolling=noise(u,v,760,3,2,.4);folds=noise(x+.6*warp,y-.6*warp,300,13,2,.4);h=-45+42*rolling+13*folds+1.6*noise(x,y,95,4,2)
    ridges=noise(x,y,1500,5,6,.5,True);h+=north*(150+95*ridges)+west*(105+60*ridges)+east*(80+55*ridges)+south*(95+55*ridges)
    h+=far*(300+420*noise(x,y,3600,6,6,.5,True)+190*smooth((y-1500)/3500))
    if np.ndim(x)==2:
        for path,level,width in((river,river_level,150),(outlet,outlet_level,130)):   # the river's own valley
            d,k=along(x,y,path,420);w=smooth(1-(d-24)/width);w2=smooth(1-(d-150)/260);z=level(path)[k];h+=(np.minimum(h,z+20)-h)*w2*.7;h+=(z+1.6-h)*w;h-=smooth(1-(d-7)/12)*3.6
    s=shore(x,y);basin=smooth(1-(s-1)/.75);h+=(LAKE+1.4+np.maximum(0,s-1)*22-h)*basin;h-=smooth((1.03-s)/.3)*9.5*(s<1.03)
    return h
def blur(a,times):
    for _ in range(times):
        a=np.pad(a,1,'edge');a=(a[:-2,1:-1]+a[2:,1:-1]+a[1:-1,:-2]+a[1:-1,2:]+4*a[1:-1,1:-1])/8
    return a
def erode(h,strength,batches=46,n=16000,life=60):
    """Rain: drops run downhill, dig where they speed up and drop their load where they slow down. Every other point is enough."""
    rng=np.random.default_rng(8);h0=h[::2,::2];H=h0.copy();flat=H.ravel();m_=H.shape[0]
    for _ in range(batches):
        p=rng.random((n,2))*(m_-4)+1.5;d=np.zeros((n,2));speed=np.ones(n);water=1.;load=np.zeros(n);live=np.ones(n,bool)
        for _ in range(life):
            i=p.astype(int);f=p-i;k=i[:,1]*m_+i[:,0];a,b,c,e=flat[k],flat[k+1],flat[k+m_],flat[k+m_+1];u,v=f.T;gx=(b-a)*(1-v)+(e-c)*v;gy=(c-a)*(1-u)+(e-b)*u;z=a*(1-u)*(1-v)+b*u*(1-v)+c*(1-u)*v+e*u*v
            d=d*.35-np.c_[gx,gy]*.65;l=np.hypot(*d.T);d/=np.maximum(l,1e-6)[:,None];q=p+d;live&=(l>1e-6)&(q>1.5).all(1)&(q<m_-2.5).all(1);q=np.where(live[:,None],q,p)
            i2=q.astype(int);g=q-i2;j=i2[:,1]*m_+i2[:,0];r,t=g.T;zn=flat[j]*(1-r)*(1-t)+flat[j+1]*r*(1-t)+flat[j+m_]*(1-r)*t+flat[j+m_+1]*r*t;dh=zn-z
            room=np.maximum(-dh,.02)*speed*water*2.2;give=np.where(dh>0,np.minimum(dh,load),np.where(load>room,(load-room)*.3,-np.minimum((room-load)*.22,-dh*.9)))*live
            # many drops can share a cell: together they may not move more than a hand's breadth per step
            flat+=np.clip(sum(np.bincount(k+o,give*w,flat.size) for o,w in((0,(1-u)*(1-v)),(1,u*(1-v)),(m_,(1-u)*v),(m_+1,u*v))),-.12,.12)
            load-=give;speed=np.sqrt(np.maximum(.05,speed**2-dh*.4));water*=.975;p=q
    i,j=np.meshgrid(np.arange(N)/2,np.arange(N)/2);return h+blur(bilinear(blur(H-h0,3),i,j),3)*strength

def bilinear(a,i,j):
    i,j=np.clip(i,0,a.shape[1]-1.001),np.clip(j,0,a.shape[0]-1.001);u,v=np.floor(i).astype(int),np.floor(j).astype(int);f,g=i-u,j-v
    return (a[v,u]*(1-f)+a[v,u+1]*f)*(1-g)+(a[v+1,u]*(1-f)+a[v+1,u+1]*f)*g
at=lambda h,x,y:bilinear(h,(np.asarray(x)+HALF)/STEP,(np.asarray(y)+HALF)/STEP)
def grid(n,step,half,centre=0.):a=np.arange(n)*step-half+centre;return np.meshgrid(a,a)

def natural():
    """The hills with the town's mound on them, before any road."""
    x,y=grid(N,STEP,HALF);h=base(x,y);d,px,py=outside(WALL,x,y);w=smooth(1-(d*(1+.45*noise(x,y,330,17,2))-6)/430)
    edge=smooth((HALF-np.maximum(abs(x),abs(y)))/260);h=erode(h,edge*(.25+smooth((h+25)/70)))
    foot=street(px,py)-2.6-np.maximum(0,d)*.085-10*smooth(d/90);h=h+(np.maximum(foot,h-4-60*(1-smooth((d-15)/115)))-h)*w;h=np.where(d<3,street(px,py)-2.6,h);return x,y,h,d

def sky_and_sun(h,step):
    """How much sky each point sees (16 directions) and whether hills hide the sun."""
    n=h.shape[0];sky=np.zeros_like(h)
    def shifted(dx,dy):i,j=np.arange(n)+dx,np.arange(n)+dy;return h[np.clip(j,0,n-1)[:,None],np.clip(i,0,n-1)[None]]
    for a in np.arange(16)*np.pi/8:
        top=np.zeros_like(h)
        for r in(1,2,3,5,8,13,21,34,55):dx,dy=round(r*np.cos(a)),round(r*np.sin(a));top=np.maximum(top,(shifted(dx,dy)-h)/(np.hypot(dx,dy)*step))
        sky+=1/(1+top*top)
    flat=np.hypot(*SUN[:2]);rise=SUN[2]/flat;high=np.full_like(h,-9.)
    for r in np.arange(2,150,1.5):dx,dy=round(r*SUN[0]/flat),round(r*SUN[1]/flat);high=np.maximum(high,(shifted(dx,dy)-h)/(np.hypot(dx,dy)*step))
    return sky/16,smooth((rise-high)/.12+.5)

def pack_heights(h,low,scale):
    """Heights as 16-bit steps, stored as differences to the plane through three neighbours: those squeeze well."""
    q=np.round((h-low)/scale).astype(np.int64);p=np.pad(q,((1,0),(1,0)));e=(q-p[:-1,1:]-p[1:,:-1]+p[:-1,:-1])&0xffff
    e=((e<<1)^-(e>>15))&0xffff;return np.concatenate([(e&255).astype('u1').ravel(),(e>>8).astype('u1').ravel()])
def picture(name,a,quality,**k):Image.fromarray(np.clip(np.round(a),0,255).astype('u1')).save(OUT/f'{name}.webp',quality=quality,method=6,**k);return (OUT/f'{name}.webp').stat().st_size//1024

if __name__=='__main__':
    import roads, props, fields
    BUILD.mkdir(exist_ok=True);cache=BUILD/'natural.npz';key=(HERE/'terrain.py').read_text(encoding='utf-8').split('if __name__')[0]
    if cache.exists() and str(np.load(cache)['key'])==key:z=np.load(cache);x,y=grid(N,STEP,HALF);h,town=z['h'],z['town']
    else:x,y,h,town=natural();np.savez(cache,h=h,town=town,key=key)
    net=roads.build(h);h=roads.lean(x,y,h,net);net=roads.build(h);sites=props.sites(h,net);h=roads.carve(x,y,h,net,town,sites);placed=props.place(h,net,sites)
    mx,my=grid(MN,MSTEP,HALF,MSTEP/2);side=roads.margin(mx,my,net);ground=at(h,mx,my);sky,sun=(at(q,mx,my) for q in sky_and_sun(h,STEP))
    tint,cover,rows,shade,plants=fields.build(mx,my,ground,side,net,sites,placed)
    fx,fy=grid(FN,FSTEP,FHALF);far=base(fx,fy);inner=(abs(fx)<HALF-1)&(abs(fy)<HALF-1);far[inner]=at(h,fx[inner],fy[inner])
    low=min(h.min(),far.min())-1;scale=(max(h.max(),far.max())-low+1)/65535;data=bytearray()
    def raw(a):
        a=np.ascontiguousarray(a);at_=len(data);data.extend(a.tobytes());data.extend(bytes(-len(data)%4));return at_
    meta={'n':N,'step':STEP,'far':[FN,FSTEP],'low':low,'scale':scale,'heights':raw(pack_heights(h,low,scale)),'distant':raw(pack_heights(far,low,scale)),'lake':LAKE,
          'river':[np.round(np.c_[p,l(p)],2).tolist() for p,l in((river,river_level),(outlet,outlet_level))]}
    meta.update(roads.export(net,raw));meta.update(plants=fields.export(plants,raw),props=props.export(placed,raw),wires=placed['wires'],parked=np.round([p for q in sites for p in q['parked']],3).tolist())
    (OUT/'land.bin').write_bytes(gzip.compress(bytes(data),9,mtime=0));(OUT/'land.json').write_text(json.dumps(meta,separators=(',',':')))
    sizes=[picture('land_tint',np.dstack([tint*255,rows]),82,exact=True),picture('land_cover',np.dstack([cover*255,np.clip(128+side*8,0,255)]),84,exact=True),picture('land_light',np.dstack([sky,sun,shade])*255,88)]
    print('height',round(h.min()),'to',round(h.max()),'far',round(far.max()),'| KB: bin',(OUT/'land.bin').stat().st_size//1024,'json',(OUT/'land.json').stat().st_size//1024,'maps',sizes)
    light=np.clip((sun*shade)[...,None]*(.25+.75*np.clip(np.dstack(np.gradient(ground,MSTEP))@np.array((-SUN[1],-SUN[0]))+SUN[2],0,1.2)[...,None])+.35*sky[...,None],0,1.4)
    Image.fromarray((np.clip(np.sqrt(tint**2.2*light*1.5),0,1)*255).astype('u1')[::-1]).save(BUILD/'above.png')
