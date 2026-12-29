# inti-blender / testes / teste_liquidos.py
# Prova do liquidos.py: conta de volume, nivel, fio, bolhas, foco e render.
#   blender -b --factory-startup -P teste_liquidos.py      (ou python com bpy)
# Termina em TUDO OK.

import math
import os
import tempfile

import bpy
import bmesh  # depois do bpy: no python com bpy ele so existe assim
import numpy as np
from mathutils import Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(AQUI, "..", "skills", "inti-blender", "scripts")
OUT = tempfile.mkdtemp(prefix="inti_liq_")
g = {"__name__": "sessao"}
for s in ("setup_cena", "liquidos", "antes_do_render"):
    with open(os.path.join(SCRIPTS, s + ".py"), encoding="utf-8") as f:
        exec(compile(f.read(), s + ".py", "exec"), g)
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.fps, scn.frame_start, scn.frame_end = 24, 1, 120


def recusa(fn, *a, **k):
    n = len(bpy.data.objects)
    try:
        fn(*a, **k)
    except ValueError:
        assert len(bpy.data.objects) == n, "recusou e deixou objeto para tras"
        return
    raise SystemExit("aceitou o que devia recusar")


def malha(o, frame):
    scn.frame_set(frame)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = e.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    v = np.array([p.co[:] for p in me.vertices])
    vol = bm.calc_volume(signed=True) * 1e6
    bm.free()
    e.to_mesh_clear()
    return v, vol


# 1. volume e nivel: cilindro tem conta exata, e ida e volta fecha no copo torto
cil = [(0, 0), (.03, 0), (.03, .1)]
assert abs(g["volume_ml"](cil) - math.pi * 3 ** 2 * 10) < .01
assert abs(g["nivel_do_volume"](cil, math.pi * 45) - .05) < 1e-6
copo = [(0, .007), (.015, .0075), (.02, .024), (.026, .062)]
for ml in (5, 20, 50):
    assert abs(g["volume_ml"](copo, g["nivel_do_volume"](copo, ml)) - ml) < .05
recusa(g["nivel_do_volume"], copo, 500)

# 2. encher: fio obedece a queda livre, o volume da malha bate com o servido
m = g["mat_liquido"]("LEITE", (.8, .75, .65))
E = g["encher"]("LEITE", copo, (.002, 0, .15), .0023, 8, 4, mat=m)
v0 = 8e-6 / (math.pi * .0023 ** 2)
assert abs(E["velocidade"] - math.sqrt(v0 ** 2 + 2 * 9.81 * (.15 - .007))) < .01, E
assert abs(math.pi * E["raio"] ** 2 * E["velocidade"] - 8e-6) < 1e-8, "a vazao nao se conserva no fio"
_, vol = malha(E["corpo"], E["fim"])
assert 32 <= vol < 32 * 1.07, vol                          # sobra = menisco + encaixe no copo
_, meio = malha(E["corpo"], int(E["chega"]) + 48)
assert abs(meio - 16) < 1.8, meio
v, _ = malha(E["fio"], 3)
assert abs(v[:, 2].min() - (.15 - v0 / 12 - 9.81 / 2 / 144)) < 1e-5, "ponta do fio fora da queda livre"
v, vf = malha(E["fio"], 60)
assert vf > 0 and v[:, 2].min() < E["nivel"](60) < v[:, 2].max(), "fio nao encosta no liquido, ou esta do avesso"
scn.frame_set(1)
assert E["corpo"].hide_render and not E["fio"].hide_render
scn.frame_set(E["fim"])
assert not E["corpo"].hide_render and E["fio"].hide_render
recusa(g["encher"], "X", copo, (0, 0, .15), .0023, 8, 60)       # transborda
recusa(g["encher"], "X", copo, (.05, 0, .15), .0023, 8, 4)      # fora do copo
recusa(g["encher"], "X", copo, (0, 0, .03), .0023, 8, 4)        # bico afogado
print(f"encher: 32 ml servidos, {vol:.1f} ml na malha; fio a {E['velocidade']:.2f} m/s")

# 3. bolhas: dentro do copo, na altura do liquido, sem atravessar umas as outras
B = g["bolhas"]("BOLHAS", copo, E["nivel"], (.002, 0), n=40)
for f in (40, 80, 118):
    scn.frame_set(f)
    viva = [o for o in B if o.scale[0] > 1e-5]
    W = g["raio_no_nivel"](copo, E["nivel"](f))
    assert all(math.hypot(*o.location[:2]) + o.scale[0] < W + 2e-4 for o in viva), f
    assert all(abs(o.location.z - E["nivel"](f)) < 8e-4 for o in viva), f
    pior = max([o.scale[0] + p.scale[0] - (o.location - p.location).length for i, o in enumerate(viva) for p in viva[:i]], default=0)
    assert pior < 3e-4, (f, pior)
