# Blocking metrico do asset de locacao S01 (loja) — roda com `python3 loja_S01.py`
# (modulo bpy) ou dentro do Blender. 1 unidade = 1 metro.
#
# Planta conforme o desenho do diretor (refs/ref4-planta-desenhada.jpg).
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
# X = leste, Y = norte. Parede da janela/porta/janelao = oeste (x = 0).
# Linha dos balcoes ao longo de X, centrada em y = 0. Camera na ponta leste.
XE = 10.5                 # limite leste (aberto, atras da camera)
YN, YS = 3.8, -8.5        # parede norte / limite sul
PE = 3.2                  # pe-direito
JY0, JY1, JZ0, JZ1 = 0.3, 1.9, 0.9, 2.6      # janela fosca (ref 2), logo ao norte da linha dos balcoes
PY0, PY1, PZ1 = -2.6, -1.4, 2.2              # porta de saida
MY0, MY1 = -7.5, -3.0                        # janelao com o M
YK = 7.5                  # fundo da cozinha atras do balcao (a parede de menu ganha um vao de passagem)
KX0, KX1, KZ0, KZ = 4.6, XE, 0.0, 2.3        # vao da cozinha aberto ate o chao; cliente: comeca em x 4,6; diretor: nao termina, sai de quadro a direita
DX0, DX1, DZ0, DZ1 = -1.6, -0.1, 0.95, 2.25   # cliente/diretor: abertura do drive-thru na parede norte, mais a esquerda, perto do canto (ref 17)
DYB = YN + 2.0                                # fundo da salinha do drive, com a janela para a rua
WX0, WX1, WZ0, WZ1 = -1.3, -0.3, 0.9, 2.2     # janela do drive (para a rua) no fundo da salinha
KW = 0.2                                      # parede oeste da cozinha = parede leste da salinha do drive
DRW = DX0 - 0.2                               # parede oeste da salinha do drive
W = -2.5                  # parede oeste afastada 2,5 m a pedido do diretor (para a porta de saida entrar no quadro)

# ---------- neutros ----------
composto("chao", "neutro", [((W + XE) / 2 - 0.1, (YK + YS) / 2, -0.05, XE - W + 0.4, YK - YS + 0.4, 0.05)])
teto, _ = composto("teto_e_sanca", "neutro", [
    ((W + XE) / 2 - 0.1, (YK + YS) / 2, PE, XE - W + 0.4, YK - YS + 0.4, 0.05),
    # cliente: sem a sanca branca sobre a parede de menu
])
proxy_humano("proxy_ref_175", 1.75, (5.6, 1.4, 0), referencia=True)

# ---------- hero: balcao do estudio (ref 3), dois niveis ----------
composto("balcao_hero_estudio", "hero", [
    # alongado a pedido do diretor: a ponta leste passa para tras da CAM_S01 (x = 8,4),
    # para o balcao atravessar o primeiro plano sem mostrar o inicio. Ponta oeste mantida em x = 4,9.
    (6.85, 0.10, 0.0, 3.90, 0.60, 1.00),         # corpo alto, frente em madeira
    (6.85, 0.10, 1.00, 4.00, 0.70, 0.05),        # tampo branco alto
    (6.85, -0.425, 0.0, 3.90, 0.45, 0.68),       # degrau baixo, lado do cliente (retirada)
    (6.85, -0.425, 0.68, 3.95, 0.50, 0.04),
], ref_slot="@img3")
copo, _ = composto("copo_ref", "hero", [(6.45, 0.15, 1.05, 0.09, 0.09, 0.17)])   # so validacao de escala

# ---------- props ----------
pdv = []
for i in range(4):                                # PEDIDO: 4 modulos saindo da parede oeste (ref 2)
    px = 0.55 + i * 1.0
    pdv += [(px, 0.0, 0.0, 0.85, 0.60, 0.92),
            (px + 0.1, 0.12, 1.00, 0.36, 0.06, 0.32),    # monitor (lado da equipe, norte)
            (px - 0.28, -0.22, 1.00, 0.10, 0.10, 0.22)]  # maquininha (lado do cliente, sul)
pdv.append((2.05, 0.0, 0.92, 4.0, 0.70, 0.08))
pdv_obj, _ = composto("balcoes_computador", "prop", pdv, ref_slot="@img2")
# os balcoes de pedido ficam lado a lado com o balcao hero (vao de 0,85 m), como no desenho do diretor;
# com a parede oeste afastada, sobra uma passagem de 2,6 m entre eles e a parede

composto("telas_menu", "prop", [(2.5 + i * 0.8, YN - 0.04, 1.15, 0.78, 0.08, 1.50) for i in range(3)],   # cliente: telas 0,8 m para a direita
         ref_slot="@img2")
# sem bancada de fundo: o diretor tirou os armarios e a pia; a parede de menu desce ate o chao

