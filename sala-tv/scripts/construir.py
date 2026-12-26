# Sala de TV 5 x 5 m, anos 60/70. Canto de referencia (parede da TV x parede
# da janela) em x = y = 2,5. P(x, y) recebe a medida a partir desse canto.
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import *
L = 5.0; PD = 2.80; C = 2.5
P = lambda x, y, z=0: Vector((x+C, y+C, z))
REF = "referencia: camera resolvida, escala pela sala de 5 x 5 m"
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene; S.unit_settings.system = "METRIC"; S.unit_settings.scale_length = 1
# ------------------------------------------------------------- materiais
teca = mat("teca", nor="teca_normal.jpg", cortex="teca_cor.jpg", rugtex="teca_rug.jpg", forca=.5, coat=.18)
nog = mat("nogueira", nor="nogueira_normal.jpg", cortex="nogueira_cor.jpg", rugtex="nogueira_rug.jpg", forca=.6, coat=.2)
piso = mat("piso", nor="piso_normal.jpg", cortex="piso_cor.jpg", rugtex="piso_rug.jpg", forca=.8)
papel = mat("papel_parede", nor="papel_normal.jpg", cortex="papel_cor.jpg", rug=.72, forca=.35, culling=True)
par = mat("parede_bege", nor="parede_normal.jpg", cortex="parede_cor.jpg", rug=.85, culling=True)
teto = mat("teto", (222, 208, 180), .9, nor="parede_normal.jpg", forca=.5, culling=True)
bra = mat("esmalte_branco", (238, 232, 216), .38); linho = mat("linho_creme", cortex="linho_cor.jpg", nor="linho_normal.jpg", rugtex="linho_rug.jpg", forca=.35, sheen=.06)      # fio de ~1 pixel a 3 m: trama forte serrilha e vira desenho ondulado
flor = mat("estofado_floral", cortex="floral_cor.jpg", nor="tecido_normal.jpg", rug=.85, forca=.8, sheen=.04)
tap = mat("tapete", cortex="tapete_cor.jpg", nor="tapete_normal.jpg", rug=.97, forca=1.0, sheen=.1)
voil = mat("voil", (236, 226, 200), .9, nor="linho_normal.jpg", forca=.6, alpha=.93, transl=.78, tinta="pano")
verniz = mat("verniz_mesa", nor="teca_normal.jpg", cortex="verniz_cor.jpg", rugtex="teca_rug.jpg", forca=.15, coat=1.0, coatrug=.045)      # mesa envernizada: escura, avermelhada, reflete a janela
latao = mat("latao", (196, 142, 66), .24, metal=1); cromo = mat("cromo", (214, 208, 196), .16, metal=1); prata = mat("aluminio", (196, 186, 164), .42, metal=.45)
preto = mat("plastico_preto", (26, 25, 24), .42); cinza = mat("grafite", (58, 56, 52), .5); tela = mat("tela_crt", (112, 118, 100), .09, coat=1.0); borr = mat("cone_falante", (34, 33, 32), .7)
ambar = mat("vidro_ambar", (186, 118, 44), .14, metal=.75, coat=1.0); cup = mat("cupula", (238, 224, 190), .85, nor="linho_normal.jpg", forca=.5, transl=.35)
opal = mat("vidro_opalino", (240, 232, 214), .12, coat=.6); loica = mat("loica", (232, 226, 210), .15, coat=.5); vidro = mat("vidro", (250, 252, 250), .0, vidro=True); jan = mat("vidro_janela", (225, 235, 235), .02, alpha=.06)
pagina = mat("paginas", (222, 210, 182), .9); dial = mat("dial", (30, 32, 30), .1, coat=1.0); marfim = mat("marfim", (226, 214, 184), .4)
ext = mat("exterior", cortex="exterior.jpg", rug=1, emis=4.2)
# ------------------------------------------------------------- arquitetura
def parede(nome, O, U, m, furos, tile, evid="medido"):
    """Parede de 5 x 2,8 m com vaos. O = canto inferior esquerdo visto de dentro; U = direcao."""
    p = Peca(nome); X_ = .15; us = sorted({-X_, L+X_, *[f[0] for f in furos], *[f[1] for f in furos]}); zs = sorted({-.05, PD+X_, *[f[2] for f in furos], *[f[3] for f in furos]})
    for a, b in zip(us, us[1:]):
        for c, d in zip(zs, zs[1:]):
            if any(f[0] <= a and b <= f[1] and f[2] <= c and d <= f[3] for f in furos): continue
            q = [(a, c), (b, c), (b, d), (a, d)]; p.poli([O+U*u+Vector((0, 0, z)) for u, z in q], m, [(u/tile, z/tile) for u, z in q])
    return p.fim("ARQ", evid, REF if evid == "medido" else "parede fora do quadro da referencia", tol=.1 if evid == "medido" else None)
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
PORTA = (1.20, 2.08, 0, 2.29)            # vao na parede da TV (u a partir do canto oeste)
JAN = (1.17, 3.17, .82, 2.40)            # vao na parede da janela (u a partir do canto da TV)
JAN2 = (3.62, 4.72, .82, 2.40)           # fora do quadro: explica o sol no tapete e na poltrona
parede("Parede_TV", Vector((-C, C, 0)), X, papel, [PORTA], 1.35)
parede("Parede_Janela", Vector((C, C, 0)), -Y, par, [JAN, JAN2], 1.6)
parede("Parede_Sul_removivel", Vector((C, -C, 0)), -X, par, [], 1.6, "chutado"); parede("Parede_Oeste_removivel", Vector((-C, -C, 0)), Y, par, [], 1.6, "chutado")
def bloqueio(nome, O, U, N, furos):
    """Espessura da parede por fora: impede vazamento de luz (EEVEE e Lumen)."""
    p = Peca(nome); us = sorted({-.2, L+.2, *[f[0] for f in furos], *[f[1] for f in furos]}); zs = sorted({-.1, PD+.1, *[f[2] for f in furos], *[f[3] for f in furos]})
    for a, b in zip(us, us[1:]):
        for c, d in zip(zs, zs[1:]):
            if any(f[0] <= a and b <= f[1] and f[2] <= c and d <= f[3] for f in furos): continue
            q = O+U*(a+b)/2+Vector((0, 0, (c+d)/2))-N*.075; dm = [abs(U[i])*(b-a)+abs(N[i])*.142+(d-c if i == 2 else 0) for i in range(3)]; p.caixa(dm, q, par2, 0, tile=1.6)
    return p.fim("BLOQUEIO_LUZ", "estimado", "espessura tipica 15 cm")
