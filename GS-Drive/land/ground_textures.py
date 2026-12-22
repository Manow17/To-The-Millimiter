"""Paint the ground close up: python GS-Drive/land/ground_textures.py

Six tileable layers for the terrain's own texture array (dist/land.mjs): land_<name>.webp holds the pattern around a
mean of one half grey, because the colour comes from land_tint.webp; land_<name>_n.webp holds
normal x, normal y and roughness.
"""
import sys
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'town'))
from textures import N, OUT, noise, normal, step, blend, rgb
LAYERS={'grass':2.4,'straw':2.4,'soil':3.2,'litter':2.8,'rock':7.,'gravel':1.8}      # metres one tile covers

def strokes(count,seed,length,width,lean=None,curl=.5,wave=None):
    """Thousands of blades laid over each other, each a little brighter than those below it: brightness and height."""
    r=np.random.default_rng(seed);im=Image.new('L',(N*2,N*2),40);d=ImageDraw.Draw(im)
    for k in range(count):
        a=r.uniform(0,2*np.pi) if lean is None else lean+r.normal(0,.35);l=r.uniform(*length)*2;w=max(1,r.uniform(*width)*2);px,py=r.uniform(0,2*N,2);c=r.normal(0,curl);v=int(np.clip(50+165*(k/count)**.8+r.normal(0,26),20,255));pts=[]
        for t in np.linspace(0,1,5):pts.append((px,py));px+=np.cos(a+c*t)*l/4;py+=np.sin(a+c*t)*l/4
        for ox in(-2*N,0,2*N):
            for oy in(-2*N,0,2*N):
                q=[(x+ox,y+oy) for x,y in pts]
                if max(x for x,_ in q)>=0 and min(x for x,_ in q)<2*N and max(y for _,y in q)>=0 and min(y for _,y in q)<2*N:d.line(q[:4],fill=v,width=round(w));d.line(q[3:],fill=min(255,v+18),width=max(1,round(w*.5)))
    return np.asarray(im.resize((N,N),Image.LANCZOS),float)/255
def stones(count,seed,size,flat=.7):
    """Pebbles of all sizes, small ones first gaps, drawn as domes: height, id."""
    r=np.random.default_rng(seed);h=np.zeros((N,N));who=np.zeros((N,N));s=np.sort(size[0]*(size[1]/size[0])**(r.random(count)**2.2))
    for k,radius in enumerate(s):
        cx,cy=r.uniform(0,N,2);a=r.uniform(0,np.pi);e=r.uniform(.6,1);m=int(radius)+2;i=np.arange(int(cx)-m,int(cx)+m+1);j=np.arange(int(cy)-m,int(cy)+m+1);u,v=np.meshgrid(i-cx,j-cy);p,q=u*np.cos(a)+v*np.sin(a),(v*np.cos(a)-u*np.sin(a))/e
        d=(abs(p)**2.6+abs(q)**2.6)**(1/2.6)/radius;z=np.sqrt(np.clip(1-d*d,0,1))**flat*radius/size[1]+.12*(k/count);jj,ii=np.ix_(j%N,i%N);w=(d<1)&(z>h[jj,ii]);h[jj,ii]=np.where(w,z,h[jj,ii]);who[jj,ii]=np.where(w,k+1,who[jj,ii])
    return h,who.astype(int)
