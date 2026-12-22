"""Paint the country's road signs: python land/sign_textures.py -> dist/assets/town_roadsigns.webp + _n.webp

A 4 x 4 atlas of 256 px cells. Each sign is drawn large at its real proportions, then squeezed into its cell, so wide
boards lose nothing in height. Order: town sign, four direction boards (tip on the right), limits 50 70 90,
stop, give way, bend chevron, hairpin, wine road, fuel, kilometre stone, price board.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'town'))
from textures import *

W=1024;DIN='bahnschrift.ttf';SERIF='georgiab.ttf'
WHITE,BLACK,RED,BLUE,BROWN=(238,238,232),(24,24,26),(186,20,26),(22,66,142),(104,62,34)
TIP=.86   # direction boards: lettering up to here, arrow head beyond

def lettering(size,name=DIN,bold=True):
    f=font(name,size)
    if name==DIN and bold:f.set_variation_by_name('Bold SemiCondensed')
    return f
def write(d,x,y,s,size,c,name=DIN,wide=None):
    while wide and d.textlength(s,lettering(size,name))>wide:size-=2
    d.text((x,y),s,c,lettering(size,name),anchor='mm')
def triangle(d,up=True,inner=WHITE):
    """Rounded triangle filling the square, red rim."""
    for r,k,c in((60,1.,RED),(36,.78,inner)):
        P=[(512+(x-512)*k,(600 if up else 424)+(y-(600 if up else 424))*k) for x,y in([(512,92),(964,874),(60,874)] if up else [(512,932),(964,150),(60,150)])]
        d.polygon(P,fill=c);d.line([*P,P[0],P[1]],fill=c,width=r*2,joint='curve');[d.ellipse((x-r,y-r,x+r,y+r),fill=c) for x,y in P]
def town(d,h):
    d.rounded_rectangle((14,14,W-15,h-15),36,outline=BLACK,width=12);write(d,512,h*.30,'BORGO',220,BLACK);write(d,512,h*.63,'VESPRO',220,BLACK);write(d,512,h*.88,'ALT. 312 m s.l.m.',58,(70,70,72))
def arrow(place,ground):
    def f(d,h):
        d.rectangle((0,0,W,h),fill=ground);d.line([(12,12),(W*TIP,12),(W-14,h/2),(W*TIP,h-12),(12,h-12),(12,12)],fill=WHITE,width=7,joint='curve');write(d,W*TIP/2+8,h/2+2,place,150,WHITE,wide=W*TIP-90)
        x=W*TIP+4;d.polygon([(x,h*.27),(x+72,h/2),(x,h*.73),(x+18,h/2)],fill=WHITE)
    return f
def limit(n):
    def f(d,h):d.rectangle((0,0,W,W),fill=RED);d.ellipse((120,120,904,904),fill=WHITE);write(d,512,530,n,560,BLACK)
    return f
def stop(d,h):
    d.rectangle((0,0,W,W),fill=WHITE);a=(np.arange(8)+.5)*np.pi/4;d.polygon([(512+528*np.cos(q),512+528*np.sin(q)) for q in a],fill=RED);write(d,512,524,'STOP',390,WHITE)
def give_way(d,h):d.rectangle((0,0,W,W),fill=RED);triangle(d,False)
def chevron(d,h):d.rectangle((0,0,W,W),fill=BLACK);d.polygon([(250,90),(520,90),(800,512),(520,934),(250,934),(530,512)],fill=WHITE)
def hairpin(d,h):
    d.rectangle((0,0,W,W),fill=RED);triangle(d);d.line([(440,800),(440,520)],fill=BLACK,width=62);d.arc((409,400,651,642),180,360,fill=BLACK,width=62);d.line([(620,520),(620,640)],fill=BLACK,width=62);d.polygon([(528,630),(712,630),(620,760)],fill=BLACK)
def wine(d,h):
    d.rectangle((0,0,W,h),fill=BROWN);d.rounded_rectangle((22,22,W-23,h-23),30,outline=WHITE,width=12)
    for i,n in enumerate((4,3,4,3,2,1)):[d.ellipse((512+(j-(n-1)/2)*84-44,196+i*68-44,512+(j-(n-1)/2)*84+44,196+i*68+44),fill=WHITE,outline=BROWN,width=9) for j in range(n)]
    d.line([(512,170),(520,110),(560,76)],fill=WHITE,width=20);d.polygon([(560,150),(640,70),(740,96),(790,170),(700,214),(610,206)],fill=WHITE);write(d,512,h*.74,'STRADA',190,WHITE,SERIF,860);write(d,512,h*.88,'DEL VINO',150,WHITE,SERIF,860)
def fuel(d,h):
    d.rectangle((0,0,W,h),fill=(236,226,200));d.rectangle((0,h*.66,W,h),fill=(176,34,28));d.pieslice((262,h*.66-250,762,h*.66+250),180,360,fill=(226,150,34))
    for a in np.linspace(200,340,7):q=np.radians(a);d.line([(512+290*np.cos(q),h*.66+290*np.sin(q)),(512+390*np.cos(q),h*.66+390*np.sin(q))],fill=(226,150,34),width=30)
    write(d,512,h*.83,'VESPROIL',210,(240,232,212),wide=900)
def stone(d,h):
    d.rectangle((0,0,W,h),fill=(214,208,194));d.rectangle((0,0,W,h*.24),fill=(150,34,28));write(d,512,h*.125,'S.P. 17',150,(232,226,212));write(d,512,h*.50,'12',430,(44,42,40));write(d,512,h*.80,'KM',170,(44,42,40))
def prices(d,h):
    d.rectangle((0,0,W,h),fill=(30,32,34));d.rectangle((0,0,W,h*.17),fill=(176,34,28));write(d,512,h*.088,'VESPROIL',130,(240,232,212))
    for i,(a,p) in enumerate((('SUPER','1.789'),('DIESEL','1.659'),('GPL','0.719'))):y=h*(.30+.205*i);d.rectangle((40,y-h*.085,W-40,y+h*.085),fill=(12,13,14));write(d,290,y,a,120,(226,222,206));write(d,750,y,p,170,(244,190,60))
    write(d,512,h*.915,'SERVITO  7-20',92,(226,222,206))

# cell: painter, height over width
CELLS=[(town,.62),(arrow('BORGO VESPRO',BLUE),.24),(arrow('PASSO DEL FALCO',BLUE),.24),(arrow('LAGO VERDE',BROWN),.24),(arrow('PIEVE SAN LUCA',BROWN),.24),(limit('50'),1),(limit('70'),1),(limit('90'),1),
       (stop,1),(give_way,1),(chevron,1),(hairpin,1),(wine,1.3),(fuel,1),(stone,1.2),(prices,1.5)]
def roadsigns():
    im=Image.new('RGB',(N,N))
    for k,(paint,tall) in enumerate(CELLS):
        h=round(W*tall);cell=Image.new('RGB',(W,h),WHITE);paint(ImageDraw.Draw(cell),h);im.paste(cell.resize((256,256),Image.LANCZOS),((k%4)*256,k//4*256))
    # Years by the road: rain streaks, dust and a faded film.
    c=np.asarray(im)/255.;streak=noise(40,101,4,stretch=(1,.10));dust=noise(9,102,5);c=blend(c,rgb((.55,.50,.42)),step(.52,.85,streak)*.30+step(.45,.8,dust)*.16);c=c*.95+.018
    save('roadsigns',c,.5+.3*dust+.2*noise(90,103,2),.42+.35*step(.45,.8,dust),.0005)
if __name__=='__main__':roadsigns()