par2 = mat("parede_externa", (190, 170, 142), .9)
bloqueio("Espessura_TV", Vector((-C, C, 0)), X, -Y, [PORTA]); bloqueio("Espessura_Janela", Vector((C, C, 0)), -Y, -X, [JAN, JAN2])
p = Peca("Laje"); p.caixa((L+.4, L+.4, .14), (0, 0, PD+.075), par2, 0, tile=1.6); p.fim("BLOQUEIO_LUZ", "estimado")
p = Peca("Piso"); p.poli([(-C, -C, 0), (C, -C, 0), (C, C, 0), (-C, C, 0)], piso, [(0, 0), (0, L/1.5), (L/1.5, L/1.5), (L/1.5, 0)][::1]); p.fim("ARQ", "medido", "cliente: 5 x 5 m", (0, 0, 0))
p = Peca("Teto"); p.poli([(-C, C, PD), (C, C, PD), (C, -C, PD), (-C, -C, PD)], teto, [(0, 3), (3, 3), (3, 0), (0, 0)]); p.fim("ARQ", "medido", REF, (0, 0, PD), tol=.1)
def moldura(nome, perfil, trechos, m, colec="ARQ"):
    """perfil [(d da parede, z)]; trechos {sufixo: (O, U, N, u0, u1, mitra0, mitra1)}"""
    for suf, (O, U, N, u0, u1, a, b) in trechos.items():
        p = Peca(f"{nome}_{suf}"); pts = [[O+U*(u0+(d if a else 0))+N*d+Z*z for d, z in perfil], [O+U*(u1-(d if b else 0))+N*d+Z*z for d, z in perfil]]
        l = [0]
        for (d0, z0), (d1, z1) in zip(perfil, perfil[1:]): l.append(l[-1]+math.hypot(d1-d0, z1-z0))
        p.grade(pts, m, [[(u0, k) for k in l], [(u1, k) for k in l]]); p.fim(colec, "estimado", "perfil tipico; altura da referencia", ang=22)
T = {"TV": (Vector((-C, C, 0)), X, -Y), "Janela": (Vector((C, C, 0)), -Y, -X), "Sul_removivel": (Vector((C, -C, 0)), -X, Y), "Oeste_removivel": (Vector((-C, -C, 0)), Y, X)}
esm = mat("esmalte_molduras", (226, 214, 190), .42, culling=True)
s0 = PD-.10; arco = [(.012+.052*(1-math.cos(t)), s0+.022+.052*math.sin(t)) for t in [math.pi/2*k/6 for k in range(7)]]
moldura("Sanca", [(0, s0), (.012, s0), (.012, s0+.022)]+[(.012+.058*(k/6)**1.7, s0+.022+.05*(1-(1-k/6)**1.7)) for k in range(1, 7)]+[(.078, s0+.072), (.078, s0+.086), (.095, s0+.086), (.095, PD)], {k: (*v, 0, L, 1, 1) for k, v in T.items()}, esm)
rod = [(.018, 0), (.018, .095), (.014, .103), (.014, .112), (.008, .125), (0, .13)]; g = .09
moldura("Rodape", rod, {"TV_a": (*T["TV"], 0, PORTA[0]-g, 1, 0), "TV_b": (*T["TV"], PORTA[1]+g, L, 0, 1), **{k: (*T[k], 0, L, 1, 1) for k in ("Janela", "Sul_removivel", "Oeste_removivel")}}, esm)
# porta
p = Peca("Porta"); p.degrau = 0.0005; a, b, _, h = PORTA; xa, xb = a-C, b-C; y0 = C
for x in (xa-g/2, xb+g/2): p.caixa((g, .028, h+g), (x, y0-.014, (h+g)/2), bra, .006, 3)
p.caixa((b-a+2*g, .030, g), ((xa+xb)/2, y0-.015, h+g/2), bra, .006, 3)
for x in (xa+.012, xb-.012): p.caixa((.024, .12, h), (x, y0+.06, h/2), bra, .002)
p.caixa((b-a, .12, .024), ((xa+xb)/2, y0+.06, h-.012), bra, .002)
w = b-a-.054; xm = (xa+xb)/2; yf = y0+.055
p.caixa((w, .034, h-.03), (xm, yf+.012, (h-.03)/2+.004), bra, .003)
for zc, hh in ((.52, .62), (1.50, 1.05)):
    for dx, ww, dz, hz in ((-w/2+.14, .02, 0, hh), (w/2-.14, .02, 0, hh), (0, w-.26, hh/2, .02), (0, w-.26, -hh/2, .02)): p.caixa((ww, .014, hz), (xm+dx, yf-.008, zc+dz), bra, .005, 2)
p.torno([(0, 0), (.026, 0), (.026, .005), (.010, .008), (.010, .034), (.024, .040), (.029, .052), (.024, .064), (0, .068)], latao, 24, Matrix.Translation((xb-.09, yf-.006, 1.0)) @ rotm((90, 0, 0)))
p.fim("ARQ", "estimado", "so o batente direito aparece na referencia")
# janelas
def janela(nome, JAN, folhas, evid):
    p = Peca(nome); p.degrau = 0.0005; u0, u1, z0, z1 = JAN; J = lambda u, z, d=0: Vector((C+d, C-u, z)); prof = .15; um = (u0+u1)/2
    def cx(u, z, du, dz, d, e, m=bra, bev=.004): p.caixa((e, du, dz), J(u, z, d), m, bev)
    for u in (u0+.012, u1-.012): cx(u, (z0+z1)/2, .024, z1-z0, prof/2, prof)
    cx(um, z1-.012, u1-u0, .024, prof/2, prof); cx(um, z0+.012, u1-u0, .024, prof/2, prof)
    for u in (u0-.042, u1+.042): cx(u, (z0+z1)/2+.02, .09, z1-z0+.13, -.012, .024, bra, .006)
    cx(um, z1+.045, u1-u0+.19, .095, -.014, .028, bra, .006); cx(um, z0-.012, u1-u0+.24, .034, -.03, .09, bra, .010); cx(um, z0-.07, u1-u0+.14, .08, -.010, .020, bra, .006)
    if folhas == 2: cx(um, (z0+z1)/2, .075, z1-z0, .06, .07)
    for c0, c1 in (((u0+.024, um-.037), (um+.037, u1-.024)) if folhas == 2 else ((u0+.024, u1-.024),)):
        m2 = (c0+c1)/2
        for u in (c0+.024, c1-.024): cx(u, (z0+z1)/2, .048, z1-z0-.05, .062, .04)
        for z in (z0+.055, z1-.05): cx(m2, z, c1-c0, .058, .062, .04)
        cx(m2, 2.02, c1-c0, .036, .062, .030)
    p.fim("ARQ", evid, REF if evid == "medido" else "fora do quadro: deduzida pela luz da referencia", tol=.08 if evid == "medido" else None)
    p = Peca(nome+"_vidro"); p.poli([J(u0, z0, .062), J(u1, z0, .062), J(u1, z1, .062), J(u0, z1, .062)], jan, [(0, 0), (1, 0), (1, 1), (0, 1)]); o = p.fim("ARQ", "estimado"); o.visible_shadow = False
