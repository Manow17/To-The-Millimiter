"""The roads: a graph of curves with heights, banked bends, bridges and junctions, cut into the land.

Nodes 12, 17 and 27 are the town's own (town/town.py, j*6+i); the country's start at 30.
"""
import numpy as np
from terrain import *

GATES={12:((-94,-1),(-126,-3.7)),17:((93,-2),(126,-5.4)),27:((16,67),(13.5,97))}   # street node, where the road takes over
NODES={30:(-640,-430),31:(760,-200),32:(460,-600),33:(-560,-1130),34:(950,-1110),35:(-200,1350),36:(80,450),37:(-1220,260),38:(-516,-330)}
LEVEL={30:-50.,33:-44.,35:92.,36:-29.,38:-52.}     # nodes that sit where a bridge, a pass or a slope wants them
SP,FAST,PASS,TOWN,GRAVEL=(7.2,'asphalt',19.5),(7.2,'asphalt',25.),(6.6,'asphalt',15.),(6.8,'asphalt',14.),(5.4,'gravel',10.5)   # width, surface, speed limit in m/s
EDGES=[
 ('tornanti',12,38,TOWN,[(-170,-7),(-235,-30),(-300,-20),(-348,26),(-396,60),(-440,44),(-436,2),(-396,-34),(-350,-76),(-306,-122),(-296,-166),(-334,-200),(-400,-184),(-470,-160),(-532,-176),(-556,-226),(-530,-280)]),
 ('discesa',38,30,TOWN,[(-512,-372),(-556,-412)]),
 ('viale',17,31,TOWN,[(180,-12),(260,-40),(350,-62),(450,-70),(560,-100),(670,-150)]),
 ('salita',27,36,PASS,[(10,150),(25,220),(80,290),(112,370)]),
 ('passo',36,35,PASS,[(30,520),(12,590),(66,660),(150,700),(214,742),(222,796),(170,830),(70,822),(-20,828),(-84,866),(-84,920),(-30,950),(50,956),(130,980),(176,1036),(150,1096),(60,1118),(-50,1130),(-130,1190),(-172,1270)]),
 ('falco',35,37,PASS,[(-300,1400),(-420,1380),(-520,1300),(-600,1200),(-720,1150),(-850,1130),(-960,1060),(-1012,950),(-990,840),(-1040,740),(-1150,690),(-1230,600),(-1240,480),(-1204,370)]),
 ('ponente',37,30,SP,[(-1180,150),(-1080,60),(-1000,-50),(-960,-170),(-880,-270),(-770,-370)]),
 ('cresta',35,31,PASS,[(-100,1420),(30,1460),(180,1450),(320,1400),(440,1420),(560,1480),(700,1470),(820,1390),(930,1290),(1060,1240),(1190,1180),(1270,1060),(1290,920),(1250,790),(1270,660),(1340,540),(1340,410),(1260,300),(1130,230),(1010,130),(920,0),(840,-110)]),
 ('valle ovest',30,32,SP,[(-540,-500),(-420,-560),(-280,-600),(-130,-640),(20,-670),(180,-680),(330,-655)]),
 ('valle est',32,31,SP,[(570,-520),(660,-410),(710,-300)]),
 ('viadotto',30,33,SP,[(-684,-530),(-700,-600),(-700,-660),(-700,-720),(-700,-800),(-700,-880),(-700,-940),(-692,-1000),(-650,-1076)]),
 ('lago',33,34,FAST,[(-440,-1230),(-290,-1310),(-120,-1345),(60,-1330),(230,-1300),(400,-1290),(560,-1310),(720,-1290),(860,-1210)]),
 ('levante',34,31,SP,[(996,-1060),(1010,-1010),(1010,-960),(1012,-900),(1030,-800),(1034,-690),(1006,-570),(950,-450),(860,-320)]),
 ('maremma',33,37,FAST,[(-700,-1200),(-880,-1240),(-1060,-1200),(-1200,-1110),(-1296,-980),(-1326,-860),(-1330,-800),(-1330,-740),(-1330,-690),(-1344,-610),(-1400,-500),(-1480,-380),(-1500,-230),(-1450,-90),(-1380,30),(-1310,150)]),
 ('strada bianca',32,38,GRAVEL,[(400,-505),(300,-440),(180,-400),(60,-380),(-60,-330),(-180,-300),(-290,-286),(-400,-318)]),
 ('crinale',36,37,GRAVEL,[(-60,440),(-200,396),(-350,420),(-500,480),(-650,520),(-800,470),(-950,400),(-1080,330)]),
]
BRIDGES={'viadotto':((-700,-640),(-700,-928)),'levante':((1010,-1014),(1010,-950)),'maremma':((-1330,-784),(-1330,-704))}
VERGE=.8                                     # gravel beside the asphalt