# booths como na ref 6: mureta de madeira ao longo do vidro do M e booths perpendiculares a ele,
# cada mesa entre dois bancos de encosto alto (bancos costas com costas entre booths)
BX0, BL = 0.12, 1.45                              # booth comeca na mureta e avanca 1,45 m para o salao
bx = BX0 + BL / 2
mesas = [(0.07, (MY0 + MY1) / 2, 0.0, 0.10, MY1 - MY0, 0.90)]         # mureta de madeira junto ao vidro
y = MY0 + 0.35
for i in range(2):
    for lado in (0, 1):                           # banco sul / banco norte do booth
        by = y if lado == 0 else y + 0.55 + 0.80
        encosto = by + (0.0 if lado == 0 else 0.55 - 0.10)
        mesas += [(bx, by + 0.275, 0.0, BL, 0.55, 0.45),               # assento
                  (bx, encosto + 0.05, 0.0, BL, 0.10, 1.15)]           # encosto alto
    mesas += [(bx - 0.05, y + 0.55 + 0.40, 0.72, BL - 0.25, 0.70, 0.04),   # tampo
              (bx - 0.05, y + 0.55 + 0.40, 0.0, 0.08, 0.08, 0.72)]         # pe central
    y += 0.55 + 0.80 + 0.55
booth_obj, _ = composto("booths", "prop", mesas, ref_slot="@img1")
booth_obj.location.x = W

# ---------- arquitetura ----------
composto("parede_tijolo_preto", "arquitetura", [
    (-0.1, (YN + JY1) / 2 + 0.1, 0.0, 0.2, YN - JY1 + 0.2, PE),          # oeste, ao norte da janela
    (-0.1, (JY0 + JY1) / 2, 0.0, 0.2, JY1 - JY0, JZ0),                   # sob a janela
    (-0.1, (JY0 + JY1) / 2, JZ1, 0.2, JY1 - JY0, PE - JZ1),              # sobre a janela
    (-0.1, (PY1 + JY0) / 2, 0.0, 0.2, JY0 - PY1, PE),                    # entre janela e porta
    (-0.1, (PY0 + PY1) / 2, PZ1, 0.2, PY1 - PY0, PE - PZ1),              # sobre a porta
    (-0.1, (MY1 + PY0) / 2, 0.0, 0.2, PY0 - MY1, PE),                    # entre porta e janelao
    (-0.1, (YS + MY0) / 2, 0.0, 0.2, MY0 - YS, PE),                      # ao sul do janelao
    ((W + DX0) / 2 - 0.1 - W, YN + 0.1, 0.0, DX0 - W + 0.2, 0.2, PE),    # parede norte, a esquerda da janela do drive
    ((DX0 + DX1) / 2 - W, YN + 0.1, 0.0, DX1 - DX0, 0.2, DZ0),           # sob a janela do drive
    ((DX0 + DX1) / 2 - W, YN + 0.1, DZ1, DX1 - DX0, 0.2, PE - DZ1),      # sobre a janela do drive
    ((DX1 + KX0) / 2 - W, YN + 0.1, 0.0, KX0 - DX1, 0.2, PE),            # parede norte entre o drive e o vao (com as telas)
    ((KX0 + KX1) / 2 - W, YN + 0.1, KZ, KX1 - KX0, 0.2, PE - KZ),       # verga sobre o vao da cozinha
    (KW - W, (YN + YK) / 2, 0.0, 0.2, YK - YN, PE),                      # cozinha: parede oeste (= parede leste da salinha do drive)
    ((KW + XE) / 2 - W, YK + 0.1, 0.0, XE - KW + 0.2, 0.2, PE),          # cozinha: parede do fundo
    (DRW - W, (YN + DYB) / 2, 0.0, 0.2, DYB - YN, PE),                   # salinha do drive: parede oeste
    ((DRW + WX0) / 2 - W, DYB + 0.1, 0.0, WX0 - DRW, 0.2, PE),           # salinha do drive: fundo, a esquerda da janela
    ((WX1 + KW) / 2 - W, DYB + 0.1, 0.0, KW - WX1, 0.2, PE),             # fundo, a direita da janela
    ((WX0 + WX1) / 2 - W, DYB + 0.1, 0.0, WX1 - WX0, 0.2, WZ0),          # sob a janela do drive
    ((WX0 + WX1) / 2 - W, DYB + 0.1, WZ1, WX1 - WX0, 0.2, PE - WZ1),     # sobre a janela do drive
    (XE + 0.1 - W, (YN + YK) / 2, 0.0, 0.2, YK - YN, PE),                # cozinha: parede leste
], ref_slot="@img2")
bpy.data.objects["parede_tijolo_preto"].location.x = W