janela("Janela", JAN, 2, "medido"); janela("Janela_2", JAN2, 1, "chutado")
p = Peca("Exterior_cartao"); w, h = 23.75, 8.1; p.poli([(9, 7.6+C-2.2, -1.15), (9, 7.6+C-2.2-w, -1.15), (9, 7.6+C-2.2-w, -1.15+h), (9, 7.6+C-2.2, -1.15+h)], ext, [(0, 0), (1, 0), (1, 1), (0, 1)]); o = p.fim("EXTERIOR", "chutado", "foto CC0 Poly Haven: suburban_garden"); o.visible_shadow = False
# ------------------------------------------------------------- cortinas
p = Peca("Varao_cortina"); zr = 2.655; p.tubo([P(-.085, -.85, zr), P(-.085, -3.72, zr)], .011, latao, 14)
for y in (-.85, -3.72): p.torno([(0, 0), (.018, .006), (.022, .02), (.018, .034), (0, .04)], latao, 20, Matrix.Translation(P(-.085, y+(.03 if y > -1 else -.0), zr)) @ rotm((90, 0, 0)))
for y in (-.92, -2.2, -3.68): p.caixa((.085, .012, .02), P(-.0425, y, zr-.012), latao, .003)
p.fim("CORTINA", "estimado", REF)
def cortina(nome, ya, yb, seed):
    """Voil franzido no varao: dobras de largura e fundo desiguais, que andam e se juntam na descida."""
    from mathutils import noise as N
    n, nz, W = 420, 70, abs(yb-ya); q = seed*17.3; k = W/.105; Pt = []; UV = []; sx = []; fio = lambda a, b, c=0: N.noise(Vector((a+q, b, c)))
    ds = np.linspace(0, 1, n+1)
    for j in range(nz+1):
        t = j/nz; z = 2.682-(2.682-.035)*t; li = []; lu = []; xs = []; ab = min(1, t/.20)**.8; topo = math.exp(-(t/.07)**2)
        # ritmo das dobras: onde o pano aperta, dobra estreita e rasa; onde sobra, larga e funda. Muda na descida, entao dobras se juntam e se abrem
        rho = np.exp([2.3*fio(s*3.4, t*.50, 1)+1.3*fio(s*8.5, t*.8, 2) for s in ds]); G = np.concatenate([[0], np.cumsum((rho[1:]+rho[:-1])/2)]); G = G/G[-1]*k; rho = rho/rho.mean()
        for i, s in enumerate(ds):
            f = G[i]+.22*fio(s*2.6, t*2.4, 9); larg = min(1.7, rho[i]**-.6); a = max(.10, .62+1.25*fio(s*5.2, t*.9, 21))*larg; onda = math.sin(2*math.pi*f+.5*math.sin(2*math.pi*f+3*fio(s*3, t, 14)))
            x = -.120+.006*topo+(.005+.029*ab)*a*onda+(.0055*topo+.0012)*math.sin(2*math.pi*(k*3.6*s+1.6*fio(s*9, 3)))+.007*fio(s*13, t*3.2, 27)*ab+.016*fio(s*1.9, t*1.7, 33)*ab
            y = ya+(yb-ya)*(s+.28/k/2/math.pi*larg*math.sin(4*math.pi*f)*ab*min(1, a))+(.012*fio(s*2, t*1.4, 40)+.022*fio(3.3, t*1.5, 44)*min(s, 1-s)*2)*ab; lim = -.101 if z > 2.6 else -.080; x = lim-.012*math.log1p(math.exp((lim-x)/.012)); xs.append((x, y)); li.append(P(x, y, z+(.010*fio(s*6, 8) if j == nz else 0))); lu.append((s*W*2.1/.6, z/.6))
        Pt.append(li); UV.append(lu); sx.append(xs)
    p = Peca(nome); p.grade(Pt, voil, UV, inv=True); o = p.fim("CORTINA", "medido" if seed == 1 else "chutado", REF if seed == 1 else "fora do quadro da referencia", ang=180); o.visible_shadow = False   # voil deixa o sol passar
    v = []                                    # pano de lado para a janela = mais fio no caminho da luz: mais escuro e mais quente
    for xs in sx:
        for i in range(n+1):
            (xa, y0), (xb, y1) = xs[max(i-2, 0)], xs[min(i+2, n)]; L = math.hypot(xb-xa, y1-y0); d = min(3.6, L/max(abs(y1-y0), 1e-5))-1; v.append((math.exp(-.55*d), math.exp(-.68*d), math.exp(-.95*d), 1))
    at = o.data.color_attributes.new("pano", "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", np.array(v, np.float32).ravel()); return o
cortina("Cortina_esq", -.93, -1.76, 1); cortina("Cortina_dir", -3.02, -3.66, 2)
# ------------------------------------------------------------- movel da TV
def rack(nome, x0, x1, yf, yb, za, zb, pernas, frente):
    p = Peca(nome); w, d, h = x1-x0, yb-yf, zb-za; c = P((x0+x1)/2, (yf+yb)/2, (za+zb)/2); e = .02
    p.caixa((w, d, e), c+Z*(h/2-e/2), teca, .003, veio="x"); p.caixa((w, d, e), c-Z*(h/2-e/2), teca, .003, veio="x")
    for s in (-1, 1): p.caixa((e, d, h-2*e), c+X*s*(w/2-e/2), teca, .002, veio="y")
    p.caixa((w-.04, .01, h-.04), c+Y*(d/2-.01), nog, 0, grao="v"); p.caixa((w-2*e, .008, h-2*e), c-Y*(d/2-.030), nog, 0, grao="v")
    frente(p, x0+e, x1-e, yf+.012, za+e, zb-e)
    for (tx, ty), (bx, by) in pernas: p.perna(P(tx, ty, za+.002), P(bx, by, 0), .019, .011, nog)
    return p.fim("MOVEIS", "medido", REF, tol=.06)
def fr_tv(p, a, b, y, z0, z1):
    m = a+(b-a)*.70; g = .002; p.caixa((m-a-g*2, .018, z1-z0-2*g), P((a+m)/2, y+.009, (z0+z1)/2), teca, .0025, veio="x")
    h = (z1-z0)/2
    for k in range(2):
        zc = z0+h*(k+.5); p.caixa((b-m-g*2, .018, h-2*g), P((m+b)/2, y+.009, zc), teca, .0025, veio="x")
        p.tubo([P((m+b)/2-.055, y-.001, zc+.02), P((m+b)/2-.05, y-.016, zc+.02), P((m+b)/2+.05, y-.016, zc+.02), P((m+b)/2+.055, y-.001, zc+.02)], .0042, latao, 10)
