# Blocking metrico do asset de locacao S01 (loja) — roda com `python3 loja_S01.py`
# (modulo bpy) ou dentro do Blender. 1 unidade = 1 metro.
#
# VERSAO 3: layout do cliente (refs/ref22-layout-cliente.webp) sobre a planta v2 (refs/ref19-planta-v2.jpg).
# Parede de fundo continua de azulejo preto com 3 paineis de menu e o vao da cozinha com moldura de inox;
# luminarias amarelas penduradas; monitor inclinado pendurado. As versoes 1 e 2 seguem em loja_S01.py / loja_S01_v2.py.
import bpy, math, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
NS = globals()
for mod in ("setup_cena", "paleta", "blocar", "passes", "exportar_prompt"):
    exec(open(os.path.join(AQUI, "lib", mod + ".py")).read(), NS)

bpy.ops.wm.read_factory_settings(use_empty=True)
setup_cena(fps=24, resolucao=(1920, 1080))


# ---------- helpers de malha (mesmo contrato do blocar.py: nome, categoria, metros) ----------
def _caixa_verts(cx, cy, z0, dx, dy, dz, rot=0.0):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    out = []
    for z in (z0, z0 + dz):
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            x, y = sx * dx / 2, sy * dy / 2
            out.append((cx + x * c - y * s, cy + x * s + y * c, z))
    return out

_FACES = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def composto(nome, categoria, caixas, local=(0, 0, 0), rot_z=0.0,
             ref_slot=None, hex_fixo=None, extra=None, colecao="BLOCKING"):
    """Varias caixas (cx, cy, z0, dx, dy, dz[, rot]) fundidas num objeto = um ID."""
    verts, faces = [], []
    for cx in caixas:
        b = len(verts)
        verts += _caixa_verts(*cx)
        faces += [tuple(b + i for i in f) for f in _FACES]
    if extra:
        b = len(verts)
        verts += extra[0]
        faces += [tuple(b + i for i in f) for f in extra[1]]
    me = bpy.data.meshes.new(nome)
    me.from_pydata(verts, [], faces)
    me.update()
    obj = bpy.data.objects.new(nome, me)
    obj.location = local
    obj.rotation_euler[2] = math.radians(rot_z)
    bpy.data.collections[colecao].objects.link(obj)
    hx = registrar(obj, categoria, ref_slot, hex_fixo)
    return obj, hx


def arco(cx, cy, larg, alt, banda, esp, eixo="x", n=40):
    """Arco tipo 'golden arch': banda entre duas curvas. Devolve (verts, faces)."""
    wo, wi = larg / 2, larg / 2 - banda
    hi = alt - banda * 1.15
    pts = []
    for i in range(n + 1):
        t = -1 + 2 * i / n
        k = 1 - abs(t) ** 2.3
        pts.append(((wo * t, alt * k), (wi * t, hi * k)))
    verts, faces = [], []
    for (ox, oz), (ix, iz) in pts:
        for d in (-esp / 2, esp / 2):
            for u, z in ((ox, oz), (ix, iz)):
                verts.append((cx + u, cy + d, z) if eixo == "x" else (cx + d, cy + u, z))
    # por amostra: 0 ext-frente, 1 int-frente, 2 ext-fundo, 3 int-fundo
    for i in range(n):
        a, b = 4 * i, 4 * (i + 1)
        faces += [(a, b, b + 1, a + 1), (a + 2, a + 3, b + 3, b + 2),
                  (a, a + 2, b + 2, b), (a + 1, b + 1, b + 3, a + 3)]
    return verts, faces


def junta(*partes):
    verts, faces = [], []
    for v, f in partes:
        b = len(verts)
        verts += v
        faces += [tuple(b + i for i in ff) for ff in f]
    return verts, faces


# ---------- medidas da sala (planta desenhada pelo diretor, refs/ref4) ----------

# ---------- planta v2 (refs/ref19-planta-v2.jpg), escala ~1:114 px/m tirada dos caixas ----------
# X = leste, Y = norte. Linha dos caixas e do balcao hero em y = 0. Camera na ponta leste.
XE = 10.5                 # limite leste (aberto, atras da camera)
YN, YS = 6.0, -8.5        # parede norte (fundo da cozinha, mais funda no v3) / limite sul
PE = 3.2                  # pe-direito
XD = -1.1                 # parede oeste da area de tras (drive-thru): mais a oeste que a do salao
W = -0.2                  # parede oeste do salao (porta + janelao com M), abaixo do degrau na linha dos caixas
YJ = -0.15                # degrau da parede oeste, na linha dos caixas
XL = 9.65                 # parede leste da area de tras (fica fora de quadro, a direita)
JY0, JY1, JZ0, JZ1 = 0.8, 3.6, 0.9, 2.4       # janela do drive-thru na parede oeste de tras (grande)
PY0, PY1, PZ1 = -2.7, -0.9, 2.2               # porta de saida (parede do salao)
MY0, MY1 = -7.6, -3.6                         # janelao com o M
BY0, BY1 = 2.6, 2.8                           # parede de fundo continua (cliente), entre o salao e a cozinha
KX0, KZ0, KZ1 = 4.5, 0.9, 2.4                  # vao da cozinha recortado nela, de x 4,5 ate sair de quadro a direita
YK = YN                   # fundo da cozinha = parede norte

