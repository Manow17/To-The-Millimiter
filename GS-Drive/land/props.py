"""What stands along the roads and between the fields: farms, bridges, walls, signs, poles. Models come from country.py."""
import numpy as np
from terrain import *

# main building, where, then its companions (model, right, forward of the front, turn)
FARMS=[
 ('casale_a',(-128,-424),[('fienile',30,-6,.4),('pozzo',-9,12,0),('pagliaio',34,14,.3),('capanno',-24,-6,-.5)]),
 ('casale_b',(262,-338),[('fienile',-32,-4,-.5),('pergola',15,8,0),('rimorchio',-20,12,.7)]),
 ('casale_c',(-640,440),[('fienile',34,4,.6),('trattore',18,13,.4),('pozzo',-12,11,0)]),
 ('villa',(398,-168),[('pergola',26,10,.2),('capanno',-34,-12,.4)]),
 ('cantina',(150,-478),[('rimorchio',18,14,.2),('trattore',-16,15,-.6),('capanno',-30,2,.3)]),
 ('pieve',(-812,-138),[('edicola',-14,12,.3)]),
 ('rudere',(-70,1492),[]),
 ('distributore',(850,-52),[('pensilina',-24,.6,0)]),
 ('casale_b',(1120,-640),[('fienile',30,-4,.3),('pagliaio',-22,8,.2),('capanno',-26,-10,0)]),
 ('casale_a',(-1420,-640),[('fienile',-34,0,-.3),('trattore',-18,14,.5)]),
 ('casale_c',(520,-1400),[('fienile',32,-6,.4),('pagliaio',38,12,0),('pozzo',-12,12,0)]),
 ('casale_a',(-290,-1420),[('pergola',-20,8,-.2),('capanno',26,4,.2)]),
 ('casale_b',(1010,-110),[('fienile',28,2,.2),('rimorchio',14,14,1.1)]),
 ('casale_c',(-1130,520),[('capanno',26,-4,.3),('pagliaio',-26,8,.4)]),
 ('casale_a',(230,560),[('fienile',32,-2,.4),('arnie',-20,16,.1)]),
 ('cantina',(-1080,-400),[('trattore',20,13,.3),('capanno',-28,0,-.2)]),
 ('casale_b',(-430,-690),[('fienile',-32,-4,.2),('pozzo',12,12,0)]),
 ('casale_c',(1180,470),[('fienile',30,0,.5),('capanno',-26,-6,.4)]),
]
ROOM={'villa':27,'cantina':25,'distributore':10,'rudere':13,'pieve':19}
# Cars left standing: metres right of the building's middle, metres in front of it, turn.
PARKED={'distributore':[(.3,1.75,.02),(.2,-2.1,3.13),(6.1,-5.2,1.6)],'villa':[(8.4,14.2,.3),(13.1,13.4,.22)],'cantina':[(8.6,9.6,1.75),(5.4,10.4,1.66)],
 'pieve':[(-7.6,9.2,1.52),(-10.6,8.8,1.6)],'casale_a':[(12.6,5.,1.4)],'casale_b':[(13.,7.,.4),(-13.2,6.,1.72)],'casale_c':[(10.8,6.4,1.9)]}
def nearest(net,x,y):
    """The closest point of any road: position, heading and its edge."""
    best=None
    for e in net['edges']:
        d=np.hypot(e['p'][:,0]-x,e['p'][:,1]-y);i=int(np.argmin(d))
        if best is None or d[i]<best[0]:t=e['p'][min(i+1,len(d)-1)]-e['p'][max(i-1,0)];best=(d[i],e['p'][i],e['z'][i],t/np.hypot(*t),e,i)
    return best
def sites(h,net):
    out=[]
    for name,(x,y),around in FARMS:
        d,p,z,t,e,i=nearest(net,x,y);room=ROOM.get(name,22);to=np.array((p[0]-x,p[1]-y))
        if name=='distributore':n=np.array((-t[1],t[0]));n*=np.sign(n@to);x,y=p-n*(e['width']/2+4.9);to=n;ground=z-.1    # its forecourt meets the edge of the road
        else:ground=float(at(h,x,y))
        yaw=float(np.arctan2(to[1],to[0])-np.pi/2);c,s=np.cos(yaw),np.sin(yaw);spot=lambda r,f:[x+r*c-f*s,y+r*s+f*c]
        pads=[(np.array([spot(r,1.6) for r in(-4,0,4)]),ground+.02,3.8),(np.array([spot(r,-5.5) for r in(-5,0,5)]),ground+.02,2.)] if name=='distributore' else [(np.array([[x,y]]),ground,room)]
        out.append(dict(name=name,at=[x,y,ground],yaw=yaw,room=room,around=around,road=p.tolist(),pads=pads,parked=[[*spot(r,f),yaw+turn] for r,f,turn in PARKED.get(name,())]))
    return out