rack("Movel_TV", -1.44, -.515, -.41, -.03, .25, .565, [((-1.35, -.34), (-1.41, -.40)), ((-.605, -.34), (-.545, -.40)), ((-1.35, -.10), (-1.41, -.04)), ((-.605, -.10), (-.545, -.04))], fr_tv)
def fr_som(p, a, b, y, z0, z1):
    p.caixa((b-a-.004, .018, z1-z0-.004), P((a+b)/2, y+.009, (z0+z1)/2), teca, .0025, veio="x"); p.torno([(0, 0), (.006, 0), (.006, .010), (.012, .014), (.013, .02), (.008, .025), (0, .026)], latao, 20, Matrix.Translation(P((a+b)/2+.02, y, z1-.075)) @ rotm((90, 0, 0)))
rack("Movel_som", -2.42, -1.73, -.38, -.03, .29, .61, [((-2.34, -.32), (-2.38, -.36)), ((-1.81, -.32), (-1.77, -.36)), ((-2.34, -.09), (-2.38, -.05)), ((-1.81, -.09), (-1.77, -.05))], fr_som)
# ------------------------------------------------------------- TV
p = Peca("Televisor"); p.degrau = 0.00015; x0, x1, zt, zb, yf, yb = -1.39, -.578, 1.005, .585, -.37, -.05; w = x1-x0; h = zt-zb; c = P((x0+x1)/2, (yf+yb)/2, (zt+zb)/2); d = yb-yf; e = .014
p.caixa((w, d, e), c+Z*(h/2-e/2), teca, .004, veio="x"); p.caixa((w, d, e), c-Z*(h/2-e/2), teca, .004, veio="x")
for s in (-1, 1): p.caixa((e, d, h-2*e), c+X*s*(w/2-e/2), teca, .002, veio="y")
p.caixa((w-2*e, d-.03, h-2*e), c+Y*.012, cinza, .002); p.caixa((w*.55, .07, h*.55), c+Y*(d/2+.02), cinza, .02)
F = lambda u, z, dy=0: P(x0+u, yf+dy, zb+z)      # coordenadas da frente
def retr(a, b, r, n=9, k=2.0):
    o = []
    for sx, sz, t0 in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)):
        for i in range(n): t = math.pi/2*(t0+i/(n-1)); o.append((sx*(a-r)+r*math.cos(t), sz*(b-r)+r*math.sin(t)))
    return o
bw = .620; cu, cz = .014+bw/2-.004, h/2; A, B = bw/2-.030, h/2-.034
def anel(l0, y0, l1, y1, m):
    n = len(l0); p.grade([[F(cu+u, cz+z, y0) for u, z in l0+[l0[0]]], [F(cu+u, cz+z, y1) for u, z in l1+[l1[0]]]], m, [[(i/n, 0) for i in range(n+1)], [(i/n, .05) for i in range(n+1)]], inv=False)
ex, me_, vi = retr(bw/2-.002, h/2-.014, .012), retr(A+.012, B+.012, .06), retr(A, B, .055); fu = retr(A-.012, B-.012, .05)
anel(ex, .012, ex, -.004, prata); anel(ex, -.004, me_, -.008, prata); anel(me_, -.008, vi, -.002, cromo); anel(vi, -.002, fu, .016, preto)
fu = [(a0+(b0-a0)*t/m, a1+(b1-a1)*t/m) for (a0, a1), (b0, b1) in zip(fu, fu[1:]+fu[:1]) for m in [max(1, round(math.hypot(b0-a0, b1-a1)/.018))] for t in range(m) if math.hypot(b0-a0, b1-a1) > 1e-6]      # lados retos tambem precisam de pontos para curvar
nr = 24; n = len(fu); bojo = lambda u, z: -.008+.014*(u/(A-.012))**2+.007*(z/(B-.012))**2      # tubo e uma calota: profundidade por posicao, nao por anel (anel deixa vinco em X no reflexo)
G = [[F(cu+u*k/nr, cz+z*k/nr, bojo(u*k/nr, z*k/nr)) for u, z in fu+[fu[0]]] for k in range(nr, -1, -1)]
p.grade([[F(cu+u, cz+z, .016) for u, z in fu+[fu[0]]], G[0]], preto, [[(k/n, 0) for k in range(n+1)], [(k/n, .02) for k in range(n+1)]])
p.grade(G, tela, [[(.5+.5*k/nr*u/A, .5+.5*k/nr*z/B) for u, z in fu+[fu[0]]] for k in range(nr, -1, -1)])
px0, px1 = .014+bw+.002, w-.014; pc = (px0+px1)/2; pw = px1-px0
p.caixa((pw, .016, h-.028), F(pc, h/2, .004), prata, .004, 3); p.caixa((pw-.02, .006, h-.05), F(pc, h/2, -.006), cinza, .002)
for z, r in ((h-.075, .030), (h-.155, .021)):
    M = Matrix.Translation(F(pc, z, -.008)) @ rotm((90, 0, 0)); p.torno([(0, 0), (r, 0), (r, .003), (r*.80, .005), (r*.74, .020), (r*.62, .024), (0, .024)], cromo, 40, M, mod=lambda a, z: 1+(.025*math.cos(20*a) if z > .004 else 0)); p.torno([(0, .024), (r*.5, .024), (r*.46, .027), (0, .027)], preto, 24, M); p.caixa((.003, .004, r*.6), F(pc, z+r*.38, -.034), marfim, .001)
for k in range(3): p.torno([(0, 0), (.007, 0), (.006, .010), (0, .011)], cromo, 16, Matrix.Translation(F(pc-.03+.03*k, h-.205, -.008)) @ rotm((90, 0, 0)))
for k in range(15): p.caixa((pw-.036, .006, .0042), F(pc, .045+k*.0095, -.010), prata, .0012, 1)
p.caixa((.05, .002, .009), F(cu, .019, -.007), latao, .001, 1)
for u in (.05, w-.05): 
    for y in (.05, d-.04): p.torno([(0, 0), (.012, 0), (.014, .02), (0, .02)], preto, 16, Matrix.Translation(F(u, -.0195, y)))