# ---------- neutros ----------
composto("chao", "neutro", [((XD + XE) / 2, (YN + YS) / 2, -0.05, XE - XD + 0.4, YN - YS + 0.4, 0.05)])
teto, _ = composto("teto", "neutro", [((XD + XE) / 2, (YN + YS) / 2, PE, XE - XD + 0.4, YN - YS + 0.4, 0.05)])
proxy_humano("proxy_ref_175", 1.75, (5.6, 1.4, 0), referencia=True)

# ---------- hero: balcao do estudio (ref 3), dois niveis ----------
composto("balcao_hero_estudio", "hero", [
    (6.85, 0.10, 0.0, 3.90, 0.60, 1.00),
    (6.85, 0.10, 1.00, 4.00, 0.70, 0.05),
    (6.85, -0.425, 0.0, 3.90, 0.45, 0.68),
    (6.85, -0.425, 0.68, 3.95, 0.50, 0.04),
], ref_slot="@img3")
copo, _ = composto("copo_ref", "hero", [(6.45, 0.15, 1.05, 0.09, 0.09, 0.17)])

# ---------- caixas: 3 modulos (desenho) ----------
pdv = []
xs_pdv = [0.75 + i * 1.3 for i in range(3)]
for px in xs_pdv:
    pdv += [(px, 0.0, 0.0, 1.2, 0.60, 0.92),
            (px + 0.1, 0.12, 1.00, 0.36, 0.06, 0.32),    # monitor (lado da equipe)
            (px - 0.35, -0.22, 1.00, 0.10, 0.10, 0.22)]  # maquininha (lado do cliente)
pdv.append((2.05, 0.0, 0.92, 3.9, 0.70, 0.08))
composto("balcoes_computador", "prop", pdv, ref_slot="@img2")

# ---------- parede solta dos LEDs ----------
# ---------- parede de fundo do cliente: continua, paineis de menu e vao da cozinha ----------
composto("paineis_menu", "prop", [(1.55 + i * 0.85, BY0 - 0.04, 1.0, 0.75, 0.08, 1.2) for i in range(3)], ref_slot="@img2")   # 3 paineis retrato (McOferta, M + hamburguer, McFlurry)
composto("moldura_inox_vao", "prop", [
    (KX0 + 0.05, BY0 - 0.03, KZ0, 0.1, 0.06, KZ1 - KZ0),              # batente esquerdo
    ((KX0 + XL) / 2, BY0 - 0.03, KZ1, XL - KX0, 0.06, 0.08),          # verga de inox
    ((KX0 + XL) / 2, BY0 - 0.03, KZ0 - 0.04, XL - KX0, 0.06, 0.04),   # peitoril de inox
], ref_slot="@img2")

# ---------- luminarias amarelas penduradas (cliente) e monitor inclinado ----------
lum = []
for (lx, ly, larg, alt) in ((0.6, -0.1, 0.40, 0.22), (2.6, -0.1, 0.40, 0.22), (5.6, 0.9, 0.70, 0.40), (7.8, 0.9, 0.70, 0.40)):
    z0 = 2.25 if larg < 0.5 else 2.15
    lum += [(lx, ly, z0, larg, larg, alt), (lx, ly, z0 + alt, 0.02, 0.02, PE - z0 - alt)]
composto("luminarias_amarelas", "prop", lum, ref_slot="@img2")
mon, _ = composto("monitor_pendurado", "prop", [(0.0, 0.0, -0.21, 0.75, 0.08, 0.45), (0.0, 0.0, 0.24, 0.03, 0.03, PE - 2.24)], ref_slot="@img2")
mon.location = (0.3, 0.9, 2.0); mon.rotation_euler = (math.radians(-15), 0, math.radians(20))

