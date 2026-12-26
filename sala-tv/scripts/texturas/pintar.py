import numpy as np, math, random, sys
from PIL import Image, ImageDraw, ImageFilter
from multiprocessing import Pool
def wrap(draw,pts,fill,S):
    xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
    for ox in (-S,0,S):
        for oy in (-S,0,S):
            if max(xs)+ox<0 or min(xs)+ox>S or max(ys)+oy<0 or min(ys)+oy>S: continue
            draw.polygon([(x+ox,y+oy) for x,y in pts],fill=fill)
def curl(x,y,a,L,w,turn,n=22):
    """folha em arco: largura afina nas pontas, curvatura cresce (voluta)"""
    l=[];r=[]
    for i in range(n+1):
        t=i/n; a2=a+turn*t*t; 
        if i: x+=math.cos(a2)*L/n; y+=math.sin(a2)*L/n
        h=w*math.sin(math.pi*min(1,t*.92+.06))**.8*(1-.35*t)
        l.append((x-math.sin(a2)*h,y+math.cos(a2)*h)); r.append((x+math.sin(a2)*h,y-math.cos(a2)*h))
    return l+r[::-1]
def jit(c,r,k): return tuple(int(max(0,min(255,v+r.gauss(0,k)))) for v in c)
def papel(_=0):
    S=3072; r=random.Random(7); im=Image.new("RGB",(S,S),(214,180,112)); d=ImageDraw.Draw(im)
    fundo=[(222,190,124),(206,168,98),(230,204,146),(196,154,84)]
    folhas=[(232,206,142),(238,218,164),(201,150,72),(214,166,84),(186,134,62),(226,192,118),(176,128,64)]
    frio=[(168,172,146),(150,160,142),(184,182,150)]; quente=[(206,112,46),(190,84,36),(222,140,62)]
    for _ in range(2600): wrap(d,curl(r.random()*S,r.random()*S,r.random()*6.28,r.uniform(90,230),r.uniform(12,34),r.uniform(-3,3)),jit(r.choice(fundo),r,5),S)
    # ramos acantos: grupos de folhas saindo de um eixo curvo
    g=9
    for gi in range(g):
        for gj in range(g):
            cx=(gi+.5+r.uniform(-.38,.38))*S/g; cy=(gj+.5+r.uniform(-.38,.38))*S/g; a=r.random()*6.28; tr=r.choice((-1,1))*r.uniform(1.6,3.2)
            wrap(d,curl(cx,cy,a,r.uniform(300,440),r.uniform(7,11),tr*1.2,40),jit((172,124,60),r,8),S)
            for k in range(13):
                t=k/12; aa=a+tr*1.2*t*t; px=cx+math.cos(a+tr*.4*t)*360*t; py=cy+math.sin(a+tr*.4*t)*360*t; s=1 if k%2 else -1
                L=r.uniform(120,210)*(1-.45*t); c=r.choice(folhas) if r.random()<.84 else r.choice(frio)
                p=curl(px,py,aa+s*r.uniform(.5,1.1),L,r.uniform(20,36)*(1-.4*t),-s*r.uniform(1.2,2.8))
                sh=[(x+5,y+7) for x,y in p]; wrap(d,sh,jit((178,134,70),r,6),S); wrap(d,p,jit(c,r,7),S)
                wrap(d,curl(px,py,aa+s*r.uniform(.5,1.1),L*.85,4,-s*2),jit((160,112,52),r,8),S)
            if r.random()<.62:
                fx,fy=cx+r.uniform(-60,60),cy+r.uniform(-60,60)
                for k in range(9): wrap(d,curl(fx,fy,k*.7+r.random(),r.uniform(36,70),r.uniform(11,18),1.6),jit(r.choice(quente),r,10),S)
                wrap(d,[(fx+13*math.cos(q),fy+13*math.sin(q)) for q in np.linspace(0,6.28,14)],(150,62,28),S)
    for _ in range(5200): # pinceladas finas
        c=r.choice(folhas+frio+[(244,228,180)]); wrap(d,curl(r.random()*S,r.random()*S,r.random()*6.28,r.uniform(30,90),r.uniform(1.6,4.5),r.uniform(-3,3),10),jit(c,r,8),S)
    im=im.resize((2048,2048),Image.LANCZOS); a=np.asarray(im,float); n=np.random.default_rng(1).normal(0,1,(2048,2048,1)); a=a*(1+.012*n)
    im=Image.fromarray(np.clip(a,0,255).astype("uint8")); im.save("tex/papel_parede_cor.png"); normal(np.asarray(im.convert("L"),float),"tex/papel_parede_normal.png",.55)