p.fim("MOVEIS", "medido", REF, tol=.05)
p = Peca("Antena"); O = P(-.93, -.17, 1.005); p.torno([(0, 0), (.155, 0), (.160, .006), (.150, .014), (.06, .020), (.045, .034), (.022, .044), (0, .046)], cinza, 48, Matrix.Translation(O) @ Matrix.Diagonal((1, .62, 1, 1)))
for q in ((-.27, -.02, .37), (.18, .0, .43)): v = Vector(q); a = O+Vector((.014*(1 if q[0] > 0 else -1), 0, .038)); p.perna(a, a+v*.5, .0030, .0026, cromo, 10); p.perna(a+v*.5, a+v, .0019, .0015, cromo, 10); p.torno([(0, -.004), (.004, -.002), (.004, .002), (0, .004)], cromo, 12, Matrix.Translation(a+v)); p.torno([(0, -.010), (.008, -.006), (.010, 0), (.008, .006), (0, .010)], cromo, 16, Matrix.Translation(a))
p.fim("OBJETOS", "medido", REF, tol=.05)
p = Peca("Enfeites_TV"); p.torno([(0, 0), (.022, 0), (.026, .012), (.020, .026), (.024, .034), (.016, .036), (0, .034)], loica, 28, Matrix.Translation(P(-1.19, -.27, 1.005))); p.torno([(0, 0), (.016, 0), (.018, .02), (.008, .038), (.012, .055), (0, .062)], nog, 20, Matrix.Translation(P(-.70, -.20, 1.005))); p.fim("OBJETOS", "estimado", REF)
# ------------------------------------------------------------- som
def caixa_som(nome, x):
    p = Peca(nome); w, d, h = .166, .20, .225; c = P(x, -.225, .610+h/2); yf = -.325; p.caixa((w, d, h), c, cinza, .006, 3); p.caixa((w-.02, .004, h-.02), P(x, yf-.001, .610+h/2), preto, .002)
    def cone(z, r):
        M = Matrix.Translation(P(x, yf-.003, z)) @ rotm((90, 0, 0)); p.torno([(r*1.16, 0), (r*1.16, .004), (r*1.02, .006), (r, .003)], cromo, 44, M); p.torno([(r, .003), (r*.93, .007), (r*.85, .003), (r*.36, -.014)], borr, 44, M); p.torno([(r*.36, -.014), (r*.30, -.004), (r*.15, .001), (0, .002)], cinza, 32, M)
    cone(.610+.086, .056); cone(.610+.174, .021); p.caixa((.07, .003, .014), P(x+.03, yf-.004, .610+.206), prata, .001, 1); return p.fim("OBJETOS", "medido", REF, tol=.04)
caixa_som("Caixa_som_esq", -2.325); caixa_som("Caixa_som_dir", -1.815)
p = Peca("Receiver"); p.degrau = 0.00015; xa, xb = -2.232, -1.904; w = xb-xa; z = .622; h = .145; xm = (xa+xb)/2; p.caixa((w, .24, h), P(xm, -.21, z+h/2), cinza, .004); yf = -.335; p.caixa((w+.006, .012, h+.004), P(xm, yf+.004, z+h/2), prata, .003)
p.caixa((w*.74, .004, .052), P(xa+w*.41, yf-.003, z+h*.66), dial, .001); p.caixa((w*.68, .001, .002), P(xa+w*.41, yf-.0056, z+h*.66), latao, 0); p.caixa((.002, .001, .042), P(xa+w*.50, yf-.0056, z+h*.66), mat("ponteiro", (220, 60, 30), .4), 0)
for k in range(17): p.caixa((.0012, .001, .008 if k % 4 else .014), P(xa+w*.09+k*w*.04, yf-.0056, z+h*.80), marfim, 0)
def botao(x, zz, r, l=.016): p.torno([(0, 0), (r, 0), (r, l*.8), (r*.9, l), (0, l)], cromo, 32, Matrix.Translation(P(x, yf-.003, zz)) @ rotm((90, 0, 0)), mod=lambda a, z: 1+.02*math.cos(18*a))
botao(xb-.040, z+h*.68, .023, .020)
for k in range(3): botao(xb-.030-.032*k, z+h*.20, .009)
for k in range(5): p.caixa((.013, .009, .008), P(xa+.03+k*.022, yf-.004, z+h*.20), cromo, .0015, 1)
for x in (xa+.03, xb-.03):
    for y in (-.31, -.12): p.torno([(0, 0), (.011, 0), (.012, .011), (0, .011)], preto, 14, Matrix.Translation(P(x, y, .611)))
p.fim("OBJETOS", "medido", REF, tol=.04)
p = Peca("Gravador_portatil"); c = P(-2.325, -.22, .835+.016); p.caixa((.135, .085, .032), c, prata, .004); p.caixa((.08, .05, .003), c+Vector((-.015, -.008, .017)), dial, .001)
for k in range(4): p.caixa((.013, .010, .006), c+Vector((.048, -.030+k*.017, .018)), preto, .001, 1)
p.fim("OBJETOS", "estimado", REF)
# ------------------------------------------------------------- mesa de centro
p = Peca("Mesa_centro"); p.degrau = .00015; x0, x1, y0, y1, zt = -2.55, -1.455, -2.285, -1.665, .345; c = P((x0+x1)/2, (y0+y1)/2)
p.caixa((x1-x0, y1-y0, .024), c+Z*(zt-.012), verniz, .008, 4, veio="x"); p.caixa((x1-x0-.16, y1-y0-.14, .016), c+Z*.115, verniz, .004, veio="x")
for s in (-1, 1):
    p.caixa((x1-x0-.20, .018, .034), c+Vector((0, s*(y1-y0-.17)/2, zt-.041)), verniz, .002, veio="x"); p.caixa((.018, y1-y0-.17, .034), c+Vector((s*(x1-x0-.20)/2, 0, zt-.041)), verniz, .002, veio="y")
    for t in (-1, 1): p.perna(c+Vector((s*(x1-x0-.17)/2, t*(y1-y0-.14)/2, zt-.024)), c+Vector((s*(x1-x0-.10)/2, t*(y1-y0-.06)/2, 0)), .020, .012, nog, 20)