def curve(points):
    """Smooth line every 4 m, its corners eased."""
    p=spline(np.array(points,float),2.);q=p.copy()
    for _ in range(60):q[1:-1]=q[1:-1]*.5+(q[:-2]+q[2:])*.25
    f=np.clip(np.minimum(np.arange(len(p)),np.arange(len(p))[::-1])/12,0,1)[:,None];return resample(p*(1-f)+q*f,4.)
def bend(p):
    """Curvature, positive to the left."""
    t=np.gradient(p[:,:2],axis=0);t/=np.hypot(*t.T)[:,None];d=np.gradient(t,axis=0)/4;return t[:,0]*d[:,1]-t[:,1]*d[:,0]
def profile(target,weight,grade):
    """Heights that follow the target without kinks and never climb steeper than grade."""
    n=len(target);D=np.zeros((n-2,n));i=np.arange(n-2);D[i,i]=1;D[i,i+1]=-2;D[i,i+2]=1;solve=np.linalg.inv(np.diag(weight)+2600*D.T@D);t=target.copy();step=grade*4
    for _ in range(14):
        z=solve@(weight*t);up,down=z.copy(),z.copy()
        for k in range(1,n):up[k]=np.clip(up[k],up[k-1]-step,up[k-1]+step)
        for k in range(n-2,-1,-1):down[k]=np.clip(down[k],down[k+1]-step,down[k+1]+step)
        t=np.where(weight>50,target,(up+down)/2)
        if abs(np.diff(z)).max()<step*1.03:break
    return z