def normal(h,out,k,blur=1.0):
    h=np.asarray(Image.fromarray(np.clip(h,0,255).astype("uint8")).filter(ImageFilter.GaussianBlur(blur)),float)/255
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*k*4; dy=(np.roll(h,-1,0)-np.roll(h,1,0))*k*4
    n=np.dstack([-dx,dy,np.ones_like(h)]); n/=np.linalg.norm(n,axis=2,keepdims=True); Image.fromarray(((n*.5+.5)*255).astype("uint8")).save(out)
def floral(_=0):
    S=2048*2; r=random.Random(3); im=Image.new("RGB",(S,S),(222,212,184)); d=ImageDraw.Draw(im); verde=(96,96,58); vd=(70,72,44)
    nx,ny=3,2; cw,ch=S/nx,S/ny
    def ell(cx,cy,a,b,rot,c,wav=0,k=5):
        wrap(d,[(cx+(a*(1+wav*math.cos(k*q)))*math.cos(q)*math.cos(rot)-(b*(1+wav*math.cos(k*q)))*math.sin(q)*math.sin(rot),cy+(a*(1+wav*math.cos(k*q)))*math.cos(q)*math.sin(rot)+(b*(1+wav*math.cos(k*q)))*math.sin(q)*math.cos(rot)) for q in np.linspace(0,6.283,60)],c,S)
    for i in range(nx):
        for j in range(ny*2):
            cx=(i+(.5 if j%2 else 0))*cw; cy=j*ch/2
            for s in (-1,1): # grade ogival: faixa curva
                pts=[];
                for t in np.linspace(0,1,40): pts.append((cx+s*cw/2*(.5-.5*math.cos(math.pi*t)),cy-ch/2+ch/2*t+0))
                w=40
                L=[(x-w*(1+.35*math.sin(9*k)),y) for k,(x,y) in enumerate(pts)]; R=[(x+w*(1+.35*math.cos(7*k)),y) for k,(x,y) in enumerate(pts)]
                wrap(d,L+R[::-1],verde,S)
                for t in (.15,.35,.55,.75,.92):
                    x=cx+s*cw/2*(.5-.5*math.cos(math.pi*t)); y=cy-ch/2+ch/2*t
                    for q in (-1,1): wrap(d,curl(x,y,q*1.2+(0 if s>0 else 3.14),r.uniform(130,190),r.uniform(26,38),q*1.6),jit(r.choice((verde,vd,(128,122,70))),r,6),S)
            pal=[((178,58,36),(208,96,52),(120,34,24)),((214,142,44),(232,182,84),(160,88,28)),((196,84,60),(226,150,110),(130,44,34))][(i+j)%3]
            # folhagem que preenche o losango
            for k in range(34):
                a=r.random()*6.28; ra=r.uniform(.30,.86); x=cx+cw*.42*ra*math.cos(a); y=cy+ch*.40*ra*math.sin(a)
                if abs(x-cx)/(cw/2)+abs(y-cy)/(ch/2)>.86: continue
                wrap(d,curl(x,y,a+r.uniform(-.9,.9),r.uniform(150,250),r.uniform(24,44),r.uniform(-1.6,1.6)),jit(r.choice((verde,vd,(126,120,72),(150,138,84),(112,92,52))),r,7),S)
            for k in range(11): a=k*.571+r.uniform(-.1,.1); wrap(d,curl(cx+60*math.cos(a),cy+76*math.sin(a),a+r.uniform(-.2,.2),r.uniform(250,330),r.uniform(74,104),r.uniform(-.7,.7)),jit(pal[0],r,12),S)
            for k in range(9): a=k*.7+.3+r.uniform(-.12,.12); wrap(d,curl(cx+40*math.cos(a),cy+50*math.sin(a),a,r.uniform(170,225),r.uniform(52,72),r.uniform(-.8,.8)),jit(pal[1],r,12),S)
            for k in range(14): a=k*.449; wrap(d,curl(cx+30*math.cos(a),cy+36*math.sin(a),a,r.uniform(120,200),r.uniform(6,11),r.uniform(-.5,.5)),jit(pal[2],r,10),S)
            for k in range(7): a=k*.9; wrap(d,curl(cx,cy,a,r.uniform(80,105),r.uniform(26,34),r.uniform(-.8,.8)),jit(pal[2],r,10),S)
            ell(cx,cy,38,42,0,(228,190,92),.1,9)
    im=im.filter(ImageFilter.GaussianBlur(3)).resize((2048,2048),Image.LANCZOS); a=np.asarray(im,float)
    y,x=np.mgrid[0:2048,0:2048]; tr=.94+.06*np.sin(x*math.pi/2)*np.sin(y*math.pi/2); a=a*tr[...,None]*(1+.03*np.random.default_rng(2).normal(0,1,(2048,2048,1)))
    Image.fromarray(np.clip(a,0,255).astype("uint8")).save("tex/estofado_floral_cor.png")
