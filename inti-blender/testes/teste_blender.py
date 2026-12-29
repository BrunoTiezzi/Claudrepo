# Teste da inti-blender no SEU Blender. Nao faz parte da skill; serve para
# conferir, numa versao ou maquina nova, que os gates continuam valendo.
#
#   blender -b -P testes/teste_blender.py
#
# Termina com "TUDO OK" ou para no primeiro assert que falhar.
# Passou no Blender 4.4.0, 4.5.18 e 5.3.1 (Linux, render por software).
# As outras areas (cena final, virtual production, animacao): teste_areas.py

import math
import os
import sys
import tempfile

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(AQUI, "..", "skills", "inti-blender", "scripts")
OUT = tempfile.mkdtemp(prefix="inti_blocking_teste_")
g = {"__name__": "sessao"}
for f in ("setup_cena", "paleta", "blocar", "passes", "verificar",
          "exportar_prompt", "snapshot", "camera_de_ref", "realismo", "comparar_foto"):
    exec(compile(open(os.path.join(SCRIPTS, f + ".py"), encoding="utf-8").read(), f, "exec"), g)


def nova_cena(res=(1920, 1080)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    g["setup_cena"](resolucao=res)
    g["chao"]()
    g["proxy_humano"]("REF_175", referencia=True, local=(6.5, 3, 0))


print("Blender", bpy.app.version_string, "| saida em", OUT)

# 1. o verificador consegue falhar
print(g["autoteste"]())

# 2. toda cor da paleta renderiza o byte exato
nova_cena()
k = 0
for cat, lista in g["PALETA"].items():
    for j in range(len(lista)):
        if cat == "neutro" and j < 2:
            continue                     # chao e REF ja usaram
        g["caixa"](f"{cat}_{j}", cat, (0.8, 0.8, 0.5 + 0.1 * j),
                   (-5 + (k % 8) * 1.4, 1 + (k // 8) * 2.4, 0))
        k += 1
assert g["conferir_setup"]() == [], g["conferir_setup"]()
cam = g["add_camera_shot"](1, 24, (0, -9, 6.0), (65, 0, 0))
scn = bpy.context.scene
scn.frame_start, scn.frame_end = 1, 12
r = g["verificar_id"](g["render_still"](1, OUT, 1)[1])
assert r["ok"], r
vazias = [hx for hx, p in r["por_hex_pct"].items() if p == 0]
assert not vazias, f"cores que nao apareceram: {vazias}"
print(f"paleta: {len(r['por_hex_pct'])} cores, todas exatas no PNG")

# 3. cada trava do ID, quando sabotada, reprova
orig = g["config_pass_id"]
for nome, fn in (
    ("anti-aliasing", lambda: setattr(scn.display, "render_aa", "8")),
    ("dither", lambda: setattr(scn.render, "dither_intensity", 1.0)),
    ("AgX", lambda: setattr(scn.view_settings, "view_transform", "AgX")),
):
    g["config_pass_id"] = lambda fn=fn: (orig(), fn())
    rs = g["verificar_id"](g["render_still"](1, os.path.join(OUT, "sab"), 1)[1])
    g["config_pass_id"] = orig
    assert not rs["ok"], f"sabotagem '{nome}' passou no verificador"
    print(f"sabotagem {nome}: reprovada ({rs['estranhos_pct']} % fora do contrato)")
orig()

# 4. objeto sem contrato e escala a olho sao pegos
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -2, 0.5))
solto = bpy.context.active_object
assert not g["verificar_id"](g["render_still"](1, os.path.join(OUT, "solto"), 1)[1])["ok"]
bpy.data.objects.remove(solto, do_unlink=True)
bpy.data.objects["hero_0"].scale = (1.2, 1, 1)
assert any("hero_0" in p for p in g["conferir_setup"]())
bpy.data.objects["hero_0"].scale = (1, 1, 1)
try:
    g["caixa"]("sem_fonte", "prop", (1, 1, 1), evidencia="medido")
    raise SystemExit("'medido' sem fonte foi aceito")
except ValueError:
    assert "sem_fonte" not in bpy.data.objects
print("objeto sem contrato, escala a olho e 'medido' sem fonte: pegos")

# 5. gate de tres momentos: o hero que sai de quadro no fim reprova
cam.keyframe_insert("rotation_euler", frame=1)
cam.rotation_euler[2] = math.radians(-75)
cam.keyframe_insert("rotation_euler", frame=12)
gate = g["gate_shot"](1, OUT)
assert not gate["ok"] and gate["frames"][1]["ok"], gate["relatorio"]
cam2 = g["add_camera_shot"](2, 24, (0, -11, 6.0), (65, 0, 0))
cam2.keyframe_insert("location", frame=1)
cam2.location.y = -9
cam2.keyframe_insert("location", frame=12)
gate = g["gate_shot"](2, OUT)
assert gate["ok"], gate["relatorio"]
print("gate inicio/meio/fim: reprova o hero que sai de quadro, aprova o que fica")

# 6. video sai, e o manifesto le o move e a distancia de verdade
clay, idp = g["render_shot"](2, OUT, 1, 12)
assert os.path.getsize(clay) > 1000 and os.path.getsize(idp) > 1000
m = g["manifesto"](2, "teste", visiveis=["#00FF00"])
assert "frente +2.00" in m and m.count("#") == 1, m
assert "pan +75.0" in g["manifesto"](1, "teste"), g["manifesto"](1, "teste")
d = g["dados_camera"](2)
hero = bpy.data.objects[d["hero"]]
centro = hero.matrix_world @ (sum((Vector(c) for c in hero.bound_box), Vector()) / 8)
real = (Vector((0, -11, 6.0)) - centro).length
assert real > 5 and abs(d["distancia_hero_m"] - real) < 0.01, (d, real)
assert "em 12 frames" in m, m
assert "ritmo arranca e para suave" in g["manifesto"](1, "teste"), g["manifesto"](1, "teste")
assert g["ritmo_camera"](1, "constante") and "ritmo constante" in g["manifesto"](1, "teste"), g["manifesto"](1, "teste")
assert g["ritmo_camera"](1, "suave") and "ritmo arranca e para suave" in g["manifesto"](1, "teste")
print("video e manifesto: ok")

# 6b. cena real que falhou: pote visto de cima sobre mesa cinza tem de ler no CLAY
nova_cena()
g["caixa"]("mesa", "prop", (1.6, .8, .75))
pote, _ = g["cilindro"]("pote", "hero", .05, .12, (0, 0, .75))
assert {p.use_smooth for p in pote.data.polygons} == {True, False}
g["add_camera_shot"](1, 35, (0, -1.0, 1.2), (90 - 17.7, 0, 0))
cor = tuple(pote.color)
clay, idp = g["render_still"](1, OUT)


def lum(c):
    i = bpy.data.images.load(c, check_existing=False)
    a = np.empty(len(i.pixels), np.float32)
    i.pixels.foreach_get(a)
    return a.reshape(i.size[1], i.size[0], -1)[..., :3]


I, C = lum(idp), lum(clay).mean(2)
m = (I[..., 1] > .9) & (I[..., 0] < .1) & (I[..., 2] < .1)
yy, xx = np.nonzero(m)
meio = xx[yy == yy.max()].astype(int)
col = range(int(meio.mean()) - 40, int(meio.mean()) + 41, 4)
q = []
for x in col:                                             # borda de cima: tampa contra a mesa
    y = np.nonzero(m[:, x])[0].max()
    q.append(abs(C[y + 10, x] - C[y - 10, x]))
assert tuple(pote.color) == cor, "o CLAY mexeu na cor do contrato"
assert g["verificar_id"](idp)["ok"]
assert min(q) > .1, f"pote some no CLAY: contraste {min(q):.3f}"

# 6c. gate: aceita so o arredondamento do Workbench (1 nivel, <= 20 px em 1080p)
_ler, _px = g["_pixels_png"], g["_pixels_png"](idp)
def _com(n, d):
    p = _px.copy(); i = np.nonzero((p == g["hex_para_bytes"](pote["hex"])).all(1))[0][:n]
    p[i, 0] += d; g["_pixels_png"] = lambda _c: p
    try: return g["verificar_id"](idp)["ok"]
    finally: g["_pixels_png"] = _ler
_max = int(g["ARREDONDA"] * len(_px))
assert _com(_max, 1) and not _com(_max + 1, 1) and not _com(1, 2) and not _com(1, 128)
print("gate: 1 nivel em", _max, "px passa; mais pixels ou mais niveis reprovam")
print(f"CLAY: o pote separa da mesa (contraste minimo {min(q):.2f})")

# 7. camera a partir de linhas: recupera uma camera conhecida
W, H = 2400, 1350
nova_cena((W, H))
real = dict(lente=32.0, alt=1.7, tilt=-10.0, pan=7.0)
cam = g["add_camera_shot"](9, real["lente"], (0.7, -4.0, real["alt"]),
                           (90 + real["tilt"], 0, -real["pan"]))
scn = bpy.context.scene
scn.camera = cam
bpy.context.view_layer.update()


def px(p):
    c = world_to_camera_view(scn, cam, Vector(p))
    return (c.x * W, (1 - c.y) * H)


def linha(a, b):
    return (*px(a), *px(b))


V = [linha((x, y, 0), (x, y, 2.6)) for x, y in ((-2.5, 3), (3.2, 4), (-1.0, 6))]
A = [linha((x, 0.5, 0), (x, 7, 0)) for x in (-2.5, 1.5, 3.2)]
X = [linha((-2.5, y, 0), (3.2, y, 0)) for y in (2, 6.5)]
sol = g["resolver"](W, H, V, A, X)
h = g["altura_camera"](sol, de_pe=[(*px((1.5, 5, 0)), *px((1.5, 5, 2.10)), 2.10)],
                       no_chao=[(*px((0, 2, 0)), *px((0, 6.6, 0)), 4.6)])
assert abs(sol["lente_mm"] - real["lente"]) < 0.3 and abs(h - real["alt"]) < 0.02, g["resumo"](sol)
assert abs(sol["tilt_graus"] - real["tilt"]) < 0.2 and abs(sol["pan_graus"] - real["pan"]) < 0.2
assert not sol["frouxo"] and not sol["avisos"], sol["avisos"]
gx, gy = g["ponto_no_chao"](sol, *px((2.0, 4.0, 0)))
assert math.hypot(gx - 1.3, gy - 8.0) < 0.03
g["criar_camera_ref"](1, sol)
g["caixa"]("porta", "arquitetura", (0.9, 0.05, 2.1), (1.5 - 0.7, 5 + 4.0, 0),
           evidencia="medido", fonte="teste", tol_m=0.02)
rc = g["conferir_ref"](1, [("topo", g["canto"]("porta", 0, 0, 1), px((1.5, 5, 2.10)))])
assert rc["ok"], rc["relatorio"]
bpy.data.objects["porta"].location.x += 0.5
bpy.context.view_layer.update()
assert not g["conferir_ref"](1, [("topo", g["canto"]("porta", 0, 0, 1), px((1.5, 5, 2.10)))])["ok"]
# camera nivelada so com verticais + ao_longo nao tem solucao: tem de avisar
bpy.data.objects.remove(cam, do_unlink=True)
cam = g["add_camera_shot"](8, 35, (0.7, -4.0, 1.5), (90, 0, -12))
scn.camera = cam
bpy.context.view_layer.update()
V = [linha((x, y, 0), (x, y, 2.6)) for x, y in ((-2.5, 3), (3.2, 4), (-1.0, 6))]
A = [linha((x, 0.5, 0), (x, 7, 0)) for x in (-2.5, 1.5, 3.2)]
assert g["resolver"](W, H, V, A)["frouxo"], "camera nivelada deveria sair como LENTE FROUXA"
print("camera de referencia: recupera a conhecida, reprova bloco deslocado, avisa lente frouxa")

print(g["evidencia_md"]().splitlines()[2])

# 8. snapshot: edicao manual entre sessoes e detectada, guardada e devolvida
nova_cena()
g["caixa"]("carro", "hero", (4.6, 1.9, 1.6), (0, 2, 0), evidencia="medido",
           fonte="ficha tecnica", tol_m=0.02)
g["caixa"]("bancada", "prop", (2.0, 0.6, 0.9), (-3, 1, 0))
cam = g["add_camera_shot"](1, 35, (0, -6, 1.4), (86, 0, 0))
scn = bpy.context.scene
scn.frame_start, scn.frame_end = 1, 24
cam.keyframe_insert("location", frame=1)
cam.location.y = -5.2
cam.keyframe_insert("location", frame=24)
blend = os.path.join(OUT, "cena.blend")
assert g["comparar_snapshot"]()["tem_snapshot"] is False
assert g["salvar_com_copia"](blend, "inicial")["copia"] is None
assert not g["comparar_snapshot"]()["mudou"], g["comparar_snapshot"]()["relatorio"]
bpy.data.objects["carro"].location.x += 0.30
bpy.data.objects.remove(bpy.data.objects["bancada"], do_unlink=True)
cam.data.lens = 50
bpy.context.view_layer.update()
c = g["comparar_snapshot"]()
assert c["removidos"] == ["bancada"], c["relatorio"]
assert any("movido 0.300" in x for x in c["alterados"]["carro"]), c["relatorio"]
assert any("ERA 'medido'" in x for x in c["alterados"]["carro"]), c["relatorio"]
assert any("lente 35.0 -> 50.0" in x for x in c["alterados"]["CAM_S01"]), c["relatorio"]
dela = g["tirar_snapshot"]("estado da pessoa")
copia = g["salvar_com_copia"]()["copia"]
assert copia and os.path.exists(copia)
bpy.ops.wm.open_mainfile(filepath=blend)
assert not g["comparar_snapshot"]()["mudou"]
bpy.data.objects["carro"].location.x = 0.0
bpy.context.view_layer.update()
assert g["comparar_snapshot"]()["mudou"]
g["restaurar"](dela, ["carro"])
assert not g["comparar_snapshot"]()["mudou"], g["comparar_snapshot"]()["relatorio"]
print("snapshot: detecta a edicao, guarda copia ao salvar, viaja no .blend e restaura")

# 9. cenario realista: camadas de uso nao tocam no contrato de cor nem na camera
nova_cena()
g["caixa"]("carro", "hero", (2.0, 1.0, 1.0), (0, 2, 0))
g["caixa"]("mesa", "prop", (1.2, 0.8, 0.7), (-2.2, 1.5, 0))
g["caixa"]("caixinha", "prop", (0.2, 0.2, 0.2), (-2.0, 1.5, 0.7))
cam = g["add_camera_shot"](1, 28, (0, -5, 1.6), (85, 0, 0))
scn = bpy.context.scene
m = bpy.data.materials.new("madeira")
m.use_nodes = True
carro, mesa, caixinha = (bpy.data.objects[n] for n in ("carro", "mesa", "caixinha"))
import bmesh
for o in (mesa, caixinha):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.003, segments=2, profile=.5, affect="EDGES")
    bm.to_mesh(o.data)
    bm.free()
    o.data.materials.append(m)
antes = g["conferir_realismo"]([carro, mesa, caixinha])
assert any("carro" in x and "aresta viva" in x for x in antes), antes
assert any("madeira" in x and "cor chapada" in x for x in antes), antes
assert not any("mesa" in x and "aresta viva" in x for x in antes), antes
cor_id = {o.name: tuple(o.color) for o in (carro, mesa, caixinha)}
bpy.context.view_layer.update()          # sem isto a matriz ainda e a identidade
cam_antes = cam.matrix_world.copy()
for o in (mesa, caixinha):
    g["marcar_arestas"](o)
at = mesa.data.attributes["quina"].data
grande = max(mesa.data.polygons, key=lambda p: p.area)
assert max(at[i].value for i in grande.loop_indices) == 0.0, "desgaste vazou para a face grande"
assert max(x.value for x in at) > .5, "chanfro sem quina marcada"
g["vestir"](m, variacao=.4, poeira=.3, dedos=.5, riscos=.5, desgaste=.9, sujeira=.5, rodape=.5)
n_nos = len(m.node_tree.nodes)
g["vestir"](m, poeira=1.0)
assert len(m.node_tree.nodes) == n_nos, "vestir duas vezes empilhou camadas"
assert not any("madeira" in x for x in g["conferir_realismo"]([mesa]))
folga = (caixinha.location - mesa.location).length
giro = g["desalinhar_grupo"](mesa, [caixinha], graus=3)
assert giro != 0 and abs((caixinha.location - mesa.location).length - folga) < 1e-5
assert g["conferir_repouso"]([mesa, caixinha]) == [], g["conferir_repouso"]([mesa, caixinha])
caixinha.location.z += .004
bpy.context.view_layer.update()
ruim = g["conferir_repouso"]([mesa, caixinha])
assert len(ruim) == 1 and ruim[0][0] == "caixinha" and abs(ruim[0][1] - 4) < .2, ruim
caixinha.location.z -= .004
bpy.context.view_layer.update()
assert {o.name: tuple(o.color) for o in (carro, mesa, caixinha)} == cor_id
assert cam.matrix_world == cam_antes
r = g["verificar_id"](g["render_still"](1, os.path.join(OUT, "uso"), 1)[1])
assert r["ok"] and {"#00FF00", "#0066FF"} <= set(r["visiveis"]), r
print("cenario realista: camadas so onde devem, PASS_ID continua exato, flutuando e pego")

# 10. comparar_foto: acha trama forte, dobra fraca e cor; pelo, trama e abrigo nao estragam o contrato
import numpy as np
rng = np.random.default_rng(3)
liso = g["_borrar"](rng.normal(size=(240, 360)).astype(np.float32), 9)
liso = np.repeat((.5 + .06 * liso / liso.std())[..., None], 3, 2)
fio = np.repeat((.10 * np.sign(np.sin(np.arange(360) * 2.1)))[None, :, None].repeat(240, 0), 3, 2)
arq = {}
for nome, a in (("foto", liso), ("trama", liso + fio), ("chapado", liso * 0 + .5), ("azul", liso * np.array([.8, .9, 1.2]))):
    arq[nome] = os.path.join(OUT, nome + ".png")
    g["_gravar"](a.astype(np.float32), arq[nome])
reg = {"r": (20, 20, 340, 220)}
mede = lambda n, **k: g["comparar_foto"](arq["foto"], arq[n], reg, **k)["r"]
igual = mede("foto")
assert igual["diz"] == "dentro" and max(abs(v) for v in igual["db"]) < .01 and igual["contraste"] == 1, igual
assert "trama" in mede("trama")["diz"], mede("trama")
assert "faltam" in mede("chapado")["diz"], mede("chapado")
assert "matiz" in mede("azul", folha=os.path.join(OUT, "folha.png"))["diz"], mede("azul")
assert os.path.getsize(os.path.join(OUT, "folha.png")) > 1000
g["_gravar"](liso[::2, ::2].astype(np.float32), arq["trama"])
try:
    mede("trama")
    raise SystemExit("aceitou render menor que a foto")
except ValueError:
    pass
pano = bpy.data.materials.new("pano")
pano.use_nodes = True
nt = pano.node_tree
bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
im = nt.nodes.new("ShaderNodeTexImage")
im.image = bpy.data.images.load(arq["foto"])
nt.links.new(im.outputs[0], bsdf.inputs["Base Color"])
nm = nt.nodes.new("ShaderNodeNormalMap")
nm.inputs["Strength"].default_value = 1.0
nt.links.new(nm.outputs[0], bsdf.inputs["Normal"])
px = g["pixel_em_metros"](cam, 3.0)
assert abs(px - 3.0 * cam.data.sensor_width / cam.data.lens / 1920) < 1e-9
assert g["trama_na_distancia"](pano.copy(), .05, px) == 1.0, "apagou trama que se ve"
rug = bsdf.inputs["Roughness"].default_value
fica = g["trama_na_distancia"](pano, .0006, px)
assert abs(fica - .15) < 1e-6 and abs(nm.inputs["Strength"].default_value - .15) < 1e-6 and bsdf.inputs["Roughness"].default_value > rug
assert g["trama_na_distancia"](pano, .0006, px) == fica and abs(nm.inputs["Strength"].default_value - .15) < 1e-6, "apagou duas vezes"
g["pelo"](pano)
g["vestir"](pano, abrigo=.6, sujeira=.3)
carro.data.materials.clear()
carro.data.materials.append(pano)
r = g["verificar_id"](g["render_still"](1, os.path.join(OUT, "pano"), 1)[1])
assert r["ok"] and "#00FF00" in r["visiveis"], r
vazio = np.zeros((200, 300, 3), np.float32); bloco = vazio.copy(); bloco[50:150, 100:200] = (0, 1, 0)
for nome, a in (("vazio", vazio), ("bloco", bloco)):
    arq[nome] = os.path.join(OUT, nome + ".png"); g["_gravar"](a, arq[nome])
sai = os.path.join(OUT, "contorno.png")
fr = g["contorno_na_foto"](arq["vazio"], arq["bloco"], sai)
c = np.argwhere(g["_ler"](sai)[..., 2] > .5)
assert (c.min(0) == (50, 100)).all() and (c.max(0) == (150, 200)).all() and 390 <= len(c) <= 402, (c.min(0), c.max(0), len(c))
assert abs(fr - len(c) / 60000) < 1e-3 and g["contorno_na_foto"](arq["bloco"], arq["vazio"], sai) == 0
print("contorno_na_foto cai na borda certa")
print("comparar_foto acha trama, falta de dobra e cor; tecido e abrigo nao tocam no PASS_ID")

print("TUDO OK")