def build(h):
    level={k:float(np.mean(at(h,p[0]+30*np.cos(np.arange(8)),p[1]+30*np.sin(np.arange(8))))) for k,p in NODES.items()};level.update(LEVEL);edges=[]
    for name,a,b,(width,kind,limit),mid in EDGES:
        street_,start=(GATES[a] if a in GATES else (None,NODES[a]));p=curve([start,*mid,NODES[b]]);skip=0
        z=at(h,*p.T);w=np.ones(len(p))
        if street_:   # out through the gate on the town's own cobbles
            n=round(np.hypot(*(np.array(start)-street_))/4);head=np.linspace(street_,start,n+1)[:-1];p=np.vstack([head,p]);skip=n;z=np.r_[street(*head.T),z];w=np.r_[np.full(n,1e4),w];z[:n+3]=street(*p[:n+3].T);w[:n+3]=1e4
        else:z[:8]=level[a];w[:8]=1e4
        z[-8:]=level[b];w[-8:]=1e4;span=None
        if name in BRIDGES:
            i,j=(int(np.argmin(np.hypot(*(p-q).T))) for q in BRIDGES[name]);j=i+4*round((j-i)/4);span=(i,j);free=z.copy();z[i:j+1]=np.linspace(z[i-3],z[j+3],j-i+1);w[i:j+1]=.02
            if name!='viadotto':z[i:j+1]=np.maximum(z[i:j+1],LAKE+9.5);w[i:j+1]=2;w[i-14:i]=w[j+1:j+15]=.05
        z=profile(z,w,.105);k=np.convolve(np.pad(bend(p),4,'edge'),np.ones(9)/9,'valid');bank=np.clip(k*limit**2/9.81*.32,-.042,.042)
        edges.append(dict(name=name,a=a,b=b,width=width,kind=kind,limit=limit,p=p,z=z,k=k,bank=bank,skip=skip,span=span,trim=[0,0]))
    joints={}
    for node,at_ in NODES.items():
        arms=[(e,0) for e in edges if e['a']==node]+[(e,1) for e in edges if e['b']==node]
        def look(e,end,d):i=round(d/4);p=e['p'][::-1] if end else e['p'];t=p[i+1]-p[i-1];return p[i],t/np.hypot(*t)
        arms.sort(key=lambda q:np.arctan2(*look(*q,16)[1][::-1]));turn=[np.arctan2(*look(*q,16)[1][::-1]) for q in arms];need=12.
        for (e,_),(f,_),s,t in zip(arms,arms[1:]+arms[:1],turn,turn[1:]+[turn[0]+2*np.pi]):
            if t-s<2.6:need=max(need,(e['width']+f['width'])/4/np.tan((t-s)/2)+6.5)
        trim=int(np.ceil(min(need,28)/4))*4;ring=[]
        ends=[look(e,end,trim) for e,end in arms]
        for (e,end),(c,t),(f,_),(d,u) in zip(arms,ends,arms[1:]+arms[:1],ends[1:]+ends[:1]):
            n,m=np.array((-t[1],t[0])),np.array((-u[1],u[0]));right,left,nxt=c-n*e['width']/2,c+n*e['width']/2,d-m*f['width']/2;cross=t[0]*u[1]-t[1]*u[0]
            mid=left-t*(((nxt-left)[0]*u[1]-(nxt-left)[1]*u[0])/-cross) if abs(cross)>.25 else (left+nxt)/2
            ring+=[right,left]+[left*(1-q)**2+2*mid*q*(1-q)+nxt*q*q for q in np.linspace(0,1,11)[1:-1]];e['trim'][end]=trim
        joints[node]=dict(at=at_,z=level[node],ring=np.array(ring),trim=trim)
        for e,end in arms:   # level through the junction
            s=slice(None,None,-1) if end else slice(None);z=e['z'][s];n=trim//4+2;f=np.clip((np.arange(len(z))-n)/9,0,1);e['z']=(level[node]*(1-smooth(f))+z*smooth(f))[s];e['bank']=(e['bank'][s]*smooth(np.clip((np.arange(len(z))-n)/8,0,1)))[s]
    for e in edges:
        if e['skip']:n=e['skip'];f=smooth((np.arange(len(e['z']))-n)/9);e['bank']=e['bank']*f
        g=abs(np.diff(e['z']))/4;r=1/np.maximum(abs(e['k']),1e-6);print(f"{e['name']:14s} {len(e['p'])*4:5d} m  z {e['z'][0]:6.1f} to {e['z'][-1]:6.1f}  steepest {g.max()*100:4.1f}%  tightest {r[6:-6].min():5.1f} m  cut {np.max(at(h,*e['p'].T)-e['z']):5.1f} fill {np.max(e['z']-at(h,*e['p'].T)):5.1f}")
    print('roads',round(sum(len(e['p']) for e in edges)*4/1000,1),'km');return dict(edges=edges,joints=joints)
def strips(net,sites=()):
    """(points, heights, half width) of every stretch that lies on the ground, and the first metres of its bridges."""
    for e in net['edges']:
        i,j=e['span'] or (len(e['p']),len(e['p']))
        for a,b in((e['skip'],i+3),(max(0,j-2),len(e['p']))):
            if b>a:yield e['p'][a:b],e['z'][a:b],e['width']/2
    for q in net['joints'].values():yield np.array([q['at']],float),np.array([q['z']]),q['trim']*.86
    for q in sites:
        for p,z,r in q['pads']:yield p,np.full(len(p),z+.5),r
def lean(x,y,h,net):
    """The land comes up or down to meet its roads over a hundred metres, so they need no high banks."""
    a=np.s_[::4,::4];u,v=x[a],y[a];top,mass=np.zeros(u.shape),np.zeros(u.shape);xs=u[0]
    for e in net['edges']:
        i,j=e['span'] or (len(e['p']),)*2
        for k in range(e['skip'],len(e['p'])):
            (px,py),pz=e['p'][k],e['z'][k];gap=pz-.5-float(at(h,px,py));gap=0 if i-6<k<j+6 else np.sign(gap)*max(0,abs(gap)-1.5);c,d=np.searchsorted(xs,(px-150,px+150));f,g=np.searchsorted(xs,(py-150,py+150));s=np.s_[f:g,c:d]
            w=np.exp(-((u[s]-px)**2+(v[s]-py)**2)/(2*42**2));top[s]+=w*gap;mass[s]+=w
    wet=np.minimum(along(u,v,river,130)[0],along(u,v,outlet,130)[0]);move=top/(mass+.9)*smooth((wet-35)/70)*smooth((shore(u,v)-1)/.2);i,j=np.meshgrid(np.arange(N)/4,np.arange(N)/4);return h+blur(bilinear(blur(move,2),i,j),6)