p.fim("MOVEIS", "medido", REF, tol=.05)
p = Peca("Prato"); pr = [(0, .004), (.05, .004), (.055, 0), (.06, .003), (.095, .010), (.128, .020), (.130, .023), (.126, .024), (.09, .015), (.06, .009), (0, .008)]; O = P(-2.02, -1.86, zt); p.torno(pr, loica, 64, Matrix.Translation(O))
q = random.Random(2)
for k in range(22): a, r = q.random()*6.28, q.uniform(0, .055); p.torno([(0, 0), (.006, .003), (.004, .008), (0, .009)], (mat("comida_a", (150, 70, 34), .6), mat("comida_b", (92, 104, 48), .6), mat("comida_c", (206, 168, 96), .6))[k % 3], 8, Matrix.Translation(O+Vector((r*math.cos(a), r*math.sin(a), .008))) @ rotm((q.uniform(-40, 40), q.uniform(-40, 40), 0)) @ Matrix.Diagonal((q.uniform(1, 2.4), q.uniform(.8, 1.5), 1, 1)))
p.caixa((.165, .016, .0022), O+Vector((.02, -.055, .026)), cromo, .0008, 1, rot=(0, 5, 24)); p.fim("OBJETOS", "medido", REF, tol=.05)
p = Peca("Copo"); p.torno([(0, 0), (.031, 0), (.033, .004), (.042, .125), (.0405, .1265), (.039, .125), (.0305, .012), (0, .010)], vidro, 48, Matrix.Translation(P(-1.80, -1.90, zt))); o = p.fim("OBJETOS", "medido", REF, tol=.05); o.visible_shadow = False
p = Peca("Livros"); p.degrau = 0.00015; zc = .124; q = random.Random(9)
for w, d, e, cr in ((.29, .22, .030, (196, 186, 166)), (.28, .21, .026, (212, 202, 184)), (.27, .20, .022, (66, 142, 138)), (.26, .19, .018, (52, 120, 122)), (.275, .20, .030, (176, 160, 134)), (.25, .185, .020, (140, 122, 98))):
    M = Matrix.Translation(P(-2.14+q.uniform(-.012, .012), -1.98+q.uniform(-.012, .012), zc+e/2)) @ rotm((0, 0, q.uniform(-7, 9))); m = mat(f"capa_{cr[0]}", cr, .45, coat=.3)
    for s in (-1, 1): p.caixa((w, d, .0026), (0, 0, s*(e/2-.0013)), m, .0008, 1, M=M)
    p.caixa((w, .003, e), (0, -d/2+.0015, 0), m, .0012, 1, M=M); p.caixa((w-.008, d-.008, e-.0052), (0, .001, 0), pagina, 0, M=M); p.caixa((w*.5, .0006, e*.32), (0, -d/2-.0002, 0), marfim, 0, M=M); zc += e+.0005
p.fim("OBJETOS", "medido", REF, tol=.04)
# ------------------------------------------------------------- mesa lateral
O = P(-.31, -.59, .028); p = Peca("Mesa_lateral"); p.torno([(0, .478), (.262, .478), (.276, .484), (.280, .492), (.276, .500), (0, .502)], nog, 72, Matrix.Translation(O), tile=.8)
for k in range(3): a = math.radians(225-52+k*120); p.perna(O+Vector((.13*math.cos(a), .13*math.sin(a), .480)), O+Vector((.245*math.cos(a), .245*math.sin(a), -.028)), .022, .012, nog, 18)
p.torno([(0, .452), (.17, .452), (.17, .479), (0, .479)], nog, 40, Matrix.Translation(O)); p.fim("MOVEIS", "medido", REF, tol=.06)
p = Peca("Abajur"); B = O+Vector((-.01, .01, .502)); ZB = Matrix.Translation(B) @ Matrix.Diagonal((1.04, 1.04, 1.125, 1)); gm = lambda a, z: 1+(.055*abs(math.cos(8*a)) if .075 < z < .33 else 0)
p.torno([(0, 0), (.066, 0), (.068, .008), (.052, .016), (.046, .030), (.026, .040), (.022, .056), (.034, .064), (.034, .074)], latao, 48, ZB)
p.torno([(.030, .074), (.034, .085), (.046, .13), (.064, .19), (.072, .235), (.066, .275), (.046, .305), (.030, .325), (.024, .334)], ambar, 128, ZB, mod=gm)
p.torno([(.027, .332), (.030, .342), (.022, .352), (.012, .362), (.010, .40), (.016, .404), (.016, .44), (0, .442)], latao, 40, ZB)
r0, r1, za, zb = .200, .118, .405, .690; p.torno([(r0, za), (r1, zb)], cup, 72, ZB, tile=.4); p.torno([(r1-.003, zb), (r0-.003, za)], cup, 72, ZB, tile=.4)
for r, z in ((r0, za), (r1, zb)): p.tubo([ZB @ Vector((r*math.cos(a), r*math.sin(a), z)) for a in np.linspace(0, 6.2832, 73)[:-1]], .0032, cup, 8, True)
p.fim("OBJETOS", "medido", REF, tol=.05)
# ------------------------------------------------------------- quadros
def quadro(nome, x0, z0, x1, z1, tx, bar=.018, esp=.022, M=None, m=None, evid="medido"):
    """Quadro no plano XZ local, face para -Y, encostado em y = 0."""
    p = Peca(nome); w, h = x1-x0, z1-z0; c = Vector(((x0+x1)/2, 0, (z0+z1)/2)); m = m or nog; Mm = M or Matrix()
    if bar:
        for s in (-1, 1): p.caixa((w, esp, bar), c+Vector((0, -esp/2, s*(h-bar)/2)), m, .003, 2, veio="x", grao="v", M=Mm); p.caixa((bar, esp, h-2*bar), c+Vector((s*(w-bar)/2, -esp/2, 0)), m, .003, 2, veio="z", grao="v", M=Mm)
        a, b, y = w/2-bar, h/2-bar, -esp*.45
    else: p.caixa((w, esp, h), c+Vector((0, -esp/2, 0)), mat("tela_lona", (120, 44, 30), .8), .003, M=Mm); a, b, y = w/2-.002, h/2-.002, -esp-.0008
    im = mat("img_"+tx.split(".")[0], cortex=tx, rug=.13 if tx.startswith("foto") else .62, coat=.4 if tx.startswith("foto") else 0)
    p.poli([c+Vector((-a, y, -b)), c+Vector((a, y, -b)), c+Vector((a, y, b)), c+Vector((-a, y, b))], im, [(0, 0), (1, 0), (1, 1), (0, 1)], M=Mm); return p.fim("QUADROS", evid, REF, tol=.03)
