import numpy as np
from PIL import Image, ImageFilter
from concurrent.futures import ThreadPoolExecutor as P
Image.MAX_IMAGE_PIXELS=None
A=lambda f:np.asarray(Image.open(f).convert("RGB").resize((2048,2048),Image.LANCZOS),float)
def sv(a,f): Image.fromarray(np.clip(a,0,255).astype("uint8")).save(f"tex/{f}.jpg",quality=93)
def tint(src,alvo,nome,k=1.0,sat=.6):
    a=A(f"src/tex/{src}_diff.jpg"); m=a.mean((0,1)); L=a.mean(2,keepdims=True)/a.mean(); C=a/m
    r=(C*sat+L*(1-sat)); r=1+(r-1)*k; sv(r*np.array(alvo),nome+"_cor")
def rough(src,med,nome,k=1.0):
    a=np.asarray(Image.open(f"src/tex/{src}_rough.jpg").convert("L").resize((1024,1024)),float)/255; a=med+(a-a.mean())*k; sv(np.repeat(np.clip(a,.03,1)[...,None],3,2)*255,nome+"_rug")
def nor(src,nome): Image.open(f"src/tex/{src}_nor.jpg").convert("RGB").resize((2048,2048),Image.LANCZOS).save(f"tex/{nome}_normal.jpg",quality=95)
def tapete():
    g=np.random.default_rng(5); S=2048; t=np.zeros((S,S))
    from numpy.fft import fft2,ifft2,fftfreq
    fx=np.hypot(*np.meshgrid(fftfreq(S),fftfreq(S)))
    def banda(f0,bw): n=np.real(ifft2(fft2(g.normal(size=(S,S)))*np.exp(-((fx-f0)/bw)**2))); return n/n.std()
    tufo=banda(.075,.03); fino=banda(.2,.08); mancha=banda(0,.004); med=banda(.012,.008)
    h=tufo*.55+fino*.3; v=1+.19*tufo+.12*fino+.05*mancha+.04*med
    sv(v[...,None]*np.array([122,94,74])*np.array([1,1,1]),"tapete_cor")
    k=.55; dx=(np.roll(h,-1,1)-np.roll(h,1,1))*k; dy=(np.roll(h,-1,0)-np.roll(h,1,0))*k; n=np.dstack([-dx,dy,np.ones_like(h)]); n/=np.linalg.norm(n,axis=2,keepdims=True); sv((n*.5+.5)*255,"tapete_normal")
def ext():
    im=Image.open("src/exterior.jpg").convert("RGB").crop((250,1150,4050,2450)); im=im.filter(ImageFilter.GaussianBlur(3)); a=np.asarray(im,float)/255
    L=a.mean(2,keepdims=True); a=L+(a-L)*.62; a=1-(1-a)**1.9; a=a*np.array([1.0,.985,.93]); sv(a*255,"exterior")
def floral():
    a=np.asarray(Image.open("tex/estofado_floral_cor.png").convert("RGB"),float); L=a.mean(2,keepdims=True); a=(L+(a-L)*.80); a=255*(a/255)**1.35*np.array([.94,.94,.98]); sv(a,"floral_cor")
def papel():
    im=Image.open("tex/papel_parede_cor.png").convert("RGB"); a=np.asarray(im.filter(ImageFilter.GaussianBlur(1.1)),float); m=a.mean((0,1)); a=(m+(a-m)*.78)*np.array([1.05,1.03,.98]); sv(a*1.0,"papel_cor"); Image.open("tex/papel_parede_normal.png").save("tex/papel_normal.jpg",quality=95)
def fotos():
    ref=Image.open("ref.png"); Q={"grande":((166,200),(347,222),(347,335),(170,322),.09,.11),"menina":((384,182),(474,190),(472,328),(388,322),.15,.07),"noiva":((490,305),(568,313),(567,427),(493,421),.12,.07),"p1":((580,280),(632,284),(630,360),(583,356),.2,.12),"p2":((582,376),(642,380),(641,472),(585,468),.17,.1),"a":((188,347),(266,352),(264,450),(193,447),.16,.1),"b":((273,345),(360,350),(358,418),(278,415),.11,.13),"c":((376,359),(474,367),(474,458),(379,454),.13,.1),"d":((388,473),(471,478),(470,542),(391,539),.13,.14),"mesinha":((1033,786),(1079,788),(1073,847),(1028,845),.17,.14)}
    for k,(tl,tr,br,bl,ix,iy) in Q.items():
        w=int(max(tr[0]-tl[0],br[0]-bl[0])*4); h=int(max(bl[1]-tl[1],br[1]-tr[1])*4)
        im=ref.transform((w,h),Image.QUAD,(*tl,*bl,*br,*tr),Image.BICUBIC).crop((int(w*ix),int(h*iy),int(w*(1-ix)),int(h*(1-iy))))
        a=np.asarray(im.filter(ImageFilter.UnsharpMask(5,90,2)),float); L=a.mean(2,keepdims=True); s=.9 if k=="mesinha" else .28
        L=(L-L.min())/(L.max()-L.min())*225+12; a=(a-a.mean(2,keepdims=True))*s+L*np.array([1.0,.965,.89]); a+=np.random.default_rng(1).normal(0,5,L.shape); sv(a,"foto_"+k)
jobs=[(tint,"teak_veneer",(128,76,40),"teca",1.35),(tint,"walnut_veneer",(84,45,27),"nogueira",1.2),(tint,"wood_floor",(98,60,38),"piso",1.25),(tint,"rough_linen",(180,167,141),"linho",.38,.0),(tint,"teak_veneer",(98,44,24),"verniz",1.15),(tint,"beige_wall_001",(190,170,142),"parede",1.0,.2),(rough,"teak_veneer",.33,"teca",.8),(rough,"walnut_veneer",.38,"nogueira",.8),(rough,"wood_floor",.36,"piso",1.0),(rough,"rough_linen",.85,"linho",.5),(nor,"teak_veneer","teca"),(nor,"walnut_veneer","nogueira"),(nor,"wood_floor","piso"),(nor,"rough_linen","linho"),(nor,"beige_wall_001","parede"),(nor,"cotton_jersey","tecido"),(tapete,),(ext,),(floral,),(papel,),(fotos,)]
with P(4) as p: [f.result() for f in [p.submit(j[0],*j[1:]) for j in jobs]]
import glob
fs=["teca_cor","nogueira_cor","piso_cor","linho_cor","parede_cor","tapete_cor","exterior","floral_cor","foto_grande","foto_menina","foto_noiva","foto_mesinha"]; m=Image.new("RGB",(1600,810))
for i,f in enumerate(fs): im=Image.open(f"tex/{f}.jpg"); im.thumbnail((398,265)); m.paste(im,(i%4*400,i//4*270))
m.save("mapas.jpg",quality=90)