def quadros(_=0):
    r=random.Random(11)
    def blob(d,cx,cy,a,b,c,seed,k=.12):
        q=random.Random(seed); ph=[q.random()*6.28 for _ in range(4)]
        d.polygon([(cx+a*(1+k*sum(math.sin((i+2)*t+ph[i])/(i+1) for i in range(4)))*math.cos(t),cy+b*(1+k*sum(math.cos((i+2)*t+ph[i])/(i+1) for i in range(4)))*math.sin(t)) for t in np.linspace(0,6.283,120)],fill=c)
    def acab(im,out,sz):
        a=np.asarray(im,float); g=np.random.default_rng(4); n=np.asarray(Image.fromarray((g.random(a.shape[:2])*255).astype("uint8")).filter(ImageFilter.GaussianBlur(5)),float); n=(n-n.mean())/n.std(); s=np.asarray(Image.fromarray((g.random((a.shape[0],a.shape[1]//40))*255).astype("uint8")).resize((a.shape[1],a.shape[0])),float)/255-.5
        a=a*(1+.045*n[...,None]+.10*s[...,None]); Image.fromarray(np.clip(a,0,255).astype("uint8")).filter(ImageFilter.GaussianBlur(1.2)).resize(sz,Image.LANCZOS).save(out)
    W,H=1400,1540; im=Image.new("RGB",(W,H),(120,66,30)); d=ImageDraw.Draw(im)   # abstrato quente
    d.rectangle((0,0,W*.3,H),fill=(142,42,30)); d.rectangle((0,H*.8,W,H),fill=(134,36,26))
    for a in ((700,330,330,270,(214,92,30),1),(980,300,290,250,(160,22,18),2),(620,300,150,190,(226,168,120),3),(630,330,110,140,(206,74,26),4),(660,380,55,62,(58,58,60),5),(420,850,180,200,(168,34,24),6),(300,1000,120,170,(224,150,84),7),(300,1010,80,120,(200,84,34),8),(960,900,420,120,(212,98,32),9),(1010,680,120,80,(224,150,96),10),(880,1230,460,150,(206,84,28),11),(880,1220,330,90,(170,40,24),12),(860,1190,95,88,(40,34,34),13),(1140,880,90,50,(230,182,120),14),(620,1060,150,90,(150,28,20),15)): blob(d,*a)
    acab(im,"tex/quadro_abstrato.png",(1024,1126))
    W,H=1000,1300; im=Image.new("RGB",(W,H),(186,178,164)); d=ImageDraw.Draw(im)   # botanico
    for x0,y0,x1,y1 in ((360,520,520,1080),(640,420,520,1080),(700,880,540,1090),(480,300,530,1060),(560,1080,360,1180),(560,1080,700,1180)): d.line([(x0+(x1-x0)*t+60*math.sin(3.1*t),y0+(y1-y0)*t) for t in np.linspace(0,1,30)],fill=(44,34,28),width=12)
    for a in ((320,430,215,240,(178,36,26),21),(520,200,85,130,(38,36,34),22),(760,260,140,130,(222,158,52),23),(760,260,62,58,(188,98,36),24),(690,830,165,160,(190,34,26),25),(470,640,110,170,(216,150,48),26),(700,480,48,60,(150,40,30),27),(230,1120,80,40,(150,40,30),28),(330,860,46,32,(60,50,40),29)): blob(d,*a,.07)
    acab(im,"tex/quadro_botanico.png",(768,998))
if __name__=="__main__":
    import sys
    if len(sys.argv)>1: floral(); Image.open("tex/estofado_floral_cor.png").resize((900,900)).save("floral.jpg"); sys.exit()
    with Pool(3) as p: [q.get() for q in (p.apply_async(papel),p.apply_async(floral),p.apply_async(quadros))]
    m=Image.new("RGB",(1800,600)); 
    for i,f in enumerate(("papel_parede_cor","estofado_floral_cor","quadro_abstrato","quadro_botanico")):
        im=Image.open(f"tex/{f}.png").convert("RGB"); im.thumbnail((600,600)); m.paste(im,((0,600,1200,1500)[i],0))
    m.save("pinturas.jpg",quality=90)