def carve(x,y,h,net,town,sites=()):
    """Cut and fill: level under the road, then slopes of earth up or down to the natural ground."""
    h=h-smooth((105-town)/50)*np.maximum(0,h-(street(x,y)-1.4-.16*town))    # the hill falls away from the town wall, so the valley sees all of it
    low,high,near,flat=np.full(h.shape,-1e9),np.full(h.shape,1e9),np.full(h.shape,1e9),h.copy();xs=x[0]
    for p,z,half in strips(net,sites):
        for (px,py),pz in zip(p,z):
            r=62.;a,b=np.searchsorted(xs,(px-r,px+r));c,d=np.searchsorted(xs,(py-r,py+r));s=np.s_[c:d,a:b];q=np.hypot(x[s]-px,y[s]-py)-half-2.6;o=np.maximum(q,0);base_=pz-.5
            low[s]=np.maximum(low[s],base_-o*.58-.004*o*o);high[s]=np.minimum(high[s],base_+o*.66+.012*o*o);w=q<near[s];near[s]=np.where(w,q,near[s]);flat[s]=np.where(w,base_,flat[s])
    out=np.where(low>high,flat,np.clip(h,low,high));out=np.where(near<0,flat,out);return np.minimum(out,street(x,y)-1.4+.66*np.maximum(0,town-14)+np.where(town>90,1e3,0))   # the town, its wall and its gates stand clear
def margin(x,y,net):
    """Metres to the nearest road edge, negative on the road."""
    d=np.full(x.shape,1e3);xs,ys=x[0],y[:,0]
    for e in net['edges']:
        p=resample(e['p'],2.)
        for px,py in p:a,b=np.searchsorted(xs,(px-24,px+24));c,f=np.searchsorted(ys,(py-24,py+24));s=np.s_[c:f,a:b];d[s]=np.minimum(d[s],np.hypot(x[s]-px,y[s]-py)-e['width']/2)
    for q in net['joints'].values():
        r=q['trim']+24;(px,py)=q['at'];a,b=np.searchsorted(xs,(px-r,px+r));c,f=np.searchsorted(ys,(py-r,py+r));s=np.s_[c:f,a:b];d[s]=np.minimum(d[s],outside(q['ring'],x[s],y[s])[0])
    return d
def lanes(net):
    out=[]
    for e in net['edges']:
        p=e['p'];t=np.gradient(p,axis=0);t/=np.hypot(*t.T)[:,None];n=np.c_[-t[:,1],t[:,0]];off=e['width']/4+.12
        gap=[round((q+4)/4) if q else 2 for q in e['trim']]
        for side,(a,b) in((-1,(e['a'],e['b'])),(1,(e['b'],e['a']))):
            q=(p+n*off*side)[gap[0]:len(p)-gap[1]];q=q[::-side][::2] if len(q)>8 else q[::-side]
            out.append({'a':a,'b':b,'v':e['limit'],'p':np.round(np.vstack([q,(p+n*off*side)[gap[0]:len(p)-gap[1]][::-side][-1:]]) if len(q)>1 else q,2).tolist()})
    return out
def export(net,raw):
    return {'nodes':{k:[*map(float,q['at']),round(q['z'],3)] for k,q in net['joints'].items()},'joints':[{'at':[*map(float,q['at']),round(q['z'],3)],'ring':np.round(q['ring'],3).tolist()} for q in net['joints'].values()],
            'roads':[{'name':e['name'],'a':e['a'],'b':e['b'],'width':e['width'],'kind':e['kind'],'limit':e['limit'],'n':len(e['p']),'skip':e['skip'],'trim':e['trim'],'span':e['span'],'at':raw(np.c_[e['p'],e['z'],e['bank']].astype('<f4'))} for e in net['edges']],'lanes':lanes(net)}