def save(name,colour,height,rough,depth):
    colour=colour*(.5/colour.mean((0,1)));low,high=np.percentile(height,(1,99));height=np.clip((height-low)/(high-low),0,1);nx,ny=normal(height,LAYERS[name],depth)
    Image.fromarray((np.clip(colour,0,1)*255).round().astype('u1')).save(OUT/f'land_{name}.webp',quality=58,method=6);Image.fromarray((np.dstack([nx,ny,np.clip(rough*np.ones((N,N)),0,1)])*255).round().astype('u1')).save(OUT/f'land_{name}_n.webp',quality=62,method=6)
    print(name,(OUT/f'land_{name}.webp').stat().st_size//1024,'+',(OUT/f'land_{name}_n.webp').stat().st_size//1024,'KB')
def tinted(h,dark,light,vary,seed,amount=.25):v=noise(7,seed,4);return blend(blend(rgb(dark),rgb(light),h),rgb(vary),step(.45,.75,v)*amount)

def grass():h=strokes(15000,1,(26,80),(1.4,3.6),curl=.8);save('grass',tinted(h,(.13,.15,.06),(.66,.68,.40),(.70,.60,.34),2,.4)*(.8+.4*noise(5,3,4))[...,None],h,.95-.2*h,.05)
def straw():h=strokes(9000,4,(50,150),(1.2,3.),curl=.25);b=noise(6,5,5);h=h*(1-.45*step(.5,.72,b));save('straw',tinted(h,(.24,.18,.11),(.86,.74,.48),(.52,.42,.30),6,.35),h,.9-.2*h,.035)
def soil():
    a,_=stones(30000,7,(1.4,26),1.1);f=noise(150,8,3);h=.62*a/a.max()+.30*f+.22*noise(9,9,5);save('soil',tinted(np.clip(h*1.1,0,1),(.24,.17,.12),(.70,.58,.46),(.60,.44,.32),10,.3)*(.72+.56*f)[...,None],h,.97,.07)
def litter():
    r=np.random.default_rng(11);im=Image.new('RGB',(2*N,2*N),(46,36,24));z=Image.new('L',(2*N,2*N),30);d,dz=ImageDraw.Draw(im),ImageDraw.Draw(z);tones=[(122,84,46),(150,110,62),(92,66,40),(110,96,52),(86,92,46),(168,132,84)]
    for k in range(26000):   # fallen leaves, a few needles and twigs
        px,py=r.uniform(0,2*N,2);a=r.uniform(0,2*np.pi);l=r.uniform(16,50);w=l*r.uniform(.22,.42) if k%5 else 1.6;t=np.linspace(0,np.pi,7);u=np.r_[np.cos(t),np.cos(t[::-1])]*l/2;v=np.r_[np.sin(t),-np.sin(t[::-1])]*w/2;c=np.array(tones[r.integers(6)])*(.45+.65*(k/26000))*r.uniform(.8,1.2);s=int(40+180*k/26000)
        for ox in(-2*N,0,2*N):
            for oy in(-2*N,0,2*N):
                q=[(px+ox+p*np.cos(a)-e*np.sin(a),py+oy+p*np.sin(a)+e*np.cos(a)) for p,e in zip(u,v)]
                if -60<px+ox<2*N+60 and -60<py+oy<2*N+60:d.polygon(q,fill=tuple(int(min(255,g)) for g in c));dz.polygon(q,fill=s);d.line([q[0],q[6]],fill=tuple(int(g*.72) for g in c),width=1)
    c,h=(np.asarray(q.resize((N,N),Image.LANCZOS),float)/255 for q in(im,z));save('litter',c,h,.95,.03)
def rock():
    a=noise(4,12,6,.55,(1,2));l=abs(((noise(3,13,5)*7+np.linspace(0,9,N,endpoint=False)[:,None])%1)-.5)*2;crack=np.exp(-(abs(noise(4,14,5)-.5)/.012)**2)+.6*np.exp(-(abs(noise(9,15,4)-.5)/.012)**2);h=.45*a+.35*l+.25*noise(24,16,4)-.35*crack
    save('rock',tinted(np.clip(h*1.3,0,1),(.26,.24,.20),(.80,.77,.68),(.62,.52,.36),17,.5)*(.8+.4*noise(40,18,3))[...,None],h,.9,.5)
def gravel():
    h,who=stones(9000,19,(3,22),.8);v=np.random.default_rng(20).uniform(.62,1.25,who.max()+1)[who];warm=np.random.default_rng(21).random(who.max()+1)[who];c=blend(rgb((.62,.58,.50)),rgb((.74,.66,.52)),warm)*(v*(.35+.75*np.clip(h/.8,0,1)))[...,None];save('gravel',c,h,.92,.03)
if __name__=='__main__':
    for name in sys.argv[1:] or LAYERS:globals()[name]()