MC = (MY0 + MY1) / 2
composto("M_amarelo", "arquitetura", [],
         # adesivo plano aplicado no vidro (1 cm so para existir no clay), nao objeto 3D
         extra=junta(arco(-0.045, MC - 0.72, 1.95, 2.95, 0.30, 0.01, eixo="y"),
                     arco(-0.045, MC + 0.72, 1.95, 2.95, 0.30, 0.01, eixo="y")),
         ref_slot="@img1")

fach = [(-0.06, MC, 0.0, 0.02, MY1 - MY0, PE), (-0.03, MC, 2.30, 0.10, MY1 - MY0, 0.07)]
for i in range(5):
    fach.append((-0.03, MY0 + i * (MY1 - MY0) / 4, 0.0, 0.10, 0.07, PE))
composto("janelao_vidro", "arquitetura", fach, ref_slot="@img1")

composto("janela_fosca", "arquitetura", [
    (-0.16, (JY0 + JY1) / 2, JZ0, 0.03, JY1 - JY0, JZ1 - JZ0)], ref_slot="@img2")

composto("porta_saida", "arquitetura", [
    (-0.10, (PY0 + PY1) / 2, 0.0, 0.04, PY1 - PY0, PZ1),
    (-0.06, PY0 + 0.03, 0.0, 0.10, 0.06, PZ1), (-0.06, PY1 - 0.03, 0.0, 0.10, 0.06, PZ1),
    (-0.06, (PY0 + PY1) / 2, PZ1 - 0.06, 0.10, PY1 - PY0, 0.06)],
    ref_slot="@img2", hex_fixo="#FF6600")

for nome in ("M_amarelo", "janelao_vidro", "janela_fosca", "porta_saida"):
    bpy.data.objects[nome].location.x = W      # tudo o que esta na parede oeste vai junto com ela

composto("janela_drive", "arquitetura", [
    ((DX0 + DX1) / 2, YN + 0.1, DZ0 - 0.04, DX1 - DX0 + 0.1, 0.5, 0.04),      # tampo de passagem na abertura
    ((WX0 + WX1) / 2, DYB + 0.1, WZ0, WX1 - WX0, 0.02, WZ1 - WZ0),            # vidro de correr da janela do drive
], ref_slot="@img2")
composto("drive_equipamento", "prop", [
    ((DX0 + DX1) / 2, DYB - 0.35, 0.0, 1.7, 0.6, 0.92),                                   # bancada de inox sob a janela
    (WX0 + 0.15, DYB - 0.08, 2.3, 0.45, 0.06, 0.30), (WX1 - 0.15, DYB - 0.08, 2.3, 0.45, 0.06, 0.30),  # telinhas sobre a janela
    (DX0 + 0.35, YN - 0.12, 2.35, 0.65, 0.06, 0.40),                          # monitor pendurado na frente da abertura
], ref_slot="@img2")
proxy_humano("fig_drive", 1.70, ((DX0 + DX1) / 2, DYB - 0.9, 0))

# ---------- cozinha atras do balcao (profundidade para o plano filmado) ----------
coz = [(5.6, 5.4, 0.0, 3.2, 0.8, 0.92),                                  # ilha de montagem no meio da cozinha
       (5.6, YK - 0.45, 0.0, 7.0, 0.8, 0.92),                            # linha quente encostada no fundo
       (5.6, YK - 0.5, 2.0, 7.0, 1.0, 0.6)]                              # coifa sobre a linha quente
composto("cozinha", "prop", coz, ref_slot="@img2")
for nome, alt, (kx, ky) in (("fig_cozinha_1", 1.72, (5.0, 6.3)), ("fig_cozinha_2", 1.66, (7.0, 4.7))):
    proxy_humano(nome, alt, (kx, ky, 0))

# ---------- figuracao (pedido do diretor) ----------
# Pedido: clientes nos balcoes de computador; ao fundo: clientes esperando e um perto da porta.
xs_pdv = [0.55 + i * 1.0 for i in range(4)]
FIG = [
    ("fig_cliente_pedido_1", 1.68, (xs_pdv[1], -0.75)),     # pedindo no 2o computador
    ("fig_cliente_pedido_2", 1.80, (xs_pdv[3], -0.75)),     # pedindo no 4o computador
    ("fig_cliente_espera_1", 1.62, (W + 5.6, -1.6)),        # esperando entre os balcoes
    ("fig_cliente_espera_2", 1.75, (W + 6.4, -2.2)),
    ("fig_cliente_porta",    1.78, (W + 1.1, -2.0)),        # perto da porta de saida
]
figs = []
for nome, alt, (fx, fy) in FIG:
    o, _ = proxy_humano(nome, alt, (fx, fy, 0))
    figs.append(o)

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
SAIDA = os.path.join(AQUI, "renders")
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
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(AQUI, "loja_S01.blend"))
print("BLOCKING OK")