MW = Matrix.Translation(P(0, -.001))
for k, a in {"grande": (-2.49, 1.905, -2.00, 2.19), "menina": (-1.885, 1.935, -1.605, 2.295), "noiva": (-1.56, 1.70, -1.30, 2.015), "p1": (-1.25, 1.895, -1.07, 2.10), "p2": (-1.245, 1.59, -1.04, 1.845), "a": (-2.445, 1.61, -2.235, 1.855), "b": (-2.205, 1.705, -1.97, 1.875), "c": (-1.92, 1.605, -1.62, 1.86), "d": (-1.885, 1.40, -1.63, 1.575)}.items(): quadro("Foto_"+k, *a, f"foto_{k}.jpg", .020 if k in ("grande", "menina") else .016, M=MW, m=nog if k not in ("p1", "p2") else None)
quadro("Quadro_abstrato", -.955, 1.47, -.30, 2.19, "quadro_abstrato.png", 0, .032, M=MW)
quadro("Quadro_botanico", -.215, -.27, .215, .27, "quadro_botanico.png", .02, .022, M=Matrix.Translation(P(-.001, -.60, 1.855)) @ rotm((0, 0, -90)))
quadro("Porta_retrato", -.058, 0, .058, .145, "foto_mesinha.jpg", .012, .012, m=bra, M=Matrix.Translation(P(-.17, -.72, .532)) @ rotm((-9, 0, -38)))
p = Peca("Enfeites_mesinha"); OO = O+Z*.502; p.caixa((.17, .11, .004), OO+Vector((-.13, -.14, .003)), pagina, .001, 1, rot=(0, 0, 18)); p.caixa((.15, .10, .006), OO+Vector((-.10, -.15, .008)), marfim, .001, 1, rot=(0, 0, -12))
p.torno([(0, 0), (.026, 0), (.036, .014), (.038, .024), (.034, .024), (.026, .006), (0, .005)], loica, 32, Matrix.Translation(OO+Vector((.03, -.19, .001)))); p.torno([(0, 0), (.020, .004), (.030, .022), (.026, .042), (.014, .052), (.016, .058), (0, .06)], loica, 32, Matrix.Translation(OO+Vector((-.20, .02, 0)))); p.fim("OBJETOS", "estimado", REF)
# ------------------------------------------------------------- luminaria do teto
p = Peca("Luminaria_globo"); O = P(-2.33, -2.11); r = .178; zc = 2.352; p.torno([(r*math.sin(t), zc-r*math.cos(t)) for t in np.linspace(0, math.pi*.93, 40)], opal, 64, Matrix.Translation(O))
p.torno([(.046, zc+r*.93), (.05, zc+r*.95), (.05, zc+r*1.09), (.012, zc+r*1.14), (.007, zc+r*1.2), (.007, PD-.03), (.055, PD-.026), (.06, PD-.004), (.06, PD)], latao, 40, Matrix.Translation(O)); p.fim("OBJETOS", "medido", REF, tol=.1)
# ------------------------------------------------------------- tapete
p = Peca("Tapete"); x0, x1, y0, y1 = -3.25, -.92, -2.93, -1.02; nx, ny = 238, 200; q = np.random.default_rng(3); H = q.normal(0, 1, (ny+1, nx+1)); H = (H+np.roll(H, 1, 0)+np.roll(H, 1, 1))/3; pt = []; uv = []
for j in range(ny+1):
    li = []; lu = []
    for i in range(nx+1):
        u, v = i/nx, j/ny; bd = min(i, nx-i, j, ny-j); z = .017*min(1, (bd+.15)/2.2)**.5+.0022*H[j, i]*(bd > 1); ex = .004*math.sin(j*1.7+3*math.sin(j*.31)) if i in (0, nx) else 0; ey = .004*math.sin(i*1.9+3*math.sin(i*.27)) if j in (0, ny) else 0
        li.append(P(x0+(x1-x0)*u+ex, y0+(y1-y0)*v+ey, max(z, .001) if bd else .0004)); lu.append(((x1-x0)*u/.62, (y1-y0)*v/.62))
    pt.append(li); uv.append(lu)
p.grade(pt, tap, uv, inv=True); p.fim("MOVEIS", "medido", REF, tol=.08, ang=180)
# ------------------------------------------------------------- sofa curvo
def sofa():
    p = Peca("Sofa_curvo"); xi, yi = -.97, -3.0; ra = .90; y0, x1 = -1.27, -2.82; cxx, cyy = xi-ra, yi+ra
    L1, L2, L3 = y0-cyy, math.pi/2*ra, cxx-x1; Lt = L1+L2+L3
    def cam(s):
        if s < L1: return Vector((xi, y0-s, 0)), Vector((1, 0, 0))
        if s < L1+L2: a = (s-L1)/ra; return Vector((cxx+ra*math.cos(a), cyy-ra*math.sin(a), 0)), Vector((math.cos(a), -math.sin(a), 0))
        return Vector((cxx-(s-L1-L2), yi, 0)), Vector((0, -1, 0))
    def arred(pts, r, n=5):
        o = []
        for i, (a, b) in enumerate(pts):
            A, B, D = Vector(pts[i-1]), Vector((a, b)), Vector(pts[(i+1) % len(pts)]); u, v = (A-B), (D-B); k = min(r[i], u.length*.45, v.length*.45); u.normalize(); v.normalize()
            for t in range(n): t /= n-1; q = (B+u*k)*(1-t)**2+B*2*t*(1-t)+(B+v*k)*t*t; o.append((q.x, q.y))
        return o
    from mathutils import noise as N
    cos = [L1*.42+.12, L1+.05, L1+L2*.36, L1+L2*.70, L1+L2+.02, L1+L2+.46]; cas = [L1+.10, L1+L2*.62]      # costuras do encosto e divisas das almofadas do assento
    ss = np.unique(np.round(np.concatenate([[0, .004, .012, .024, .04], np.linspace(.06, Lt-.06, 190), [Lt-.04, Lt-.024, Lt-.012, Lt-.004, Lt]]+[c+np.linspace(-.045, .045, 25) for c in cos+cas]), 4))
    def fino(pr, cont):                       # pontos no meio das faces, para o pano poder ceder e enrugar
        o = []
        for i, (a, b) in enumerate(pr): c, d = pr[(i+1) % len(pr)]; o += [(a+(c-a)*k/cont[i], b+(d-b)*k/cont[i]) for k in range(cont[i])]
        return o
    def casca(sec, m, s0, s1, tile, gom=None, fechar=True):
        Q = [s for s in ss if s0 <= s <= s1]; Q = [s0]+[s for s in Q if s0+.002 < s < s1-.002]+[s1]; Pt = []; UV = []; pm = sec((s0+s1)/2); cont = [max(1, round(math.hypot(pm[i-len(pm)+1][0]-a, pm[i-len(pm)+1][1]-b)/.035)) for i, (a, b) in enumerate(pm)] if gom else None
        for s in Q:
            o, nn = cam(s); e = min(s-s0, s1-s); k = 1-(max(0, .035-e)/.035)**2*.10 if fechar else 1; pr = fino(sec(s), cont) if gom else sec(s); cd = sum(a for a, b in pr)/len(pr); cz = sum(b for a, b in pr)/len(pr); li = []; lu = []; l = 0
            for i, (a, b) in enumerate(pr+[pr[0]]):
                if i: l += math.hypot(a-pr[i-1][0], b-pr[i-1][1])
                a2, b2 = cd+(a-cd)*k, cz+(b-cz)*k; ga, gb = gom(s, a, b) if gom else (0, 0); w = o+nn*(a2+ga); li.append(P(w.x, w.y, b2+gb)); lu.append((s/tile, l/tile))
            Pt.append(li); UV.append(lu)
        p.grade(Pt, m, UV, inv=True)
        for li, inv in ((Pt[0], 0), (Pt[-1], 1)): q = li[:-1]; q = q[::-1] if inv else q; p.poli(q, m, [((v.x+v.y)/tile, v.z/tile) for v in q])
        return Pt
    sm = lambda t: max(0, min(1, t))**2*(3-2*max(0, min(1, t)))
    casca(lambda s: arred([(.015, .135), (.745, .135), (.745, .255), (.015, .255)], (.012,)*4), linho, 0, Lt, .5)
    def assento(s): c = .006*math.sin(s*7)*.5; return arred([(-.005, .262), (.755, .262), (.755, .374), (.34, .392+c), (-.005, .380)], (.014, .012, .03, .22, .032), 7)
    ruga = lambda s, a, b, d: .0042*math.exp(-d/.10)*N.noise(Vector((s*9, a*34, b*34)))+.0030*N.noise(Vector((s*5.5, a*7, b*9+3)))      # repuxo perto da costura, onda larga no resto
    def macio(s, a, b):
        d = min(abs(s-c) for c in cas); li_ = [0]+cas+[Lt]; e = min(min(s-x, y-s)/(y-x) for x, y in zip(li_, li_[1:]) if x <= s <= y) if 0 < s < Lt else 0
        v = .013*math.exp(-(d/.0065)**2); r = ruga(s, a, b, d); topo = sm((b-.30)/.06); fr = sm((.10-a)/.08)*sm((b-.268)/.02)
        return fr*(v+r*.6-.004*min(1, e*4)), topo*(-v+r+.009*math.sin(math.pi*min(1, e*2)/2)*max(0, 1-((a-.30)/.36)**2))
    A = casca(assento, linho, 0, Lt, .5, macio)
    def alt(s): return .395+.385*min(sm(max(0, s-.13)/.62)**.72, sm(max(0, Lt-.05-s)/.40)**.55)
    def enc(s): h = alt(s); t = (h-.395)/.385; return arred([(.50+.0*t, .30), (.735, .30), (.757+.02*t, .30+(h-.30)*.6), (.735+.02*t, h), (.60+.045*t, h), (.515+.03*t, .395+(h-.395)*.45)], (.02, .02, .10, .055, .055, .14), 7)
    def gomo(s, a, b):
        d = min(abs(s-c) for c in cos); m_ = 1 if a < .68 and b > .38 else 0; f = sm((b-.38)/.05)*sm((.70-a)/.05)
        return f*(.011*math.exp(-(d/.0055)**2)-.016*(1-math.exp(-(d/.10)**2))+ruga(s, a, b, d)), 0
    casca(enc, linho, .13, Lt-.05, .5, gomo)
    for z, dd in ((.381, -.004), (.264, -.004)):          # vivo (debrum)
        pt = []
        for s in np.unique(np.concatenate([np.linspace(.003, Lt-.003, 150), np.linspace(.003, .05, 12), Lt-np.linspace(.003, .05, 12)])): o, nn = cam(s); e = min(s, Lt-s); w = o+nn*(dd+.006+.038*(max(0, .035-e)/.035)**2+.007*(e < .005)); pt.append(P(w.x, w.y, z-(.006 if z > .3 else 0)-(z-.32)*.10*(max(0, .035-e)/.035)**2))       # a ponta acompanha a quina e entra no pano
        p.tubo(pt, .0042, linho, 8)
    for s, dd in ((.10, .09), (.10, .55), (L1+.3, .1), (L1+L2*.5, .56), (L1+L2, .1), (Lt-.10, .09), (Lt-.10, .55)): o, nn = cam(s); w = o+nn*dd; b = P(w.x, w.y); p.perna(b+Z*.137, b+(b-P(-1.7, -2.2)).normalized()*.018, .021, .012, nog, 16)
    p.normais(); return p.fim("MOVEIS", "medido", REF, tol=.10, ang=50)
