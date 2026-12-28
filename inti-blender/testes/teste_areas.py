# inti-blender / testes / teste_areas.py
# Prova dos modulos de cena final, virtual production e animacao.
#   blender -b --factory-startup -P teste_areas.py      (ou python com bpy)
# Dados sinteticos com resposta conhecida; nada e baixado. Termina em TUDO OK.

import math
import os
import re
import struct
import sys
import tempfile

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(AQUI, "..", "skills", "inti-blender", "scripts")
OUT = tempfile.mkdtemp(prefix="inti_areas_")
g = {"__name__": "sessao"}
for s in ("setup_cena", "paleta", "blocar", "passes", "verificar", "exportar_prompt", "tremor_dados",
          "camera_viva", "antes_do_render", "luz", "lugar_real", "usd_cenario", "foto_em_3d", "mocap"):
    with open(os.path.join(SCRIPTS, s + ".py"), encoding="utf-8") as f:
        exec(compile(f.read(), s + ".py", "exec"), g)
scn = None


def nova():
    global scn
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    scn.render.resolution_x, scn.render.resolution_y, scn.render.resolution_percentage = 1920, 1080, 100
    scn.render.fps = 24
    scn.frame_start, scn.frame_end = 1, 48


def cubo(nome, dim, loc=(0, 0, 0), mat=None):
    x, y, z = (d / 2 for d in dim)
    v = [(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me = bpy.data.meshes.new(nome)
    me.from_pydata(v, [], f)
    o = bpy.data.objects.new(nome, me)
    o.location = loc
    if mat:
        me.materials.append(mat)
    scn.collection.objects.link(o)
    return o


def camera(nome, loc, alvo=(0, 0, 0), lente=35):
    d = bpy.data.cameras.new(nome)
    d.sensor_width, d.lens = 24.89, lente
    o = bpy.data.objects.new(nome, d)
    o.location = loc
    o.rotation_euler = (Vector(alvo) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scn.collection.objects.link(o)
    scn.camera = o
    return o


def luz(nome, tipo, loc, energia, **k):
    d = bpy.data.lights.new(nome, tipo)
    d.energy = energia
    for a, b in k.items():
        setattr(d, a, b)
    o = bpy.data.objects.new(nome, d)
    o.location = loc
    scn.collection.objects.link(o)
    return o


def material(nome, cor=(.6, .5, .4, 1)):
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = cor
    return m


def caminho_px(cam):
    R = []
    for f in range(scn.frame_start, scn.frame_end + 1):
        scn.frame_set(f)
        c = world_to_camera_view(scn, cam, Vector((0, 0, 0)))
        R.append((c.x * 1920, c.y * 1080))
    return np.array(R)


# 1. tremor: forca 0 nao muda nada; refazer nao soma; tirar devolve o original
nova()
cam = camera("CAM_S01", (0, -5, 1.6))
cam.keyframe_insert("location", frame=1)
cam.location.y = -4
cam.keyframe_insert("location", frame=48)
P0 = caminho_px(cam)
g["tremor"](1, "andando", forca=0)
assert np.abs(caminho_px(cam) - P0).max() < .01
g["tremor"](1, "andando")
P1 = caminho_px(cam)
g["tremor"](1, "andando")
assert np.abs(caminho_px(cam) - P1).max() < .01, "refazer somou tremor"
assert 5 < np.abs(P1 - P0).max() < 200
assert "Câmera na mão: andando" in g["manifesto"](1) and "frente +1.00" in g["manifesto"](1), g["manifesto"](1)
for t in g["TREMOR_DADOS"]:                               # ciclo sem tranco e media zero
    A = g["_curva_tremor"](t)
    passo = np.abs(np.diff(A, axis=0)).max(0)
    assert (np.abs(A[0] - A[-1]) <= 2.0 * passo + 1e-9).all() and np.abs(A.mean(0)).max() < 1e-3, t
g["tirar_tremor"](1)
assert scn.camera.name == "CAM_S01" and "CAM_S01_LIMPA" not in bpy.data.objects
assert np.abs(caminho_px(scn.camera) - P0).max() < .01
print("tremor: neutro em 0, nao soma, volta ao original, 9 gravacoes em ciclo")

# 2. enquadrar: encosta exatamente na margem; folha devolve a cena
nova()
A, B = cubo("A", (1.8, .9, .45), (1, 2, .3)), cubo("B", (.4, .4, 1.7), (2.2, 2.5, .85))
cam = camera("CAM_S01", (0, -6, 2))
for lente in (18, 35, 85):
    for d in ((0, -1, .15), (1, -1, .6), (-1, .3, .2), (0, -.001, 1)):
        cam.data.lens = lente
        g["enquadrar"](cam, [A, B], d, .08)
        c = np.array([world_to_camera_view(scn, cam, o.matrix_world @ v.co)[:] for o in (A, B) for v in o.data.vertices])
        folga = min(c[:, 0].min(), 1 - c[:, 0].max(), c[:, 1].min(), 1 - c[:, 1].max())
        assert (c[:, 2] > 0).all() and abs(folga - .08) < 2e-4, (lente, d, folga)
        assert min(abs(c[:, 0].min() + c[:, 0].max() - 1), abs(c[:, 1].min() + c[:, 1].max() - 1)) < 4e-4
antes = (scn.camera.name, scn.render.engine, scn.render.resolution_x, scn.render.filepath, len(bpy.data.cameras))
fo = g["folha_vistas"]([A, B], os.path.join(OUT, "folha.png"))
assert os.path.getsize(fo) > 3000 and not os.path.exists(fo + "._v.png")
assert antes == (scn.camera.name, scn.render.engine, scn.render.resolution_x, scn.render.filepath, len(bpy.data.cameras))
print("enquadrar: 12 quadros exatos; folha de vistas devolve a cena")

# 3. antes do render: cena boa passa; cada defeito plantado aparece
nova()
m = material("bom")
cubo("chao", (6, 6, .1), (0, 0, -.05), m)
cubo("caixa", (1, 1, 1), (0, 0, .5), m)
camera("CAM_S01", (3, -4, 2), (0, 0, .5))
assert any("nenhuma luz" in e[2] for e in g["antes_do_render"]())
luz("Sol", "SUN", (0, 0, 5), 3)
assert g["antes_do_render"]() == [], g["antes_do_render"]()
x = cubo("virada", (.8, .8, .8), (1.4, -.6, .4), m)
x.data.flip_normals()
cubo("nan", (.2, .2, .2), (-2, 0, 1)).data.vertices[0].co.x = float("nan")
cubo("zero", (.2, .2, .2), (-2, 1, 1)).scale.z = 0
cubo("escondida", (.2, .2, .2), (-2, 2, 1)).hide_render = True
mu = material("pede_uv")
ti = mu.node_tree.nodes.new("ShaderNodeTexImage")
tc = mu.node_tree.nodes.new("ShaderNodeTexCoord")
mu.node_tree.links.new(tc.outputs["UV"], ti.inputs[0])
mu.node_tree.links.new(ti.outputs[0], mu.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
cubo("sem_uv", (.2, .2, .2), (-1, 2, 1), mu)
mf = material("sem_arquivo")
tf = mf.node_tree.nodes.new("ShaderNodeTexImage")
tf.image = bpy.data.images.new("x", 4, 4)
tf.image.source, tf.image.filepath = "FILE", "/nao/existe.png"
mf.node_tree.links.new(tf.outputs[0], mf.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
cubo("sumida", (.2, .2, .2), (-1, 1, 1), mf)
bpy.context.view_layer.update()
E = g["antes_do_render"]()
for quem, txt in (("virada", "de costas"), ("nan", "NaN"), ("zero", "escala zero"), ("escondida", "some no render"),
                  ("sem_uv", "pede UV"), ("pede_uv", "imagem vazio"), ("sem_arquivo", "sumiu do disco")):
    assert any(q == quem and txt in p for _g, q, p in E), (quem, E)
assert "FALHOU" in g["relatorio_render"](E)
print("antes do render: cena boa limpa, 8 de 8 defeitos achados")

# 4. exposicao nas luzes e grupos de luz
nova()
scn.render.engine = "CYCLES"
scn.cycles.samples, scn.cycles.seed, scn.cycles.use_denoising = 48, 1, False
scn.render.resolution_x, scn.render.resolution_y = 96, 54
scn.view_settings.view_transform = "Standard"
m = material("m")
me_ = material("lampada")
me_.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1, .6, .3, 1)
me_.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 4
cubo("chao", (6, 6, .1), (0, 0, -.05), m)
cubo("caixa", (1, 1, 1), (0, 0, .5), m)
cubo("Abajur", (.3, .3, .3), (1.2, -.8, .3), me_)
camera("CAM_S01", (3, -4, 2), (0, 0, .5))
luz("Janela", "AREA", (-2, -2, 3), 60, size=1.0)
w = bpy.data.worlds.new("W")
scn.world = w
w.use_nodes = True
fundo = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
fundo.inputs[0].default_value, fundo.inputs[1].default_value = (.4, .5, .7, 1), .2


def png(nome):
    scn.render.image_settings.file_format = "PNG"
    scn.render.filepath = os.path.join(OUT, nome)
    bpy.ops.render.render(write_still=True)
    i = bpy.data.images.load(scn.render.filepath, check_existing=False)
    a = np.empty(len(i.pixels), np.float32)
    i.pixels.foreach_get(a)
    return a.reshape(54, 96, -1)[..., :3]


scn.view_settings.exposure = .8
a = png("exp_a.png")
ganho, fora = g["exposicao_nas_luzes"]()
assert abs(ganho - 2 ** .8) < 1e-5 and not fora and scn.view_settings.exposure == 0
b = png("exp_b.png")
assert np.abs(a - b).max() <= 2.1 / 255, np.abs(a - b).max() * 255
assert g["conferir_render"](os.path.join(OUT, "exp_b.png"))["ok"]
gr = g["grupos_de_luz"]()
assert set(gr) == {"Janela", "Abajur"}, gr
antes = (scn.render.filepath, scn.render.image_settings.file_format)
arq = g["render_grupos"](os.path.join(OUT, "g.exr"))
assert antes == (scn.render.filepath, scn.render.image_settings.file_format)
G = g["grupos_do_exr"](arq)
assert set(G) == {"Janela", "Abajur", "Mundo"}, list(G)
C = g["ler_exr_camadas"](arq)
base = next(k[:-1] for k in C if re.search(r"(^|\.)Combined\.R$", k))
tot = np.dstack([C[base + c] for c in "RGB"])
assert np.abs(g["misturar"](arq, {}) - tot).max() < 1e-3 * max(1, tot.max())
S = g["misturar"](arq, {"Janela": .3, "Abajur": (2, 1.5, 1), "Mundo": 0}, os.path.join(OUT, "noite.png"))
bpy.data.lights["Janela"].energy *= .3
s = me_.node_tree.nodes["Principled BSDF"].inputs
s["Emission Color"].default_value = (2, .9, .3, 1)
fundo.inputs[1].default_value = 0
N = np.dstack([v for k in [next(k[:-1] for k in g["ler_exr_camadas"](g["render_grupos"](os.path.join(OUT, "h.exr"))) if re.search(r"(^|\.)Combined\.R$", k))]
               for v in [g["ler_exr_camadas"](os.path.join(OUT, "h.exr"))[k + c] for c in "RGB"]])
assert abs(S.mean() / N.mean() - 1) < .03, (S.mean(), N.mean())
assert os.path.getsize(os.path.join(OUT, "noite.png")) > 1000
print(f"luz: exposicao virou potencia; grupos somam a imagem; mistura bate com render novo ({100 * abs(S.mean() / N.mean() - 1):.1f}% na media)")

# 5. lugar real: .hgt e .osm ficticios com medida conhecida
nova()
C0 = (-23.5, -46.5)
lado = 1201
yy, xx = np.mgrid[0:lado, 0:lado]
alt = (700 + (xx - 600) * .5).astype(">i2")                # sobe para leste
alt[600, 610] = -32768                                     # furo do satelite
hg = os.path.join(OUT, "S24W047.hgt")
alt.tofile(hg)
d = g["ler_hgt"](hg, C0, 500)
assert d[0].min() > 0
T = g["relevo"]("Terreno", *d)
z = g["altura_do_terreno"](T)
assert abs(z(0, 0)) < .01 and z(300, 0) > 0 > z(-300, 0) and T.data.polygons[0].normal.z > 0


def quad(i, x, y, a, b, tg):
    k = math.degrees(1 / g["RAIO_TERRA"])
    ns = "".join(f'<node id="{i}{j}" lat="{C0[0] + v * k}" lon="{C0[1] + u * k / math.cos(math.radians(C0[0]))}"/>' for j, (u, v) in enumerate(((x, y), (x + a, y), (x + a, y + b), (x, y + b))))
    tg = "".join(f'<tag k="{p}" v="{q}"/>' for p, q in tg.items())
    return ns, f'<way id="{i}">' + "".join(f'<nd ref="{i}{j}"/>' for j in (0, 1, 2, 3, 0)) + tg + "</way>"


Q = [quad(1, 10, 10, 20, 12, {"building": "yes", "height": "35 m", "name": "Torre"}),
     quad(2, -40, 10, 15, 15, {"building": "yes", "building:levels": "8", "name": "Andares"}),
     quad(3, -40, -40, 10, 10, {"building": "yes", "name": "Nada"}),
     quad(4, 40, -40, 30, 20, {"building": "yes", "height": "70;3.006", "min_height": "4,95", "name": "Museu"}),
     quad(5, 900, 900, 10, 10, {"building": "yes", "height": "9", "name": "Longe"}),
     quad(6, -80, 60, 20, 20, {"building": "yes", "height": "10", "name": "Contorno"}),
     quad(7, -78, 62, 10, 10, {"building:part": "yes", "height": "22", "min_height": "4", "name": "Parte"})]
osm = os.path.join(OUT, "m.osm")
open(osm, "w").write("<osm>" + "".join(q[0] for q in Q) + "".join(q[1] for q in Q) + "</osm>")
ct = g["ll_para_m"](*g["centro_do_lugar"](osm, "torre"), C0)
assert math.hypot(ct[0] - 20, ct[1] - 16) < .01, ct
P = g["predios"](osm, C0, 300, juntar=None)
O = {o.name: o for o in P["objetos"]}
bpy.context.view_layer.update()
assert set(O) == {"Torre", "Andares", "Nada", "Museu", "Parte"}, set(O)
assert all(abs(p - q) < .02 for p, q in zip(O["Torre"].dimensions, (20, 12, 35))), O["Torre"].dimensions[:]
assert abs(O["Andares"].dimensions.z - 24) < .01 and abs(O["Nada"].dimensions.z - 6) < .01
assert [O[n]["evidencia"] for n in ("Torre", "Andares", "Nada", "Museu")] == ["estimado", "estimado", "chutado", "chutado"]
assert abs(min(v.co.z for v in O["Museu"].data.vertices) - 4.95) < .01 and "Museu" in P["relatorio"]
assert all(p.normal.dot(p.center - sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)) > 0 for o in O.values() for p in o.data.polygons)
P = g["predios"](osm, C0, 300, terreno=T)
assert P["objetos"][0]["categoria"] == "arquitetura" and P["conta"] == {"altura": 2, "andares": 1, "sem": 2}
print("lugar real: relevo sem furo, 5 predios em metros, dado estranho avisado")

# 6. USD: confere, avisa procedural, variante muda sem tocar no original
nova()
m = material("madeira")
n = m.node_tree.nodes.new("ShaderNodeTexNoise")
m.node_tree.links.new(n.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Roughness"])
cubo("Chao", (5, 5, .1), (0, 0, -.05))
cubo("Mesa", (1.2, .7, .4), (1, 2, .2), m)
camera("CAM_S01", (0, -4, 1.6))
luz("Sol", "SUN", (0, 0, 4), 3)
usd = os.path.join(OUT, "sala.usdc")
r = g["exportar_usd"](usd)
assert r["ok"] and "3 malhas" not in r["relatorio"] and "2 malhas" in r["relatorio"] and list(r["perde"]) == ["madeira"] and r["luzes"], r["relatorio"]
bpy.data.objects["Mesa"].location.x += .05
bpy.context.view_layer.update()
assert not g["conferir_usd"](usd)["ok"], "nao viu 5 cm de diferenca"
v = os.path.join(OUT, "versoes.usda")
tam = os.path.getsize(usd)
g["variantes_usd"](v, "sala.usdc", "/root/Mesa", "posicao", {"centro": {}, "canto": {"loc": (1.8, 2, .2)}, "sem": {"visivel": False}})
g["variantes_usd"](v, "sala.usdc", "/root/Chao", "piso", {"com": {}, "sem": {"visivel": False}})
from pxr import Usd, UsdGeom  # noqa: E402
st = Usd.Stage.Open(v)
p = st.GetPrimAtPath("/cenario/Mesa")
x = lambda: round(UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0).ExtractTranslation()[0], 3)  # noqa: E731
vs = p.GetVariantSet("posicao")
L = []
for k in ("centro", "canto", "sem"):
    vs.SetVariantSelection(k)
    L.append((x(), str(UsdGeom.Imageable(p).ComputeVisibility())))
assert L == [(1.0, "inherited"), (1.8, "inherited"), (1.0, "invisible")], L
assert os.path.getsize(usd) == tam and st.GetPrimAtPath("/cenario/Chao").GetVariantSets().GetNames() == ["piso"]
print("USD: confere em mm, pega 5 cm, avisa procedural, 3 versoes de um objeto")

# 7. foto em 3D: profundidade de raio, relativa inversa, e escala por medida
nova()
cubo("parede", (6, .1, 3), (0, 4, 1.5))
cubo("piso", (6, 8, .1), (0, 0, -.05))
cubo("cx", (1, 1, 1), (.4, 1.5, .5))
cam = camera("CAM_S01", (0, -3, 1.5), (0, 2, .9))
bpy.context.view_layer.update()
W, H = 160, 90
fov = g["fov_da_camera"](cam)
X, Y = g["_direcoes"](H, W, fov)
dg = bpy.context.evaluated_depsgraph_get()
Z = np.full((H, W), np.inf)
R3 = cam.matrix_world.to_3x3()
for j in range(H):
    for i in range(W):
        d = Vector((X[j, i], Y[j, i], -1))
        ok, p, *_ = scn.ray_cast(dg, cam.matrix_world.translation, (R3 @ d).normalized())
        if ok:
            Z[j, i] = (p - cam.matrix_world.translation).length / d.length
REL = np.where(np.isfinite(Z), 1 / Z, 0)
REL = (REL - REL.min()) / np.ptp(REL)
pts = [(u, w, Z[w, u]) for u, w in ((80, 85), (95, 55), (20, 30), (150, 70))]
assert all(math.isfinite(p[2]) for p in pts)
Zr, erro = g["profundidade_relativa"](REL, pts)
assert erro < .02 and np.nanmax(np.abs(Zr / Z - 1)[np.isfinite(Z)]) < .06, erro
Zc = g["escala_por_medida"](Z * 1.17, fov, (20, 30), (150, 70), np.linalg.norm(
    np.array([X[30, 20], Y[30, 20], -1]) * Z[30, 20] - np.array([X[70, 150], Y[70, 150], -1]) * Z[70, 150]))
assert np.nanmax(np.abs(Zc / Z - 1)[np.isfinite(Z)]) < 1e-9
o = g["malha_de_profundidade"]("Fundo", Zc, fov)
o.matrix_world = cam.matrix_world
bpy.context.view_layer.update()
co = np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices])
alvos = np.minimum.reduce([np.abs(co[:, 1] - 3.95), np.abs(co[:, 2]), np.abs(co[:, 1] - 1.0), np.abs(co[:, 2] - 1.0),
                           np.abs(co[:, 0] + .1), np.abs(co[:, 0] - .9)])
assert np.quantile(alvos, .98) < .002, np.quantile(alvos, .98)
c = [world_to_camera_view(scn, cam, o.matrix_world @ o.data.vertices[l.vertex_index].co) for l in list(o.data.loops)[::501]]
u = [o.data.uv_layers[0].data[i].uv for i in range(0, len(o.data.loops), 501)]
assert max(abs(a.x - b.x) + abs(a.y - b.y) for a, b in zip(c, u)) < 1e-3, "foto nao cai no lugar"
i = bpy.data.images.new("f", W, H)
i.filepath_raw, i.file_format = os.path.join(OUT, "f.png"), "PNG"
i.save()
g["vestir_com_foto"](o, os.path.join(OUT, "f.png"))
print("foto em 3D: vertice no lugar, mapa relativo e escala errada corrigidos, UV casa com a camera")

# 8. mocap: rig que patina e treme; travar segura o pe e e reversivel
nova()
scn.frame_end = 120
arm = bpy.data.armatures.new("Rig")
rig = bpy.data.objects.new("Rig", arm)
scn.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
ant = None
for nome, a, b in (("quadril", (0, 0, .95), (0, 0, 1.1)), ("coxa", (0, 0, .95), (0, -.04, .5)), ("canela", (0, -.04, .5), (0, 0, .08)), ("pe", (0, 0, .08), (0, -.15, .02))):
    e = arm.edit_bones.new(nome)
    e.head, e.tail, e.parent = a, b, ant
    ant = e
bpy.ops.object.mode_set(mode="OBJECT")
rng = np.random.default_rng(3)
pb = rig.pose.bones
for b in pb:
    b.rotation_mode = "XYZ" if b.name != "coxa" else "QUATERNION"
from mathutils import Euler  # noqa: E402
for f in range(1, 121):                                    # apoio 1-60 (deslizando 1 cm/s), passo, apoio
    s = min(max((f - 60) / 20, 0), 1)
    arco = math.sin(math.pi * s)
    pb["quadril"].location = (0, 0, 0)
    rig.location = (0, -.0004 * f - .5 * s, -.03 - .01 * arco)
    pb["coxa"].rotation_quaternion = Euler((-.25 - .7 * arco + rng.normal(0, .006), 0, 0)).to_quaternion()
    pb["canela"].rotation_euler.x = .5 + 1.0 * arco + rng.normal(0, .006)
    for b, k in (("coxa", "rotation_quaternion"), ("canela", "rotation_euler")):
        pb[b].keyframe_insert(k, frame=f)
    rig.keyframe_insert("location", frame=f)
t0 = g["medir_patinacao"](rig, "pe")
assert t0["mm_por_quadro"] > 2 and 40 < t0["apoio"].sum() < 118, (t0["mm_por_quadro"], t0["apoio"].sum())
fc0 = {(c.data_path, c.array_index): [k.co[1] for k in c.keyframe_points] for c in g["curvas_de"](rig)}
g["suavizar_giros"](rig, 5)
t1 = g["medir_patinacao"](rig, "pe", apoio=t0["apoio"])["mm_por_quadro"]
assert t1 < .6 * t0["mm_por_quadro"], (t0["mm_por_quadro"], t1)
r = g["travar_pes"](rig, ["pe"])["pe"]
assert r["depois"] < .3 and r["falta_mm"] < 5, r
g["destravar_pes"](rig)
assert not any(b.constraints for b in pb) and not any(o.name.startswith("ALVO_") for o in bpy.data.objects)
assert abs(g["medir_patinacao"](rig, "pe", apoio=t0["apoio"])["mm_por_quadro"] - t1) < .01
J = np.cumsum(np.full((60, 4, 3), .2), 1) + rng.normal(0, .01, (60, 4, 3))
Jr = g["ossos_rigidos"](J, [-1, 0, 1, 2])
assert np.ptp(np.linalg.norm(np.diff(Jr, axis=1), axis=2), axis=0).max() < 1e-9
print(f"mocap: deslize {t0['mm_por_quadro']} -> {t1} (suave) -> {r['depois']} mm/quadro (travado); destrava limpo")
print("TUDO OK", bpy.app.version_string)