# ---------- booths junto ao janelao com M (ref 6) ----------
BX0, BL = 0.12, 1.45
bx = BX0 + BL / 2
mesas = [(0.07, (MY0 + MY1) / 2, 0.0, 0.10, MY1 - MY0, 0.90)]
y = MY0 + 0.3
for i in range(2):
    for lado in (0, 1):
        by = y if lado == 0 else y + 0.55 + 0.80
        encosto = by + (0.0 if lado == 0 else 0.55 - 0.10)
        mesas += [(bx, by + 0.275, 0.0, BL, 0.55, 0.45), (bx, encosto + 0.05, 0.0, BL, 0.10, 1.15)]
    mesas += [(bx - 0.05, y + 0.55 + 0.40, 0.72, BL - 0.25, 0.70, 0.04), (bx - 0.05, y + 0.55 + 0.40, 0.0, 0.08, 0.08, 0.72)]
    y += 0.55 + 0.80 + 0.55
booth_obj, _ = composto("booths", "prop", mesas, ref_slot="@img1")
booth_obj.location.x = W

# ---------- paredes (coordenadas de mundo) ----------
composto("parede_tijolo_preto", "arquitetura", [
    # area de tras: parede oeste com a janela do drive
    (XD - 0.1, (YJ + JY0) / 2, 0.0, 0.2, JY0 - YJ, PE),
    (XD - 0.1, (JY0 + JY1) / 2, 0.0, 0.2, JY1 - JY0, JZ0),
    (XD - 0.1, (JY0 + JY1) / 2, JZ1, 0.2, JY1 - JY0, PE - JZ1),
    (XD - 0.1, (JY1 + YN) / 2 + 0.1, 0.0, 0.2, YN - JY1 + 0.2, PE),
    # degrau na linha dos caixas
    ((XD + W) / 2 - 0.1, YJ - 0.1, 0.0, W - XD + 0.2, 0.2, PE),
    # salao: parede oeste com porta e janelao
    (W - 0.1, (YJ + PY1) / 2, 0.0, 0.2, YJ - PY1, PE),
    (W - 0.1, (PY0 + PY1) / 2, PZ1, 0.2, PY1 - PY0, PE - PZ1),
    (W - 0.1, (MY1 + PY0) / 2, 0.0, 0.2, PY0 - MY1, PE),
    (W - 0.1, (YS + MY0) / 2, 0.0, 0.2, MY0 - YS, PE),
    # parede de fundo continua (cliente): cheia a esquerda do vao, abaixo e acima do vao da cozinha
    ((XD + KX0) / 2, (BY0 + BY1) / 2, 0.0, KX0 - XD, BY1 - BY0, PE),
    ((KX0 + XL) / 2, (BY0 + BY1) / 2, 0.0, XL - KX0, BY1 - BY0, KZ0),
    ((KX0 + XL) / 2, (BY0 + BY1) / 2, KZ1, XL - KX0, BY1 - BY0, PE - KZ1),
    # fundo da cozinha e parede leste da area de tras
    ((XD + XL) / 2, YN + 0.1, 0.0, XL - XD + 0.4, 0.2, PE),
    (XL + 0.1, (0.7 + YN) / 2, 0.0, 0.2, YN - 0.7, PE),
], ref_slot="@img2")

MC = (MY0 + MY1) / 2
composto("M_amarelo", "arquitetura", [],
         extra=junta(arco(-0.045, MC - 0.72, 1.95, 2.95, 0.30, 0.01, eixo="y"),
                     arco(-0.045, MC + 0.72, 1.95, 2.95, 0.30, 0.01, eixo="y")),
         ref_slot="@img1")
fach = [(-0.06, MC, 0.0, 0.02, MY1 - MY0, PE), (-0.03, MC, 2.30, 0.10, MY1 - MY0, 0.07)]
for i in range(5):
    fach.append((-0.03, MY0 + i * (MY1 - MY0) / 4, 0.0, 0.10, 0.07, PE))
composto("janelao_vidro", "arquitetura", fach, ref_slot="@img1")
composto("porta_saida", "arquitetura", [
    (-0.10, (PY0 + PY1) / 2, 0.0, 0.04, PY1 - PY0, PZ1),
    (-0.06, PY0 + 0.03, 0.0, 0.10, 0.06, PZ1), (-0.06, PY1 - 0.03, 0.0, 0.10, 0.06, PZ1),
    (-0.06, (PY0 + PY1) / 2, PZ1 - 0.06, 0.10, PY1 - PY0, 0.06)],
    ref_slot="@img2", hex_fixo="#FF6600")
for nome in ("M_amarelo", "janelao_vidro", "porta_saida"):
    bpy.data.objects[nome].location.x = W

# ---------- drive-thru: janela grande na parede oeste de tras, atendente de costas ----------
JC = (JY0 + JY1) / 2
composto("janela_drive", "arquitetura", [
    (XD - 0.16, JC, JZ0, 0.03, JY1 - JY0, JZ1 - JZ0),
    (XD - 0.12, JC, JZ0, 0.08, 0.05, JZ1 - JZ0),
], ref_slot="@img2")
composto("drive_estacao", "prop", [
    # diretor: sem a bancada de inox na frente do atendente do drive
    (XD + 0.05, JC, JZ1 + 0.08, 0.06, 0.6, 0.35),        # telinha sobre a janela
], ref_slot="@img2")
proxy_humano("fig_drive", 1.72, (XD + 0.8, JC + 0.5, 0))