sofa()
# ------------------------------------------------------------- poltrona
def poltrona():
    M = Matrix.Translation(P(-3.03, -1.43)) @ rotm((0, 0, 45.5+180-1.5)); p = Peca("Poltrona")       # frente local = +Y
    for s in (-1, 1):
        x = s*.345; p.perna((x, .205, .545), (x, .375, 0), .021, .013, nog, 16, M=M); p.perna((x, -.235, .535), (x, -.385, 0), .021, .013, nog, 16, M=M)
        pt = []; uv = []; n = 14
        for i in range(n+1):
            t = i/n; y = -.36+.69*t; w = .030+.022*math.sin(math.pi*(t*.8+.12)); zc = .552+.018*t+.006*math.sin(math.pi*t); e = .013*(1 if .03 < t < .97 else .6); se = [(-w/2, -e*.4), (-w/2, e*.4), (-w*.36, e), (w*.36, e), (w/2, e*.4), (w/2, -e*.4), (w*.36, -e), (-w*.36, -e)]
            pt.append([Vector((x+a, y, zc+b)) for a, b in se+[se[0]]]); uv.append([(k*.012, y) for k in range(9)])
        p.grade(pt, nog, uv, M=M, inv=False); p.poli([v for v in pt[0][:-1]][::-1], nog, [(v.x, v.z) for v in pt[0][:-1]], M=M); p.poli([v for v in pt[-1][:-1]], nog, [(v.x, v.z) for v in pt[-1][:-1]], M=M)
        p.caixa((.022, .63, .042), (x*.965, 0, .205), nog, .005, 2, veio="y", grao="v", rot=(2.5, 0, 0), M=M)
    for y, z in ((.30, .218), (-.27, .195), (0, .205)): p.caixa((.67, .026, .036), (0, y, z), nog, .004, 2, veio="x", grao="v", M=M)
    def alm(w, d, h, bev, puff, T):
        bm = almofada(w, d, h, bev, puff, 18, .40); p._add(bm, flor, M @ T)
        for sz in (-1, 1):
            r = retr(w/2-.010, d/2-.010, .032, 7); p.tubo([(u, v, sz*(h/2-.007)) for u, v in r[:]], .0045, flor, 8, True, M @ T)
    alm(.605, .66, .155, .022, .018, Matrix.Translation((0, .035, .312)) @ rotm((3.5, 0, 0)))
    T = Matrix.Translation((0, -.335, .625)) @ rotm((90+20, 0, 0)); alm(.605, .64, .125, .022, .018, T)
    for s in (-1, 1): p.perna((s*.27, -.47, .84), (s*.27, -.262, .20), .012, .014, nog, 12, M=M)
    p.caixa((.56, .02, .045), (0, -.468, .80), nog, .004, veio="x", grao="v", rot=(-18, 0, 0), M=M); p.normais(); return p.fim("MOVEIS", "medido", REF, tol=.06, ang=50)
poltrona()
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "uso.py")).read())
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "luz.py")).read())
tri = sum(len(o.data.polygons) and sum(len(f.vertices)-2 for f in o.data.polygons) for o in bpy.data.objects if o.type == "MESH"); print("OBJETOS", len(bpy.data.objects), "TRIANGULOS", tri)
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.environ["SALA_BLEND"])