assert len(viva) > 15, len(viva)
C = g["bolhas"]("PRONTAS", copo, .03, n=30, frames=(1, 1), prontas=True)
assert all(o.scale[0] > 3e-4 and abs(o.location.z - .03) < 1e-6 for o in C)
print("bolhas: dentro do copo, no nivel, sem se atravessar;", len(viva), "vivas no fim")

# 4. foco: a conta bate com a da lente fina, feita por outro caminho
perto, longe = g["profundidade_de_campo"](50, 8, .25)
borrao = lambda d: abs(.05 / 8 * (d - .25) / d * .05 / (.25 - .05)) * 1500 / .02489
assert abs(borrao(perto) - 1) < .02 and abs(borrao(longe) - 1) < .02, (borrao(perto), borrao(longe))
cd = bpy.data.cameras.new("CAM")
cam = bpy.data.objects.new("CAM", cd)
scn.collection.objects.link(cam)
cd.sensor_width, cd.lens = 24.89, 50
cam.location = (0, -.25, .12)
cam.rotation_euler = (Vector((0, 0, .03)) - cam.location).to_track_quat("-Z", "Y").to_euler()
scn.camera = cam
mm = g["camera_macro"](cam, lambda f: (0, 0, E["nivel"](f)))
assert 0 < mm < 20 and cd.clip_start < .0021, mm

# 5. torno: quina viva marcada, curva nao
o = g["torno"]("COPO", [(0, 0), (.03, 0), (.03, .07), (.0285, .07), (.0285, .004), (0, .004)], m)
viva = np.empty(len(o.data.edges), bool)
o.data.attributes["sharp_edge"].data.foreach_get("value", viva)
assert viva.sum() == 4 * 128, viva.sum()
_, vol = malha(o, 1)
assert abs(vol - math.pi * (.03 ** 2 * .07 - .0285 ** 2 * .066) * 1e6) < .3, vol

# 6. tudo renderiza: creme, cha, pelicula e vapor sem no solto nem preto
E["corpo"].data.materials[0] = g["mat_espuma"]("CREMA", (.002, 0))
E["fio"].data.materials[0] = g["mat_liquido"]("CHA", (.8, .3, .05), turvo=0)
va = g["vapor"]("VAPOR", (0, 0, .062), .026)
bpy.data.objects.remove(o)
for c in C:
    c.hide_render = True
    c.animation_data_clear()
w = bpy.data.worlds.new("W")
scn.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (.02, .02, .02, 1)
ld = bpy.data.lights.new("L", "AREA")
ld.energy, ld.size = 4, .2
luz = bpy.data.objects.new("L", ld)
luz.location = (0, .1, .5)
scn.collection.objects.link(luz)
r = scn.render
r.engine, r.resolution_x, r.resolution_y, scn.cycles.samples = "CYCLES", 160, 160, 8
r.image_settings.color_depth = "16"


def foto(nome, frame=100):
    scn.frame_set(frame)
    r.filepath = os.path.join(OUT, nome + ".png")
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(r.filepath)
    a = np.array(im.pixels[:]).reshape(160, 160, 4)[..., :3]
    return a


cam.location = (0, -.12, .22)
cam.rotation_euler = (Vector((0, 0, .04)) - cam.location).to_track_quat("-Z", "Y").to_euler()
g["camera_macro"](cam, (0, 0, E["nivel"](100)))
com = foto("com")
va.hide_render = True
sem = foto("sem")
c = sem[60:100, 60:100].mean((0, 1))
assert c[0] > c[1] > c[2] > .02, ("creme sem cor de creme", c)
assert abs(com - sem).mean() > 1e-3 and com[120:].mean() > sem[120:].mean(), "vapor nao aparece"
scn.frame_set(100)
drv = [d for mt in bpy.data.materials for d in (mt.node_tree.animation_data.drivers if mt.node_tree and mt.node_tree.animation_data else ())]
assert drv and all(d.driver.is_simple_expression and d.driver.is_valid for d in drv), "driver pede Auto Run"
for f in (1, 100):                                          # no 1 quase toda bolha ainda esta encolhida
    scn.frame_set(f)
    E_ = [e for e in g["antes_do_render"]() if e[0] == "erro"]
    assert not E_, E_
B[0].scale.x = 0
B[0].animation_data_clear()
bpy.context.view_layer.update()
assert any(e[1] == B[0].name and "escala zero" in e[2] for e in g["antes_do_render"]()), "escala zero de verdade passou"
print("render: creme com cor, vapor aparece, animacao de material sem Auto Run")
print("TUDO OK", bpy.app.version_string)