# ---------- cozinha atras do vao (cliente: equipe de preto, inox, monitores de pedido) ----------
coz = [(6.8, YN - 0.45, 0.0, 6.0, 0.8, 0.92),             # linha quente no fundo
       (6.8, YN - 0.5, 2.0, 6.0, 1.0, 0.6),               # coifa
       (6.8, BY1 + 0.45, 0.0, 4.4, 0.6, 1.0),             # bancada de passagem logo atras do vao
       (5.4, BY1 + 0.5, 1.75, 0.5, 0.06, 0.32), (7.4, BY1 + 0.5, 1.75, 0.5, 0.06, 0.32), (8.4, BY1 + 0.5, 1.75, 0.5, 0.06, 0.32),  # monitores de pedido
       (6.8, 4.4, 0.0, 3.0, 0.8, 0.92)]                    # ilha de montagem
composto("cozinha", "prop", coz, ref_slot="@img2")
for nome, alt, (kx, ky) in (("fig_cozinha_1", 1.65, (5.6, 3.9)), ("fig_cozinha_2", 1.74, (7.4, 3.7)), ("fig_cozinha_3", 1.70, (9.0, 4.6))):
    proxy_humano(nome, alt, (kx, ky, 0))

# ---------- figuracao ----------
FIG = [
    ("fig_cliente_pedido_1", 1.68, (xs_pdv[1], -0.75)),
    ("fig_cliente_pedido_2", 1.80, (xs_pdv[2], -0.75)),
    ("fig_cliente_espera_1", 1.62, (3.4, -1.6)),
    ("fig_cliente_espera_2", 1.75, (4.2, -2.2)),
    ("fig_cliente_porta",    1.78, (0.8, -2.0)),
]
for nome, alt, (fx, fy) in FIG:
    proxy_humano(nome, alt, (fx, fy, 0))

# ---------- cameras ----------
add_camera_shot(1, 35.0, (8.40, -0.45, 1.22), (89, 0, 84))        # camera do desenho: ponta leste, ao longo dos balcoes
add_camera_shot(2, 18.0, (9.60, -1.50, 1.50), (88, 0, 80))        # master wide da loja
add_camera_shot(3, 35.0, (8.03, -2.65, 1.30), (90, 0, 33.7))      # angulo do frame de estudio (ref 3), reconstruido
add_camera_shot(90, 24.0, (17.0, -15.0, 11.0), (59.5, 0, 42.5))   # maquete aerea (so validacao)
plan = bpy.data.objects.new("CAM_PLANTA", bpy.data.cameras.new("CAM_PLANTA"))
plan.data.type = "ORTHO"; plan.data.ortho_scale = 28.0; plan.data.sensor_fit = "HORIZONTAL"
plan.location = (4.0, -0.5, 20.0)
bpy.data.collections["CAMS"].objects.link(plan)

# ---------- passes ----------
SAIDA = os.path.join(AQUI, "renders_v3")
proxy = bpy.data.objects["proxy_ref_175"]
scn = bpy.context.scene

for shot in (1, 2, 3):
    proxy.hide_render = copo.hide_render = True   # conditioning: loja vazia, sem produto
    render_still(shot, SAIDA)
proxy.hide_render = copo.hide_render = False      # validacao de escala
for shot in (1, 3):
    scn.camera = bpy.data.objects[f"CAM_S{shot:02d}"]; config_pass_clay()
    scn.render.filepath = os.path.join(SAIDA, f"VALID_S{shot:02d}_CLAY_proxy.png"); bpy.ops.render.render(write_still=True)

teto.hide_render = True
for nome, cam, cfg in (("VALID_AEREA_CLAY", "CAM_S90", config_pass_clay),
                       ("PLANTA_ID", "CAM_PLANTA", config_pass_id),
                       ("PLANTA_CLAY", "CAM_PLANTA", config_pass_clay)):
    scn.camera = bpy.data.objects[cam]; cfg()
    scn.render.filepath = os.path.join(SAIDA, nome + ".png"); bpy.ops.render.render(write_still=True)
teto.hide_render = False

with open(os.path.join(SAIDA, "MANIFESTO.txt"), "w") as f:
    for shot in (1, 2, 3):
        f.write(manifesto(shot, cena="S01 loja", arquivos_video=False) + "\n\n")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(AQUI, "loja_S01_v3.blend"))
print("BLOCKING OK")

