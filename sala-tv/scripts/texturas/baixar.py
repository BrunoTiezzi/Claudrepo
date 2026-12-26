import json,urllib.request,os,concurrent.futures as cf
UA={"User-Agent":"Mozilla/5.0 asset-fetch"}
def get(u,b=False):
    r=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=50).read(); return r if b else json.loads(r)
jobs=[]
def tex(a,res="2k"):
    f=get(f"https://api.polyhaven.com/files/{a}")
    for k,n in (("Diffuse","diff"),("Rough","rough"),("nor_gl","nor")):
        if k in f and res in f[k]: jobs.append((f[k][res]["jpg"]["url"],f"src/tex/{a}_{n}.jpg"))
        else: print("falta",a,k,list(f)[:12])
def model(a,res="1k"):
    f=get(f"https://api.polyhaven.com/files/{a}")
    if "gltf" not in f: print("sem gltf",a,list(f)); g=f["blend"][res]["blend"]; e="blend"
    else: g=f["gltf"][res]["gltf"]; e="gltf"
    d=f"src/models/{a}"
    jobs.append((g["url"],f"{d}/{a}.{e}"))
    for p,v in g["include"].items():
        assert ".." not in p; jobs.append((v["url"],f"{d}/{p}"))
with cf.ThreadPoolExecutor(8) as ex:
    fs=[ex.submit(tex,a) for a in ("teak_veneer","walnut_veneer","wood_floor","rough_linen","dirty_carpet","beige_wall_001","cotton_jersey")]+[ex.submit(model,a) for a in ("decorative_book_set_01","standing_picture_frame_01")]
    [f.result() for f in fs]
h=get("https://api.polyhaven.com/files/suburban_garden"); jobs.append((h["tonemapped"]["url"],"src/exterior.jpg")); jobs.append((h["hdri"]["1k"]["hdr"]["url"],"src/ceu.hdr"))
def dl(j):
    os.makedirs(os.path.dirname(j[1]),exist_ok=True); open(j[1],"wb").write(get(j[0],True))
with cf.ThreadPoolExecutor(8) as ex: list(ex.map(dl,jobs))
print(len(jobs),"arquivos")