def side(e,i,off):
    """A point off metres left of the road's centre at sample i (may lie between two), with the road's heading there."""
    s=np.arange(len(e['p']));q=lambda c:np.interp(i,s,c);p=np.array((q(e['p'][:,0]),q(e['p'][:,1])));j=int(np.clip(i,1,len(s)-2));t=e['p'][j+1]-e['p'][j-1];t/=np.hypot(*t);return p+np.array((-t[1],t[0]))*off,float(q(e['z'])),t
def runs(flags,shortest,join):
    """Stretches of True, gaps up to join closed, those under shortest dropped."""
    f=flags.copy();edge=np.flatnonzero(np.diff(np.r_[0,f,0]));s=edge.reshape(-1,2)
    for (_,a),(b,_) in zip(s,s[1:]):
        if b-a<=join:f[a:b]=True
    return [(a,b) for a,b in np.flatnonzero(np.diff(np.r_[0,f,0])).reshape(-1,2) if b-a>=shortest]
def place(h,net,sites):
    rng=np.random.default_rng(5);out={'wires':[]};free=lambda x,y,r=0:all(np.hypot(x-q['at'][0],y-q['at'][1])>q['room']+r for q in sites)
    def put(name,x,y,z,yaw,length=1.,tall=1.,pitch=0.):out.setdefault(name,[]).append([x,y,z,yaw%(2*np.pi),length,tall,pitch])
    land=lambda x,y:float(at(h,x,y))
    for q in sites:
        x,y,z=q['at'];c,s=np.cos(q['yaw']),np.sin(q['yaw']);put(q['name'],x,y,z,q['yaw'])
        for name,r,f,turn in q['around']:u,v=x+r*c-f*s,y+r*s+f*c;put(name,u,v,land(u,v),q['yaw']+turn)
    facing=lambda t:float(np.arctan2(-t[1],-t[0])-np.pi/2)                    # a board's front towards drivers heading t
    for e in net['edges']:
        n=len(e['p']);half=e['width']/2;first,last=max(e['skip']+3,e['trim'][0]//4+1),n-1-e['trim'][1]//4-1;span=e['span'] or (n,n);guarded={1:np.zeros(n,bool),-1:np.zeros(n,bool)}
        stone=e['kind']=='gravel' or e['limit']==14.
        def rail(name,a,b,off):
            for i in range(a,b):
                (p,z,t),(q,w,_)=side(e,i,off),side(e,i+1,off);d=float(np.hypot(*(q-p)));put(name,*(p+q)/2,(z+w)/2,float(np.arctan2(*(q-p)[::-1])),d/4,1.,float(np.arctan2(w-z,d)))
        for s in(1,-1):
            low=np.zeros(n,bool)
            for i in range(first,last):
                p,z,t=side(e,i,s*(half+9));low[i]=z-land(*p)>(1.9 if stone else 2.6) and not span[0]-1<=i<=span[1] and free(*p,4)
            if stone:                                                          # old roads also keep walls for the view of them
                for i in range(first,last,9):low[i:i+9]|=rng.random()<.16
            for a,b in runs(low,5,4):
                b=min(b,last)
                if span[0]<n and a<span[0]<=b+2:b=span[0]
                if span[0]<n and a-2<=span[1]<b:a=span[1]
                rail('muretto' if stone else 'guardrail',a,b,s*(half+(.75 if stone else .62)));guarded[s][a:b+1]=True
        if span[0]<n:
            for s in(1,-1):rail('parapetto',*span,s*(half+.65));guarded[s][span[0]:span[1]+1]=True
            for i in range(span[0],span[1],4):
                (p,z,t),(q,w,_)=side(e,i,0),side(e,i+4,0);yaw=float(np.arctan2(*(q-p)[::-1]));put('arcata',*(p+q)/2,(z+w)/2-.1,yaw,float(np.hypot(*(q-p)))/16,1.,float(np.arctan2(w-z,16)))
                if i>span[0]:
                    foot=min(land(p[0]+a*3,p[1]+b*3) for a in(-1,1) for b in(-1,1))-1.5
                    for k in range(max(0,int(np.ceil(z-8.1-foot)))):put('pila',*p,z-8.1-k,yaw)   # a metre at a time, down into the ground
        if not stone:
            for i in range(first+3,last,12):
                for s in(1,-1):
                    if not guarded[s][i]:
                        p,z,t=side(e,i,s*(half+.95))
                        if free(*p):put('delineatore',*p,z-.12,facing(t*(-s)))
        bends=abs(e['k'])>1/64
        for a,b in runs(bends,6,3):
            s=-1 if e['k'][(a+b)//2]>0 else 1
            for j,i in enumerate(range(a+1,b,3)):
                if first<i<last:
                    d=1 if j%2 else -1;p,z,t=side(e,i,s*(half+1.75));turn=.5*d*s;c,q=np.cos(turn),np.sin(turn);put('gallone' if d*s>0 else 'gallone_sx',*p,min(z-.1,max(land(*p),z-1.2)),facing(np.array((t[0]*c-t[1]*q,t[0]*q+t[1]*c))*d))
            for d,i in((1,a-14),(-1,b+14)):
                if first<i<last and abs(e['k'][(a+b)//2])>1/45:p,z,t=side(e,i,-d*(half+1.7));put('tornante',*p,z-.35,facing(t*d))
        if e['kind']=='asphalt':
            sign='limite_90' if e['limit']>22 else 'limite_70' if e['limit']>17 else 'limite_50'
            for d,i in((1,first+9),(-1,last-9)):p,z,t=side(e,i,-d*(half+1.6));put(sign,*p,z-.35,facing(t*d))
            for i in range(first+60,last-20,250):p,z,t=side(e,i,-(half+1.15));put('pietra_km',*p,z-.2,facing(t))
        else:
            for d,i in((1,first+6),(-1,last-6)):p,z,t=side(e,i,-d*(half+1.6));put('strada_vino',*p,z-.35,facing(t*d))
        for d,i,node in((-1,first+1,e['a']),(1,last-1,e['b'])):                   # who gives way where
            if node>=30 and e['name'] in('discesa','salita','strada bianca','crinale','valle est','viadotto','falco'):p,z,t=side(e,i,-d*(half+1.5));put('stop' if e['kind']=='gravel' else 'precedenza',*p,z-.35,facing(t*d))
        if e['a'] in(12,17,27):p,z,t=side(e,e['skip']+16,half+1.8);put('cartello_borgo',*p,min(z-.2,max(land(*p),z-1)),facing(-t))
        if e['name'] in('valle ovest','ponente','crinale','levante','lago'):      # power line, always on the same side
            chain=[]
            for i in range(first+4,last-3,11):
                p,z,t=side(e,i,half+8.5)
                if span[0]-6<i<span[1]+6 or not free(*p,4):
                    if len(chain)>1:out['wires'].append(chain)
                    chain=[];continue
                chain.append(len(out.get('palo',[])));put('palo',*p,land(*p)-.1,float(np.arctan2(t[1],t[0])+np.pi/2))
            if len(chain)>1:out['wires'].append(chain)
        if e['name'] in('valle ovest','maremma','lago','cresta'):                 # paddocks
            for a in range(first+10,last-30,46):
                s=rng.choice((1,-1));m=int(rng.integers(12,26))
                for i in np.arange(a,min(a+m,last-4),.75):
                    (p,_,_),(q,_,_)=side(e,i,s*(half+5.5)),side(e,i+.75,s*(half+5.5));u,v=land(*p),land(*q);d=float(np.hypot(*(q-p)))
                    if not span[0]-4<i<span[1]+4 and free(*p,2) and abs(v-u)<.9:put('staccionata',*(p+q)/2,(u+v)/2,float(np.arctan2(*(q-p)[::-1])),d/3,1.,float(np.arctan2(v-u,d)))
    arrow=lambda node,name,e,end:None
    for node,q in net['joints'].items():
        for j,(e,end) in enumerate([(e,0) for e in net['edges'] if e['a']==node]+[(e,1) for e in net['edges'] if e['b']==node]):
            other=e['a'] if end else e['b'];name={12:'freccia_a',17:'freccia_a',27:'freccia_a',38:'freccia_a',35:'freccia_b',34:'freccia_c',33:'freccia_c',32:'freccia_c',37:'freccia_d',36:'freccia_a'}.get(other)
            if name and e['kind']=='asphalt':i=e['trim'][end]//4+1;i=len(e['p'])-1-i if end else i;d=-1 if end else 1;p,z,t=side(e,i,d*(e['width']/2+2.1));put(name,*p,z-.4,float(np.arctan2(*(t*d)[::-1])))
    shore=lambda x,y0,s:next(y for y in np.arange(y0,y0+s*400,s*.5) if land(x,y)>LAKE+.15)
    for x,y0,s in((120,-960,1),(330,-1010,-1)):y=shore(x,y0,s);put('pontile',x,y-s*5.4,LAKE,np.pi/2);put('barca',x+2.6,y-s*7,LAKE-.12,1.4);put('barca',x-2.8,y-s*3.6,LAKE-.12,1.8)
    return out
def export(placed,raw):return {k:[len(v),raw(np.array(v,'<f4'))] for k,v in placed.items() if k!='wires'}
